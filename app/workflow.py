"""One run: 4 advocates at the same time, then 3 judges (docs/SPEC.md, sections 5 and 7).

If any participant fails, the whole run fails and the calls still going are stopped.
"""

import asyncio
import logging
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
from app.store import Store

TIME_LIMIT = 90.0  # seconds for 1 model call
ATTEMPTS = 2  # the first reply, and 1 more if its format is wrong

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Reply:
    text: str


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
    client: ModelClient,
    participant: Participant,
    model: str,
    messages: list[Message],
    output: type[Output],
    time_limit: float,
) -> Output:
    request = messages
    for _ in range(ATTEMPTS):
        try:
            async with asyncio.timeout(time_limit):
                reply = await client.complete(model, request)
        except TimeoutError:
            raise ParticipantFailed(participant, "took too long to answer.") from None
        except Exception as error:
            # Only the kind of error is logged: its text could contain a secret.
            log.warning("Model call failed: %s, %s", participant.key, type(error).__name__)
            raise ParticipantFailed(participant, "could not answer: the model call failed.") from None
        try:
            return parse_reply(reply.text, output)
        except FormatError as error:
            request = _ask_again(messages, reply.text, error.problems)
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
        speech = await _ask(client, advocate, model, prompt, Speech, time_limit)
        store.save_speech(run_id, advocate.key, speech)
        speeches[advocate.key] = speech

    async def rule(judge: Participant) -> None:
        store.set_status(run_id, judge.key, "working")
        model = run.parts[judge.key].model
        prompt = judge_prompt(judge, sheet, speeches)
        rulings[judge.key] = await _ask(client, judge, model, prompt, Ruling, time_limit)
        # The ruling itself is saved only when all 3 are ready.
        store.set_status(run_id, judge.key, "done")

    async with asyncio.TaskGroup() as stage:
        for advocate in ADVOCATES:
            stage.create_task(argue(advocate))
    async with asyncio.TaskGroup() as stage:
        for judge in JUDGES:
            stage.create_task(rule(judge))
    store.complete_run(run_id, rulings)
