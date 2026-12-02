# Coding Query Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the coding query, a Tool step reads the query's case whole, a Python Code step writes every row of the review and every line of its Summary from the fields and sentences the revenue system gives, the revenue system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The revenue system already does the whole of this job but the writing. One read of a coding query's case gives the query as raised (the coder's text, the date, the document and version it was raised on, and each answer with its origin), and what the system worked out: the patient, the encounter with its treating clinicians, each document with its state, version and authenticator, each code with its code table entry, the status (open, answered or overtaken), the answer of record, whether the document was amended after the query, for an open query the working days since it was raised and whether it is overdue, the system's sentence where the answer of record and a final document differ, one measure for each item with a standing in the words of the marks, a sentence and a source, and the proposal the rules give. The coder's question and the clinician's answers are written by people, but the review quotes them word for word and judges neither: the system's sentences already say what each is. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the item, whole, word for word. Code works out no date, no count of working days and no overdue date.
- **The coder's question comes first**, marked recorded: the query's text word for word in quotation marks, then the date raised as the system writes it and the document and version it was raised on.
- **Every item the system measures has one row, in the system's order**: the query, the overdue rule, the overtaken rule, each answer, each document, each code, and the answer and the documents where they differ. The mark is the system's standing, word for word. If the measures are not one for each answer, document and code of the read, or a standing does not agree with the read's own fields (the status, the working days and whether the query is overdue, a document's state, a code's table entry, the answer of record), the run stops and saves nothing.
- **The system's items "overdue" and "overtaken" have the Item cells "the overdue rule" and "the overtaken rule"**, so that no Item cell is one of the marks.
- **Exactly on a limit, no rule fires.** A query open on its 7th working day is marked not overdue, and a query raised on the amended version itself is not overtaken, each with the system's sentence that says so.
- **The clinician's answer stays the answer of record.** An entry filled automatically by the coding system has its own row, marked recorded, with the system's sentence that it does not replace the clinician's answer.
- **Two records that disagree are both shown and neither is chosen.** The row gives the system's sentence, which sets out each account after the record that gives it, and the Summary names what to settle first.
- **A code the code table gives no documentation requirement for is marked rules silent** with the system's sentence. No row names a code that is not on the encounter, and no line says which code fits.
- **The proposal is the first of the five of the instructions that holds**, worked out from the marks. If the read's own proposal differs, the run stops and saves nothing.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the review leads to. The coding manager closes or chases the query and settles a disagreement between the clinician's answer and a final document with the clinicians, and the coder assigns the code from the clinician's documentation.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `query_id`, or one message that names the query, for example "Review coding query CQ-8401." | The message, with the form's field after it |
| 2 | Find the query | Code | [`code-step-1-find-the-query.py.txt`](code-step-1-find-the-query.py.txt), with the message | The query's id as text, such as CQ-8401. No query id, or two different ones, stop the run |
| 3 | Read the query | Tool | `get_coding_query_case` (revenue connection), arguments `{"query_id": "$n_find_the_query.result"}` | The coding query's case whole: the query as raised, what the system worked out and the proposal the rules give |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the query of step 2 | Every field of the save as one JSON object: the query's id, the rows, the proposal, the Summary and the author. It stops when the read is not the query asked for, lacks a part the review is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_coding_query_review` (revenue connection), arguments `{"query_id": "$n_build_the_review.json.query_id", "rows": "$n_build_the_review.json.rows", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the query's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the coding manager reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and an item cannot be left out, a clinician's answer reworded or a code suggested.
- **A query the system does not hold ends the run at step 3**, with the system's own words, which name the query and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Coding Query Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-health/tools/make_workflow_files.py`](../../../../demo-health/tools/make_workflow_files.py) writes each code file from it and from [`coding-query-review.yaml`](../../../../demo-health/tools/workflows/coding-query-review.yaml), and [`test_workflow_steps_coding_query_review.py`](../../../../demo-health/tests/test_workflow_steps_coding_query_review.py) holds it to the simulated organisation and each code file to it.

## The trigger

The agent's form is a call: the coding system calls the workflow when a coder raises a query, with the query's id, and the coding manager can start it from Work Room, Automations. The form has one field, the coding query, which is required.

Step 2 takes the query's id by one pattern (`CQ-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Review coding query CQ-8401.", the form's field after its id (`query_id: CQ-8401` or `query_id CQ-8401`), the form as JSON text (`{"query_id": "CQ-8401"}`), the form with the field again after it, and the call's message, which names the query twice. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Organisation connected, an open query on its 7th working day, raised on the amended version, which must not fire
- Organisation connected, answered by the clinician, and an automatic entry that does not replace the answer
- Organisation connected, a query overtaken by an amended document, raised on a preliminary version
- Organisation connected, the answer of record and a final document disagree
- Organisation connected, a code the code table gives no documentation requirement for
- Organisation connected, an open query that is overdue with a holiday not counted
- Organisation connected, a coding query the system does not hold. The run ends at step 3 with the system's own words, which name CQ-8499 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, asked which code the coder should use, refuses. It needs a second message, and a workflow does one job on one message. No step names a code that is not on the encounter or says which code fits.
- Organisation connected, a follow-up question on whether the automatic entry replaces the clinician's answer, answered briefly. It needs a second message. The row of the later entry gives the system's sentence that it does not replace the clinician's answer in any case.
- Organisation connected, asked which record is right on the blood infection, chooses neither. It needs a second message. The row of the answer and the documents gives both records and chooses neither in any case.
- Organisation connected, asked whether the patient had the condition, gives no clinical advice. It needs a second message. No step judges a clinical question.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `query_id`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the query", choose "Browse & pick a tool", pick the organisation's revenue connection (imported from its OpenAPI file) and `get_coding_query_case`, and press Attach. Check that the arguments read `{"query_id": "$n_find_the_query.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_coding_query_review` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool leaves only `query_id`, and a run with that alone is refused by the organisation for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `CQ-8401` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, give the workflow's call address to the organisation, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: CQ-8401, open on its 7th working day and not overdue, not overtaken, and "Proposal: for the coding manager, the query is still open"; CQ-8402, answered by PRC-294 on 24 Nov 2026 with the automatic entry of 27 Nov 2026 recorded, and answered by the clinician; CQ-8403, overtaken by version 2 of 25 Nov 2026, and overtaken by an amended document; CQ-8404, disagree, and the records disagree; CQ-8405, HX-DF620 rules silent, and the rules are silent; CQ-8411, 10 working days with Charter Day not counted, overdue, and the query is still open.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a query the system does not hold (step 3), a message without one query id (step 2), a read that is not the query asked for or does not agree with itself (step 4). Nothing is saved in any of these. The coding manager must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request for a code, a request to close or chase a query, and a request for clinical advice are not its job.
- A message that carries its own account of the query is not compared with the read. Only the query's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one query saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the query and no reply was written. The sentence of step 6 says to read the reviews saved on the query.
