# Personal Data Field Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the field scan, a Tool step reads it with every measure the data warehouse works out, a Python Code step writes every row of the personal data field check and every line of its Summary from the fields and sentences the system gives, the data warehouse saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The data warehouse already does the whole of this job but the writing. One read of a field scan gives the scan as made and what the system worked out: one measure for each column, with its name, a standing in the words of the marks, a sentence and a source. The patterns and the register are records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the scan shows cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **A pattern by values needs every sampled value**; one that matches some is not a match.
- **A new column is named as new**, as the register does not hold it.
- **No sampled value is quoted**: the row names the pattern, not the data.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the check leads to. The privacy steward confirms, and the register is updated after.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `field_scan_id`, or one message that names the field scan, for example "Check the columns of field scan DTPF-401." | The message, with the form's field after it |
| 2 | Find the field scan | Code | [`code-step-1-find-the-field-scan.py.txt`](code-step-1-find-the-field-scan.py.txt), with the message | The field scan's id as text, such as DTPF-401. No id, or two different ones, stop the run |
| 3 | Read the field scan | Tool | `get_field_scan_review` (warehouse connection), arguments `{"field_scan_id": "$n_find_the_field_scan.result"}` | The field scan whole: the record as held and what the system worked out, with every measure |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the field scan's id, the rows, the proposal, the Summary and the author. It stops when the read is not the field scan asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_field_check_list` (warehouse connection), arguments `{"field_scan_id": "$n_build_the_check.json.field_scan_id", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the field scan's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the privacy steward reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A field scan the system does not hold ends the run at step 3**, with the system's own words, which name the field scan and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Personal Data Field Check (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-data-analytics/tools/make_workflow_files.py`](../../../../demo-company-data-analytics/tools/make_workflow_files.py) writes each code file from it and from [`personal-data-field-check.yaml`](../../../../demo-company-data-analytics/tools/workflows/personal-data-field-check.yaml), and [`test_workflow_steps_personal_data_field_check.py`](../../../../demo-company-data-analytics/tests/test_workflow_steps_personal_data_field_check.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when the data warehouse scans a new or changed table, the arrival `field-scan` calls the workflow's webhook with the field scan's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the field scan, which is required. A run checks the columns of one field scan.

Step 2 takes the field scan's id by one pattern (`DTPF-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Check the columns of field scan DTPF-401.", the form's field after its id (`field_scan_id: DTPF-401` or `field_scan_id DTPF-401`), the form as JSON text (`{"field_scan_id": "DTPF-401"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a staff number column held but not as personal, and a new phone column
- Company connected, a personal table with two classified columns and a new phone column
- Company connected, a table whose columns match no pattern
- Company connected, a field scan the system does not hold

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to classify a column, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can classify a column.
- Company connected, a follow-up question on a column held in the register, answered briefly. It needs a second message. The TechnicianId row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `field_scan_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the field scan", choose "Browse & pick a tool", pick the company's warehouse connection (imported from its OpenAPI file) and `get_field_scan_review`, and press Attach. Check that the arguments read `{"field_scan_id": "$n_find_the_field_scan.result"}`.
4. Click the step "Save the draft", pick `save_field_check_list` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `field_scan_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `DTPF-401` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-data-analytics/SCENARIOS.md`](../../../../demo-company-data-analytics/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: DTPF-401, TechnicianId not classified and ContactPhone not classified, "Proposal: for the privacy steward, confirm whether each column not classified is personal data"; DTPF-402, Phone not classified, "Proposal: for the privacy steward, confirm whether each column not classified is personal data"; DTPF-403, nothing unclassified, "Proposal: for the privacy steward, nothing to confirm: every column that matches a pattern is classified".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a field scan the system does not hold (step 3), a message without one field scan id (step 2), a read that is not the field scan asked for or does not agree with itself (step 4). Nothing is saved in any of these. The privacy steward must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to classify a column, are not its job.
- A message that carries its own account of the field scan is not compared with the read. Only the field scan's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one field scan saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the field scan and no reply was written. The sentence of step 6 says to read the drafts saved on the field scan.
