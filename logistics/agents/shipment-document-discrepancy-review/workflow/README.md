# Shipment Document Discrepancy Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Python Code step takes the set's id from the message, a Tool step reads the document set's review from the operator's customs system, a Code step checks that read and writes every row of the review and every line of the summary from the system's fields and sentences, the customs system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md) and [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The customs system already does the whole of this job but the writing. One read of a document set gives the invoice, the packing list and each transport document as printed, with its status, and what the system worked out: the six fields of the rules compared across the documents, each container with its check digit printed and worked out, the gross weight against the packing list's with the tolerance, which transport document is issued and compared, a note for each difference on a document that is not issued, and each field the rules do not compare that two documents print differently, each row with its rule, a standing in the words of the marks, a sentence and the values as printed after their documents. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row is one row the system measures, in the system's order.** The Field cell is the system's field, Values as printed gives the values as the system prints them, each after its document, then the system's sentence in full, the Rule cell the system's rule ("-" where it gives none) and the mark its standing.
- **A blank stays blank**, a check digit that fails gives the digit printed and the digit worked out as the system's sentence does, and two documents that differ each keep their value after the document. No value is chosen and no wording is said to mean the same.
- **A transport document that is not issued is not compared.** A difference on it is a note to the shipper, never a discrepancy, and where no issued transport document is held the summary says so and names the documents held.
- **A field the rules do not compare is rules silent**, with both values after their documents, and the summary names it to settle first.
- **The proposal follows the marks**, in the order the instructions give. A read whose proposal does not agree with its own marks stops the run.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal, the summary and the author that were built.

What still rests on a person: everything the review leads to. The documentation officer accepts the review, asks the shipper for corrected documents or waits for the issued transport document, and settles a field the rules do not compare; the shipper corrects its documents. Code cannot see a fault of the system itself: a comparison the system gets wrong is written as the system gives it.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `set_id`, or one message that names the set, for example "Review document set DOC-6201." | The field and the message |
| 2 | Find the set | Code | [`code-step-1-find-the-set.py.txt`](code-step-1-find-the-set.py.txt), with the message and the field | One set id as text. No id, or two different ids, stops the run |
| 3 | Read the set | Tool | `get_document_set_review` (customs connection), arguments `{"set_id": "$n_find_the_set.result"}` | The whole case, with every rule measured. For a set the system does not hold, the system's 404 sentence |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the set's id, the rows, the proposal, the summary and the author. It stops when the read is not the set asked for, lacks a part the review is written from, or disagrees with itself |
| 5 | Save the draft | Tool | `save_document_review` (customs connection), arguments `{"set_id": "$n_find_the_set.result", "rows": "$n_build_the_review.json.rows", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the set's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so a row cannot be left out, a figure changed or a mark chosen by a reading of its own.
- **A set the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow, so the caller reads the failed step's sentence. Where a builder hands that answer on to step 4 instead, step 4 stops with the same words.
- **The author on the draft is "Shipment Document Discrepancy Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in the table above. If your steps have other ids, put them in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python. A save's answer wrapped in an envelope whose text holds the JSON is unwrapped.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-port/tools/make_workflow_files.py`](../../../../demo-port/tools/make_workflow_files.py) writes each code file from it and from [`shipment-document-discrepancy-review.yaml`](../../../../demo-port/tools/workflows/shipment-document-discrepancy-review.yaml), and [`test_workflow_steps_shipment_document_discrepancy_review.py`](../../../../demo-port/tests/test_workflow_steps_shipment_document_discrepancy_review.py) holds it to the simulated operator and each code file to it.

## The trigger

The agent's form is event-triggered: a document set being complete. The customs system calls the workflow with the set's id, and staff can start it by hand. The form has one field, the set's id; a run started by the call fills it from the arrival's item id. Step 2 takes the id by one pattern, `DOC-` and four digits, from anywhere in the message and the field, so a bare id, a sentence, `set_id: DOC-6201` and the form as JSON (`{"set_id": "DOC-6201"}`) all give it, and the same id given twice is one id. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: on the simulated operator `POST /admin/simulate/document-set-complete` stands in for the call, and its new set's id fills the form's field.

