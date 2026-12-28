"""Definition of done 2, 4 and 5, and the user's own judgments, as seen on the pages."""

import asyncio
import html
import json
import re

import pytest
from fastapi.testclient import TestClient

from app.charge_sheet import load_default, to_form
from app.main import create_app
from app.participants import ADVOCATES, JUDGES, PARTICIPANTS
from app.sample import SampleClient, sample_models
from app.store import JudgmentRefused, Store
from app.versions import models_for
from tests.conftest import wait_for
from tests.fakes import BAD, HANG, FakeModel
from tests.test_outputs import RULING, SPEECH

START = {**to_form(load_default()), "version": "1", "first_verdict": "JUSTIFIED"}
JUDGMENT = {"final_verdict": "NOT JUSTIFIED", "final_reason": "There was still time."}


def begin(client, **changes):
    response = client.post("/trials", data={**START, **changes}, follow_redirects=False)
    assert response.status_code == 303
    return response.headers["location"].rsplit("/", 1)[1]


def finish(client, store, **changes):
    run_id = begin(client, **changes)
    wait_for(store, run_id)
    return run_id


def text(client, run_id):
    return html.unescape(client.get(f"/trials/{run_id}").text)


def card(page, key):
    return re.search(rf'<article class="card" id="{key}".*?</article>', page, re.S)[0]


def distinct_answers():
    """Every participant says something different, and the judges disagree."""
    answers = {a.key: {**SPEECH, "doubt": f"Doubt of {a.key}"} for a in ADVOCATES}
    for judge, verdict in zip(JUDGES, ["JUSTIFIED", "NOT JUSTIFIED", "JUSTIFIED"]):
        answers[judge.key] = {**RULING, "verdict": verdict, "doubt": f"Doubt of {judge.key}"}
    return {key.replace("-", "_"): [json.dumps(value)] for key, value in answers.items()}


# Starting a trial


@pytest.mark.parametrize("version", ["1", "2"])
def test_both_versions_run_in_the_same_app(site, version):
    client, store = site()
    run_id = finish(client, store, version=version, first_verdict="NOT JUSTIFIED")
    run = store.get_run(run_id)
    assert (run.status, run.version, run.first_verdict) == ("complete", int(version), "NOT JUSTIFIED")
    page = text(client, run_id)
    assert f"Version {version}" in page
    for key, model in models_for(int(version)).items():
        assert f"Played by {model}<" in card(page, key)


@pytest.mark.parametrize(
    "name, value",
    [("version", ""), ("version", "3"), ("first_verdict", ""), ("first_verdict", "MAYBE")],
)
def test_trial_needs_a_version_and_a_first_verdict(site, name, value):
    model = FakeModel()
    client, _ = site(model)
    response = client.post("/trials", data={**START, name: value})
    assert response.status_code == 422
    assert f'id="{name}-error"' in response.text
    assert model.calls == []


def test_no_choice_is_made_for_the_user(site):
    assert " checked" not in site()[0].get("/").text


def test_without_models_no_trial_starts(tmp_path):
    store = Store(tmp_path / "test.db")
    with TestClient(create_app(store, client=None)) as client:
        response = client.post("/trials", data=START)
    assert response.status_code == 503
    assert "no trial was started" in response.text


def test_unknown_address_is_not_found(site):
    client, _ = site()
    for response in (
        client.get("/trials/unknown"),
        client.post("/trials/unknown/judgment", data=JUDGMENT),
        client.post("/trials/unknown/again", data=START),
    ):
        assert response.status_code == 404
        assert "Run not found" in response.text


# While it runs


def test_speeches_appear_as_they_finish_and_rulings_only_together(site):
    speech_gate, ruling_gate = asyncio.Event(), asyncio.Event()
    client, store = site(FakeModel(jon_snow=[speech_gate.wait], judge_a=[ruling_gate.wait]))
    run_id = begin(client)

    wait_for(store, run_id, lambda run: len(run.speeches) == 3)
    page = text(client, run_id)
    assert "3 of 4 speeches are ready" in page
    assert "Preparing a speech" in card(page, "jon-snow")
    assert SPEECH["position"] in card(page, "grey-worm")
    assert "Waiting for the speeches" in card(page, "judge-a")

    client.portal.call(speech_gate.set)
    wait_for(store, run_id, lambda run: run.parts["judge-c"].status == "done"
             and run.parts["judge-b"].status == "done")
    page = text(client, run_id)
    assert "Deciding" in card(page, "judge-a")
    assert "Waiting for the other judges" in card(page, "judge-b")
    assert 'class="verdict"' not in page
    assert "/judgment" not in page and "/again" not in page

    client.portal.call(ruling_gate.set)
    wait_for(store, run_id)
    assert text(client, run_id).count('class="verdict"') == 3


