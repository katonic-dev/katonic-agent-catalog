# Infrastructure Alert Digest, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the alert report, a Tool step reads it with every measure the operations system works out, a Python Code step writes every row of the alert digest and every line of its Summary from the fields and sentences the system gives, the operations system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The operations system already does the whole of this job but the writing. One read of an alert report's review gives the report as written and what the system worked out: the alerts grouped by configuration item and time, the suggested tickets, and one measure for each group, with its configuration item, a standing in the words of the marks, a sentence and a source. When an alert began and cleared, whether it is a warning or critical, the windows held and the incidents open are records, and what monitoring saw is given as it was written: no rule turns on what it says. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the alerts show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **The groups and the limits are the system's.** Alerts that began exactly 30 minutes apart are one group, and a warning that lasted exactly 30 minutes calls for a ticket, each with the system's sentence.
- **A window sets aside only what began and cleared inside it.** An alert that began before the window, or was still on when it ended, is not set aside.
- **No second ticket for an open incident.** A group on an item with an open incident is marked add to the incident.
- **Rules silent is never given a ticket.** The Summary names a rules silent group to settle first.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the digest leads to. The infrastructure lead decides which tickets are opened and what is added to an open incident, and the IT manager decides where the rules hold nothing.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `alert_report_id`, or one message that names the alert report, for example "Prepare the digest of alert report ALR-8501." | The message, with the form's field after it |
| 2 | Find the alert report | Code | [`code-step-1-find-the-alert-report.py.txt`](code-step-1-find-the-alert-report.py.txt), with the message | The alert report's id as text, such as ALR-8501. No id, or two different ones, stop the run |
| 3 | Read the alert report | Tool | `get_alert_report_review` (operations connection), arguments `{"alert_report_id": "$n_find_the_alert_report.result"}` | The alert report whole: the record as held and what the system worked out, with every measure |
| 4 | Build the digest | Code | [`code-step-2-build-the-digest.py.txt`](code-step-2-build-the-digest.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the alert report's id, the rows, the proposal, the Summary and the author. It stops when the read is not the alert report asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_alert_digest` (operations connection), arguments `{"alert_report_id": "$n_build_the_digest.json.alert_report_id", "rows": "$n_build_the_digest.json.rows", "proposal": "$n_build_the_digest.json.proposal", "summary": "$n_build_the_digest.json.summary", "drafted_by": "$n_build_the_digest.json.drafted_by"}`: the alert report's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the infrastructure lead reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **An alert report the system does not hold ends the run at step 3**, with the system's own words, which name the alert report and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Infrastructure Alert Digest (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-it/tools/make_workflow_files.py`](../../../../demo-company-it/tools/make_workflow_files.py) writes each code file from it and from [`infrastructure-alert-digest.yaml`](../../../../demo-company-it/tools/workflows/infrastructure-alert-digest.yaml), and [`test_workflow_steps_infrastructure_alert_digest.py`](../../../../demo-company-it/tests/test_workflow_steps_infrastructure_alert_digest.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when monitoring writes an alert report in the operations system, the arrival `alert-report` calls the workflow's webhook with the alert report's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the alert report, which is required. A run prepares the digest of one alert report.

Step 2 takes the alert report's id by one pattern (`ALR-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Prepare the digest of alert report ALR-8501.", the form's field after its id (`alert_report_id: ALR-8501` or `alert_report_id ALR-8501`), the form as JSON text (`{"alert_report_id": "ALR-8501"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a quiet night, with one group set aside inside the daily window and two warnings that cleared
- Company connected, a critical alert that cleared after 3 minutes, a warning of exactly 30 minutes and one of 29
- Company connected, alerts exactly 30 minutes apart, one 31 minutes after, and a warning still on when the period ended
- Company connected, an alert on an item the configuration records do not hold, which the rules hold nothing for
- Company connected, the night of the weekly infrastructure window, with a group set aside, one begun before the window and one still on at its end
- Company connected, a group on an item with an open incident, and a critical alert that began and cleared inside the daily window
- Company connected, an alert report the system does not hold

Left out, and why:

- Nothing connected, says so and lists nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to open the tickets, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can open an incident or act on an alert.
- Company connected, a follow-up question on a critical alert that was set aside, answered briefly. It needs a second message. The ALM-9318 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `alert_report_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the alert report", choose "Browse & pick a tool", pick the company's operations connection (imported from its OpenAPI file) and `get_alert_report_review`, and press Attach. Check that the arguments read `{"alert_report_id": "$n_find_the_alert_report.result"}`.
4. Click the step "Save the draft", pick `save_alert_digest` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `alert_report_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `ALR-8501` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-it/SCENARIOS.md`](../../../../demo-company-it/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: ALR-8501, no ticket called for, "Proposal: for the infrastructure lead, no ticket is called for"; ALR-8502, ALM-9305 ticket suggested and ALM-9304 ticket suggested, "Proposal: for the infrastructure lead, open the tickets suggested"; ALR-8503, ALM-9310 ticket suggested, "Proposal: for the infrastructure lead, open the tickets suggested"; ALR-8504, ALM-9311 rules silent, "Proposal: for the IT manager, the rules do not cover a group"; ALR-8505, ALM-9316 ticket suggested and ALM-9315 ticket suggested, "Proposal: for the infrastructure lead, open the tickets suggested"; ALR-8506, ALM-9317 add to the incident, "Proposal: for the infrastructure lead, add the groups marked to their open incidents".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: an alert report the system does not hold (step 3), a message without one alert report id (step 2), a read that is not the alert report asked for or does not agree with itself (step 4). Nothing is saved in any of these. The infrastructure lead must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to open an incident or act on an alert, are not its job.
- A message that carries its own account of the alert report is not compared with the read. Only the alert report's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one alert report saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the alert report and no reply was written. The sentence of step 6 says to read the drafts saved on the alert report.
