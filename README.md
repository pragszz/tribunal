# The Tribunal

The Tribunal is a web app for weighing a hard decision: was Jon Snow justified in killing Daenerys Targaryen?

Four AI advocates argue the case and three AI judges rule on it separately. Their verdicts are shown side by side and never combined. The final judgment is yours.

## Status

The whole trial works in the browser in both versions: 1 LLM for all 7 participants, or 7 different LLMs. It uses real models through OpenRouter. The app is online at <https://tribunal-cwbp.onrender.com> and allows 10 trials a day. After a quiet period, the first page takes about a minute to load. The plan is in section 11 of the [specification](docs/SPEC.md).

## Stack

Python and FastAPI. Trials are saved in SQLite. Models are reached through OpenRouter.

## How to run it

You need Python 3.11 or later. In the project folder, run:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
TRIBUNAL_SAMPLE_MODE=1 .venv/bin/uvicorn app.main:app --reload
```

Then open http://127.0.0.1:8000. This is sample mode, which shows placeholder text and needs no API key.

To run real trials, create a file called `.env` with your own OpenRouter key. Git ignores this file.

```
OPENROUTER_API_KEY=your-key-here
```

Then start the app without sample mode. Each trial costs money. To change the limit of 10 trials a day, set `TRIBUNAL_DAILY_LIMIT` when you start the app.

```bash
.venv/bin/uvicorn app.main:app
```

To run the tests:

```bash
.venv/bin/pytest
```

## How it is deployed

`render.yaml` describes the app for [Render](https://render.com)'s free plan. In Render, choose New, then Blueprint, connect this repository and enter the OpenRouter key when asked.

The free plan stops the app after 15 minutes without a visitor. The next visit then takes about a minute, and earlier trials are gone.

## Documents

- [Specification](docs/SPEC.md): what the app must do, and how each requirement is checked
- [Audit trail](docs/AUDIT.md): what was asked, built and checked in each agent run
- Real trials on the deployed app: [version 1](docs/trials/version-1.md) and [version 2](docs/trials/version-2.md)
- [Context file](CLAUDE.md): instructions for the coding agent

This is a course project for Agentic Software Engineering at Plaksha University. The case is based on the HBO series *Game of Thrones*.
