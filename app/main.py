"""Web pages of the Tribunal."""

import asyncio
import os
from collections.abc import Callable
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.charge_sheet import (
    ALLOWED_VERDICTS,
    FIELDS,
    ChargeSheet,
    from_form,
    load_default,
    to_form,
)
from app.openrouter import OpenRouterClient, read_key
from app.participants import ADVOCATES, JUDGES, PARTICIPANTS
from app.sample import SampleClient, sample_models
from app.store import JudgmentRefused, Run, RunNotFound, Store
from app.versions import VERSIONS, models_for
from app.workflow import ModelClient, run_trial

HERE = Path(__file__).parent
templates = Jinja2Templates(directory=HERE / "templates")

CHOOSE_VERSION = "Choose a version."
CHOOSE_VERDICT = "Choose a verdict."


def _verdict_error(form: dict[str, str], name: str) -> dict[str, str]:
    return {} if form.get(name) in ALLOWED_VERDICTS else {name: CHOOSE_VERDICT}


def _version_error(form: dict[str, str], allowed: tuple[int, ...]) -> dict[str, str]:
    chosen = form.get("version")
    return {} if chosen in {str(v) for v in allowed} else {"version": CHOOSE_VERSION}


def versions_to_run_again(run: Run) -> tuple[int, ...]:
    """After a complete run, the other version. After a failed run, either version."""
    if run.status == "complete":
        return tuple(version for version in VERSIONS if version != run.version)
    return tuple(VERSIONS) if run.status == "failed" else ()


async def _text_fields(request: Request) -> dict[str, str]:
    # Anything that is not text, such as an uploaded file, is ignored.
    return {k: v for k, v in (await request.form()).items() if isinstance(v, str)}


def create_app(
    store: Store | None = None,
    client: ModelClient | None = None,
    models: Callable[[int], dict[str, str]] = models_for,
    sample_mode: bool = False,
) -> FastAPI:
    """Build the app. Without a store, it opens the database when the server starts."""
    trials: set[asyncio.Task] = set()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.store = store or Store(
            os.environ.get("TRIBUNAL_DB", "sample.db" if sample_mode else "tribunal.db")
        )
        app.state.store.fail_interrupted_runs()
        yield
        for trial in trials:
            trial.cancel()

    app = FastAPI(
        title="The Tribunal", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan
    )
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")

    def page(request: Request, name: str, context: dict, status_code: int = 200):
        shared = {"versions": VERSIONS, "verdicts": ALLOWED_VERDICTS, "sample_mode": sample_mode}
        return templates.TemplateResponse(
            request, name, {**shared, **context}, status_code=status_code
        )

    def start_page(request: Request, values: dict, errors: dict, status_code: int = 200):
        context = {"fields": FIELDS, "values": values, "errors": errors}
        return page(request, "start.html", context, status_code)

    def trial_page(
        request: Request,
        run: Run,
        values: dict | None = None,
        errors: dict | None = None,
        status_code: int = 200,
    ):
        context = {
            "run": run,
            "sheet": run.charge_sheet.model_dump(),
            "fields": FIELDS,
            "advocates": ADVOCATES,
            "judges": JUDGES,
            "names": {p.key: p.name for p in PARTICIPANTS},
            "again": versions_to_run_again(run),
            "values": values or {},
            "errors": errors or {},
        }
        return page(request, "trial.html", context, status_code)

    def message_page(request: Request, heading: str, message: str, status_code: int):
        context = {"heading": heading, "message": message}
        return page(request, "message.html", context, status_code)

    def start_trial(
        request: Request,
        sheet: ChargeSheet,
        version: int,
        first_verdict: str,
        started_from: str | None = None,
    ):
        if client is None:
            return message_page(
                request,
                "Trials are not available yet",
                "The app is not connected to any models, so no trial was started.",
                503,
            )
        saved: Store = request.app.state.store
        run_id = saved.create_run(sheet, version, models(version), first_verdict, started_from)
        trial = asyncio.create_task(run_trial(saved, client, run_id))
        # Without this reference, Python may discard a task before it finishes.
        trials.add(trial)
        trial.add_done_callback(trials.discard)
        return RedirectResponse(f"/trials/{run_id}", status_code=303)

    @app.exception_handler(RunNotFound)
    def run_not_found(request: Request, _: RunNotFound):
        return message_page(
            request,
            "Run not found",
            "This address is wrong, or the trial was lost when the app restarted.",
            404,
        )

    @app.get("/", response_class=HTMLResponse)
    def show_start(request: Request):
        return start_page(request, to_form(load_default()), {})

    @app.post("/trials", response_class=HTMLResponse)
    async def submit_start(request: Request):
        form = await _text_fields(request)
        sheet, errors = from_form(form)
        errors |= _version_error(form, tuple(VERSIONS)) | _verdict_error(form, "first_verdict")
        if sheet is None or errors:
            return start_page(request, form, errors, 422)
        return start_trial(request, sheet, int(form["version"]), form["first_verdict"])

    @app.get("/trials/{run_id}", response_class=HTMLResponse)
    def show_trial(request: Request, run_id: str):
        return trial_page(request, request.app.state.store.get_run(run_id))

    @app.post("/trials/{run_id}/judgment", response_class=HTMLResponse)
    async def submit_judgment(request: Request, run_id: str):
        saved: Store = request.app.state.store
        run = saved.get_run(run_id)
        form = await _text_fields(request)
        errors = _verdict_error(form, "final_verdict")
        if not form.get("final_reason", "").strip():
            errors["final_reason"] = "Write your reason."
        if errors and run.status == "complete" and run.final_verdict is None:
            return trial_page(request, run, form, errors, 422)
        try:
            saved.save_judgment(run_id, form.get("final_verdict", ""), form.get("final_reason", ""))
        except JudgmentRefused:
            return message_page(
                request,
                "Your judgment was not saved",
                "A judgment can be saved once, and only for a complete trial.",
                409,
            )
        return RedirectResponse(f"/trials/{run_id}#judgment", status_code=303)

    @app.post("/trials/{run_id}/again", response_class=HTMLResponse)
    async def run_again(request: Request, run_id: str):
        run = request.app.state.store.get_run(run_id)
        allowed = versions_to_run_again(run)
        if not allowed:
            return message_page(
                request, "This trial is still running", "Wait for it to finish first.", 409
            )
        form = await _text_fields(request)
        errors = _version_error(form, allowed) | _verdict_error(form, "first_verdict")
        if errors:
            return trial_page(request, run, form, errors, 422)
        return start_trial(
            request, run.charge_sheet, int(form["version"]), form["first_verdict"], run_id
        )

    return app


if os.environ.get("TRIBUNAL_SAMPLE_MODE") == "1":
    app = create_app(client=SampleClient(), models=sample_models, sample_mode=True)
else:
    key = read_key()
    app = create_app(client=OpenRouterClient(key) if key else None)
