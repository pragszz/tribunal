"""A fake model, so that tests make no network calls."""

import asyncio
import json

from app.participants import PARTICIPANTS
from app.workflow import Reply
from tests.test_outputs import RULING, SPEECH

GOOD = {p.key: json.dumps(SPEECH if p.role == "advocate" else RULING) for p in PARTICIPANTS}
BAD = "I would rather not say."
HANG = object()


class FakeModel:
    """Answers well unless `answers` gives a participant other replies, in order.

    An answer is text, an exception to raise, HANG, or an async function to wait for.
    """

    def __init__(self, **answers):
        self.answers = {key.replace("_", "-"): list(value) for key, value in answers.items()}
        self.calls = []  # (participant, model, messages)
        self.stopped = []

    async def complete(self, model, messages):
        system = messages[0]["content"]
        [key] = [p.key for p in PARTICIPANTS if p.profile in system]
        self.calls.append((key, model, messages))
        queue = self.answers.get(key)
        answer = queue.pop(0) if queue else GOOD[key]
        try:
            await asyncio.sleep(0)
            if answer is HANG:
                await asyncio.Event().wait()
            if isinstance(answer, Exception):
                raise answer
            if callable(answer):
                await answer()
                answer = GOOD[key]
        except asyncio.CancelledError:
            self.stopped.append(key)
            raise
        return Reply(answer)

    def called(self):
        return [key for key, _, _ in self.calls]
