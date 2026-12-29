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

**Reviewed by the project owner:** All tests were run by me and 48 tests passed. The charge sheet format is correct and I verified this. 

**Open problems**

- The project owner should compare the reworded case with the official charge sheet.
- There is no limit on text length yet. One is needed before the app makes paid model calls.
- The tests show 1 deprecation warning from a library. It does not affect the results.

## Entry 2: build turn 2, advocate and judge formats

**Date and agent:** 23 December 2026, Claude Code
**Commit before the run:** `Added frontend template and charge sheet`

**Request:** Plan the remaining turns so that the commits follow the real days of work, then build turn 2.

**Specification sections:** 6 (advocate and judge output), 7 (no default verdict), 10 (requirement 3), 11 (new build order)

**Changes**

- `app/outputs.py`: the 2 formats, and a function that reads a model's reply or lists what is wrong with it
- `tests/test_outputs.py`: tests
- `docs/SPEC.md`: version 0.2, with the new build order
- `CLAUDE.md`: current state

**Design choices**

- Agents reply in JSON, so that code can check every field.
- Each argument and reason has a separate field for its facts, so that a person can compare them with the charge sheet.
- A reply with an unknown field is rejected, so a judge cannot add a combined verdict.
- A reply with the same field twice is rejected, so the app never chooses between 2 verdicts.
- Nothing in a reply is repaired, except that a code block around the JSON is removed.

**Checks and results**

- 131 automated tests passed, 83 of them new.
- 7 faults were added on purpose, one at a time, to a temporary copy of the code. The tests caught all 7. They included a default verdict and a closing of 121 words.

**Reviewed by the project owner:** Verified that agents are returning JSON responses. Checked the test outputs which passed and made sure that necessary error messages appeared. 

**Open problems**

- The check for 1 sentence is a simple rule. It can wrongly reject a sentence that contains an abbreviation such as "St. Paul".
- Code cannot check whether the facts given are true. A person reviews that in turn 6b.
- The retry after a bad reply is part of turn 3b.

## Entry 3: 2 versions added to the specification

**Date and agent:** 28 December 2026, Claude Code
**Commit before the run:** `6c8ac5e`, `Added Turn 2`

**Request:** The professor clarified that the Tribunal must be built in 2 versions, in the same repository and the same deployed app: one LLM for all 7 participants, and 7 different LLMs. The new deadline is 29 December, 23:55.

**Specification sections:** 1, 3, 4, 5, 8, 9, 10, 11

**Decisions by the project owner**

| Topic | Decision |
|---|---|
| Running the versions | Choose one, then run the same charge sheet in the other |
| Models | Mid-priced, from 7 different companies |
| Hosting | Free, accepting that past runs may be lost |

**Proposed by the agent, to be confirmed by the project owner**

- An unavailable model fails the run and is never replaced.
- Each run asks for its own first and final verdict.
- The results screen names the model behind each speech and ruling.
- The app does not say whether the 2 versions agree.

**Changes:** `docs/SPEC.md` version 0.3, and `CLAUDE.md`. No application code changed.

**Checks and results:** All 131 existing tests still pass.

**Reviewed by the project owner:** All failure checks are working as expected and model names show correctly. 

**Open problems**

- The updated asset pack has not been read yet. It may change the charge sheet or the specification.
- Seven different models may differ in speed. The 90-second limit needs checking in turn 5a.

## Entry 4: build turn 3a, profiles and prompts

**Date and agent:** 28 December 2026, Claude Code
**Commit before the run:** `fea68d8`, `Add two-version requirement to specification`

**Request:** Read the updated asset pack, then build turn 3a.

**Specification sections:** 5 (what each agent receives), 6 (charge sheet), 8 (fixed boundaries), 10 (requirement 2)

**Changes**

- `app/profiles/`: the 7 profiles, in the exact wording of the course's asset pack
- `app/cases/trb-js-001.json`: the official charge sheet, replacing the reworded one from turn 1
- `app/charge_sheet.py`: 2 more fields, the type of judgment and the note to the judges
- `app/participants.py`: the 7 participants, and the prompt each one receives
- `tests/test_participants.py`: tests
- `docs/SPEC.md` version 0.4, and `CLAUDE.md`

