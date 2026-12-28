import time

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.store import Store
from tests.fakes import FakeModel


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Any attempt to reach the network fails the test, so tests can never cost money."""

    async def refuse(*_):
        pytest.fail("A test tried to use the network")

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", refuse)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)


@pytest.fixture
def site(tmp_path):
    """Open the app with a fake model. Use: `client, store = site(FakeModel())`."""
    opened = []

    def open_site(model=None, **options):
        store = Store(tmp_path / f"site-{len(opened)}.db")
        client = TestClient(create_app(store, model or FakeModel(), **options))
        client.__enter__()
        opened.append(client)
        return client, store

    yield open_site
    for client in opened:
        client.__exit__(None, None, None)


def wait_for(store, run_id, condition=lambda run: run.status != "running"):
    end = time.monotonic() + 5
    while time.monotonic() < end:
        run = store.get_run(run_id)
        if condition(run):
            return run
        time.sleep(0.005)
    raise AssertionError("The run did not reach the expected state")