def test_running_trial_cannot_be_judged_or_repeated(site):
    client, store = site(FakeModel(jon_snow=[HANG]))
    run_id = begin(client)
    assert client.post(f"/trials/{run_id}/judgment", data=JUDGMENT).status_code == 409
    assert client.post(f"/trials/{run_id}/again", data=START).status_code == 409
    assert store.get_run(run_id).final_verdict is None


# Results


def test_results_show_every_speech_and_ruling_in_its_own_place(site):
    client, store = site(FakeModel(**distinct_answers()))
    page = text(client, finish(client, store))
    for participant in PARTICIPANTS:
        for other in PARTICIPANTS:
            found = f"Doubt of {other.key}<" in card(page, participant.key)
            assert found == (participant == other)
    defence, prosecution = page.split('id="prosecution"')
    assert 'id="jon-snow"' in defence and 'id="tyrion-lannister"' in defence
    assert 'id="daenerys-targaryen"' in prosecution and 'id="grey-worm"' in prosecution
    assert page.index("The arguments") < page.index("The rulings") < page.index("Your judgment")
    assert "trial.js" not in page


def test_verdicts_are_side_by_side_and_never_combined(site):
    client, store = site(FakeModel(**distinct_answers()))
    page = text(client, finish(client, store))
    shown = {j.key: re.findall(r'class="verdict">([^<]+)<', card(page, j.key)) for j in JUDGES}
    assert shown == {
        "judge-a": ["JUSTIFIED"], "judge-b": ["NOT JUSTIFIED"], "judge-c": ["JUSTIFIED"]
    }
    outside = page
    for judge in JUDGES:
        outside = outside.replace(card(page, judge.key), "")
    assert 'class="verdict"' not in outside
    words = re.sub(r"<[^>]+>", " ", outside).lower()
    for word in ("majority", "unanimous", "average", "overall", "panel", "score", "agree with",
                 "disagree", "2 of 3", "two of three", "2 judges", "most judges"):
        assert word not in words


def test_model_text_is_shown_as_text(site):
    script = "<script>alert(1)</script>"
    speech = json.dumps({**SPEECH, "closing": script})
    ruling = json.dumps({**RULING, "main_principle": script})
    client, store = site(FakeModel(jon_snow=[speech], judge_a=[ruling]))
    raw = client.get(f"/trials/{finish(client, store)}").text
    assert script not in raw
    assert raw.count("&lt;script&gt;alert(1)") == 2


@pytest.mark.parametrize("version", ["1", "2"])
@pytest.mark.parametrize("participant", PARTICIPANTS, ids=lambda p: p.key)
def test_failed_run_shows_a_failure_and_no_verdict(site, participant, version):
    client, store = site(FakeModel(**{participant.key.replace("-", "_"): [BAD, BAD]}))
    run_id = finish(client, store, version=version)
    page = text(client, run_id)
    assert "Run failed, no verdict" in page
    assert f"{participant.name} did not answer in the required format" in page
    assert 'class="verdict"' not in page
    assert RULING["main_principle"] not in page
    assert "/judgment" not in page
    assert page.count(SPEECH["position"]) == len(store.get_run(run_id).speeches)
    if participant in JUDGES:
        assert page.count(SPEECH["position"]) == 4
    assert client.post(f"/trials/{run_id}/judgment", data=JUDGMENT).status_code == 409


# The user's judgment


def test_judgment_is_saved_and_shown_beside_the_first_verdict(site):
    client, store = site()
    run_id = finish(client, store)
    response = client.post(f"/trials/{run_id}/judgment", data=JUDGMENT)
    run = store.get_run(run_id)
    assert (run.final_verdict, run.final_reason) == ("NOT JUSTIFIED", "There was still time.")
    judgment = response.text.split('id="judgment"')[1]
    assert re.findall(r'class="verdict">([^<]+)<', judgment) == ["JUSTIFIED", "NOT JUSTIFIED"]
    assert "There was still time." in judgment


