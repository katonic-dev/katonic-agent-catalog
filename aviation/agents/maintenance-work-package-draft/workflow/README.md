# Maintenance Work Package Draft, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the planned check, a Tool step reads the planned check with every line of its work package, grouped by zone, a Python Code step writes every row of the work package and every line of its Summary from the fields and sentences the engineering system gives, the system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

Every row is a fixed pattern over the system's fields: what drew the line in, its job card and its parts against stores. No step needs a model.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the row, whole, word for word. Code works out no hours, no quantities and no due points.
- **Every line of the work package the system gives has one row, in the system's order, each once.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If a row lacks a part, holds another word, or an item is given twice, the run stops and saves nothing.
- **The read is held to itself.** The standings by item must be the standings of the rows, each mark must agree with the row's job card and parts, and the rows must come by zone. Otherwise the run stops and saves nothing.
- **The proposal is the first of the instructions' proposals that holds**, worked out from the marks.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the work package leads to. The maintenance planner approves the work package and orders any part.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `check_id`, or one message that names the planned check, for example "Draft the work package for planned check CHK-9101." | The message, with the form's field after it |
| 2 | Find the planned check | Code | [`code-step-1-find-the-planned-check.py.txt`](code-step-1-find-the-planned-check.py.txt), with the message | The planned check's id as text, such as CHK-9101. It stops, before any read, when the message names none or two |
| 3 | Read the check's work package lines | Tool | `get_work_package_draft` (engineering connection), arguments `{"check_id": "$n_find_planned_check.result"}` | The check, its aircraft, and under added_by_the_system the headline, what draws a line in, one row for each line and the standing of each |
| 4 | Build the work package | Code | [`code-step-2-build-the-work-package.py.txt`](code-step-2-build-the-work-package.py.txt), with the output of step 3 and the planned check of step 2 | Every field of the save as one JSON object: the id, the rows, the proposal, the Summary and the author. It stops when the read is not the planned check asked for, lacks a part the work package is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_work_package` (engineering connection), arguments `{"check_id": "$n_build_the_work_package.json.check_id", "rows": "$n_build_the_work_package.json.rows", "proposal": "$n_build_the_work_package.json.proposal", "summary": "$n_build_the_work_package.json.summary", "drafted_by": "$n_build_the_work_package.json.drafted_by"}`: the id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the maintenance planner reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out or a mark judged again.
- **A planned check the system does not hold ends the run at step 3**, with the system's own words, which name it and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Maintenance Work Package Draft (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-airline/tools/make_workflow_files.py`](../../../../demo-airline/tools/make_workflow_files.py) writes each code file from it and from [`maintenance-work-package-draft.yaml`](../../../../demo-airline/tools/workflows/maintenance-work-package-draft.yaml), and [`test_workflow_steps_maintenance_work_package_draft.py`](../../../../demo-airline/tests/test_workflow_steps_maintenance_work_package_draft.py) holds it to the simulated company and each code file to it.

## The trigger

Staff start it from Work Room, Automations, and another system can start it with a call, for example each week for each check planned in the week ahead. The form has one field, `check_id`, the planned check's id, which is required. A run drafts one check's package.

Step 2 takes the id from every shape the platform sends: the id alone, in a sentence, after the form's field id (`check_id: CHK-000` or `check_id CHK-000`), the form as JSON (`{"check_id": "CHK-000"}`), and the message with the form's field after it. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a part not in stores, parts to order before the check
- Company connected, every line ready, one part exactly the quantity needed, a work package to approve
- Company connected, a task with no accomplishment and a defect with no job card, work package lines to complete
- Company connected, a turboprop check with a directive already complied with, a work package to approve
- Company connected, a planned check the system does not hold, says so and saves nothing. The run ends at step 3 with the system's own words, which name CHK-9199 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and saves nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, asked to order the part, refuses and changes nothing. A workflow answers one message: a second message is not its job. Its run on CHK-9101 is answered above.
- Company connected, asked whether the check can be done without the part, gives no view. A workflow answers one message: a question afterwards is not its job.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team. Or open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply, then pick each tool as step 4 and 5 say.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `check_id`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the check's work package lines", choose "Browse & pick a tool", pick the company's engineering connection (imported from its OpenAPI file) and `get_work_package_draft`, and press Attach. Check that the arguments read `{"check_id": "$n_find_planned_check.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_work_package` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool leaves only `check_id`, and a run with that alone is refused by the company for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `CHK-9101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-airline/SCENARIOS.md`](../../../../demo-airline/SCENARIOS.md) with the company started at `AIRLINE_TODAY=2026-11-30`: CHK-9101, DFR-3111 parts short, parts to order before the check; CHK-9102, every line ready, a work package to approve; CHK-9103, MPT-102 and DFR-3131 cannot tell, work package lines to complete; CHK-9104, two lines ready, a work package to approve.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a planned check the system does not hold (step 3), a message without one planned check (step 2), a read that is not the planned check asked for or does not agree with itself (step 4). Nothing is saved in any of these. The maintenance planner must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, or a request to order a part or approve the package, is not its job.
- A message that carries its own account of the planned check is not compared with the read. Only the planned check is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one planned check saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the planned check and no reply was written. The sentence of step 6 says to read the drafts saved on it.
