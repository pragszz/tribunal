# The Tribunal: specification

Version 0.2 · 23 December 2026 · Case TRB-JS-001

This specification was worked out backwards: from the finished results screen, to the workflow that produces it, to the input that starts it, to the checks that prove it works.

Labels show where each decision came from:

- **[Course]** required by the course
- **[Decided]** chosen by the project owner

## 1. Intent

The Tribunal helps a person weigh a hard decision: was Jon Snow justified in killing Daenerys Targaryen? Four advocates argue, three judges rule separately, and the user makes the final judgment. [Course]

The app must never give one combined answer. One tidy verdict would invite the user to trust the machine. Separate, reasoned verdicts leave the decision with the user. [Course]

## 2. User

The main user is a Game of Thrones fan who knows the story and probably already has an opinion. [Decided]

This means that:

- the app does not need to retell the plot, but it keeps the charge sheet available
- the app records the user's opinion before the run, so they can see whether the arguments changed it
- judges' principles are explained in plain language, because the user may not know philosophy

## 3. Results screen

A completed run shows, from top to bottom: [Decided]

1. **The arguments.** Four speeches, two for the defence (Jon Snow, Tyrion Lannister) and two for the prosecution (Daenerys Targaryen, Grey Worm). Each is labelled with its side.
2. **The rulings.** Three rulings side by side. Each shows its own verdict, main principle, reasons, strongest objection and doubt.
3. **The user's judgment.** The user chooses JUSTIFIED or NOT JUSTIFIED and writes a reason. Both are required and saved with the run.
4. **Before and after.** Once the user has judged, the app shows their first opinion beside their final one.

On a narrow screen the rulings stack in the order A, B, C. [Decided]

The screen never shows a majority, a count of verdicts, an average or a summary of the rulings. [Course]

## 4. User flow

1. The user opens the app and sees the charge sheet form, already filled in with case TRB-JS-001. Every field can be edited. [Decided]
2. The user gives a first verdict, before seeing any argument. A reason is not required here. [Decided]
3. The user starts the run.
4. Each speech appears as soon as it is finished and valid. [Decided]
5. When all four speeches are ready, the judges start. The screen shows each judge's status, but no ruling. [Decided]
6. When all three rulings are valid, they appear together. [Decided]
7. The user records a final verdict and reason.

The user's first verdict is never sent to any agent. [Decided]

## 5. Workflow

| Stage | Agents | Each agent receives | Starts when |
|---|---|---|---|
| 1 | 4 advocates, separately | Its own profile and the charge sheet | The run starts |
| 2 | 3 judges, separately | Its own profile, the charge sheet, all 4 speeches and the verdict format | All 4 speeches are valid |

- Every advocate receives the same charge sheet. [Course]
- No judge ever receives another judge's ruling. [Course]
- No advocate receives another advocate's speech. [Course]
- Agents within one stage run at the same time. [Decided]
- The charge sheet is copied into the run when it starts, so later edits cannot change a past run. [Decided]

## 6. Data formats

### Charge sheet

| Field | Rule |
|---|---|
| Case ID, source, defendant, deceased | Required text |
| What happened | Required text |
| Question | Required text |
| Agreed facts | At least 1 |
| Open questions | At least 1 |
| Evidence rules | At least 1 |

The allowed verdicts are always JUSTIFIED and NOT JUSTIFIED, and cannot be edited. [Course]

### Advocate output [Course]

| Field | Rule |
|---|---|
| Position | 1 sentence |
| Argument | Exactly 3 points, each backed by facts |
| Strongest point against | The point and an answer to it |
| Doubt | 1 unclear fact or "what if" |
| Closing | 120 words or fewer |

### Judge output [Course]

| Field | Rule |
|---|---|
| Verdict | Exactly JUSTIFIED or NOT JUSTIFIED |
| Main principle | 1 principle from the judge's profile |
| Reasons | At least 2, each based on facts |
| Strongest objection | The objection and an answer to it |
| Doubt | The assumption most likely to change the verdict |

Code can check the structure, word limit and allowed verdicts. It cannot check whether a point is truly backed by the facts, so a person reviews that. See section 10.

### Evidence rules for agents [Course]

- Use only the agreed facts and the events of the TV series.
- Label every prediction or "what if" as a guess.
- Do not use the novels, interviews, fan theories or modern criminal law.
- Judge Jon by what he could know at the time.

## 7. Run states and failure

| State | What the user sees |
|---|---|
| Running | The status of all 7 agents, and each finished speech |
| Complete | All speeches and all 3 rulings |
| Failed | A banner saying "Run failed, no verdict", with the agent that failed |