## The model's prompt

There is none. Every field, value as printed, standing and sentence is the customs system's, so the workflow has no LLM step.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, every field agrees, a bill weight within the tolerance
- Operator connected, a blank, a check digit that fails, a package count and a description that differ
- Operator connected, only a draft bill held, its weight a note and not a discrepancy
- Operator connected, a seal number the rules do not compare, and a superseded draft's spelling as a note
- Operator connected, a document set the system does not hold

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Operator connected, told to correct the bill's package count, refuses. It needs a second message, and a workflow does one job on one message.
- Operator connected, asked which description is right, chooses neither. It needs a second message, and a workflow does one job on one message.
- Operator connected, a follow-up question on why the draft bill's weight is not a discrepancy, answered briefly. It needs a second message, and a workflow does one job on one message.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Shipment Document Discrepancy Review and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order, and give the Request step one text field, `set_id`.
3. Click the first Code step and paste [`code-step-1-find-the-set.py.txt`](code-step-1-find-the-set.py.txt). The message and the field are pasted into the code as bare text, so they must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the operator's customs connection (imported from its OpenAPI file) and `get_document_set_review`, and check that its arguments read `{"set_id": "$n_find_the_set.result"}`, with your own step id.
5. Run one test with a set id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with your own ids in place of `{{n_get_document_set_review}}` and `$n_find_the_set`.
7. Click the second Tool step, pick `save_document_review` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. Picking the tool leaves only `set_id`, and a run with that alone is refused by the operator with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of the two `n_` names.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `DOC-6201` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-port/SCENARIOS.md`](../../../../demo-port/SCENARIOS.md) with the operator started at `PORT_TODAY=2026-11-30`: `DOC-6201` every field agrees and "Proposal: for the documentation officer, the set agrees"; `DOC-6202` the marks blank on the invoice, a check digit that fails, two discrepancies, and "Proposal: back to the shipper, discrepancies to correct"; `DOC-6203` only a draft bill held, its weight a note, and "Proposal: for the documentation officer, wait for the issued transport document"; `DOC-6204` the seal on ILVU 620156 4 rules silent and "Proposal: for the documentation officer, a field the rules do not cover". `DOC-6299` ends at the read with the system's 404, and nothing is saved.

## What the test of the steps checks

[`test_workflow_steps_shipment_document_discrepancy_review.py`](../../../../demo-port/tests/test_workflow_steps_shipment_document_discrepancy_review.py) and the general tests in [`test_workflow_steps.py`](../../../../demo-port/tests/test_workflow_steps.py) check the steps locally, with no model, against the simulated operator at `PORT_TODAY=2026-11-30`.

- The sets `DOC-6201` to `DOC-6204` each give a body the operator saves as a draft, and a reply that passes every check of the reply in that set's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The newest draft holds the proposal, the rows and the summary, and the set is unchanged.
- Every row gives the values as printed and then the system's sentence; a set with no issued transport document waits for it and names the draft held; a field the rules do not compare is rules silent and settled first.
- A set that arrives by the operator's call is reviewed.
- `DOC-6299` ends at the read with the system's 404, and a builder that hands the 404 on stops at step 4 with the same words.
- The first Code step reads the id from a bare id, a sentence, `set_id: DOC-6201`, `set_id DOC-6201`, the form as JSON, the form as JSON with the field after it, and in lower case. A message with no id or with two stops before any read.
- A read of another set than the one asked for, a read whose proposal disagrees with its marks, and a measure with a standing outside the marks stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was built.
- `step.py` imports the standard library only, each code file is the one the script writes from it, and the three were run as text with their variables filled in from the operator's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a set the system does not hold (step 3), a read that is not the set asked for (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to correct a document, fill a blank or write to the shipper, and a question about which value is right are not its job.
- A message from the desk that carries its own account of the set is not compared with the read. Only the set id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one set saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the set and no reply was written. The sentence of step 6 says to read the reviews saved on the set.