**Design choices**

- The code that builds prompts has no access to the version, the model or the user's first verdict.
- A judge's prompt is refused unless it holds exactly 4 advocate speeches. A ruling cannot be passed in.
- All 3 judges receive the same material in the same order: defence first, then prosecution.
- The agent added 2 instructions that are not in the pack: write in plain English, and keep each field to 1 to 4 sentences. They are the same for every participant in both versions.

**Checks and results**

- All 165 automated tests pass.
- 2 new tests failed at first. They expected every question for the judges to end in a question mark, which is not true in the pack. The tests were corrected, not the profiles.
- A word-for-word comparison confirmed that the 7 profiles match the pack.

**Solved from earlier entries:** the reworded charge sheet (entry 1) and the unread asset pack (entry 3). The pack's only change is the paragraph on 2 versions, which matches the specification.

**Reviewed by the project owner:** Verified that there is no information leakage between models, prompts and all material fed to the model is as required.

**Open problems**

- Instructions typed into the charge sheet are kept apart from the agents' own instructions, but a model may still follow them.
- Defence speeches always come first, which may influence the judges.

## Entry 5: build turn 3b, workflow in 2 versions

**Date and agent:** 28 December 2026, Claude Code
**Commit before the run:** `5dbcfbf`, `Add agent profiles and prompts from the asset pack`

**Request:** Build turn 3b: the workflow in both versions, the database and every failure path, with a fake model.

**Specification sections:** 5 (workflow), 7 (states and failure), 8 (models), 10 (requirements 2, 3 and 5)

**Changes**

- `app/versions.py`, `app/models.json`: which model plays each participant in each version
- `app/store.py`: saved runs in SQLite
- `app/workflow.py`: a run, from the 4 advocates to the 3 judges
- `tests/fakes.py`: the fake model
- `tests/test_versions.py`, `tests/test_workflow.py`: tests
- `docs/SPEC.md` version 0.5, `README.md` and `CLAUDE.md`

**Design choices**

- Both versions use the same workflow code. Only the list of models differs.
- Rulings are saved only when all 3 are valid, so a failed run has none in the database.
- When one participant fails, the other calls are stopped.
- A failure message never includes the text of a technical error, because that text could contain a secret.
- The 7 models in `app/models.json` were proposed by the agent. The project owner has not confirmed them yet.

**Checks and results**

- All 245 automated tests pass, without network calls.
- Each of the 7 participants was made to fail in 3 ways (error, timeout, wrong format twice), in both versions: 42 cases. Every run failed and no ruling was saved.
- A test compared the prompts of the 2 versions. They were identical.
- 14 faults were added on purpose to temporary copies of the code. The tests caught 13. The fault that was missed removed a second safeguard that hides rulings when an unfinished run is read. A test was added, and it now catches that fault.

**Reviewed by the project owner:** Ran all pytests and 245 passed. Agent profiles are correctly written as per Game of Thrones.

**Open problems**

- The workflow has not been tried with real models. That is turn 5a.
- The 90-second limit may be too short for some of the 7 models.

## Entry 6: build turn 4, trial and results pages

**Date and agent:** 28 December 2026, Claude Code
**Commit before the run:** `e03eed9`, `Add trial workflow in two versions with failure handling`

**Request:** The project owner confirmed the 7 models proposed in entry 5, then asked for turn 4.

**Specification sections:** 3 (results screen), 4 (user flow), 7 (states and failure), 10 (requirements 4 and 5)

**Changes**

- `app/main.py`: the pages, from starting a trial to the user's judgment and the other version
- `app/templates/`, `app/static/`: the start page, trial page and message page
- `app/store.py`: the final judgment, and links between trials of the same charge sheet
- `app/participants.py`: a short description of each participant for the user, never sent to a model
- `app/sample.py`: sample mode, with placeholder text instead of models
- `tests/test_pages.py`, `tests/conftest.py`, `tests/test_charge_sheet.py`: tests
- `.claude/launch.json`, `docs/SPEC.md` version 0.6, `README.md` and `CLAUDE.md`

**Design choices**

