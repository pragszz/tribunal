"""The OpenRouter client and the call log. No test here uses the network."""

import asyncio
import json
import sqlite3

import httpx
import pytest

from app import openrouter
from app.charge_sheet import load_default
from app.openrouter import SETTINGS, URL, OpenRouterClient, read_key
from app.participants import PARTICIPANTS
from app.store import Store
from app.versions import models_for
from app.workflow import ModelError, run_trial
from tests.fakes import BAD, GOOD, HANG, FakeModel

KEY = "test-key-that-must-stay-secret"
MESSAGES = [{"role": "user", "content": "Hello"}]


def body(text="Hi", **changes):
    return {
        "model": "lab/model-2026",
        "choices": [{"message": {"content": text}}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 5, "cost": 0.002},
        **changes,
    }


def client_that_gets(answer):
    """`answer` is a response, or a function from a request to a response."""
    requests = []

    def handle(request):
        requests.append(request)
        return answer(request) if callable(answer) else answer

    return OpenRouterClient(KEY, httpx.MockTransport(handle)), requests


def ask(client):
    return asyncio.run(client.complete("lab/model", MESSAGES))


def test_request_names_1_model_and_uses_the_shared_settings():
    client, requests = client_that_gets(httpx.Response(200, json=body()))
    ask(client)
    [request] = requests
    assert str(request.url) == URL
    assert request.headers["authorization"] == f"Bearer {KEY}"
    # No list of other models to fall back on.
    assert json.loads(request.content) == {"model": "lab/model", "messages": MESSAGES, **SETTINGS}


def test_reply_keeps_the_text_and_what_the_call_used():
    reply = ask(client_that_gets(httpx.Response(200, json=body()))[0])
    assert (reply.text, reply.model) == ("Hi", "lab/model-2026")
    assert (reply.input_tokens, reply.output_tokens, reply.cost) == (10, 5, 0.002)


def test_missing_usage_is_unknown_and_missing_text_is_empty():
    data = body(None)
    del data["usage"]
    reply = ask(client_that_gets(httpx.Response(200, json=data))[0])
    assert (reply.text, reply.cost, reply.input_tokens) == ("", None, None)


@pytest.mark.parametrize(
    "response, reason",
    [
        (httpx.Response(401, text=KEY), "HTTP 401"),
        (httpx.Response(402, json={"error": {"message": KEY}}), "HTTP 402"),
        (httpx.Response(429), "HTTP 429"),
        (httpx.Response(200, json={"error": {"message": KEY}}), "reported an error"),
        (httpx.Response(200, json=body(choices=[{"error": {"message": KEY}}])), "reported an error"),
        (httpx.Response(200, text="not JSON"), "unreadable"),
        (httpx.Response(200, json=[]), "unreadable"),
        (httpx.Response(200, json={"choices": []}), "unreadable"),
    ],
)
def test_failed_call_raises_an_error_without_secrets(response, reason):
    with pytest.raises(ModelError, match=reason) as caught:
        ask(client_that_gets(response)[0])
    assert KEY not in str(caught.value)


def test_key_does_not_appear_when_the_client_is_printed():
    assert KEY not in repr(OpenRouterClient(KEY))


def test_key_comes_from_the_environment_first_then_the_file(tmp_path, monkeypatch):
    file = tmp_path / ".env"
    assert read_key(file) is None
    file.write_text('# A comment\nOTHER=1\nOPENROUTER_API_KEY="from-file"\n')
    assert read_key(file) == "from-file"
    monkeypatch.setenv("OPENROUTER_API_KEY", "from-environment")
    assert read_key(file) == "from-environment"


def test_empty_key_counts_as_missing(tmp_path):
    file = tmp_path / ".env"
    file.write_text("OPENROUTER_API_KEY=\n")
    assert read_key(file) is None


def test_only_this_module_knows_the_address():
    folder = openrouter.Path(openrouter.__file__).parent
    users = [file.name for file in folder.glob("*.py") if "httpx" in file.read_text()]
    assert users == ["openrouter.py"]


# The call log


def trial(tmp_path, client, version=1, time_limit=5):
    store = Store(tmp_path / "test.db")
    run_id = store.create_run(load_default(), version, models_for(version), "JUSTIFIED")
    asyncio.run(run_trial(store, client, run_id, time_limit))
    return store, store.get_run(run_id), store.calls(run_id)


@pytest.mark.parametrize("version", [1, 2])
def test_whole_trial_through_the_client_is_logged(tmp_path, version):
    def answer(request):
        sent = json.loads(request.content)
        [key] = [p.key for p in PARTICIPANTS if p.profile in sent["messages"][0]["content"]]
        return httpx.Response(200, json=body(GOOD[key], model=sent["model"] + "-dated"))

    store, run, calls = trial(tmp_path, client_that_gets(answer)[0], version)
    assert run.status == "complete"
    assert {call.participant: call.model for call in calls} == models_for(version)
    for call in calls:
        assert call.reported_model == call.model + "-dated"
        assert (call.attempt, call.result) == (1, "ok")
        assert (call.input_tokens, call.output_tokens, call.cost) == (10, 5, 0.002)
        assert call.seconds >= 0
    with sqlite3.connect(store.path) as db:
        assert KEY not in "\n".join(db.iterdump())


def test_retry_error_slow_and_stopped_calls_are_logged(tmp_path):
    def results(folder, time_limit=5, **answers):
        path = tmp_path / folder
        path.mkdir()
        calls = trial(path, FakeModel(**answers), time_limit=time_limit)[2]
        return {(call.participant, call.attempt): call.result for call in calls}

    retried = results("retry", judge_a=[BAD, GOOD["judge-a"]])
    assert retried["judge-a", 1] == "wrong format" and retried["judge-a", 2] == "ok"

    failed = results("error", jon_snow=[ModelError("HTTP 402")], grey_worm=[HANG])
    assert failed["jon-snow", 1] == "error: HTTP 402"
    assert failed["grey-worm", 1] == "stopped"

    assert results("other", judge_a=[RuntimeError(KEY)])["judge-a", 1] == "error: RuntimeError"
    assert results("slow", 0.15, judge_a=[HANG])["judge-a", 1] == "too slow"
