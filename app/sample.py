"""Sample mode: placeholder text instead of real models, for trying out the pages.

It is on only when TRIBUNAL_SAMPLE_MODE=1, and every page then says so.
"""

import asyncio
import json
import random

from app.participants import PARTICIPANTS, Message
from app.workflow import Reply

NOTE = "Sample text, not written by a model."


def sample_models(version: int) -> dict[str, str]:
    return {
        p.key: f"sample model {1 if version == 1 else n}"
        for n, p in enumerate(PARTICIPANTS, start=1)
    }


def _point(n: int) -> dict[str, str]:
    return {"point": f"Point {n}. {NOTE}", "facts": f"Facts for point {n}. {NOTE}"}


SPEECH = {
    "position": "Sample position, not written by a model.",
    "argument": [_point(1), _point(2), _point(3)],
    "strongest_point_against": {"point": NOTE, "answer": NOTE},
    "doubt": NOTE,
    "closing": NOTE,
}
RULING = {
    "main_principle": NOTE,
    "reasons": [_point(1), _point(2)],
    "strongest_objection": {"point": NOTE, "answer": NOTE},
    "doubt": NOTE,
}


class SampleClient:
    def __init__(self, longest_wait: float = 5.0):
        self.longest_wait = longest_wait

    async def complete(self, model: str, messages: list[Message]) -> Reply:
        await asyncio.sleep(random.uniform(0.2, 1) * self.longest_wait)
        if '"verdict"' in messages[0]["content"]:
            verdict = random.choice(["JUSTIFIED", "NOT JUSTIFIED"])
            return Reply(json.dumps({"verdict": verdict, **RULING}))
        return Reply(json.dumps(SPEECH))