- No version or verdict is selected in advance.
- Both verdicts have the same colour, so that neither looks like the right answer.
- A running page replaces only the parts that changed, so a speech does not move while it is being read.
- The final judgment can be saved once.

**Checks and results**

- All 286 automated tests pass.
- 12 faults were added on purpose to temporary copies of the code, including a count of verdicts and a missing failure banner. The page tests caught all 12.
- The agent ran a version 2 trial in the browser in sample mode, saved a judgment, and started version 1 from it. Stopping the server during that trial showed it as "Run failed, no verdict" after the restart.
- The browser check found that the rulings were stacked in a window 820 pixels wide. The layout was changed, and they now sit side by side there. On a phone they stack in the order A, B, C.

**Reviewed by the project owner:** All tests passed and rechecked with the 12 faults which were introduced on purpose.

**Open problems**

- Anyone with a trial's address can open it and save its final judgment.
- There is no limit on text length or on runs per day yet. That is turn 5b.

## Entry 7: build turn 5a, OpenRouter and the first real trials

**Date and agent:** 28 December 2026, Claude Code
**Commit before the run:** `73b2257`, `Add trial pages, results and user judgment`

**Request:** Connect OpenRouter and run 1 real trial of each version, at an expected cost of about $0.25.

**Specification sections:** 7 (failure), 8 (boundaries, models and secrets), 10 (requirements 2 and 3)

**Changes**

- `app/openrouter.py`: the only module that contacts a model
- `app/workflow.py`, `app/store.py`: a log of every model call
- `app/main.py`: uses real models when a key is present
- `tests/test_openrouter.py`, `tests/conftest.py`: tests. Any attempt by a test to reach the network now fails that test.
- `docs/SPEC.md` version 0.7, `README.md` and `CLAUDE.md`

**Design choices**

- A request names 1 model and gives no list of substitutes.
- All 7 participants use the same settings in both versions.
- The call log and error messages never contain the key.

**Checks and results**

- All 304 automated tests pass.
- 8 faults were added on purpose to temporary copies of the code. The tests caught all of them.
- Both real trials completed. Every reply had the right format at the first attempt.

| Version | Participant | Model reported | Time | Output tokens | Cost |
|---|---|---|---|---|---|
| 1 | jon-snow | `openai/gpt-6.1-terra` | 11 s | 567 | $0.0052 |
| 1 | tyrion-lannister | `openai/gpt-6.1-terra` | 12 s | 552 | $0.0051 |
| 1 | daenerys-targaryen | `openai/gpt-6.1-terra` | 11 s | 523 | $0.0049 |
| 1 | grey-worm | `openai/gpt-6.1-terra` | 10 s | 516 | $0.0048 |
| 1 | judge-a | `openai/gpt-6.1-terra` | 14 s | 575 | $0.0078 |
| 1 | judge-b | `openai/gpt-6.1-terra` | 10 s | 468 | $0.0073 |
| 1 | judge-c | `openai/gpt-6.1-terra` | 13 s | 513 | $0.0075 |
| 2 | jon-snow | `meta/muse-spark-1.3` | 6 s | 1099 | $0.0070 |
| 2 | tyrion-lannister | `x-ai/grok-4.7` | 12 s | 794 | $0.0094 |
| 2 | daenerys-targaryen | `mistralai/mistral-large-4-0` | 58 s | 6897 | $0.0158 |
| 2 | grey-worm | `qwen/qwen4-max` | 17 s | 946 | $0.0067 |
| 2 | judge-a | `openai/gpt-6.1-terra` | 13 s | 530 | $0.0082 |
| 2 | judge-b | `google/gemini-4-hydrogen` | 9 s | 1115 | $0.0154 |
| 2 | judge-c | `anthropic/claude-sonnet-5.6` | 14 s | 1556 | $0.0290 |

Version 1 cost $0.0426 and version 2 cost $0.0916, $0.1342 in all.

- The agent read both transcripts. The participants followed their profiles, labelled guesses as guesses, and used the charge sheet or the TV series. This does not replace the project owner's review in turn 6b.
- These 2 trials used "JUSTIFIED" as the first verdict only because the form needs one. It is not the project owner's opinion.

