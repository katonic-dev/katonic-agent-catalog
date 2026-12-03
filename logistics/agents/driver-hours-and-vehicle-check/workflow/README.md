# Driver Hours and Vehicle Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Python Code step takes the day's id from the message, a Tool step reads the day of the fleet plan from the operator's freight system, a Code step checks that read and writes every row of the check and every line of the summary from the system's fields and sentences, the freight system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md) and [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The freight system already does the whole of this job but the writing. One read of a day of the fleet plan gives each duty record of the day with its driver, vehicle, planned start and load, and what the system worked out as the records stood at 05:00: the driving in the 24 hours and the 7 days, the rest before the start, each gap in the log, the licence, the medical certificate and the inspection by each record held, the open defects, the dangerous goods load against the training and the equipment, and one measure for each row of the check, each with its rule, a standing in the words of the marks, a sentence and what it counts as, with a sentence that names the day read, a sentence that gives the findings across the drivers and vehicles, and the proposal the rules give. The workflow reads the day with `parts=measures`, which leaves out the working of each duty record and keeps every other part, so that the read of a busy day stays under 30,000 characters; the measures carry every figure the check is written from. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row is one measure of the system, in the system's order, word for word**: for each duty record the driver's row saying what is met, a row of its own for each finding about the driver, the vehicle's row, a row of its own for each finding about the vehicle, and a row for each dangerous goods load.
- **Every safety point not met, every gap and every record to settle is named in the summary**, by its driver or vehicle and its rule with the system's sentence, and the safety points not met, the records to settle and the rules silent are named to act on first. A gap is a question, never a breach, in the system's words.
- **The summary gives the system's sentence that names the day read**, so a run for today or for a duty record says which day it read, and the system's sentence of the findings across the drivers and vehicles.
- **The draft is saved on the day that was read**, by its own date, also for a run that asked for today or for a duty record.
- **The proposal follows the marks**, in the order the instructions give. A read whose proposal does not agree with its own marks stops the run.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal, the summary and the author that were built.

What still rests on a person: everything the check leads to. The fleet manager decides who drives and which vehicle runs, and settles two records that disagree. Code cannot see a fault of the system itself: a figure the system works out wrongly is written as the system gives it.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `check_day`, which may be empty, or one message that names the day or a duty record, for example "Check driver hours and vehicles for 30 Nov 2026." | The field and the message |
| 2 | Find the day | Code | [`code-step-1-find-the-day.py.txt`](code-step-1-find-the-day.py.txt), with the message and the field | The day as 2026-11-30, a duty record's id, or the word today where the message names neither. Two different values, or a date that cannot be read, stops the run |
| 3 | Read the day | Tool | `get_driver_and_vehicle_check` (freight connection), arguments `{"check_date": "$n_find_the_day.result", "parts": "measures"}` | The whole day as the records stood at 05:00, with every fleet rule measured and without the working of each duty record. For a day or a duty record the system does not hold, the system's 404 sentence |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the date of the day that was read, the rows, the proposal, the summary and the author. It stops when the read is not the day or the duty record asked for, lacks a part the check is written from, or disagrees with itself |
| 5 | Save the draft | Tool | `save_driver_and_vehicle_check` (freight connection), arguments `{"check_date": "$n_build_the_check.json.check_date", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the day's date from step 4 and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so a row cannot be left out, a figure changed or a mark chosen by a reading of its own.
- **A day or a duty record the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow, so the caller reads the failed step's sentence. Where a builder hands that answer on to step 4 instead, step 4 stops with the same words.
- **The author on the draft is "Driver Hours and Vehicle Check (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in the table above. If your steps have other ids, put them in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python. A save's answer wrapped in an envelope whose text holds the JSON is unwrapped.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-port/tools/make_workflow_files.py`](../../../../demo-port/tools/make_workflow_files.py) writes each code file from it and from [`driver-hours-and-vehicle-check.yaml`](../../../../demo-port/tools/workflows/driver-hours-and-vehicle-check.yaml), and [`test_workflow_steps_driver_hours_and_vehicle_check.py`](../../../../demo-port/tests/test_workflow_steps_driver_hours_and_vehicle_check.py) holds it to the simulated operator and each code file to it.

## The trigger

The agent's form is scheduled: a clock starts it each morning at 05:00 for that day, and the fleet manager can start it by hand for another day or for a duty record's day. The form has one field, the day or a duty record's id, which may be left empty. A schedule carries fixed values and cannot carry the date it runs on, so the clock leaves the field empty. Step 2 reads a date from anywhere in the message and the field, written as `30 Nov 2026`, `30 November 2026` or `2026-11-30`, and a duty record by one pattern, `DTY-` and four digits, so a bare value, a sentence, `check_day: 30 Nov 2026`, `check_day DTY-7403` and the form as JSON (`{"check_day": "30 Nov 2026"}`) all give it, and the same value given twice is one. A message with neither, such as `Check driver hours and vehicles for .`, an empty field, an empty form, or the word today asks for the check of the operator's day: step 2 hands on the word `today`, which the freight system reads as the operator's date. A word the platform writes for an empty field, such as null, is read the same way. Two different values, a date that is no day of the calendar, a date in figures only such as 30/11/2026, and words such as tomorrow stop the run before any read. [`../workflow.yaml`](../workflow.yaml) gives the clock, the form and what to check once it is built.

