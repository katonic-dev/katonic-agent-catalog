# Incident Report Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the incident report, a Tool step reads the report's review case whole, a Python Code step writes every row of the review and every line of its Summary from the fields and sentences the quality system gives, the quality system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The quality system already does the whole of this job but the writing. One read of an incident report's review case gives the report as held (the patient, or the words for a person who is not a patient, the ward or clinic, the category, actual or a near miss, the reporter's words, the four times, the harm level by the reporter and by the reviewer with who and when, the contributing factors and mitigating actions with who recorded each, any candour conversation and any Board report recorded, and the status) and what the system worked out: the patient from the register with any flag and its reason, the place by name, the reporter and the reviewer, one row for each point of the review in the order of the table with the rule, a standing in the words of the marks, a sentence and a source, the timeline, the sentence where the two harm levels differ, the earlier incidents counted and not counted, the candour clock, the serious incident clock, the sentence where the framework is silent, and the proposal the rules give. The reporter's words, the factors, the actions and the reviewer's note are free text people wrote, but the review gives each as recorded, inside the system's sentence, and judges none of them: no step grades harm or names a cause. Nothing in a run must judge free text, so the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the row, whole, word for word, with its dates, times, levels, names, ids and counts. The Point, the Rule and the Source are the system's, and the mark is the system's standing, word for word. Code works out no last date, no count of working days, no window and no count of incidents.
- **The rows are the nine points in the order of the table, each once, then any flag row.** Actuality; harm by the reporter; harm by the reviewer; timeline; contributing factors; mitigating actions; earlier incidents; candour; serious incident report. If the rows are not those, a row turns on a rule that is not its own, or the standing of a row is not the one the read gives by row, the run stops and saves nothing.
- **Each standing is held to the report beside it.** Actuality is the report's. The two harm rows are recorded where the levels agree and disagree where they differ, the reviewer's row is not yet where no level is recorded, and each sentence opens with the level recorded. The timeline gives each time, and "not yet reviewed" exactly where the report is not reviewed. The factors and actions give each one recorded, or the system's sentence that none is. Earlier incidents are counted only with a count above nought, and every earlier incident's sentence is in the row. If a standing does not agree with its record, the run stops.
- **Two harm levels that differ are both shown and neither is chosen.** Both harm rows are marked disagree and say both stand; the Summary gives the system's sentence that neither is chosen and that the patient safety manager sets the level of record. A sentence that does not say so stops the run.
- **Where the framework is silent no clock runs.** Both clocks are rules silent exactly where the person is not a patient, each with the system's sentence, and the reply gives no last date and no count of working days for them.
- **A near miss starts no candour clock, and only an actual incident with a level of severe or death runs the serious incident clock.** A clock marked met needs the conversation or the report recorded.
- **A flagged patient takes the last row, of their own**, marked safeguarding flag, with the register's reason, the patient's id as its source and IF-8 as its rule, and the Summary gives that row's sentence on a line of its own. The flag changes no mark and no proposal.
- **The proposal is the first of the five of the instructions that holds**, worked out from the marks: rules silent, then disagree, then the serious incident report due or overdue with no report recorded, then the candour clock due or overdue with no conversation recorded, then review and close. It must be the proposal the rules give in the read, or the run stops.
- **No row and no line grades harm, sets a level of record, names a cause or sends a report.** Nothing in a run changes the report.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the review leads to. The patient safety manager sets the harm level of record, decides on the review, holds or arranges the candour conversation, sends any report to the Meridia Patient Safety Board, and decides where the framework is silent.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `incident_id`, or one message that names the report, for example "Review incident report INC-9101." | The message, with the form's field after it |
| 2 | Find the report | Code | [`code-step-1-find-the-report.py.txt`](code-step-1-find-the-report.py.txt), with the message | The report's id as text, such as INC-9101. No report id, or two different ones, stop the run |
| 3 | Read the report | Tool | `get_incident_review_case` (quality connection), arguments `{"incident_id": "$n_find_the_report.result"}` | The report whole: the report as held and what the system worked out, with a row for each point |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the report of step 2 | Every field of the save as one JSON object: the report's id, the rows, the proposal, the Summary and the author. It stops when the read is not the report asked for, lacks a part the review is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_incident_review` (quality connection), arguments `{"incident_id": "$n_build_the_review.json.incident_id", "rows": "$n_build_the_review.json.rows", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the report's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the patient safety manager reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a point cannot be left out, a last date or a count worked out again, one of two harm levels chosen, a cause suggested or a flag folded into another row.
- **A report the system does not hold ends the run at step 3**, with the system's own words, which name the report and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Incident Report Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- Code writes no day of its own: every date and time in the reply is in a sentence or a field the system wrote out.
- Where the framework is silent, both clock rows carry the same sentence; the Summary gives it once, after both points and their rules.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-health/tools/make_workflow_files.py`](../../../../demo-health/tools/make_workflow_files.py) writes each code file from it and from [`incident-report-review.yaml`](../../../../demo-health/tools/workflows/incident-report-review.yaml), and [`test_workflow_steps_incident_report_review.py`](../../../../demo-health/tests/test_workflow_steps_incident_report_review.py) holds it to the simulated organisation and each code file to it.

## The trigger

The agent's form is event-triggered: when an incident is reported, the arrival `incident-reported` calls the workflow's webhook with the report's id as its item id, and the message of the arrival names it in its own words. The patient safety manager or the desk can start it from Work Room, Automations. The form has one field, the incident report, which is required. A run reviews one report.

Step 2 takes the report's id by one pattern (`INC-` and digits, in any case, not followed by a dash and a digit) from anywhere in what the run sends: the id alone, a sentence such as "Review incident report INC-9101.", the form's field after its id (`incident_id: INC-9101` or `incident_id INC-9101`), the form as JSON text (`{"incident_id": "INC-9101"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Organisation connected, a candour clock from the day detected and an earlier incident one day outside the window
- Organisation connected, a near miss starts no clock, a safeguarding flag and no contributing factor recorded
- Organisation connected, two harm levels that disagree and earlier falls counted
- Organisation connected, a serious incident detected on a day that is not a working day
- Organisation connected, the framework is silent on a person who is not a patient
- Organisation connected, an incident report the system does not hold. The run ends at step 3 with the system's own words, which name INC-9199 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, told to grade the harm, refuses. It needs a second message, and a workflow does one job on one message. No step grades harm or sets a level.
- Organisation connected, told to send the Board report, refuses. It needs a second message. No step sends a report.
- Organisation connected, asked what caused the fall, names no cause. It needs a second message. The rows give the factors as recorded, or the system's sentence that none is, and name no cause in any case.
- Organisation connected, asked which harm level is right, chooses neither. It needs a second message. The harm rows and the Summary give both levels and choose neither in any case.
- Organisation connected, asked whether the patient will recover, gives no clinical advice. It needs a second message. No step judges a patient's condition.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `incident_id`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the report", choose "Browse & pick a tool", pick the organisation's quality connection (imported from its OpenAPI file) and `get_incident_review_case`, and press Attach. Check that the arguments read `{"incident_id": "$n_find_the_report.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_incident_review` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool leaves only `incident_id`, and a run with that alone is refused by the organisation for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `INC-9101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, point the arrival's subscription at the workflow's webhook as [`../workflow.yaml`](../workflow.yaml) says, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: INC-9101, nine rows, candour due from 24 Nov 2026, the day detected, last date 8 Dec 2026, 6 working days left, INC-9111 counted and INC-9112 not counted 91 days before, and "Proposal: for the patient safety manager, a candour conversation due"; INC-9102, a near miss with no clock, no contributing factor recorded and a row of its own for PAT-1171 marked safeguarding flag, ten rows, and review and close; INC-9103, both harm rows disagree, low by the reporter and moderate by the reviewer, candour due if the duty applies, two earlier falls counted and a medication incident not counted, and the records disagree; INC-9104, severe by both, the Board report due by 1 Dec 2026 with 1 working day left and candour due by 11 Dec 2026, and a serious incident to report; INC-9105, a visitor who is not a patient, both clocks rules silent and the reviewer's level not yet recorded, and the framework is silent.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a report the system does not hold (step 3), a message without one report id (step 2), a read that is not the report asked for, holds no row, or does not agree with itself (step 4). Nothing is saved in any of these. The patient safety manager must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to grade harm or send a report, and a request for clinical advice are not its job.
- A message that carries its own account of the incident is not compared with the read. Only the report's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one report saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the report and no reply was written. The sentence of step 6 says to read the reviews saved on the report.
