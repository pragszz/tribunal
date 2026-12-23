"""What each agent must return (docs/SPEC.md, section 6).

A reply either matches its format completely or raises FormatError. Nothing is
repaired or filled in, so a missing verdict can never become a verdict.
"""

import json
import re
from typing import Annotated, Literal, TypeVar

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
)

CLOSING_WORD_LIMIT = 120

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


def _one_sentence(text: str) -> str:
    # A sentence end followed by the start of another sentence.
    if re.search(r"[.!?][\"'”’)]*\s+[\"'“‘(]*[A-Z]", text):
        raise ValueError("must be 1 sentence")
    return text


def _within_word_limit(text: str) -> str:
    words = len(re.findall(r"[^\s—–]+", text))
    if words > CLOSING_WORD_LIMIT:
        raise ValueError(f"must be {CLOSING_WORD_LIMIT} words or fewer, but has {words}")
    return text


class _Format(BaseModel):
    # Unknown fields are refused, so a reply cannot add a combined verdict or score.
    model_config = ConfigDict(extra="forbid", frozen=True)


class Point(_Format):
    point: Text
    facts: Text


class Rebuttal(_Format):
    point: Text
    answer: Text


class Speech(_Format):
    """An advocate's output."""

    position: Annotated[Text, AfterValidator(_one_sentence)]
    argument: Annotated[list[Point], Field(min_length=3, max_length=3)]
    strongest_point_against: Rebuttal
    doubt: Text
    closing: Annotated[Text, AfterValidator(_within_word_limit)]


class Ruling(_Format):
    """A judge's output."""

    verdict: Literal["JUSTIFIED", "NOT JUSTIFIED"]
    main_principle: Text
    reasons: Annotated[list[Point], Field(min_length=2)]
    strongest_objection: Rebuttal
    doubt: Text


class FormatError(ValueError):
    """A reply does not match its format. `problems` says why, one line each."""

    def __init__(self, problems: list[str]):
        super().__init__("; ".join(problems))
        self.problems = problems


def _no_repeated_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
    # JSON readers keep the last copy, which would silently choose between 2 verdicts.
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise FormatError(["The reply contains the same field more than once."])
    return fields


Output = TypeVar("Output", Speech, Ruling)


def parse_reply(reply: str, output: type[Output]) -> Output:
    """Read a model's reply as a Speech or a Ruling, or raise FormatError."""
    text = reply.strip()
    # Models often wrap JSON in a code block. That changes nothing in the content.
    fenced = re.fullmatch(r"```(?:json)?\s*\n(.*)\n\s*```", text, re.DOTALL | re.IGNORECASE)
    if fenced:
        text = fenced.group(1)

    try:
        data = json.loads(text, object_pairs_hook=_no_repeated_fields)
    except FormatError:
        raise
    except (ValueError, RecursionError):
        raise FormatError(["The reply is not valid JSON."]) from None
    if not isinstance(data, dict):
        raise FormatError(["The reply is not a JSON object."])

    try:
        return output.model_validate(data)
    except ValidationError as error:
        raise FormatError(
            [
                f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}"
                for item in error.errors()
            ]
        ) from None
