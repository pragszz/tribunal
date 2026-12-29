# The Tribunal: context for the coding agent

A web app in which 4 advocates argue and 3 judges rule separately on whether Jon Snow was justified in killing Daenerys Targaryen. The user makes the final judgment.

The app has 2 versions. In version 1, one LLM plays all 7 participants. In version 2, 7 different LLMs play them.

Read `docs/SPEC.md` before any change. It is the source of truth. If a request conflicts with it, stop and ask.

## Firm rules

1. Never combine, count, average or summarise the verdicts.
2. Never show a failure as a verdict, and never fill in a default verdict.
3. Never give a judge another judge's ruling, or an advocate another advocate's speech.
4. Never send the user's first verdict to an agent.
5. Never show rulings from a failed run.
6. Never commit or log an API key. Read it from `OPENROUTER_API_KEY`.
7. Only the OpenRouter client module may contact a model. Tests use a fake client and make no network calls.
8. The 2 versions differ only in their models. They share all other code, profiles, prompts and settings.
9. Never replace an unavailable model with another one, and never say whether the 2 versions agree.

## Stack

- Python 3.11 or later, FastAPI, SQLite
- Pages served by the same FastAPI server
- pytest for tests

Do not add a framework, database or service without asking.

## Planned layout

| Path | Purpose |
|---|---|
| `app/` | Server, formats, workflow, storage and OpenRouter client |
| `app/profiles/` | One text file for each of the 7 agent profiles |
| `app/static/`, `app/templates/` | Pages and styling |
| `tests/` | Tests |
| `docs/SPEC.md` | Specification |
| `docs/AUDIT.md` | Record of every agent run |

## Commands

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload
.venv/bin/pytest
```

## How we work

1. The project owner commits before every agent run. Do not run git commands unless asked.
2. Show a short plan before writing code, and build only the turn that was requested.
3. Write tests for each requirement, including the ways it can fail.
4. Run all tests and report the real result, including failures.
5. Add an entry to `docs/AUDIT.md`: request, changes, checks and open problems.
6. If a decision changes, update `docs/SPEC.md` and its change table in the same turn.

## Current state

Build turns 1 to 6a and the final styling are done, and the app is deployed at https://tribunal-cwbp.onrender.com. The specification is at version 0.13.

| Part | File |
|---|---|
| Charge sheet | `app/charge_sheet.py`, `app/cases/` |
| Advocate and judge formats | `app/outputs.py` |
| Participants and prompts | `app/participants.py`, `app/profiles/` |
| 2 versions and their models | `app/versions.py`, `app/models.json` |
| Workflow | `app/workflow.py` |
| Database | `app/store.py` |
| Pages | `app/main.py`, `app/templates/`, `app/static/` |
| Emblems and start page artwork | `app/static/emblems.svg`, `app/static/storm.svg`, `app/templates/hero.html`. Original drawings only. |
| Sections of a page | `app/static/sections.js`. Without it, all sections show on one page. |
| OpenRouter client | `app/openrouter.py`, the only module that contacts a model |
| Daily limit and text length limits | `app/limits.py`, `LENGTH_LIMITS` in `app/charge_sheet.py` |
| Deployment on Render | `render.yaml`. A push that changes `app/` redeploys the app and deletes its trials. |
| Sample mode | `app/sample.py`, on only with `TRIBUNAL_SAMPLE_MODE=1` |

Both versions have completed a real trial. Outside sample mode, every trial costs money: ask before starting one. Without a key in `.env` or the environment, trials cannot start. One real trial of each version was run on the deployed app on 29 December 2026 and copied to `docs/trials/`. All build turns are done. Left for the project owner: the reviews in `docs/AUDIT.md` and the submission.
