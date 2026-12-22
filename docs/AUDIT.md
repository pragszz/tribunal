# Audit trail

This file links the specification, the context, the agent's work and its verification. Each agent run gets one entry.

## Coding agent

This project uses Claude Code.

## Entry 0: specification and context

**Date:** 22 December 2026
**Agent:** Claude Code
**Commit:** Added by Pragya

**Request:** Work backwards from the finished app to write the specification.

**How it was done:** The agent read the course's project slides and case pack, then asked 12 questions in 3 rounds. The project owner answered them, and the agent drafted the specification from the answers.

**Decisions made by answering the questions**

| Topic | Decision |
|---|---|
| Main user | Game of Thrones fan |
| Results screen | Arguments first, then rulings |
| User's judgment | Verdict and reason are saved |
| First opinion | Recorded before the run |
| Charge sheet | Prefilled, editable form |
| While waiting | Speeches appear as they finish |
| One agent fails | The whole run fails |
| Speeches in a failed run | Kept, and marked as failed |
| Reply in the wrong format | One retry, then the run fails |
| Models | One for advocates, a stronger one for judges |
| Stack | Python, FastAPI and SQLite |
| Access | Open, with a daily limit |

**Proposed by the agent and accepted by the project owner:** the remaining details, including the 90-second timeout, the limit of 10 runs a day, rulings appearing together, and past runs opening only by their own link. The draft marked these as assumptions. The project owner then had them changed to decisions.

**Conflict found:** Speeches appear during a run, but any failure fails the whole run. Resolved by keeping the speeches under a failure banner and showing no rulings.

**Files:** `docs/SPEC.md`, `CLAUDE.md`, `README.md`, `.gitignore`, `docs/AUDIT.md`

**Checks:** No application code exists, so there are no tests yet.

## Entry 1: build turn 1, charge sheet

**Date and agent:** 22 December 2026, Claude Code
**Commit before the run:** to be added by the project owner

**Request:** Build turn 1 from section 11 of the specification: the app skeleton, charge sheet format and prefilled form, with tests. It followed feedback from the course site's checker, which asked for tests.

**Specification sections:** 4 (step 1), 6 (charge sheet), 7 (incomplete charge sheet), 10 (requirement 1)

**Changes**

- `app/charge_sheet.py`: the format, its validation and the fixed verdicts
- `app/cases/trb-js-001.json`: the default case, reworded from the course's case pack
- `app/main.py`, `app/templates/`, `app/static/`: the form and the page shown after a valid submission
- `tests/test_charge_sheet.py`: tests
- `requirements.txt`: fixed package versions
- `.claude/launch.json`: setting for previewing the app
- `README.md`, `CLAUDE.md`: current state and commands

**Checks and results**

- 48 automated tests passed. They cover a valid sheet, each of the 9 fields left blank or missing, fixed verdicts, text kept after an error, and submitted HTML shown as plain text.
- The agent checked the page in a browser: the prefilled form, an error for a missing defendant, a corrected submission, and the layout at phone width.

**Reviewed by the project owner:** not yet

**Open problems**

- The project owner should compare the reworded case with the official charge sheet.
- There is no limit on text length yet. One is needed before the app makes paid model calls.
- The tests show 1 deprecation warning from a library. It does not affect the results.

## Template for the next entries

**Date, agent, commit before the run:**
**Request:**
**Specification sections:**
**Changes:**
**Checks and results:**
**Reviewed by the project owner:**
**Open problems:**