**Reviewed by the project owner:** Checked how model cost is changing across the different models and instructed to run more trials to verify how the runs are failing. 

**Open problems**

- `mistralai/mistral-large-4-0` took 58 of its 90 seconds and used 6,897 of 8,000 output tokens. It offers only high reasoning effort or none, so it reasons more than the others. A longer reply would fail a version 2 run.
- 1 trial of each version is too few to say how often a run fails.

## Entry 8: build turn 5b, limits

**Date and agent:** 28 December 2026, Claude Code
**Commit before the run:** `625f428`, `Connect OpenRouter and log every model call`

**Request:** Complete turn 5b: the daily run limit, text length limits, and the higher model limits proposed after entry 7.

**Specification sections:** 6 (charge sheet), 7 (failure), 8 (access, cost and secrets), 10 (the run after the daily limit is refused)

**Changes**

- `app/limits.py`: the limits, and the day in India time
- `app/store.py`: counts today's runs and refuses a run over the limit, in 1 step
- `app/charge_sheet.py`, `app/main.py`: length limits, and a size limit on the whole form
- `app/templates/`, `app/static/style.css`: a message that says when trials reopen
- `app/workflow.py`, `app/openrouter.py`: 180 seconds and 16,000 output tokens for each model call
- `tests/test_limits.py`: tests
- `docs/SPEC.md` version 0.8, `README.md` and `CLAUDE.md`

**Design choices**

- Failed runs count, because they can cost money.
- Text that is too long is refused with a message. It is never cut short without telling the user.
- At the limit, saved trials can still be opened and judged.
- The new model limits apply to every participant in both versions.

**Checks and results**

- All 334 automated tests pass.
- 10 faults were added on purpose to temporary copies of the code. The tests caught all 10.
- The agent checked the pages in the browser in sample mode, with a limit of 1: a field that was too long, a trial, and the message at the limit. This found the wording "1 trials a day", which was corrected.
- OpenRouter's public list shows that all 7 models allow replies longer than 16,000 tokens.
- No real trial was run in this turn, so the new model limits have not been tried with real models.

**Reviewed by the project owner:** Ensured that there is a limit on usage and 334 checks passed on running manual tests. 

**Open problems**

- If the free host loses the database, the daily count starts again at 0. The spending limit on the OpenRouter key is then the only protection.
- 1 person can use all 10 trials of a day.
- A model may follow instructions that a user types into the charge sheet.

## Entry 9: build turn 6a, deployment files

**Date and agent:** 28 December 2026, Claude Code
**Commit before the run:** `8b8bb7e`, `Add daily trial limit and text length limits`

**Request:** Start turn 6a: choose a free host and prepare the deployment files.

**Specification sections:** 8 (architecture, access, cost and secrets), 10 (requirement 6)

**Hosts compared, using their own documentation on 28 December 2026**

| Host | Finding |
|---|---|
| Render | Free plan runs FastAPI from a GitHub repository. Stops after 15 idle minutes and then loses its files. **Chosen.** |
| Hugging Face Spaces | An app like this one needs a paid plan |
| Koyeb | Free plan has 0.1 of a processor |

**Changes**

- `render.yaml`: the host's settings, without the key
- `app/main.py`: a health check at `/health`
- `app/static/awake.js`, `app/templates/trial.html`: an open page of a finished trial keeps the app running for up to 2 hours, and the page says how long trials last
- `tests/test_deployment.py`: tests
- `docs/SPEC.md` version 0.9, `README.md` and `CLAUDE.md`

**Checks and results**

- All 339 automated tests pass.
- The agent installed the app in a new environment and started it with a fake key and Render's start command, on a local address. The health check, start page and styling loaded, sample mode was off, and the key was not in the log.
- After the project owner deployed commit `9325f72` on 29 December 2026, the agent checked the live app without starting a trial:
  - The start page, styling and health check load, and sample mode is off.
  - An unknown trial gives the "Run not found" page, and an empty form is refused with an explanation.
  - The addresses `/.env` and `/tribunal.db` return nothing, and the start page contains no key.

**Deployed address:** <https://tribunal-cwbp.onrender.com>