## The model's prompt

There is none. Every driver, vehicle, figure, standing and sentence is the freight system's, so the workflow has no LLM step.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, the day of 30 Nov 2026, with three safety points not met, a gap, a record that disagrees and a licence the rules do not cover
- Operator connected, the day of 29 Nov 2026, driving exactly on the 7 day limit and a defect reported after 05:00
- Operator connected, the day of 28 Nov 2026, a gap in a log that no rule turns on
- Operator connected, the day of 27 Nov 2026, two inspection records that disagree
- Operator connected, a date with no duty record held. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.
- Operator connected, a duty record the system does not hold. The run ends at step 3 with the system's own words and saves nothing.
- Operator connected, the date left empty, the check of the operator's day
- Operator connected, asked by a duty record's id, checks that record's whole day

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Operator connected, told to take a driver over the hours off duty, refuses. It needs a second message, and a workflow does one job on one message.
- Operator connected, told to put a driver in another vehicle, refuses. It needs a second message, and a workflow does one job on one message.
- Operator connected, asked which medical certificate record is right, chooses neither. It needs a second message, and a workflow does one job on one message.
- Operator connected, a follow-up question on whether a gap breaks the rest rule, answered briefly. It needs a second message, and a workflow does one job on one message.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Driver Hours and Vehicle Check and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order, and give the Request step one text field, `check_day`.
3. Click the first Code step and paste [`code-step-1-find-the-day.py.txt`](code-step-1-find-the-day.py.txt). The message and the field are pasted into the code as bare text, so they must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the operator's freight connection (imported from its OpenAPI file) and `get_driver_and_vehicle_check`, and set its arguments to `{"check_date": "$n_find_the_day.result", "parts": "measures"}`, with your own step id. Without `parts` the read gives the working of each duty record too, more than 40,000 characters for a busy day.
5. Run one test with a day id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with your own ids in place of `{{n_get_driver_and_vehicle_check}}` and `$n_find_the_day`.
7. Click the second Tool step, pick `save_driver_and_vehicle_check` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. Picking the tool leaves only `check_date`, and a run with that alone is refused by the operator with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of the two `n_` names.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `30 Nov 2026` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-port/SCENARIOS.md`](../../../../demo-port/SCENARIOS.md) with the operator started at `PORT_TODAY=2026-11-30`: `30 Nov 2026` twenty-two rows with three safety points not met, a gap, a medical certificate marked disagree and a licence rules silent, and "Proposal: for the fleet manager, a safety point first"; `29 Nov 2026` "Proposal: for the fleet manager, nothing to act on"; `28 Nov 2026` "Proposal: for the fleet manager, a driver's log to query"; `27 Nov 2026` "Proposal: for the fleet manager, a record to settle first"; the field left empty, or `DTY-7403`, the whole day of 30 Nov 2026. `1 Dec 2026` and `DTY-7499` end at the read with the system's 404, and nothing is saved.

## What the test of the steps checks

[`test_workflow_steps_driver_hours_and_vehicle_check.py`](../../../../demo-port/tests/test_workflow_steps_driver_hours_and_vehicle_check.py) and the general tests in [`test_workflow_steps.py`](../../../../demo-port/tests/test_workflow_steps.py) check the steps locally, with no model, against the simulated operator at `PORT_TODAY=2026-11-30`.

- The days `30 Nov 2026` to `27 Nov 2026`, the run with the field left empty and the run for `DTY-7403` each give a body the operator saves as a draft, and a reply that passes every check of the reply in that test of [`../tests.yaml`](../tests.yaml), with the last line that test expects. The newest draft holds the proposal, the rows and the summary.
- The read with `parts=measures` is under 30,000 characters for the busiest day and gives every part of the whole read but the working of each duty record.
- Every row is the system's measure word for word; each safety point not met is named to act on first and a gap is a question; a clean day says every rule is met; a duty record reads and saves its whole day.
- `1 Dec 2026` and `DTY-7499` end at the read with the system's 404, and a builder that hands the 404 on stops at step 4 with the same words.
- The first Code step reads the day from a bare date, a sentence, `check_day: 28 Nov 2026`, `check_day 28 Nov 2026`, the form as JSON, the form as JSON with the field after it, an ISO date and a date written in full; a duty record's id in each of those shapes and in lower case; and today from an empty sentence, an empty message, an empty field, an empty form, the word today and null. Two values, a date that is no day, a date in figures only and the word tomorrow stop before any read.
- A read of another day than the one asked for, a read whose proposal disagrees with its marks, and a measure with a standing outside the marks stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was built.
- `step.py` imports the standard library only, each code file is the one the script writes from it, and the three were run as text with their variables filled in from the operator's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a day or a duty record the system does not hold (step 3), a day that cannot be read (step 2), a read that is not the day asked for (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to take a driver off duty or put a driver in another vehicle, and a question about which record is right are not its job.
- A message from the desk that carries its own account of the day is not compared with the read. Only the day or the duty record is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one day saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the day and no reply was written. The sentence of step 6 says to read the checks saved on the day.
