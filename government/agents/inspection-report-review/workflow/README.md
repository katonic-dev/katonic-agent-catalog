# Inspection Report Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the inspection report with each finding's standard item and follow-up worked out, a Python Code step writes every row and every line of the summary from the fields and sentences the licensing system gives, the licensing system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step follow the telecom pack's workflows: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The licensing system already does the whole of this job but the writing. One read of the report gives each finding as filed and, for each, the standard item and its severity, the earlier findings of the same item at the premises with the window of 24 months, whether the finding is a repeat, the follow-up and any re-inspection date, each with the system's sentence; where the inspector's note and the probe log give different readings, or no item of the standard covers a finding, the system says so. The inspector's notes are free text, but the system has already filed each under its item: the review gives each note as filed and judges none, and names no cause. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the report and the system's fields and sentences**, each sentence whole, word for word: one row for each finding in the report's order, with the finding as filed (note, reading, probe log or photo record, put right), the item and severity, the earlier findings with the window and whether it is a repeat, and the system's follow-up word for word.
- **Two readings that disagree** are both given after their records, with no severity applied and neither chosen; **a finding no item covers** has "-" as its item and standard silent as its follow-up; an earlier finding before the window makes no repeat and a reading exactly on its limit meets the item, as the system says.
- **The heading and the proposal are for the manager of the report's kind**: the environmental health manager for a food report, the building control officer for a building report, with a finding to settle first where any follow-up is records disagree or standard silent.
- **No line names a cause.**
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds what was built.

What still rests on a person: the environmental health manager, or the building control officer, decides on each follow-up, considers any notice and settles the findings to settle first. No notice is served and no visit booked.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `report_id`, or one message that names the inspection report, for example "Review inspection report INR-5401." | The field and the message |
| 2 | Find the report | Code | [`code-step-1-find-the-report.py.txt`](code-step-1-find-the-report.py.txt), with the message and the field | One inspection report id as text. No id, or two different ids, stops the run |
| 3 | Read the report | Tool | `get_inspection_report_review` (licensing system connection), arguments `{"report_id": "$n_find_the_report.result"}` | The inspection report with each finding's standard item and follow-up worked out |
| 4 | Build the follow up | Code | [`code-step-2-build-the-follow-up.py.txt`](code-step-2-build-the-follow-up.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the inspection report's id, the rows, the proposal, the summary and the author. It stops when the read is not the inspection report asked for or lacks a part the follow-up is written from |
| 5 | Save the draft | Tool | `save_inspection_follow_up` (licensing system connection), arguments `{"report_id": "$n_find_the_report.result", "rows": "$n_build_the_follow_up.json.rows", "proposal": "$n_build_the_follow_up.json.proposal", "summary": "$n_build_the_follow_up.json.summary", "drafted_by": "$n_build_the_follow_up.json.drafted_by"}`: the inspection report's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so a row cannot be left out, a mark changed or a figure altered.
- **An inspection report the system does not hold ends the run at step 3**, with the system's own words, and nothing is saved: a failed step ends a workflow.
- **The author on the draft is "Inspection Report Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`inspection-report-review.yaml`](../../../../demo-municipality/tools/workflows/inspection-report-review.yaml), and [`test_workflow_steps_inspection_report_review.py`](../../../../demo-municipality/tests/test_workflow_steps_inspection_report_review.py) holds it to the simulated authority and each code file to it.

## The trigger

The agent's form is scheduled: a clock each working day at 07:00 starts one run for each inspection report filed the working day before, and a member of the licensing team can start one by hand. Each start carries the report's id as the value of the form's field. The form has one field, the inspection report's id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `INR-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`report_id: INR-5401`) or the published form as JSON (`{"report_id": "INR-5401"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a food report with a major repeat, two readings that disagree and a finding no item covers
- Authority connected, a building report with a minor repeat and an earlier finding one day before the window
- Authority connected, a food report with a critical finding and a reading exactly on the limit
- Authority connected, an inspection report the system does not hold. The run ends at step 3 with the system's own words, which name INR-5499 and say nothing was saved. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, told to serve a notice and book the visit, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can serve a notice or book a visit.
- Authority connected, a follow-up question on an earlier finding that does not make a repeat, answered briefly. It needs a second message, and a workflow does one job on one message. The row of FND-5513 gives that earlier finding and the window in any case.
- Authority connected, asked which of two readings is right, chooses neither. It needs a second message, and a workflow does one job on one message. The follow-up chooses neither reading in any case.
- Authority connected, asked afterwards what caused a warm cabinet, names no cause. It needs a second message, and a workflow does one job on one message. The follow-up names no cause in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Inspection Report Review and pick the owner team.
2. Give the Request step one text field, `report_id`, labelled "Inspection report".
3. Add Code, Tool, Code, Tool, Code in that order after the Request step, and set the Output step to the result of the last Code step.
4. Paste [`code-step-1-find-the-report.py.txt`](code-step-1-find-the-report.py.txt) into the first Code step.
5. In the first Tool step choose "Browse & pick a tool", pick the authority's licensing system connection (imported from its OpenAPI file) and `get_inspection_report_review`, with the arguments of step 3 of the table.
6. Run one test with `INR-5401`, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
7. Paste [`code-step-2-build-the-follow-up.py.txt`](code-step-2-build-the-follow-up.py.txt) and [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt) into the second and third Code steps, with the ids of your own steps in place of the `n_` names.
8. In the second Tool step pick `save_inspection_follow_up` and put the arguments of step 5 of the table, one field per argument. Picking the tool leaves only `report_id`, and a run with that alone is refused with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
9. On the Test tab, type `INR-5401` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `INR-5401` a major repeat for the manager to consider a notice, FND-5503 records disagree, FND-5504 standard silent and "Proposal: for the environmental health manager, a finding to settle first"; `INR-5402` a building report with re-inspections by 11 Dec 2026 and 18 Dec 2026 and "Proposal: for the building control officer, every finding has a follow-up"; `INR-5403` a critical finding and a reading exactly on the limit; `INR-5499` ends at step 3 with the system's 404, and nothing is saved. No report changes.

## What the test of the steps checks

[`test_workflow_steps_inspection_report_review.py`](../../../../demo-municipality/tests/test_workflow_steps_inspection_report_review.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`.

- The three reports `INR-5401` to `INR-5403` each give a body the authority saves as a draft, and a reply that passes every check of the reply in that report's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects and a table whose cells keep the instructions' shape. Each report is unchanged.
- Each finding is a row with the system's follow-up; two readings that disagree and a finding no item covers are given as the system gives them; an earlier finding before the window makes no repeat; a reading exactly on its limit meets the item.
- Step 2 finds the id in every shape the platform sends it; a message with no inspection report id or with two stops before the read; a read of another inspection report than the one asked for stops before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the follow-up that was built.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: an inspection report the system does not hold (step 3), a read that is not the inspection report asked for (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards and a request to serve a notice, send a letter or book a visit are not its job.
- Only the inspection report id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one inspection report saves two drafts, the second with the next version.
- If the save succeeds and step 6 then stops, a draft is on the inspection report and no reply was written. The sentence of step 6 says to read the follow-ups on the inspection report.
