# The Tribunal: specification

Version 0.13 · 29 December 2026 · Case TRB-JS-001

This specification was worked out backwards: from the finished results screen, to the workflow that produces it, to the input that starts it, to the checks that prove it works.

Labels show where each decision came from:

- **[Course]** required by the course
- **[Decided]** chosen by the project owner

## 1. Intent

The Tribunal helps a person weigh a hard decision: was Jon Snow justified in killing Daenerys Targaryen? Four advocates argue, three judges rule separately, and the user makes the final judgment. [Course]

The app must never give one combined answer. One tidy verdict would invite the user to trust the machine. Separate, reasoned verdicts leave the decision with the user. [Course]

The Tribunal has 2 versions in the same repository and the same deployed app. In version 1, one LLM plays all 7 participants. In version 2, 7 different LLMs play them. Everything else is the same, so the only planned difference between the versions is the models. [Course]

## 2. User

The main user is a Game of Thrones fan who knows the story and probably already has an opinion. [Decided]

This means that:

- the app does not need to retell the plot, but it keeps the charge sheet available
- the app records the user's opinion before the run, so they can see whether the arguments changed it
- judges' principles are explained in plain language, because the user may not know philosophy

## 3. Results screen

A completed run shows these sections, one at a time: [Decided]

1. **The arguments.** Four speeches, shown one at a time: two for the defence (Jon Snow, Tyrion Lannister) and two for the prosecution (Daenerys Targaryen, Grey Worm). Each is labelled with its side.
2. **The rulings.** Three rulings side by side. Each shows its own verdict, main principle, reasons, strongest objection and doubt.
3. **The user's judgment.** The user chooses JUSTIFIED or NOT JUSTIFIED and writes a reason. Both are required and saved with the run.
4. **Before and after.** Once the user has judged, the app shows their first opinion beside their final one.

The user can move between sections in any order. The charge sheet and the other version have their own sections. Without JavaScript, all sections appear on one page.

On a narrow screen the rulings stack in the order A, B, C. [Decided]

The screen names the version and the model behind each speech and ruling.

The screen never shows a majority, a count of verdicts, an average or a summary of the rulings. [Course]

**Styling.** The pages use original artwork inspired by the series, with no logos or images from it. The look is a winter storm: dark steel, white light and cold blue. Text sits on dark, rounded glass panels in a plain modern typeface. Blue marks the defence and silver the prosecution. Both verdicts always look the same. A bar shows the state of each participant, but never a verdict. Movement stops for people who ask their device for less of it. [Decided]

## 4. User flow

1. The user opens the app and sees the charge sheet form, already filled in with case TRB-JS-001. Every field can be edited. The form has 4 steps: the case, the evidence, the participants and the first verdict. [Decided]
2. The user chooses version 1 or version 2. [Decided]
3. The user gives a first verdict, before seeing any argument. A reason is not required here. [Decided]
4. The user starts the run.
5. Each speech appears as soon as it is finished and valid. [Decided]
6. When all four speeches are ready, the judges start. The screen shows each judge's status, but no ruling. [Decided]
7. When all three rulings are valid, they appear together. [Decided]
8. The user records a final verdict and reason.
9. The user can run the same charge sheet in the other version. [Decided] It is a separate run with its own speeches, rulings and judgments, and the 2 runs link to each other.

The app does not say whether the 2 versions agree. The user compares them.

The final judgment can be saved once. After a failed run, the user can start a new one in either version.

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
- Both versions use the same workflow, charge sheet, profiles, prompts, formats, limits and model settings. [Course]
- The charge sheet is copied into the run when it starts, so later edits cannot change a past run. [Decided]

## 6. Data formats

### Charge sheet

| Field | Rule |
|---|---|
| Case ID, source, defendant, deceased | Required text |
| What happened | Required text |
| Question, type of judgment | Required text |
| Agreed facts | At least 1 |
| Open questions | At least 1 |
| Note to the judges | Required text |
| Evidence rules | At least 1 |

