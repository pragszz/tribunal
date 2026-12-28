"""The deployed app: health check, staying awake, and the host's settings."""

import re
import sqlite3
from pathlib import Path

import pytest

from tests.fakes import HANG, FakeModel
from tests.test_pages import begin, finish

SETTINGS = (Path(__file__).parent.parent / "render.yaml").read_text("utf-8")


def test_health_check_answers_without_starting_anything(site):
    model = FakeModel()
    client, store = site(model)
    response = client.get("/health")
    assert (response.status_code, response.json()) == (200, {"status": "ok"})
    assert store.runs_today() == 0 and model.calls == []


def test_health_check_fails_without_a_working_database(site):
    client, store = site()
    with sqlite3.connect(store.path) as db:
        db.execute("ALTER TABLE runs RENAME TO lost")
    with pytest.raises(sqlite3.OperationalError):
        client.get("/health")


def test_only_a_finished_trial_keeps_the_app_awake(site):
    client, store = site(FakeModel(jon_snow=[HANG]))
    running = begin(client)
    assert "awake.js" not in client.get("/").text
    assert "awake.js" not in client.get(f"/trials/{running}").text
    client, store = site()
    assert "awake.js" in client.get(f"/trials/{finish(client, store)}").text


def test_host_settings_hold_no_key_and_never_use_sample_mode():
    assert re.search(r"- key: OPENROUTER_API_KEY\n\s+sync: false\n", SETTINGS)
    assert "sk-or" not in SETTINGS
    assert "SAMPLE" not in SETTINGS


def test_host_runs_1_process_on_the_free_plan():
    assert "plan: free" in SETTINGS
    assert "--workers" not in SETTINGS
    assert "healthCheckPath: /health" in SETTINGS