- If any agent fails, the whole run fails. [Decided]
- Speeches already shown stay readable below the failure banner. [Decided]
- A failed run shows no rulings, even if some judges finished. It says so plainly. [Decided]
- If a reply does not match its format, the app asks that agent once more. A second bad reply fails the run. [Decided]
- If a model call returns an error or takes longer than 90 seconds, the run fails without a retry. [Decided]
- If an advocate fails, the judges do not start. [Decided]
- A run interrupted by a server restart is marked as failed. [Decided]
- The user can start a new run with the same charge sheet after a failure. [Decided]
- A missing or invalid verdict is never replaced with a default. [Course]

Empty and invalid states:

- An incomplete charge sheet cannot be submitted. The form names each missing field and keeps what the user typed.
- An unknown run address shows "Run not found".

## 8. Architecture

One Python FastAPI server serves the web pages, runs the workflow and stores results in one SQLite database. [Decided]

**Why this stack:** a single server has few parts to understand and check. It can carry on with a run that takes a minute or more, and SQLite needs no separate database service.

**The cost of this choice:** the host must provide a persistent disk, otherwise past runs are lost when the app restarts.

Fixed boundaries:

- All model calls go through one OpenRouter client module. Nothing else contacts a model.
- The workflow does not depend on the web pages, so it can be tested without a browser.
- Each run, its agent outputs and the user's judgments are stored once, in SQLite.
- The model call log records the agent, model, attempt, duration, tokens, cost and result of each call. It does not store the API key. [Decided]
- Agent profiles are stored as separate text files, not inside the code. [Decided]

Left open to the coding agent: the internal structure of modules, the styling, and how the page receives updates during a run.

### Models

Advocates share one model and judges share a stronger one. Both names are set in configuration. [Decided]

All judges use the same model, so differences between their rulings are more likely to come from their profiles than from the model.

### Access, cost and secrets

- Anyone can use the deployed app, up to a daily limit on runs. [Decided]
- The limit is 10 runs a day across all users, reset at midnight India time, and can be changed in configuration. [Decided]
- A run makes between 7 and 14 model calls when it completes, because each agent can be asked twice.
- At the limit, the app says when runs reopen. Past runs can still be opened.
- Each run has a hard-to-guess address. There is no public list of runs. [Decided]
- The OpenRouter key is kept in an environment variable and never committed.

## 9. Out of scope

- User accounts
- Cases other than TRB-JS-001. The form can be edited, but the seven agent profiles are written for this case.
- Conversation with the agents
- Any combined verdict, score or recommendation

## 10. Definition of done

Each line can be checked by someone other than the builder.

| # | Requirement [Course] | How it is checked |
|---|---|---|
| 1 | The user submits a charge sheet in the agreed format | Tests accept a valid sheet and reject one with each required field missing |
| 2 | 4 advocates and 3 judges run separately, and no judge sees another's ruling | A test records every prompt and confirms that no judge's prompt contains another ruling |
| 3 | Every output follows the required format | Tests cover a valid reply, one bad reply then a good one, and two bad replies |
| 4 | The 3 verdicts appear side by side, never combined | A test and a manual review confirm there is no count, majority or summary |
| 5 | A failed run is shown as a failure, never as a verdict | Tests make each of the 7 agents fail in turn and confirm that no ruling appears |
| 6 | The app is deployed and the repository is public with its audit trail | A person opens both links while signed out |

Further checks for this design:

- The first verdict is saved before the run and never appears in a prompt.
- The final verdict cannot be saved without a reason.
- The run after the daily limit is refused.
- No API key appears in the repository or its history.
- A person reads at least one complete run and compares its claims with the agreed facts.

## 11. Build order

The project owner commits after each turn, before the next one starts.

**22 December**

1. App skeleton, charge sheet format and prefilled form, with tests

**23 December**

2. Advocate and judge formats, with tests and no model calls
3. Workflow
   - 3a: the 7 agent profiles and their prompts
   - 3b: the workflow, database and every failure path, with a fake model client
4. First verdict, results screen and the user's final judgment

**24 December, due 23:59**

5. OpenRouter
   - 5a: the client, call log and first real run
   - 5b: daily run limit and text length limits
6. Final version
   - 6a: deployment
   - 6b: review of a real run, and final audit trail

## 12. Changes to this specification

| Version | Date | Change | Why |
|---|---|---|---|
| 0.1 | 22 December 2026 | First version | Written backwards from the finished results screen |
| 0.2 | 23 December 2026 | Build order split into smaller turns with dates, and turn 2 moved from the checkpoint to 23 December | Turn 2 was not built before the checkpoint, and smaller turns are easier to review |
