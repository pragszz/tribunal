"""Definition of done 3: every output follows the required format.

The retry after a bad reply belongs to the workflow and is tested there.
"""

import copy
import json
from typing import get_args

import pytest

from app.charge_sheet import ALLOWED_VERDICTS
from app.outputs import FormatError, Ruling, Speech, parse_reply

SPEECH = {
    "position": "The killing was justified because the danger was real.",
    "argument": [
        {"point": f"Point {n}", "facts": f"Agreed fact {n}"} for n in (1, 2, 3)
    ],
    "strongest_point_against": {"point": "She was unarmed.", "answer": "Drogon was near."},
    "doubt": "Whether arrest was possible.",
    "closing": "Weigh what he knew. The verdict is yours.",
}
RULING = {
    "verdict": "NOT JUSTIFIED",
    "main_principle": "Lawful authority",
    "reasons": [{"point": f"Reason {n}", "facts": f"Agreed fact {n}"} for n in (1, 2)],
    "strongest_objection": {"point": "No court was left.", "answer": "Others could decide."},
    "doubt": "Whether an attack was about to happen.",
}
BOTH = [(SPEECH, Speech), (RULING, Ruling)]


def problems(data, output):
    reply = data if isinstance(data, str) else json.dumps(data)
    with pytest.raises(FormatError) as caught:
        parse_reply(reply, output)
    return caught.value.problems


def changed(data, **changes):
    return {**copy.deepcopy(data), **changes}


@pytest.mark.parametrize("data, output", BOTH)
def test_valid_reply_is_read_unchanged(data, output):
    assert parse_reply(json.dumps(data), output).model_dump() == data


@pytest.mark.parametrize("data, output", BOTH)
@pytest.mark.parametrize("fence", ["```json\n{}\n```", "```\n{}\n```", "\n {} \n"])
def test_code_block_around_the_reply_is_allowed(data, output, fence):
    reply = fence.replace("{}", json.dumps(data, indent=2))
    assert parse_reply(reply, output).model_dump() == data


@pytest.mark.parametrize(
    "data, output, name",
    [(data, output, name) for data, output in BOTH for name in data],
)
@pytest.mark.parametrize("fault", ["missing", "empty", "null"])
def test_every_field_is_required(data, output, name, fault):
    broken = copy.deepcopy(data)
    if fault == "missing":
        del broken[name]
    elif fault == "empty":
        broken[name] = type(broken[name])()
    else:
        broken[name] = None
    assert all(problem.startswith(name) for problem in problems(broken, output))


@pytest.mark.parametrize("data, output", BOTH)
def test_blank_text_is_rejected(data, output):
    assert problems(changed(data, doubt="  \n "), output)


@pytest.mark.parametrize("data, output", BOTH)
def test_unknown_field_is_rejected(data, output):
    assert problems(changed(data, overall_verdict="JUSTIFIED"), output)


@pytest.mark.parametrize(
    "reply",
    ["", "The killing was JUSTIFIED.", '{"verdict": "JUSTIFIED"', "[]", '"JUSTIFIED"', "[" * 100_000],
)
@pytest.mark.parametrize("output", [Speech, Ruling])
def test_reply_that_is_not_a_json_object_is_rejected(reply, output):
    assert problems(reply, output)


def test_text_around_the_json_is_rejected():
    assert problems("Here is my ruling: " + json.dumps(RULING), Ruling)


# Advocates


@pytest.mark.parametrize("count", [0, 1, 2, 4])
def test_speech_needs_exactly_3_points(count):
    point = {"point": "A point", "facts": "A fact"}
    assert problems(changed(SPEECH, argument=[point] * count), Speech)


@pytest.mark.parametrize("name", ["point", "facts"])
def test_each_point_needs_a_claim_and_its_facts(name):
    broken = copy.deepcopy(SPEECH)
    broken["argument"][1][name] = ""
    assert problems(broken, Speech)[0].startswith(f"argument.1.{name}")


def test_strongest_point_against_needs_an_answer():
    broken = changed(SPEECH, strongest_point_against={"point": "She was unarmed."})
    assert problems(broken, Speech)[0].startswith("strongest_point_against.answer")


@pytest.mark.parametrize(
    "position", ["It was right. He had no choice.", 'It was "right." He had to.', "Was it? Yes."]
)
def test_position_of_2_sentences_is_rejected(position):
    assert "1 sentence" in problems(changed(SPEECH, position=position), Speech)[0]


@pytest.mark.parametrize(
    "position", ["He acted in Season 8.6 of the story", "He had, at last, no choice!"]
)
def test_position_of_1_sentence_is_accepted(position):
    assert parse_reply(json.dumps(changed(SPEECH, position=position)), Speech)


def test_closing_may_have_120_words_but_not_121():
    assert parse_reply(json.dumps(changed(SPEECH, closing="word " * 120)), Speech)
    found = problems(changed(SPEECH, closing="word " * 121), Speech)
    assert "120 words or fewer, but has 121" in found[0]


def test_dashes_do_not_hide_words_from_the_limit():
    assert problems(changed(SPEECH, closing="—".join(["word"] * 121)), Speech)


# Judges


def test_verdicts_match_the_charge_sheet():
    assert get_args(Ruling.model_fields["verdict"].annotation) == ALLOWED_VERDICTS


@pytest.mark.parametrize("verdict", ALLOWED_VERDICTS)
def test_both_verdicts_are_accepted(verdict):
    assert parse_reply(json.dumps(changed(RULING, verdict=verdict)), Ruling).verdict == verdict


@pytest.mark.parametrize(
    "verdict",
    ["justified", "UNJUSTIFIED", "JUSTIFIED.", " JUSTIFIED", "NOT  JUSTIFIED", "UNDECIDED", True, ["JUSTIFIED"]],
)
def test_any_other_verdict_is_rejected(verdict):
    assert problems(changed(RULING, verdict=verdict), Ruling)[0].startswith("verdict")


def test_2_verdicts_in_1_reply_are_rejected():
    reply = json.dumps(RULING).replace("{", '{"verdict": "JUSTIFIED", ', 1)
    assert "more than once" in problems(reply, Ruling)[0]


def test_ruling_needs_at_least_2_reasons():
    reason = {"point": "A reason", "facts": "A fact"}
    assert problems(changed(RULING, reasons=[reason]), Ruling)
    assert parse_reply(json.dumps(changed(RULING, reasons=[reason] * 3)), Ruling)


def test_a_speech_is_not_a_ruling():
    assert problems(SPEECH, Ruling)
    assert problems(RULING, Speech)