@pytest.mark.parametrize(
    "name, value", [("final_verdict", ""), ("final_verdict", "MAYBE"), ("final_reason", " \n ")]
)
def test_judgment_needs_a_verdict_and_a_reason(site, name, value):
    client, store = site()
    run_id = finish(client, store)
    response = client.post(f"/trials/{run_id}/judgment", data={**JUDGMENT, name: value})
    assert response.status_code == 422
    assert f'id="{name}-error"' in response.text
    kept = " checked" if name == "final_reason" else JUDGMENT["final_reason"]
    assert kept in response.text
    assert store.get_run(run_id).final_verdict is None


def test_judgment_cannot_be_changed(site):
    client, store = site()
    run_id = finish(client, store)
    client.post(f"/trials/{run_id}/judgment", data=JUDGMENT)
    again = {"final_verdict": "JUSTIFIED", "final_reason": "Another reason."}
    assert client.post(f"/trials/{run_id}/judgment", data=again).status_code == 409
    assert store.get_run(run_id).final_reason == "There was still time."


def test_store_refuses_a_judgment_without_a_reason(site):
    client, store = site()
    run_id = finish(client, store)
    for verdict, reason in (("JUSTIFIED", " "), ("MAYBE", "A reason")):
        with pytest.raises(JudgmentRefused):
            store.save_judgment(run_id, verdict, reason)


# The other version


@pytest.mark.parametrize("first, second", [("1", "2"), ("2", "1")])
def test_same_charge_sheet_runs_in_the_other_version(site, first, second):
    client, store = site()
    old = finish(client, store, version=first, defendant="Edited name")
    assert f"Run version {second}" in text(client, old)
    data = {"version": second, "first_verdict": "NOT JUSTIFIED"}
    new = client.post(f"/trials/{old}/again", data=data).url.path.rsplit("/", 1)[1]
    run = wait_for(store, new)
    assert (run.status, run.version, run.first_verdict) == ("complete", int(second), "NOT JUSTIFIED")
    assert run.charge_sheet == store.get_run(old).charge_sheet
    assert f'href="/trials/{old}"' in text(client, new)
    assert f'href="/trials/{new}"' in text(client, old)


def test_complete_trial_only_offers_the_other_version_and_needs_a_first_verdict(site):
    client, store = site()
    run_id = finish(client, store)
    for data in ({"version": "1", "first_verdict": "JUSTIFIED"}, {"version": "2"}):
        assert client.post(f"/trials/{run_id}/again", data=data).status_code == 422
    assert store.get_run(run_id).related == ()


@pytest.mark.parametrize("version", ["1", "2"])
def test_failed_trial_can_be_tried_again_in_either_version(site, version):
    client, store = site(FakeModel(grey_worm=[BAD, BAD]))
    failed = finish(client, store)
    data = {"version": version, "first_verdict": "JUSTIFIED"}
    new = client.post(f"/trials/{failed}/again", data=data).url.path.rsplit("/", 1)[1]
    assert wait_for(store, new).status == "complete"
    assert store.get_run(failed).status == "failed"


# Sample mode


def test_sample_mode_works_and_says_so_on_every_page(site):
    client, store = site(SampleClient(longest_wait=0), models=sample_models, sample_mode=True)
    assert "Sample mode" in client.get("/").text
    for version, models in (("1", 1), ("2", 7)):
        run_id = finish(client, store, version=version)
        assert store.get_run(run_id).status == "complete"
        page = text(client, run_id)
        assert "Sample mode" in page
        assert len(set(re.findall(r"Played by (sample model \d)<", page))) == models


def test_sample_mode_is_off_by_default(site):
    assert "Sample mode" not in site()[0].get("/").text


# Restart


def test_starting_the_server_marks_interrupted_runs(tmp_path):
    store = Store(tmp_path / "test.db")
    run_id = store.create_run(load_default(), 1, models_for(1), "JUSTIFIED")
    with TestClient(create_app(store, FakeModel())) as client:
        page = text(client, run_id)
    assert "Run failed, no verdict" in page and "restarted" in page
