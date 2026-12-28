"""Definition of done 2, 3 and 5: separate runs, 1 retry, and failures shown as failures."""

import asyncio
import json
import sqlite3

import pytest

from app.charge_sheet import load_default
from app.outputs import Ruling, Speech
from app.participants import ADVOCATES, JUDGES, PARTICIPANTS
from app.store import INTERRUPTED, RunNotFound, Store
from app.versions import models_for
from app.workflow import run_trial
from tests.fakes import BAD, GOOD, HANG, FakeModel
from tests.test_outputs import RULING, SPEECH

ADVOCATE_KEYS = [p.key for p in ADVOCATES]
JUDGE_KEYS = [p.key for p in JUDGES]
KEYS = ADVOCATE_KEYS + JUDGE_KEYS
BOTH_VERSIONS = pytest.mark.parametrize("version", [1, 2])
EACH = pytest.mark.parametrize("key", KEYS)


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "test.db")


def create(store, version=1, first_verdict="JUSTIFIED"):
    return store.create_run(load_default(), version, models_for(version), first_verdict)


def run(store, model, version=1, time_limit=5, **options):
    run_id = create(store, version, **options)
    asyncio.run(run_trial(store, model, run_id, time_limit))
    return store.get_run(run_id)


def everything_saved(store):
    with sqlite3.connect(store.path) as db:
        return " ".join(str(row) for row in db.execute("SELECT * FROM parts"))


# A run that works


@BOTH_VERSIONS
def test_complete_run_has_4_speeches_and_3_rulings(store, version):
    model = FakeModel()
    result = run(store, model, version)
    assert (result.status, result.failure, result.version) == ("complete", None, version)
    assert result.speeches == dict.fromkeys(ADVOCATE_KEYS, Speech.model_validate(SPEECH))
    assert result.rulings == dict.fromkeys(JUDGE_KEYS, Ruling.model_validate(RULING))
    assert {part.status for part in result.parts.values()} == {"done"}
    assert sorted(model.called()) == sorted(KEYS)


def test_versions_differ_only_in_their_models(store):
    sent = {}
    for version in (1, 2):
        model = FakeModel(judge_b=[BAD])
        result = run(store, model, version)
        assert result.status == "complete"
        assert {key: part.model for key, part in result.parts.items()} == models_for(version)
        for key, used, _ in model.calls:
            assert used == models_for(version)[key]
        sent[version] = sorted((key, json.dumps(messages)) for key, _, messages in model.calls)
    assert sent[1] == sent[2]


def test_first_verdict_is_saved_before_the_run_and_never_sent(store):
    sent = []
    for verdict in ("JUSTIFIED", "NOT JUSTIFIED"):
        run_id = create(store, first_verdict=verdict)
        assert store.get_run(run_id).first_verdict == verdict
        model = FakeModel()
        asyncio.run(run_trial(store, model, run_id))
        sent.append(sorted(json.dumps(messages) for _, _, messages in model.calls))
    assert sent[0] == sent[1]


def test_no_judge_receives_another_ruling(store):
    answers = {
        key.replace("-", "_"): [json.dumps({**RULING, "doubt": f"SECRET {key}"})]
        for key in JUDGE_KEYS
    }
    model = FakeModel(**answers)
    assert run(store, model).status == "complete"
    assert "SECRET" not in json.dumps([messages for _, _, messages in model.calls])


def test_stages_run_in_order_and_speeches_appear_as_they_finish(store):
    async def scenario():
        gate, judges_gate = asyncio.Event(), asyncio.Event()
        model = FakeModel(jon_snow=[gate.wait], judge_a=[judges_gate.wait])
        run_id = create(store)
        task = asyncio.create_task(run_trial(store, model, run_id))

        async def until(condition):
            async with asyncio.timeout(5):
                while not condition(store.get_run(run_id)):
                    await asyncio.sleep(0)
            return store.get_run(run_id)

        # All 4 advocates started together. 3 are readable while the last one works.
        early = await until(lambda r: len(r.speeches) == 3)
        assert sorted(model.called()) == sorted(ADVOCATE_KEYS)
        assert early.parts["jon-snow"].status == "working"
        assert {early.parts[key].status for key in JUDGE_KEYS} == {"waiting"}

        # 2 judges finish first. Their rulings are neither returned nor saved yet.
        gate.set()
        late = await until(
            lambda r: [r.parts[key].status for key in JUDGE_KEYS] == ["working", "done", "done"]
        )
        assert late.status == "running" and late.rulings == {}
        assert "main_principle" not in everything_saved(store)

        judges_gate.set()
        await task
        assert len(store.get_run(run_id).rulings) == 3

    asyncio.run(scenario())


# Failures


def failures():
    return {
        "error": ([RuntimeError("sk-or-secret")], "model call failed"),
        "timeout": ([HANG], "took too long"),
        "format": ([BAD, BAD], "required format"),
    }


