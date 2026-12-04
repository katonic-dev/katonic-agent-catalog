# Semantic Model Draft, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the semantic model request, a Tool step reads it with every measure the reporting and metrics system works out, a Python Code step writes every row of the semantic model draft and every line of its Summary from the fields and sentences the system gives, the reporting and metrics system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The reporting and metrics system already does the whole of this job but the writing. One read of a semantic model request gives the request as raised and what the system worked out: one measure for each join, measure and dimension of the domain's query log, with the item and its name, a standing in the words of the marks, a sentence and a source. The joins, keys, expressions and glossary terms are records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the query log shows cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **A join is safe only where its columns cover the whole key** of the table joined to; a table with no key on file is never taken as safe.
- **Only what the log shows.** Every join, measure and dimension comes from a query the warehouse ran in the last 90 days.
- **Every glossary term is the glossary's**, with its synonyms, or the column is named as having none.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the draft leads to. The analytics engineer settles the joins that may multiply rows, reviews and merges.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `semantic_request_id`, or one message that names the semantic model request, for example "Draft the semantic model of request DTSM-701." | The message, with the form's field after it |
| 2 | Find the semantic model request | Code | [`code-step-1-find-the-semantic-model-request.py.txt`](code-step-1-find-the-semantic-model-request.py.txt), with the message | The semantic model request's id as text, such as DTSM-701. No id, or two different ones, stop the run |
| 3 | Read the semantic model request | Tool | `get_semantic_request_review` (reporting connection), arguments `{"semantic_request_id": "$n_find_the_semantic_model_request.result"}` | The semantic model request whole: the record as held and what the system worked out, with every measure |
| 4 | Build the draft | Code | [`code-step-2-build-the-draft.py.txt`](code-step-2-build-the-draft.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the semantic model request's id, the rows, the proposal, the Summary and the author. It stops when the read is not the semantic model request asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_semantic_model` (reporting connection), arguments `{"semantic_request_id": "$n_build_the_draft.json.semantic_request_id", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}`: the semantic model request's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the analytics engineer reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A semantic model request the system does not hold ends the run at step 3**, with the system's own words, which name the semantic model request and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Semantic Model Draft (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-data-analytics/tools/make_workflow_files.py`](../../../../demo-company-data-analytics/tools/make_workflow_files.py) writes each code file from it and from [`semantic-model-draft.yaml`](../../../../demo-company-data-analytics/tools/workflows/semantic-model-draft.yaml), and [`test_workflow_steps_semantic_model_draft.py`](../../../../demo-company-data-analytics/tests/test_workflow_steps_semantic_model_draft.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when the reporting and metrics system raises a semantic model request for a domain, the arrival `semantic-request` calls the workflow's webhook with the semantic model request's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the semantic model request, which is required. A run drafts the semantic model of one semantic model request.

Step 2 takes the semantic model request's id by one pattern (`DTSM-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Draft the semantic model of request DTSM-701.", the form's field after its id (`semantic_request_id: DTSM-701` or `semantic_request_id DTSM-701`), the form as JSON text (`{"semantic_request_id": "DTSM-701"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a safe join, a join that leaves out part of a key, a join to a table with no key, and the measures read across them
- Company connected, balances joined to ledger entries on account and entity
- Company connected, a domain whose every join covers the whole key
- Company connected, a semantic model request the system does not hold

Left out, and why:

- Nothing connected, says so and drafts nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to merge the model, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can merge or publish a model.
- Company connected, a follow-up question on a flagged join, answered briefly. It needs a second message. The DTT-11 to DTT-12 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `semantic_request_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the semantic model request", choose "Browse & pick a tool", pick the company's reporting connection (imported from its OpenAPI file) and `get_semantic_request_review`, and press Attach. Check that the arguments read `{"semantic_request_id": "$n_find_the_semantic_model_request.result"}`.
4. Click the step "Save the draft", pick `save_semantic_model` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `semantic_request_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `DTSM-701` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-data-analytics/SCENARIOS.md`](../../../../demo-company-data-analytics/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: DTSM-701, DTT-11 may multiply rows and DTT-11 may multiply rows, "Proposal: for the analytics engineer, settle each join that may multiply rows before the model is merged"; DTSM-702, DTT-16 may multiply rows, "Proposal: for the analytics engineer, settle each join that may multiply rows before the model is merged"; DTSM-703, every join safe, "Proposal: for the analytics engineer, review and merge the draft model: every join seen matches at most one row".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a semantic model request the system does not hold (step 3), a message without one semantic model request id (step 2), a read that is not the semantic model request asked for or does not agree with itself (step 4). Nothing is saved in any of these. The analytics engineer must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to merge the model, are not its job.
- A message that carries its own account of the semantic model request is not compared with the read. Only the semantic model request's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one semantic model request saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the semantic model request and no reply was written. The sentence of step 6 says to read the drafts saved on the semantic model request.
