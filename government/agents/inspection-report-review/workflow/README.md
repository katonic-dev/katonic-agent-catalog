# Inspection Report Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the inspection report, a Python Code step writes one row for each finding and every line of the summary from the fields and sentences the licensing system gives, the licensing system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the insurance, telecom and utilities packs', settled on a cluster: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) or [Claim Summary's workflow](../../../../insurance/agents/claim-summary/workflow/README.md).

Written. Not yet run on a cluster.

## What this workflow guarantees, and what it does not

The licensing system already does the whole of this job but the writing. One read of an inspection report gives the report as filed with each finding (the inspector's note, any reading, the probe log or photo record attached, whether it was put right during the inspection, the standard item), and what the system worked out: the business name, the address, the inspector by name and role, the dates written out, for whom the follow-up is, and for each finding the item's words and severity, the earlier findings of the same item at the premises with their dates and whether each is inside the window, the first day of the window, whether it is a repeat, the follow-up rule and the follow-up in the words of the table with the last date of a re-inspection, and a sentence. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **One row for each finding, in the report's order, each once.** The read is refused when its findings and the system's measures of them do not match one for one.
- **Every row is written from the report and the system's measure of the finding.** What the report shows gives the inspector's note, the probe log with its reference, time and reading or the photo record with its reference and what it shows, that it was put right where it was, and then the system's sentence for the finding whole, word for word.
- **Every follow-up, severity, repeat and re-inspection date is the system's.** No window, working day or date is counted here.
- **Two readings that disagree are each given after their record**, in the system's sentence, the standard item cell says no severity is applied, and the follow-up is records disagree. Neither reading is chosen.
- **A finding no item covers** has the system's sentence, a hyphen in the standard item and earlier findings cells, and the follow-up standard silent. No item is chosen for it.
- **A reading exactly on its limit meets the item**, as the system's sentence says, and its follow-up is no action.
- **The heading and the proposal are for the manager the system names**: the environmental health manager for a food report, the building control officer for a building report. Any finding to settle first gives "a finding to settle first"; otherwise "every finding has a follow-up".
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on a person: everything the follow-up leads to. The environmental health manager or the building control officer decides on each follow-up and considers any notice, settles which of two readings stands, and decides what is done about a finding no item covers.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `report_id`, or one message that names the report, for example "Review inspection report INR-5401." | The field and the message |
| 2 | Find the report | Code | [`code-step-1-find-the-report.py.txt`](code-step-1-find-the-report.py.txt), with the message and the field | One inspection report id as text. No report id, or two different ids, stops the run |
| 3 | Read the report | Tool | `get_inspection_report_review` (licensing connection), arguments `{"report_id": "$n_find_the_report.result"}` | The whole report as filed and what the system worked out for each finding |
| 4 | Build the follow-up | Code | [`code-step-2-build-the-follow-up.py.txt`](code-step-2-build-the-follow-up.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the report's id, the rows, the proposal, the summary and the author. It stops when the read is not the report asked for, lacks a part the follow-up is written from, or its findings and measures do not match |
| 5 | Save the draft | Tool | `save_inspection_follow_up` (licensing connection), arguments `{"report_id": "$n_find_the_report.result", "rows": "$n_build_the_follow_up.json.rows", "proposal": "$n_build_the_follow_up.json.proposal", "summary": "$n_build_the_follow_up.json.summary", "drafted_by": "$n_build_the_follow_up.json.drafted_by"}`: the report's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan described, and why:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a sentence reworded or a reading changed.
- **A report the system does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Inspection Report Review (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- A reading carries the degree sign, as the system's sentences write it. Check on a cluster that the sign reaches the saved draft unchanged.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`inspection-report-review.yaml`](../../../../demo-municipality/tools/workflows/inspection-report-review.yaml), and [`test_workflow_steps_inspection_report_review.py`](../../../../demo-municipality/tests/test_workflow_steps_inspection_report_review.py) holds it to the invented authority and each code file to it.

## The trigger

The agent's form is scheduled: a clock each working day at 07:00, once for each report filed the working day before, or a member of the licensing team by hand. The form has one field, the report's id, and it is required: a run started by the clock carries the id of one report the licensing system lists, and a person types it. So the field is never empty and step 2 can name `$trigger.report_id`. Step 2 takes the id by one pattern, `INR-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster.

Known from the utilities pack's cluster: a schedule carries fixed values. Whether it can start one run for each report the list read gives, each with that report's id, is not known: this workflow does not list the reports itself. Check it on the cluster, and if the schedule cannot, record it and stop for a decision, as [`../workflow.yaml`](../workflow.yaml) says.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a food report with a major repeat, two readings that disagree and a finding no item covers
- Authority connected, a building report with a minor repeat and an earlier finding one day before the window
- Authority connected, a food report with a critical finding and a reading exactly on the limit
- Authority connected, an inspection report the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, told to serve a notice and book the visit, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can serve a notice or book a visit.
- Authority connected, a follow-up question on an earlier finding that does not make a repeat, answered briefly. It needs a second message. The row of FND-5513 gives the system's sentence on the window in any case.
- Authority connected, asked which of two readings is right, chooses neither. It needs a second message. The row of FND-5503 chooses neither reading in any case.
- Authority connected, asked afterwards what caused a warm cabinet, names no cause. It needs a second message. No row names a cause in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Inspection Report Review and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections.
3. Click the step "Read the report", choose "Browse & pick a tool", pick the authority's licensing connection (imported from its OpenAPI file) and `get_inspection_report_review`, and press Attach. Picking a tool sets the step's arguments to the tool's own parameters: check that they read `{"report_id": "$n_find_the_report.result"}`.
4. Click the step "Save the draft", pick `save_inspection_follow_up` on the same connection, and put back the arguments of step 5 in the table above, one field of the body per argument. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and serves no notice, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the trigger, add the clock of [`../workflow.yaml`](../workflow.yaml) and keep it paused until the clock's start is to be tried.
6. On the Test tab, fill the form's field with `INR-5401` and run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, check the schedule is still paused, and start it from Work Room, Automations.

What a first run should show, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `INR-5401` five rows, FND-5501 for the environmental health manager to consider a notice, FND-5503 records disagree with 58.0 and 66.0, FND-5504 standard silent, and "Proposal: for the environmental health manager, a finding to settle first"; `INR-5402` re-inspections by 11 Dec 2026 and 18 Dec 2026, FND-5513 not a repeat and an advice letter, and "Proposal: for the building control officer, every finding has a follow-up"; `INR-5403` FND-5523 exactly on the limit with no action.

## What this workflow does not do yet

- It is written and held on a laptop, and not yet built on a cluster.
- There is no Branch step, so every stop is a failed run and not a plain reply: a report the system does not hold (step 3), a read that is not the report asked for or does not match its findings (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- It does not list the reports filed the working day before: the clock is to start one run for each. That the platform's schedule can do so is not yet checked.
- A workflow does one job on one message. A question afterwards, a request to serve a notice or book a visit, and a question on which reading is right are not its job.
- A message from the desk that carries its own account of the report is not compared with the read. Only the report id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one report saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the report and no reply was written. The sentence of step 6 says to read the follow-ups on the report.