Length limits, in characters: 200 for case ID, source, defendant and deceased; 3,000 for each list; 1,000 for the other fields. The user's reason can have 2,000.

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
- If a model call returns an error or takes longer than 180 seconds, the run fails without a retry. [Decided]
- If an advocate fails, the judges do not start. [Decided]
- When one agent fails, model calls that are still going are stopped, so that they cost nothing more.
- Rulings are saved only when all 3 are valid, in the same step that marks the run complete. A failed run therefore has no rulings, even in the database.
- A run interrupted by a server restart is marked as failed. [Decided]
- The user can start a new run with the same charge sheet after a failure. [Decided]
- A missing or invalid verdict is never replaced with a default. [Course]

Empty and invalid states:

- An incomplete charge sheet cannot be submitted. The form names each missing field and keeps what the user typed.
- A field with too much text is refused in the same way. The message gives the limit and the current length.
- An unknown run address shows "Run not found".

## 8. Architecture

One Python FastAPI server serves the web pages, runs the workflow and stores results in one SQLite database. [Decided]

**Why this stack:** a single server has few parts to understand and check. It can carry on with a run that takes a minute or more, and SQLite needs no separate database service.

**The cost of this choice:** the app uses free hosting, which does not keep files. Past runs are lost when the app restarts, and the app tells the user so. [Decided] Keeping them would need a host with a persistent disk.

**Host:** Render's free plan, set up in `render.yaml`. It stops the app after 15 minutes without a visitor, which deletes its runs, and the next visitor waits about 1 minute. An open page of a finished run therefore contacts the app every 5 minutes, for up to 2 hours. Changes to documents and tests do not cause a new deployment.

Fixed boundaries:

- All model calls go through one OpenRouter client module. Nothing else contacts a model.
- The workflow does not depend on the web pages, so it can be tested without a browser.
- Each run, its agent outputs and the user's judgments are stored once, in SQLite.
- The model call log records the agent, model, attempt, duration, tokens, cost and result of each call. It does not store the API key. [Decided]
- Agent profiles are stored as separate text files, not inside the code. [Decided] They use the exact wording of the course's asset pack.
- Prompts are built without knowing the version or the model, so both versions send the same ones.
- The charge sheet and speeches are sent to the agents as evidence, separate from their instructions, because a user can edit the charge sheet.

**Sample mode** shows the pages with placeholder text instead of real models. It is off unless `TRIBUNAL_SAMPLE_MODE=1` is set, every page then says so, and it must stay off in the deployed app.

Left open to the coding agent: the internal structure of modules, the styling, and how the page receives updates during a run.

### Models

| Version | Models |
|---|---|
| 1. One LLM | The same LLM plays all 4 advocates and all 3 judges |
| 2. Seven LLMs | Each of the 7 participants is played by a different LLM |

- All model names are set in configuration. The app refuses to start a version 2 run unless its 7 model names are all different.
- The models are mid-priced and, for version 2, come from 7 different companies. [Decided]
- If a model is unavailable, the run fails. The app never replaces it with another model, because that would change which version was run.
- The call log records the model that OpenRouter reports for each reply.
- Every call uses the same settings: a JSON reply, low reasoning effort, and at most 16,000 output tokens including reasoning. A model that does not offer low effort may reason more than the others.

### Access, cost and secrets

- Anyone can use the deployed app, up to a daily limit on runs. [Decided]
- The limit is 10 runs a day across all users, reset at midnight India time, and can be changed in configuration. [Decided]
- The setting is `TRIBUNAL_DAILY_LIMIT`. 0 switches new runs off, and a value that is not a whole number stops the app from starting.
- A run of either version counts as 1 run. Failed runs count too, because they can cost money.
- The count comes from the saved runs. The free host deletes them whenever the app stops, and the count then starts again at 0. The OpenRouter key therefore also needs its own daily spending limit, which is the firm limit on cost.
- A run makes between 7 and 14 model calls when it completes, because each agent can be asked twice.
- At the limit, the app says when runs reopen. Past runs that are still stored can be opened.
- Each run has a hard-to-guess address. There is no public list of runs. [Decided]
- The OpenRouter key is kept in an environment variable and never committed.

