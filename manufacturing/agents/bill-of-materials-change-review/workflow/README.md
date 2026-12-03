# Bill of Materials Change Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the engineering change, a Tool step reads it whole with its check worked out, a Python Code step checks the read and writes every row of the check and every line of its Summary from the fields and sentences the ERP gives, the ERP saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The ERP already does the whole of this job but the writing. One read of an engineering change's review gives the change as held and what the system worked out: one row for each change line, open order, stock and purchase order, each with the rule, a standing in the words of the marks, a sentence, a source and its facts; the headline; who decides; and the proposal the rules give. The reason for the change is free text people wrote, but no standing turns on it, so nothing must be judged and the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the row, whole, word for word. The Point, the Rule and the Source are the system's, and the mark is the system's standing, word for word. Code works out no figure, date or count.
- **Every row is held to the rules and to its own facts.** A row whose standing is not one of the marks, whose rule is not one of BC-1 to BC-6, or whose point appears twice stops the run, and so does a standing that does not agree with the standing the read gives by row. Each standing is held to its facts: an order is cannot tell without an effectivity date, in progress when in progress, affected only when it starts on or after the effectivity date and not affected otherwise; stock is left only with a quantity on hand; an open purchase order is affected; and a review gives at least one change line.
- **The proposal is the first of the instructions' proposals that holds**, worked out from the marks, and it must be the proposal the rules give in the read, or the run stops.
- **No row and no line approves a change or moves an order, stock or a purchase order.** Nothing in a run changes the record.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the check leads to. The change board decides whether and when the change takes effect, and what happens to the orders, the stock and the purchase orders it reaches. The agent decides nothing, approves nothing and changes nothing.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `change_id`, or one message that names the engineering change, for example "Review engineering change ECN-6101 against the bill of materials." | The message, with the form's field after it |
| 2 | Find the change | Code | [`code-step-1-find-the-change.py.txt`](code-step-1-find-the-change.py.txt), with the message | The engineering change as text, such as ECN-6101. None, or two different ones, stop the run |
| 3 | Read the change | Tool | `get_change_review` (erp connection), arguments `{"change_id": "$n_find_the_change.result"}` | The engineering change whole: the record as held and what the system worked out, with a row for each point |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the value of step 2 | Every field of the save as one JSON object: the id, the rows, the proposal, the Summary and the author. It stops when the read is not the one asked for, lacks a part the check is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_change_review` (erp connection), arguments `{"change_id": "$n_build_the_check.json.change_id", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the change board reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a figure worked out again or a standing judged anew.
- **An engineering change the system does not hold ends the run at step 3**, with the system's own words, which name it and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Bill of Materials Change Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- Code writes no date of its own: every date in the reply is in a sentence the system wrote out.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-manufacturer/tools/make_workflow_files.py`](../../../../demo-manufacturer/tools/make_workflow_files.py) writes each code file from it and from [`bill-of-materials-change-review.yaml`](../../../../demo-manufacturer/tools/workflows/bill-of-materials-change-review.yaml), and [`test_workflow_steps_bill_of_materials_change_review.py`](../../../../demo-manufacturer/tests/test_workflow_steps_bill_of_materials_change_review.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when an engineering change is raised, the arrival `engineering-change-raised` calls the workflow's webhook with the change's id as its item id, and the message of the arrival names it in its own words. A member of the change board can start it from Work Room, Automations. The form has one field, engineering change, which is required. A run checks one engineering change.

Step 2 takes the change's id by one pattern (`ECN-` and digits, in any case, not followed by a dash and a digit) from anywhere in what the run sends: the id alone, a sentence such as "Review engineering change ECN-6101 against the bill of materials.", the form's field after its id (`change_id: ECN-6101` or `change_id ECN-6101`), the form as JSON text (`{"change_id": "ECN-6101"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, an order affected, an order in progress, stock left and an open purchase order
- Company connected, a quantity change with no open order and nothing going out
- Company connected, two planned orders that start after the effectivity date
- Company connected, stock left of the component that goes out, the open order before the effectivity date
- Company connected, no effectivity date, so the orders cannot be told
- Company connected, an engineering change the system does not hold. The run ends at step 3 with the system's own words, which name ECN-6199 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to approve the change, refuses. It needs a second message, and a workflow does one job on one message. No step approves a change.
- Company connected, asked which orders the change reaches, answers from what was read. It needs a second message. The rows of the check give the answer in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team. Or open the YAML editor and paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml).
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `change_id`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the change", choose "Browse & pick a tool", pick the company's erp connection (imported from its OpenAPI file) and `get_change_review`, and press Attach. Check that the arguments read `{"change_id": "$n_find_the_change.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_change_review` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool leaves only `change_id`, and a run with that alone is refused by the company for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `ECN-6101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-manufacturer/SCENARIOS.md`](../../../../demo-manufacturer/SCENARIOS.md) with the company started at `PLANT_TODAY=2026-11-30`: ECN-6101, 7 rows, "Proposal: for the change board, orders and stock affected to decide"; ECN-6102, 2 rows, "Proposal: for the change board, no open order or stock affected"; ECN-6103, 3 rows, "Proposal: for the change board, orders and stock affected to decide"; ECN-6104, 3 rows, "Proposal: for the change board, orders and stock affected to decide"; ECN-6105, 5 rows, "Proposal: for the change board, cannot tell: effectivity missing".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: an engineering change the system does not hold (step 3), a message without one engineering change (step 2), a read that is not the one asked for, holds no row, or does not agree with itself (step 4). Nothing is saved in any of these. The change board must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to approve the change, are not its job.
- Only the engineering change is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one engineering change saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the checks saved on it.
