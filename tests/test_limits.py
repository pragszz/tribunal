"""The daily limit on trials and the limits on text length."""

import html
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import pytest

from app.charge_sheet import FIELDS, LENGTH_LIMITS, from_form, load_default, to_form
from app.limits import DAILY_LIMIT, FORM_LIMIT, REASON_LIMIT, read_daily_limit
from app.openrouter import SETTINGS
from app.store import DailyLimitReached, Store
from app.versions import models_for
from app.workflow import TIME_LIMIT
from tests.conftest import wait_for
from tests.fakes import BAD, FakeModel
from tests.test_pages import JUDGMENT, START, begin, finish

AGAIN = {"version": "2", "first_verdict": "JUSTIFIED"}


def utc(day, hour, minute=0, second=0):
    return datetime(2026, 12, day, hour, minute, second, tzinfo=timezone.utc)


def create(store, limit=None):
    return store.create_run(load_default(), 1, models_for(1), "JUSTIFIED", daily_limit=limit)


# Trials a day


def test_limit_is_10_unless_configured(monkeypatch):
    monkeypatch.delenv("TRIBUNAL_DAILY_LIMIT", raising=False)
    assert read_daily_limit() == DAILY_LIMIT == 10
    monkeypatch.setenv("TRIBUNAL_DAILY_LIMIT", "3")
    assert read_daily_limit() == 3
    monkeypatch.setenv("TRIBUNAL_DAILY_LIMIT", "0")
    assert read_daily_limit() == 0


@pytest.mark.parametrize("setting", ["ten", "-1", "1.5", "²"])
def test_wrong_setting_stops_the_app(monkeypatch, setting):
    monkeypatch.setenv("TRIBUNAL_DAILY_LIMIT", setting)
    with pytest.raises(ValueError, match="TRIBUNAL_DAILY_LIMIT"):
        read_daily_limit()


def test_run_after_the_default_limit_is_refused(site):
    model = FakeModel()
    client, store = site(model)
    for _ in range(10):
        assert "No new trials right now" not in client.get("/").text
        finish(client, store)
    calls = len(model.calls)
    response = client.post("/trials", data={**START, "defendant": "Edited name"})
    assert response.status_code == 429
    assert "No new trials right now" in response.text
    assert "Edited name" in response.text
    assert store.runs_today() == 10
    assert len(model.calls) == calls


def test_failed_runs_and_both_versions_count(site):
    client, store = site(FakeModel(jon_snow=[BAD, BAD]), daily_limit=2)
    assert store.get_run(finish(client, store)).status == "failed"
    finish(client, store, version="2")
    assert client.post("/trials", data=START).status_code == 429


def test_refused_forms_do_not_count(site):
    client, store = site(daily_limit=1)
    client.post("/trials", data={**START, "version": ""})
    assert store.runs_today() == 0


def test_at_the_limit_saved_trials_can_be_opened_and_judged_but_not_repeated(site):
    client, store = site(daily_limit=1)
    run_id = finish(client, store)
    page = client.get(f"/trials/{run_id}")
    assert page.status_code == 200
    assert "All of today&#39;s trials have been used" in page.text
    assert "/again" not in page.text
    refused = client.post(f"/trials/{run_id}/again", data=AGAIN)
    assert refused.status_code == 429
    assert store.runs_today() == 1
    assert client.post(f"/trials/{run_id}/judgment", data=JUDGMENT).status_code == 200
    assert store.get_run(run_id).final_verdict


def test_limit_of_0_switches_new_trials_off(site):
    client, store = site(daily_limit=0)
    assert "switched off" in client.get("/").text
    assert client.post("/trials", data=START).status_code == 429
    assert store.runs_today() == 0


