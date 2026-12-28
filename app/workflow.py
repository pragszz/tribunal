"""One run: 4 advocates at the same time, then 3 judges (docs/SPEC.md, sections 5 and 7).

If any participant fails, the whole run fails and the calls still going are stopped.
"""

import asyncio
import logging
import time
from dataclasses import dataclass
from typing import Protocol

from app.outputs import FormatError, Output, Ruling, Speech, parse_reply
from app.participants import (
    ADVOCATES,
    JUDGES,
    Message,
    Participant,
    advocate_prompt,
    judge_prompt,
)
from app.store import Call, Store

TIME_LIMIT = 180.0  # seconds for 1 model call
ATTEMPTS = 2  # the first reply, and 1 more if its format is wrong

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Reply:
    text: str
    model: str | None = None  # the model that answered, as reported by OpenRouter
    input_tokens: int | None = None
    output_tokens: int | None = None
    cost: float | None = None  # in US dollars


class ModelError(Exception):
    """A model call failed. The message is saved, so it must never contain a secret."""


class ModelClient(Protocol):
    async def complete(self, model: str, messages: list[Message]) -> Reply: ...


class ParticipantFailed(Exception):
    def __init__(self, participant: Participant, reason: str):
        super().__init__(f"{participant.name} {reason}")
        self.participant = participant


def _ask_again(messages: list[Message], reply: str, problems: list[str]) -> list[Message]:
    earlier = [{"role": "assistant", "content": reply}] if reply.strip() else []
    correction = (
        "Your reply did not match the required format:\n"
        + "\n".join(f"- {problem}" for problem in problems)
        + "\n\nSend the whole reply again as 1 JSON object in the required format."
    )
    return [*messages, *earlier, {"role": "user", "content": correction}]


async def _ask(
    store: Store,
    run_id: str,
    client: ModelClient,
    participant: Participant,
    model: str,
    messages: list[Message],
    output: type[Output],
    time_limit: float,
) -> Output:
    request = messages
    for attempt in range(1, ATTEMPTS + 1):
        started = time.monotonic()

        def record(result: str, reply: Reply = Reply("")) -> None:
            call = Call(
                participant=participant.key,
                attempt=attempt,
                model=model,
                reported_model=reply.model,
                seconds=round(time.monotonic() - started, 1),
                input_tokens=reply.input_tokens,
                output_tokens=reply.output_tokens,
                cost=reply.cost,
                result=result,
            )
            store.log_call(run_id, call)

        try:
            async with asyncio.timeout(time_limit):
                reply = await client.complete(model, request)
        except asyncio.CancelledError:
            record("stopped")
            raise
        except TimeoutError:
            record("too slow")
            raise ParticipantFailed(participant, "took too long to answer.") from None
        except Exception as error:
            # Other errors are logged by kind only: their text could contain a secret.
            kind = str(error) if isinstance(error, ModelError) else type(error).__name__
            record(f"error: {kind}")
            log.warning("Model call failed: %s, %s", participant.key, kind)
            raise ParticipantFailed(participant, "could not answer: the model call failed.") from None
        try:
            answer = parse_reply(reply.text, output)
        except FormatError as error:
            record("wrong format", reply)
            log.warning("Wrong format: %s, %s", participant.key, error)
            request = _ask_again(messages, reply.text, error.problems)
        else:
            record("ok", reply)
            return answer
    raise ParticipantFailed(participant, "did not answer in the required format, even after a retry.")


async def run_trial(
    store: Store, client: ModelClient, run_id: str, time_limit: float = TIME_LIMIT
) -> None:
    """Carry out a run that was created in the store. The result is saved there."""
    try:
        await _run_stages(store, client, run_id, time_limit)
    except* ParticipantFailed as group:
        first = group.exceptions[0]
        while isinstance(first, BaseExceptionGroup):
            first = first.exceptions[0]
        store.fail_run(run_id, str(first), first.participant.key)
    except* Exception as group:
        log.error("Run stopped by an error: %s", [type(e).__name__ for e in group.exceptions])
        store.fail_run(run_id, "The app had an unexpected error.")


async def _run_stages(store: Store, client: ModelClient, run_id: str, time_limit: float) -> None:
    run = store.get_run(run_id)
    sheet = run.charge_sheet
    speeches: dict[str, Speech] = {}
    rulings: dict[str, Ruling] = {}

    async def argue(advocate: Participant) -> None:
        store.set_status(run_id, advocate.key, "working")
        model = run.parts[advocate.key].model
        prompt = advocate_prompt(advocate, sheet)
        speech = await _ask(store, run_id, client, advocate, model, prompt, Speech, time_limit)
        store.save_speech(run_id, advocate.key, speech)
        speeches[advocate.key] = speech

    async def rule(judge: Participant) -> None:
        store.set_status(run_id, judge.key, "working")
        model = run.parts[judge.key].model
        prompt = judge_prompt(judge, sheet, speeches)
        rulings[judge.key] = await _ask(
            store, run_id, client, judge, model, prompt, Ruling, time_limit
        )
        # The ruling itself is saved only when all 3 are ready.
        store.set_status(run_id, judge.key, "done")

    async with asyncio.TaskGroup() as stage:
        for advocate in ADVOCATES:
            stage.create_task(argue(advocate))
    async with asyncio.TaskGroup() as stage:
        for judge in JUDGES:
            stage.create_task(rule(judge))
    store.complete_run(run_id, rulings)