## 9. Out of scope

- User accounts
- Cases other than TRB-JS-001. The form can be edited, but the seven agent profiles are written for this case.
- Conversation with the agents
- Any combined verdict, score or recommendation, within a version or across the 2 versions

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

- Both versions run in the same deployed app. [Course]
- A test confirms that version 1 uses 1 model for all 7 participants, and that version 2 uses 7 different models.
- A test confirms that, given the same charge sheet and speeches, both versions send identical prompts.
- The first verdict is saved before the run and never appears in a prompt.
- The final verdict cannot be saved without a reason.
- The run after the daily limit is refused.
- No API key appears in the repository or its history.
- A person reads at least one complete run of each version and compares its claims with the agreed facts.

## 11. Build order

The project owner commits after each turn, before the next one starts.

**22 December**

1. App skeleton, charge sheet format and prefilled form, with tests

**23 December**

2. Advocate and judge formats, with tests and no model calls

**28 December**

3. Workflow
   - 3a: the 7 agent profiles and their prompts, from the updated asset pack
   - 3b: the workflow in 2 versions, the database and every failure path, with a fake model client
4. Choice of version, first verdict, results screen and the user's final judgment

**29 December, due 23:55**

5. OpenRouter
   - 5a: the client, call log and first real run of each version
   - 5b: daily run limit and text length limits
6. Final version
   - 6a: deployment
   - 6b: review of a real run of each version, and final audit trail

## 12. Changes to this specification

| Version | Date | Change | Why |
|---|---|---|---|
| 0.1 | 22 December 2026 | First version | Written backwards from the finished results screen |
| 0.2 | 23 December 2026 | Build order split into smaller turns with dates, and turn 2 moved from the checkpoint to 23 December | Turn 2 was not built before the checkpoint, and smaller turns are easier to review |
| 0.3 | 28 December 2026 | Added 2 versions: one LLM for all 7 participants, and 7 different LLMs. This replaces one model for advocates and a stronger one for judges. Chose free hosting, and moved the final deadline to 29 December, 23:55 | The professor clarified the requirement and set the new deadline |
| 0.4 | 28 December 2026 | Added the type of judgment and the note to the judges to the charge sheet, and stated how prompts are built | The official charge sheet contains both, and every participant must receive the same one |
| 0.5 | 28 December 2026 | Stated when rulings are saved, and that remaining calls stop after a failure | Decided while building the workflow |
| 0.6 | 28 December 2026 | Added sample mode, and stated that a judgment is saved once and a failed run can be repeated in either version | Decided while building the pages |
| 0.7 | 28 December 2026 | Stated the settings used for every model call | Needed to connect real models with the same settings in both versions |
| 0.8 | 28 December 2026 | Added text length limits and details of the daily limit. Raised the time limit from 90 to 180 seconds and the output limit from 8,000 to 16,000 tokens, for every participant in both versions | Keeps the open app affordable. In the first real trial, 1 model came close to both old limits |
| 0.9 | 28 December 2026 | Chose Render as the free host, and stated what its limits mean for saved runs and the daily count | Needed for deployment |
| 0.10 | 29 December 2026 | Described the styling, and the bar that shows the state of each participant | The project owner asked for a look inspired by the series |
| 0.11 | 29 December 2026 | Split the start page into 4 steps and the results screen into sections, with one speech shown at a time | The project owner asked for separate sections instead of one long page |
| 0.12 | 29 December 2026 | Changed the colours from stone, parchment and fire to a winter storm in steel and blue | The project owner chose this scheme from a reference picture |
| 0.13 | 29 December 2026 | Replaced the square, frosted steel boxes and serif text with rounded glass panels and a plain typeface | The project owner found the boxes and text dated |