def test_trials_reopen_at_midnight_in_india(site):
    client, store = site(daily_limit=1)
    # 23:59:59 on 28 December in India is 18:29:59 UTC.
    store.now = lambda: utc(28, 18, 29, 59)
    wait_for(store, begin(client))
    page = html.unescape(client.get("/").text)
    assert "midnight India time, at the start of Tuesday 29 December" in page
    assert "Start the trial" not in page
    store.now = lambda: utc(28, 18, 30)
    assert "Start the trial" in client.get("/").text
    wait_for(store, begin(client))
    assert client.post("/trials", data=START).status_code == 429


def test_day_starts_at_midnight_in_india_not_utc(tmp_path):
    store = Store(tmp_path / "test.db", now=lambda: utc(28, 18, 30))
    create(store)
    store.now = lambda: utc(29, 5)  # the next day in UTC, the same day in India
    assert store.runs_today() == 1


def test_users_at_the_same_moment_cannot_pass_the_limit(tmp_path):
    store = Store(tmp_path / "test.db")

    def attempt(_):
        try:
            return create(store, limit=3)
        except DailyLimitReached:
            return None

    with ThreadPoolExecutor(8) as users:
        started = [run_id for run_id in users.map(attempt, range(16)) if run_id]
    assert len(started) == store.runs_today() == 3


# Text length


@pytest.mark.parametrize("field", FIELDS, ids=lambda field: field["name"])
def test_each_field_has_a_length_limit(field):
    name, limit = field["name"], LENGTH_LIMITS[field["kind"]]
    form = to_form(load_default())
    sheet, errors = from_form({**form, name: "x" * limit})
    assert sheet and not errors
    sheet, errors = from_form({**form, name: "x" * (limit + 1)})
    assert sheet is None
    assert list(errors) == [name]
    assert f"{limit:,} characters or fewer. It has {limit + 1:,}." in errors[name]


def test_line_breaks_count_once_and_long_and_missing_fields_are_both_named():
    form = to_form(load_default())
    limit = LENGTH_LIMITS["list"]
    lines = "\r\n".join(["x"] * (limit // 2))  # 1 character and 1 line break each
    assert from_form({**form, "agreed_facts": lines})[1] == {}
    errors = from_form({**form, "agreed_facts": "x" * (limit + 1), "source": ""})[1]
    assert set(errors) == {"agreed_facts", "source"}


def test_long_field_starts_nothing_and_keeps_the_text(site):
    model = FakeModel()
    client, store = site(model)
    typed = "y" * (LENGTH_LIMITS["text"] + 1)
    response = client.post("/trials", data={**START, "question": typed})
    assert response.status_code == 422
    assert 'id="question-error"' in response.text and typed in response.text
    assert store.runs_today() == 0 and model.calls == []


def test_reason_has_a_length_limit(site):
    client, store = site()
    run_id = finish(client, store)
    address = f"/trials/{run_id}/judgment"
    long = client.post(address, data={**JUDGMENT, "final_reason": "z" * (REASON_LIMIT + 1)})
    assert long.status_code == 422
    assert 'id="final_reason-error"' in long.text
    assert store.get_run(run_id).final_verdict is None
    client.post(address, data={**JUDGMENT, "final_reason": "z" * REASON_LIMIT})
    assert len(store.get_run(run_id).final_reason) == REASON_LIMIT


def test_huge_form_is_refused_on_every_page(site):
    client, store = site()
    run_id = finish(client, store)
    for address in ("/trials", f"/trials/{run_id}/judgment", f"/trials/{run_id}/again"):
        response = client.post(address, data={**START, "extra": "x" * FORM_LIMIT})
        assert response.status_code == 413
        assert "too much text" in response.text
    assert store.runs_today() == 1


def test_longest_allowed_form_fits_even_when_encoded(site):
    # 1 of these characters takes 12 bytes in a submitted form.
    client, store = site()
    full = {field["name"]: "😀" * LENGTH_LIMITS[field["kind"]] for field in FIELDS}
    assert store.get_run(begin(client, **full)).charge_sheet.source == "😀" * 200


# Model calls


def test_model_limits_leave_room_for_slow_models():
    assert TIME_LIMIT == 180
    assert SETTINGS["max_tokens"] == 16_000