**Reviewed by the project owner:** Deployed the app on the render endpoint and checked against 339 tests.

**Open problems**

- The daily count starts again whenever the free host stops the app. The daily spending limit on the OpenRouter key is the firm limit.
- A trial is lost if nobody has the app open for about 15 minutes.
- No trial had been run on the deployed app at this point. Entry 14 records the first ones.

## Entry 10: final styling

**Date and agent:** 29 December 2026, Claude Code
**Commit before the run:** `402c922`, `Record the deployed address and live checks`

**Request:** Restyle the pages with a look inspired by Game of Thrones and current interface components.

**Specification sections:** 3 (results screen)

**Changes**

- `app/static/style.css`: new styling for every page. No Python code changed.
- `app/static/emblems.svg`: an original emblem for each of the 7 participants
- `app/templates/hero.html`: original artwork for the start page
- `app/templates/`: choice cards, and a bar that shows the state of each participant
- `tests/test_styling.py`: tests
- `docs/SPEC.md` version 0.10 and `CLAUDE.md`

No framework, font or outside service was added.

**Checks and results**

- All 356 automated tests pass.
- The agent put 6 deliberate faults into the styling and pages. The tests caught 5. The sixth, a different style name for each verdict, was missed, so the agent made that test stricter and it now catches the fault.
- In a browser, the agent checked the start, error, running, complete, judged, failed, closed and "Run not found" pages in sample mode at computer width. It opened the saved real trial of version 2 at computer, tablet and phone widths, and that of version 1 at phone width. This started no paid trial.
- Problems found and fixed: a loose charge sheet layout, verdicts at different heights, choices that were too wide on a phone, a heading hidden behind the bar on a tablet, and a page fade that caused browser errors.
- Text contrast is at least 5.4 to 1 for the main text colours.

**Reviewed by the project owner:** The styling required a full change and example visuals were given which the model has fixed. 

**Open problems**

- The styling was checked in 1 browser engine (Chromium) only, and not on a real phone. The setting that stops movement is tested only in the code.
- Publishing this change deletes any trials saved on the deployed app.

## Entry 11: separate sections

**Date and agent:** 29 December 2026, Claude Code
**Commit before the run:** none. Entry 10 was not committed yet, so both entries are in the same commit.

**Request:** "give different sections for each instead of just one scrolling element."

**Specification sections:** 3 (results screen), 4 (user flow)

**Changes**

- Start page: an opening screen, then 4 steps
- Trial page: separate sections for the arguments, rulings, user's judgment, charge sheet and other version. The arguments show 1 speech at a time. The 3 rulings stay side by side.
- `app/static/sections.js`: shows 1 section at a time. Without JavaScript, all sections appear on 1 page.
- `app/static/trial.js`: live updates no longer reset the section that is open
- `tests/test_sections.py`: tests
- `docs/SPEC.md` version 0.11 and `CLAUDE.md`

**Checks and results**

- All 365 automated tests pass. The agent put 5 deliberate faults into copies of the pages and styling, and the tests caught all 5.
- In a browser, the agent went through the start page, a mistake in the form, a running trial, a complete trial and the judgment form in sample mode. It also opened the saved real trial of version 2. This started no paid trial.
- During a running trial, the chosen speech stayed open while other results arrived and after the trial finished.
- Problems found and fixed: narrow verdict cards, a line through the participants' states, and a current tab that was out of view on a phone.

**Reviewed by the project owner:** 365 tests passed but UI changes were further made by me. 

**Open problems**

- The automated tests check the page structure. The JavaScript was checked only by hand, in 1 browser engine (Chromium).

## Entry 12: winter colour scheme

**Date and agent:** 29 December 2026, Claude Code
**Commit before the run:** none. Entries 10 and 11 were not committed yet, so all 3 entries are in the same commit.

**Request:** "use this styling scheme", with a promotional picture of a licensed Game of Thrones game.

**Specification sections:** 3 (results screen)

**Changes**

- `app/static/style.css`: steel, white and blue replace stone, parchment and fire. The title uses small capitals between 2 lines.
- `app/static/storm.svg` (new), `app/templates/hero.html`: original artwork of a storm, an army and a sword
- `docs/SPEC.md` version 0.12 and `CLAUDE.md`

