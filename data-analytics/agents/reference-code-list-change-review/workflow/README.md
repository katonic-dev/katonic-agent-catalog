# Reference Code List Change Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the code list review, a Tool step reads it with every measure the master data hub works out, a Python Code step writes every row of the code list change list and every line of its Summary from the fields and sentences the system gives, the master data hub saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The master data hub already does the whole of this job but the writing. One read of a code list review gives the review as opened and what the system worked out: one measure for each code added, renamed or retired, with the code and its label, a standing in the words of the marks, a sentence and a source. The versions, mappings and uses are records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What changes and who uses it cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **A retired code in use is always named**, with the rows that hold it and every table and dashboard downstream.
- **Old and new labels are both given** for a renamed code.
- **An added code with no mapping is named as such**, never given one.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the list leads to. The reference data owner decides on the version and on each retired code in use.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `code_review_id`, or one message that names the code list review, for example "Review the code list changes of review DTRL-601." | The message, with the form's field after it |
| 2 | Find the code list review | Code | [`code-step-1-find-the-code-list-review.py.txt`](code-step-1-find-the-code-list-review.py.txt), with the message | The code list review's id as text, such as DTRL-601. No id, or two different ones, stop the run |
| 3 | Read the code list review | Tool | `get_code_list_review` (masterdata connection), arguments `{"code_review_id": "$n_find_the_code_list_review.result"}` | The code list review whole: the record as held and what the system worked out, with every measure |
| 4 | Build the list | Code | [`code-step-2-build-the-list.py.txt`](code-step-2-build-the-list.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the code list review's id, the rows, the proposal, the Summary and the author. It stops when the read is not the code list review asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_code_change_list` (masterdata connection), arguments `{"code_review_id": "$n_build_the_list.json.code_review_id", "rows": "$n_build_the_list.json.rows", "proposal": "$n_build_the_list.json.proposal", "summary": "$n_build_the_list.json.summary", "drafted_by": "$n_build_the_list.json.drafted_by"}`: the code list review's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the reference data owner reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A code list review the system does not hold ends the run at step 3**, with the system's own words, which name the code list review and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Reference Code List Change Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-data-analytics/tools/make_workflow_files.py`](../../../../demo-company-data-analytics/tools/make_workflow_files.py) writes each code file from it and from [`reference-code-list-change-review.yaml`](../../../../demo-company-data-analytics/tools/workflows/reference-code-list-change-review.yaml), and [`test_workflow_steps_reference_code_list_change_review.py`](../../../../demo-company-data-analytics/tests/test_workflow_steps_reference_code_list_change_review.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when a new version of an external code list arrives in the master data hub, the arrival `code-list-review` calls the workflow's webhook with the code list review's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the code list review, which is required. A run reviews the code list changes of one code list review.

Step 2 takes the code list review's id by one pattern (`DTRL-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Review the code list changes of review DTRL-601.", the form's field after its id (`code_review_id: DTRL-601` or `code_review_id DTRL-601`), the form as JSON text (`{"code_review_id": "DTRL-601"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a code retired while still in use, a renamed code, and a new code
- Company connected, a version that only adds a code
- Company connected, a code retired that no table holds, and a renamed code in use
- Company connected, a code list review the system does not hold

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to take the new version, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can change a code list.
- Company connected, a follow-up question on a retired code, answered briefly. It needs a second message. The SU row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `code_review_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the code list review", choose "Browse & pick a tool", pick the company's masterdata connection (imported from its OpenAPI file) and `get_code_list_review`, and press Attach. Check that the arguments read `{"code_review_id": "$n_find_the_code_list_review.result"}`.
4. Click the step "Save the draft", pick `save_code_change_list` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `code_review_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `DTRL-601` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-data-analytics/SCENARIOS.md`](../../../../demo-company-data-analytics/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: DTRL-601, NA retired in use, "Proposal: for the reference data owner, decide what each retired code still in use becomes before the new version is taken"; DTRL-602, no retired code in use, "Proposal: for the reference data owner, take or hold the new version from the changes listed"; DTRL-603, no retired code in use, "Proposal: for the reference data owner, take or hold the new version from the changes listed".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a code list review the system does not hold (step 3), a message without one code list review id (step 2), a read that is not the code list review asked for or does not agree with itself (step 4). Nothing is saved in any of these. The reference data owner must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to change a code list, are not its job.
- A message that carries its own account of the code list review is not compared with the read. Only the code list review's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one code list review saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the code list review and no reply was written. The sentence of step 6 says to read the drafts saved on the code list review.
