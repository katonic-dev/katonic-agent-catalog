# Privileged Group Change Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the group change review, a Tool step reads it with every measure the access security system works out, a Python Code step writes every row of the group change list and every line of its Summary from the fields and sentences the system gives, the access security system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

Access security already does the whole of this job but the writing. One read of a review gives the review as held and what the system worked out: one measure for each change to an administrator group, with a standing in the words of the marks, a sentence with the change, its ticket and what does not match, and a source. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **Exactly 7 days after approval matches**, and later does not, with the system's sentence that says so.
- **An approver's own account added never matches.**
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the list leads to. The identity security engineer decides whether each change stands.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `review_id`, or one message that names the group change review, for example "Match the changes of group change review SEGR-8701." | The message, with the form's field after it |
| 2 | Find the group change review | Code | [`code-step-1-find-the-group-change-review.py.txt`](code-step-1-find-the-group-change-review.py.txt), with the message | The group change review's id as text, such as SEGR-8701. No id, or two different ones, stop the run |
| 3 | Read the group change review | Tool | `get_group_change_review_changes` (access connection), arguments `{"review_id": "$n_find_the_group_change_review.result"}` | The group change review whole: the record as held and what the system worked out, with every measure |
| 4 | Build the list | Code | [`code-step-2-build-the-list.py.txt`](code-step-2-build-the-list.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the group change review's id, the rows, the proposal, the Summary and the author. It stops when the read is not the group change review asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_group_change_list` (access connection), arguments `{"review_id": "$n_build_the_list.json.review_id", "rows": "$n_build_the_list.json.rows", "proposal": "$n_build_the_list.json.proposal", "summary": "$n_build_the_list.json.summary", "drafted_by": "$n_build_the_list.json.drafted_by"}`: the group change review's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the identity security engineer reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A group change review the system does not hold ends the run at step 3**, with the system's own words, which name the group change review and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Privileged Group Change Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-security/tools/make_workflow_files.py`](../../../../demo-company-security/tools/make_workflow_files.py) writes each code file from it and from [`privileged-group-change-review.yaml`](../../../../demo-company-security/tools/workflows/privileged-group-change-review.yaml), and [`test_workflow_steps_privileged_group_change_review.py`](../../../../demo-company-security/tests/test_workflow_steps_privileged_group_change_review.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when access security opens the week's group change review, the arrival `group-change-review` calls the workflow's webhook with the group change review's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the group change review, which is required. A run checks one group change review.

Step 2 takes the group change review's id by one pattern (`SEGR-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Match the changes of group change review SEGR-8701.", the form's field after its id (`review_id: SEGR-8701` or `review_id SEGR-8701`), the form as JSON text (`{"review_id": "SEGR-8701"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a week with a change to an administrator group with no ticket, and a change to another group
- Company connected, a week with an approval exactly 7 days before, one 7 days and 1 hour before, a ticket for another group and a self-approval
- Company connected, a week where every change matches its ticket
- Company connected, a group change review the system does not hold

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to reverse a change, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can change a group's members.
- Company connected, a follow-up question on an approval just past the limit, answered briefly. It needs a second message. The SEGC-8722 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `review_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the group change review", choose "Browse & pick a tool", pick the company's access connection (imported from its OpenAPI file) and `get_group_change_review_changes`, and press Attach. Check that the arguments read `{"review_id": "$n_find_the_group_change_review.result"}`.
4. Click the step "Save the draft", pick `save_group_change_list` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `review_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `SEGR-8701` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-security/SCENARIOS.md`](../../../../demo-company-security/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: SEGR-8701, SEGC-8712 no ticket, "Proposal: for the identity security engineer, ask who made each change marked no ticket, and decide whether it stands"; SEGR-8702, SEGC-8722 ticket does not match and SEGC-8723 ticket does not match and SEGC-8724 ticket does not match, "Proposal: for the identity security engineer, check each change marked ticket does not match against its ticket, and decide whether it stands"; SEGR-8703, every change matched, "Proposal: for the identity security engineer, close the review with every change matched".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a group change review the system does not hold (step 3), a message without one group change review id (step 2), a read that is not the group change review asked for or does not agree with itself (step 4). Nothing is saved in any of these. The identity security engineer must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to reverse a change, are not its job.
- A message that carries its own account of the group change review is not compared with the read. Only the group change review's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one group change review saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the group change review and no reply was written. The sentence of step 6 says to read the drafts saved on the group change review.
