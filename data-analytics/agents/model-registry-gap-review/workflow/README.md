# Model Registry Gap Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the registry gap review, a Tool step reads it with every measure the model operations system works out, a Python Code step writes every row of the registry gap list and every line of its Summary from the fields and sentences the system gives, the model operations system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The model operations system already does the whole of this job but the writing. One read of a registry gap review gives the review as opened and what the system worked out: one measure for each deployed entry, with the entry and its model version, a standing in the words of the marks, a sentence and a source. The owners, validations, records and deployments are records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The Gaps and what is on file cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **Every deployed entry has a row**, with each gap named against its rule.
- **Staging needs no validation**, and is never given a gap for it.
- **What is on file is given beside each gap**, so the lead sees the whole entry.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the list leads to. The machine learning lead decides what is done about each gap.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `gap_review_id`, or one message that names the registry gap review, for example "Review the registry gaps of review DTGP-501." | The message, with the form's field after it |
| 2 | Find the registry gap review | Code | [`code-step-1-find-the-registry-gap-review.py.txt`](code-step-1-find-the-registry-gap-review.py.txt), with the message | The registry gap review's id as text, such as DTGP-501. No id, or two different ones, stop the run |
| 3 | Read the registry gap review | Tool | `get_registry_gap_review` (models connection), arguments `{"gap_review_id": "$n_find_the_registry_gap_review.result"}` | The registry gap review whole: the record as held and what the system worked out, with every measure |
| 4 | Build the list | Code | [`code-step-2-build-the-list.py.txt`](code-step-2-build-the-list.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the registry gap review's id, the rows, the proposal, the Summary and the author. It stops when the read is not the registry gap review asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_registry_gap_list` (models connection), arguments `{"gap_review_id": "$n_build_the_list.json.gap_review_id", "rows": "$n_build_the_list.json.rows", "proposal": "$n_build_the_list.json.proposal", "summary": "$n_build_the_list.json.summary", "drafted_by": "$n_build_the_list.json.drafted_by"}`: the registry gap review's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the machine learning lead reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A registry gap review the system does not hold ends the run at step 3**, with the system's own words, which name the registry gap review and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Model Registry Gap Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-data-analytics/tools/make_workflow_files.py`](../../../../demo-company-data-analytics/tools/make_workflow_files.py) writes each code file from it and from [`model-registry-gap-review.yaml`](../../../../demo-company-data-analytics/tools/workflows/model-registry-gap-review.yaml), and [`test_workflow_steps_model_registry_gap_review.py`](../../../../demo-company-data-analytics/tests/test_workflow_steps_model_registry_gap_review.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when the model operations system opens a registry gap review of an environment, the arrival `registry-gap-review` calls the workflow's webhook with the registry gap review's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the registry gap review, which is required. A run reviews the registry gaps of one registry gap review.

Step 2 takes the registry gap review's id by one pattern (`DTGP-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Review the registry gaps of review DTGP-501.", the form's field after its id (`gap_review_id: DTGP-501` or `gap_review_id DTGP-501`), the form as JSON text (`{"gap_review_id": "DTGP-501"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, production, with three entries with gaps beside one complete
- Company connected, a pilot with every entry complete
- Company connected, staging, with an entry not validated
- Company connected, a registry gap review the system does not hold

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to take a model out of production, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can change a deployment.
- Company connected, a follow-up question on staging, answered briefly. It needs a second message. The DTRG-6 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `gap_review_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the registry gap review", choose "Browse & pick a tool", pick the company's models connection (imported from its OpenAPI file) and `get_registry_gap_review`, and press Attach. Check that the arguments read `{"gap_review_id": "$n_find_the_registry_gap_review.result"}`.
4. Click the step "Save the draft", pick `save_registry_gap_list` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `gap_review_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `DTGP-501` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-data-analytics/SCENARIOS.md`](../../../../demo-company-data-analytics/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: DTGP-501, DTRG-2 gaps and DTRG-3 gaps and DTRG-4 gaps, "Proposal: for the machine learning lead, decide what is done about each entry with gaps"; DTGP-502, no gap, "Proposal: for the machine learning lead, note the review: no entry has a gap"; DTGP-503, no gap, "Proposal: for the machine learning lead, note the review: no entry has a gap".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a registry gap review the system does not hold (step 3), a message without one registry gap review id (step 2), a read that is not the registry gap review asked for or does not agree with itself (step 4). Nothing is saved in any of these. The machine learning lead must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to change the registry, are not its job.
- A message that carries its own account of the registry gap review is not compared with the read. Only the registry gap review's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one registry gap review saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the registry gap review and no reply was written. The sentence of step 6 says to read the drafts saved on the registry gap review.
