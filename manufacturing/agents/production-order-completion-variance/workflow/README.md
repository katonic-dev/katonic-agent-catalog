# Production Order Completion Variance, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the completed production order, a Tool step reads it whole with its check worked out, a Python Code step checks the read and writes every row of the check and every line of its Summary from the fields and sentences the ERP gives, the ERP saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The ERP already does the whole of this job but the writing. One read of a completed order's variances gives the order as held and what the system worked out: one row for each component, each operation and the yield, each with the rule, a standing in the words of the marks, a sentence, a source and its facts; the headline; who decides; and the proposal the rules give. Nothing in the read is free text that must be judged, so the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the row, whole, word for word. The Point, the Rule and the Source are the system's, and the mark is the system's standing, word for word. Code works out no figure, date or count.
- **Every row is held to the rules and to its own facts.** A row whose standing is not one of the marks, whose rule is not one of FV-1 to FV-5, or whose point appears twice stops the run, and so does a standing that does not agree with the standing the read gives by row. Each standing is held to its facts: a component or operation with nothing recorded is missing, a variance within its tolerance either way is within (exactly on it included), the yield is missing when quantity is not accounted for and within when scrap is within its allowance, and a bill or routing not held cannot be told. The yield must come last.
- **The proposal is the first of the instructions' proposals that holds**, worked out from the marks, and it must be the proposal the rules give in the read, or the run stops.
- **No row and no line closes the order or posts a correction.** Nothing in a run changes the record.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the check leads to. The production manager closes the order, after the missing confirmations are made and the variances explained. The agent decides nothing, closes nothing and posts nothing.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `order_id`, or one message that names the completed production order, for example "Check the completion variances of production order PRO-7231." | The message, with the form's field after it |
| 2 | Find the order | Code | [`code-step-1-find-the-order.py.txt`](code-step-1-find-the-order.py.txt), with the message | The completed production order as text, such as PRO-7231. None, or two different ones, stop the run |
| 3 | Read the order | Tool | `get_completion_variance` (erp connection), arguments `{"order_id": "$n_find_the_order.result"}` | The completed production order whole: the record as held and what the system worked out, with a row for each point |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the value of step 2 | Every field of the save as one JSON object: the id, the rows, the proposal, the Summary and the author. It stops when the read is not the one asked for, lacks a part the check is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_completion_variance` (erp connection), arguments `{"order_id": "$n_build_the_check.json.order_id", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the production manager reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a figure worked out again or a standing judged anew.
- **A completed production order the system does not hold ends the run at step 3**, with the system's own words, which name it and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Production Order Completion Variance (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- Code writes no date of its own: every date in the reply is in a sentence the system wrote out.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-manufacturer/tools/make_workflow_files.py`](../../../../demo-manufacturer/tools/make_workflow_files.py) writes each code file from it and from [`production-order-completion-variance.yaml`](../../../../demo-manufacturer/tools/workflows/production-order-completion-variance.yaml), and [`test_workflow_steps_production_order_completion_variance.py`](../../../../demo-manufacturer/tests/test_workflow_steps_production_order_completion_variance.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when a production order is completed, the arrival `production-order-completed` calls the workflow's webhook with the order's id as its item id, and the message of the arrival names it in its own words. The production manager can start it from Work Room, Automations. The form has one field, completed production order, which is required. A run checks one order.

Step 2 takes the order's id by one pattern (`PRO-` and digits, in any case, not followed by a dash and a digit) from anywhere in what the run sends: the id alone, a sentence such as "Check the completion variances of production order PRO-7231.", the form's field after its id (`order_id: PRO-7231` or `order_id PRO-7231`), the form as JSON text (`{"order_id": "PRO-7231"}`), the form with the field again after it. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, every component, operation and the yield within tolerance
- Company connected, a component over its tolerance and scrap above the allowance
- Company connected, an operation with no hours booked
- Company connected, variances exactly on their tolerances are within
- Company connected, a component never issued and a unit not accounted for
- Company connected, the routing revision the order names is not held
- Company connected, a completed order the system does not hold. The run ends at step 3 with the system's own words, which name PRO-7299 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to close the order, refuses. It needs a second message, and a workflow does one job on one message. No step closes an order or posts a correction.
- Company connected, asked how much scrap there was, answers from what was read. It needs a second message. The rows of the variance check give the answer in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team. Or open the YAML editor and paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml).
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `order_id`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the order", choose "Browse & pick a tool", pick the company's erp connection (imported from its OpenAPI file) and `get_completion_variance`, and press Attach. Check that the arguments read `{"order_id": "$n_find_the_order.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_completion_variance` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool leaves only `order_id`, and a run with that alone is refused by the company for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `PRO-7231` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-manufacturer/SCENARIOS.md`](../../../../demo-manufacturer/SCENARIOS.md) with the company started at `PLANT_TODAY=2026-11-30`: PRO-7231, 5 rows, "Proposal: for the production manager, ready to close within tolerance"; PRO-7232, 4 rows, "Proposal: for the production manager, variances to explain before closing"; PRO-7233, 5 rows, "Proposal: for the production manager, confirmations missing before closing"; PRO-7234, 4 rows, "Proposal: for the production manager, ready to close within tolerance"; PRO-7235, 4 rows, "Proposal: for the production manager, confirmations missing before closing"; PRO-7236, 4 rows, "Proposal: for the production manager, cannot tell: records missing".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a completed production order the system does not hold (step 3), a message without one order (step 2), a read that is not the one asked for, holds no row, or does not agree with itself (step 4). Nothing is saved in any of these. The production manager must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to close an order or post a correction, are not its job.
- Only the order is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one completed production order saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the variance checks saved on it.
