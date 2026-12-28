# The Tribunal

The Tribunal is a web app for weighing a hard decision: was Jon Snow justified in killing Daenerys Targaryen?

Four AI advocates argue the case and three AI judges rule on it separately. Their verdicts are shown side by side and never combined. The final judgment is yours.

## Status

The whole trial works in the browser in both versions: 1 LLM for all 7 participants, or 7 different LLMs. It is not connected to real models yet, so for now it runs only in sample mode, with placeholder text. The plan is in section 11 of the [specification](docs/SPEC.md).

## Stack

Python and FastAPI. Trials are saved in SQLite. Models reached through OpenRouter will be added in the next build turn.

## How to run it

You need Python 3.11 or later. In the project folder, run:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
TRIBUNAL_SAMPLE_MODE=1 .venv/bin/uvicorn app.main:app --reload
```

Then open http://127.0.0.1:8000. No API key is needed in sample mode.

To run the tests:

```bash
.venv/bin/pytest
```

## Documents

- [Specification](docs/SPEC.md): what the app must do, and how each requirement is checked
- [Audit trail](docs/AUDIT.md): what was asked, built and checked in each agent run
- [Context file](CLAUDE.md): instructions for the coding agent

This is a course project for Agentic Software Engineering at Plaksha University. The case is based on the HBO series *Game of Thrones*.