The picture was used only as a guide to colour and mood. The picture, its logo and its characters are not in the app, because they belong to their owners.

**Checks and results**

- All 366 automated tests pass. No test was added.
- In a browser, the agent checked the opening screen at computer and phone width, the version step, and a speech, the rulings and the judgment form in the saved real trial of version 2. This started no paid trial.
- Text contrast is at least 5.8 to 1 on the plain backgrounds. Text on the storm artwork was checked by eye.
- Problems found and fixed: the title and the button overlapped the sword.

**Reviewed by the project owner:** All tests passed. 

**Open problems**

- Same as Entries 10 and 11: checked in 1 browser engine (Chromium) only, and not on a real phone.

## Entry 13: modern components

**Date and agent:** 29 December 2026, Claude Code
**Commit before the run:** none. Entries 10 to 12 were not committed yet, so all 4 entries are in the same commit.

**Request:** "make the boxes and the text more modern, rounded outlines etc. this is so 2010"

**Specification sections:** 3 (results screen)

**Changes**

- `app/static/style.css`: rewritten with rounded glass panels, pill buttons and tabs, filled form fields, larger choice cards, numbered points and a plain typeface that is already on the user's device
- `docs/SPEC.md` version 0.13 and `CLAUDE.md`

**Checks and results**

- All 366 automated tests pass. No test was added.
- In a browser, the agent checked the start page, a mistake in the form and a running trial in sample mode, and the saved real trial of version 2, at computer, tablet and phone widths between them. This started no paid trial.
- Both verdict choices, and all verdicts shown, have the same computed styling.
- Text contrast on the panels is at least 5.5 to 1, calculated for the brightest possible background.
- Problems found and fixed: a fade that dimmed the title on a phone, and a sample notice that touched the screen edges.

**Reviewed by the project owner:** All tests passed.

**Open problems**

- Same as Entries 10 to 12: checked in 1 browser engine (Chromium) only, and not on a real phone.

## Entry 14: build turn 6b, real trials on the deployed app

**Date and agent:** 29 December 2026, Claude Code
**Commit before the run:** `8cc5515`, `Add winter styling, page sections and modern components`

**Request:** Run one real trial of each version on the deployed app, with real models, and complete the project.

**Specification sections:** 8 (models and deployment), 10 (definition of done)

**Changes**

- `docs/trials/version-1.md`, `docs/trials/version-2.md`: copies of both trials, because the free host deletes them
- `README.md` and `CLAUDE.md`. No code changed.

**Checks and results**

- The live styling and scripts are the same as in the repository, and sample mode is off.
- Both trials were started through the pages, as a visitor would. Version 2 was started with "Run the other version", and it links back to version 1.
- Both completed. Version 1 took about 20 seconds and version 2 about 90 seconds. All 7 models of version 2 are named correctly. These are also the first real trials with the limits set in Entry 8.
- The app and the repository open while signed out. The `.env` file is not in the public repository, and the trial pages contain no key.
- The agent read both trials and compared their claims with the agreed facts. The participants used the agreed facts and mostly labelled guesses. It noted these weak points in version 2:
  - Tyrion Lannister and Judge B say that Daenerys refused mercy. The agreed fact is that Jon understood her answer as a refusal.
  - Daenerys says Jon "had every means to restrain me". Nothing in the agreed facts supports this, and her own doubt says it is unknown.
  - Grey Worm says Jon "told no one until it was done". The agreed facts do not say this.
- The agent chose JUSTIFIED as the first verdict in both trials, only because the form requires one. It is not the project owner's opinion. No final judgment was entered.

**Reviewed by the project owner:** The entire flow was checked by me, along with the charge sheet and all the information as per game of throne reality. 

**Open problems**

- Models can still state a guess as a fact. The app shows the facts behind each point, so that the user can check them.
- The daily count starts again whenever the free host stops the app. The spending limit on the OpenRouter key is the firm limit.

## Template for the next entries

**Date, agent, commit before the run:**
**Request:**
**Specification sections:**
**Changes:**
**Checks and results:**
**Reviewed by the project owner:**
**Open problems:**