@BOTH_VERSIONS
@EACH
@pytest.mark.parametrize("kind", ["error", "timeout", "format"])
def test_any_failure_fails_the_run_and_leaves_no_ruling(store, version, key, kind):
    answers, reason = failures()[kind]
    model = FakeModel(**{key.replace("-", "_"): answers})
    result = run(store, model, version, time_limit=0.15 if kind == "timeout" else 5)

    assert result.status == "failed"
    assert result.failed_participant == key
    assert reason in result.failure
    assert "secret" not in result.failure
    assert result.parts[key].status == "failed"
    assert result.rulings == {}
    assert "main_principle" not in everything_saved(store)
    assert model.called().count(key) == (2 if kind == "format" else 1)
    assert not {"waiting", "working"} & {part.status for part in result.parts.values()}

    if key in ADVOCATE_KEYS:
        assert not set(model.called()) & set(JUDGE_KEYS)
        assert key not in result.speeches
    else:
        assert set(result.speeches) == set(ADVOCATE_KEYS)


@EACH
def test_1_bad_reply_is_asked_again_with_the_reasons(store, key):
    model = FakeModel(**{key.replace("-", "_"): [BAD, GOOD[key]]})
    assert run(store, model).status == "complete"
    first, second = [messages for called, _, messages in model.calls if called == key]
    assert second[: len(first)] == first
    assert second[-2] == {"role": "assistant", "content": BAD}
    assert "not valid JSON" in second[-1]["content"]


def test_an_empty_reply_is_also_asked_again(store):
    model = FakeModel(judge_a=["", GOOD["judge-a"]])
    assert run(store, model).status == "complete"
    retry = [messages for key, _, messages in model.calls if key == "judge-a"][1]
    assert all(message["content"] for message in retry)


def test_a_failure_stops_the_calls_that_are_still_going(store):
    model = FakeModel(jon_snow=[RuntimeError()], grey_worm=[HANG])
    result = run(store, model, time_limit=30)
    assert model.stopped == ["grey-worm"]
    assert result.parts["grey-worm"].status == "stopped"


def test_2_failures_at_once_still_give_1_failed_run(store):
    model = FakeModel(judge_a=[RuntimeError()], judge_b=[RuntimeError()], judge_c=[RuntimeError()])
    result = run(store, model)
    assert result.status == "failed"
    assert result.failed_participant in JUDGE_KEYS
    assert result.rulings == {}


def test_an_unexpected_error_in_the_app_fails_the_run(store, monkeypatch):
    def broken(*_):
        raise sqlite3.OperationalError("disk is full")

    monkeypatch.setattr(store, "save_speech", broken)
    result = run(store, FakeModel())
    assert result.status == "failed"
    assert result.failure == "The app had an unexpected error."


# Saved runs


def test_restart_fails_only_the_runs_that_were_going(store):
    complete = run(store, FakeModel()).id
    failed = run(store, FakeModel(judge_a=[RuntimeError()]))
    going = create(store)
    store.save_speech(going, "jon-snow", Speech.model_validate(SPEECH))

    reopened = Store(store.path)
    assert reopened.fail_interrupted_runs() == 1
    result = reopened.get_run(going)
    assert (result.status, result.failure) == ("failed", INTERRUPTED)
    assert list(result.speeches) == ["jon-snow"]
    assert reopened.get_run(complete).status == "complete"
    assert reopened.get_run(failed.id) == failed


def test_a_run_cannot_be_completed_without_every_output(store):
    rulings = dict.fromkeys(JUDGE_KEYS, Ruling.model_validate(RULING))
    run_id = create(store)
    with pytest.raises(ValueError):
        store.complete_run(run_id, {"judge-a": rulings["judge-a"]})
    with pytest.raises(ValueError):
        store.complete_run(run_id, rulings)  # no speeches yet
    assert store.get_run(run_id).status == "running"
    assert "main_principle" not in everything_saved(store)


@pytest.mark.parametrize("status", ["running", "failed"])
def test_a_ruling_is_hidden_unless_the_run_is_complete(store, status):
    """A second safeguard, in case a ruling ever reaches the database too early."""
    run_id = create(store)
    if status == "failed":
        store.fail_run(run_id, "A reason.")
    with sqlite3.connect(store.path) as db:
        db.execute(
            "UPDATE parts SET status = 'done', output = ? WHERE participant = 'judge-a'",
            (json.dumps(RULING),),
        )
    assert store.get_run(run_id).rulings == {}


def test_a_failed_run_cannot_become_complete(store):
    result = run(store, FakeModel(judge_c=[RuntimeError()]))
    with pytest.raises(ValueError):
        store.complete_run(result.id, dict.fromkeys(JUDGE_KEYS, Ruling.model_validate(RULING)))
    assert store.get_run(result.id) == result


@pytest.mark.parametrize("verdict", ["", "justified", "MAYBE"])
def test_first_verdict_must_be_an_allowed_verdict(store, verdict):
    with pytest.raises(ValueError):
        create(store, first_verdict=verdict)


def test_later_changes_do_not_reach_a_saved_run(store):
    sheet = load_default()
    models = models_for(1)
    run_id = store.create_run(sheet, 1, models, "JUSTIFIED")
    models["judge-a"] = "another/model"
    assert store.get_run(run_id).charge_sheet == sheet
    assert store.get_run(run_id).parts["judge-a"].model == models_for(1)["judge-a"]


def test_runs_have_long_addresses_and_unknown_ones_are_not_found(store):
    first, second = create(store), create(store)
    assert first != second and len(first) >= 20
    with pytest.raises(RunNotFound):
        store.get_run("unknown")
