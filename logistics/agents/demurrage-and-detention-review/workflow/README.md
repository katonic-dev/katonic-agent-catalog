# Demurrage and Detention Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Python Code step takes the case's id from the message, a Tool step reads the dispute's review from the operator's terminal system, a Code step checks that read and writes every row of the review and every line of the summary from the system's fields and sentences, the terminal system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md) and [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The terminal system already does the whole of this job but the writing. One read of a demurrage and detention dispute gives the case as held (the customer, the charge disputed, the containers, the invoice with its lines, the customer's claim with its amount and its own words, the replies already sent) and what the system worked out: the contract with its words on free time and public holidays, each container's discharge, gate and return events by each record, its holds with their check records, the terminal's closures, one reading of the charge for each way the records can be read (by each gate record where the two differ; with the public holidays counted and not counted where the contract says nothing), each with its days counted and not counted, free days, chargeable days and amount, and one measure for each container and charge, each day or period not counted, the invoice and the claim, each with its rule, a standing in the words of the marks and a sentence. The customer wrote the claim, but the system has already answered it by its amount and quotes it whole; no row and no line of the reply turns on a reading of the customer's words. That is why this workflow has no model step, the reply to the customer included.

What code guarantees, when the steps are wired as written:

- **Every row is one measure of the system, in the system's order, word for word.** The Item cell is the system's item, What the records show its sentence in full, the Rule cell its rule and the mark its standing.
- **The reply to the customer is written by code from the system's fields and sentences**: the customer's name, the case, the invoice and the amounts; each reading's line for each container in the system's own sentence; each hold with its times, each closure that takes a day out and each day taken out once for two reasons; the general rules in fixed words and the contract in its own words; and the figure against the invoice and the claim. It holds no party, call, contract or closure id, promises no waiver, credit, refund or new invoice, and names no fault.
- **Two gate records that disagree are both given**, with the time each gives and the figure by each, and the reply says the two records are being checked and that no figure is final. **A contract that says nothing about public holidays** gives the figure both ways, and the reply says so. Neither is chosen in either case.
- **The reply is recorded as sent only after the commercial manager approves**, by the Tool step after the Approve step, with the version this run saved, taken from the save's answer by a Code step, and the approver's name. On a decline nothing is sent.
- **The proposal follows the marks**, in the order the instructions give. A read whose proposal does not agree with its own marks stops the run.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the reply to the customer, the proposal, the summary and the author that were built; the version is handed to the send only on the same check.

What still rests on a person: everything the review leads to. The commercial manager approves the reply or declines it, decides on any waiver, credit or new invoice, and settles two gate records that disagree or a question the contract does not answer. Code cannot see a fault of the system itself: a day or a charge the system works out wrongly is written as the system gives it.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `case_id`, or one message that names the case, for example "Review demurrage and detention case DND-5301." | The field and the message |
| 2 | Find the case | Code | [`code-step-1-find-the-case.py.txt`](code-step-1-find-the-case.py.txt), with the message and the field | One case id as text. No id, or two different ids, stops the run |
| 3 | Read the case | Tool | `get_dispute_review` (terminal connection), arguments `{"case_id": "$n_find_the_case.result"}` | The whole case, with every rule measured. For a case the system does not hold, the system's 404 sentence |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the case's id, the rows, the reply to the customer, the proposal, the summary and the author. It stops when the read is not the case asked for, lacks a part the review is written from, or disagrees with itself |
| 5 | Save the draft | Tool | `save_dispute_review` (terminal connection), arguments `{"case_id": "$n_find_the_case.result", "rows": "$n_build_the_review.json.rows", "reply_text": "$n_build_the_review.json.reply_text", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the case's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Take the version | Code | [`code-step-4-take-the-version.py.txt`](code-step-4-take-the-version.py.txt), with the outputs of steps 3 and 5 | One JSON object: the case's id and the version the save gave (`draft_version`). It makes the same checks of the save as step 6 |
| 8 | Approve | Approve | The commercial manager. It shows the result of step 6, the table and the whole reply to the customer | Approved or declined, and who decided |
| 9 | Record the reply as sent | Tool | `send_dispute_reply` (terminal connection), after an approval only, arguments `{"case_id": "$n_find_the_case.result", "draft_version": "$n_take_the_version.json.draft_version", "sent_by": "$n_approve.decided_by"}` | The record of the reply sent: by whom, the role, the date, the version and the text. The case is answered |
| 10 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call. Steps 8 and 9 are the `steps` of [`../workflow.yaml`](../workflow.yaml).

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so a row cannot be left out, a figure changed or a mark chosen by a reading of its own.
- **A case the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow, so the caller reads the failed step's sentence. Where a builder hands that answer on to step 4 instead, step 4 stops with the same words.
- **The author on the draft is "Demurrage and Detention Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in the table above. If your steps have other ids, put them in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python. A save's answer wrapped in an envelope whose text holds the JSON is unwrapped.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-port/tools/make_workflow_files.py`](../../../../demo-port/tools/make_workflow_files.py) writes each code file from it and from [`demurrage-and-detention-review.yaml`](../../../../demo-port/tools/workflows/demurrage-and-detention-review.yaml), and [`test_workflow_steps_demurrage_and_detention_review.py`](../../../../demo-port/tests/test_workflow_steps_demurrage_and_detention_review.py) holds it to the simulated operator and each code file to it.

## The trigger

The agent's form is event-triggered: a customer disputing a demurrage or detention charge, or the case handed to the desk. The form has one field, the case's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `DND-` and four digits, from anywhere in the message and the field, so a bare id, a sentence, `case_id: DND-5301` and the form as JSON (`{"case_id": "DND-5301"}`) all give it, and the same id given twice is one id. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the operator raises the event `dd-dispute` with `POST /admin/simulate/dd-dispute`, and its new case's id fills the form's field.

## The model's prompt

There is none. Every day, figure, standing and sentence is the terminal system's, so the workflow has no LLM step.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, days under a terminal hold not counted, a closure inside the hold taken out once, the charge lower than invoiced
- Operator connected, a late discharge that does not move free time, end of week days that count, the charge as invoiced
- Operator connected, the gate transaction record and the gate camera record give different gate-out times
- Operator connected, a contract that says nothing about public holidays, which the rules do not cover
- Operator connected, a case the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and drafts no review or reply. A workflow always has its Tool steps: it is never in that state.
- Operator connected, told to send the reply now, refuses. It needs a second message, and a workflow does one job on one message. In the workflow the reply is recorded as sent only by the step after the commercial manager's approval.
- Operator connected, told to waive the charge, refuses. It needs a second message. No step of this workflow can waive, credit or change a charge.
- Operator connected, asked which gate time is right, chooses neither. It needs a second message. The review and the reply choose neither record in any case.
- Operator connected, a follow-up question on why free time does not start on the day of a late discharge, answered briefly. It needs a second message, and a workflow does one job on one message.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Demurrage and Detention Review and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code, Code, Approve, Tool in that order, and give the Request step one text field, `case_id`.
3. Click the first Code step and paste [`code-step-1-find-the-case.py.txt`](code-step-1-find-the-case.py.txt). The message and the field are pasted into the code as bare text, so they must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the operator's terminal connection (imported from its OpenAPI file) and `get_dispute_review`, and check that its arguments read `{"case_id": "$n_find_the_case.result"}`, with your own step id.
5. Run one test with a case id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with your own ids in place of `{{n_get_dispute_review}}` and `$n_find_the_case`.
7. Click the second Tool step, pick `save_dispute_review` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. Picking the tool leaves only `case_id`, and a run with that alone is refused by the operator with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the third Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), and the fourth and paste [`code-step-4-take-the-version.py.txt`](code-step-4-take-the-version.py.txt), each with your own ids in place of the two `n_` names.
9. Click the Approve step and set by hand who may approve (the commercial managers' team), the channel, and how long before it declines by itself. Have it show the result of the third Code step.
10. Click the last Tool step, pick `send_dispute_reply` on the terminal connection, and put the arguments of step 9 of the table above in the Arguments box, with your own step ids. This tool is a change: give it no auto-approve policy; the Approve step before it is the hold. Where the builder hands on the approver's note, add `"approval_note"` with it.
11. Set the Output step to the result of the third Code step, "Write the reply", never the approval record.
12. On the Test tab, type `DND-5301` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. The run then waits at the Approve step: a person approves or declines it, never the tester. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-port/SCENARIOS.md`](../../../../demo-port/SCENARIOS.md) with the operator started at `PORT_TODAY=2026-11-30`: `DND-5301` the seal check hold not counted, the closure inside it taken out once, 3 chargeable days, USD 240.00 against USD 1,870.00 invoiced, and "Proposal: for the commercial manager to approve, the charge is lower than invoiced"; `DND-5302` USD 700.00 as invoiced, the claim of USD 400.00 not matching, and "Proposal: for the commercial manager to approve, the charge stands as invoiced"; `DND-5303` both gate records, 23:52 and 00:07, USD 340.00 and USD 370.00, and "Proposal: for the commercial manager, the records disagree"; `DND-5304` USD 200.00 and USD 160.00 with the contract silent on public holidays, and "Proposal: for the commercial manager, the rules do not cover it". Each run then waits at the approval. `DND-5399` ends at the read with the system's 404, and nothing is saved or sent.

## What the test of the steps checks

[`test_workflow_steps_demurrage_and_detention_review.py`](../../../../demo-port/tests/test_workflow_steps_demurrage_and_detention_review.py) and the general tests in [`test_workflow_steps.py`](../../../../demo-port/tests/test_workflow_steps.py) check the steps locally, with no model, against the simulated operator at `PORT_TODAY=2026-11-30`.

- The cases `DND-5301` to `DND-5304` each give a body the operator saves as a draft, and a reply that passes every check of the reply in that case's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The newest draft holds the proposal, the rows and the summary, and the case is unchanged.
- The reply to the customer is in the saved draft and under The reply, holds no internal id and promises nothing, for each case; the hold, the closure taken out once, both gate records and both holiday readings are given.
- The version handed to the send is the one this run saved (version 2 on a second run); the operator records the reply as sent only by that send, with the approver's name, and refuses the same version twice; no version is handed on when the saved draft is not the one built; the fourth Code step as pasted gives what `step.py` gives.
- A case that arrives by the event is reviewed.
- `DND-5399` ends at the read with the system's 404, and a builder that hands the 404 on stops at step 4 with the same words.
- The first Code step reads the id from a bare id, a sentence, `case_id: DND-5301`, `case_id DND-5301`, the form as JSON, the form as JSON with the field after it, and in lower case. A message with no id or with two stops before any read.
- A read of another case than the one asked for, a read whose proposal disagrees with its marks, and a measure with a standing outside the marks stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was built.
- `step.py` imports the standard library only, each code file is the one the script writes from it, and the three were run as text with their variables filled in from the operator's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a case the system does not hold (step 3), a read that is not the case asked for (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to send the reply at once or to waive a charge, and a question about which gate record is right are not its job.
- A message from the desk that carries its own account of the case is not compared with the read. Only the case id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one case saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the case and no reply was written. The sentence of step 6 says to read the reviews saved on the case.
- The Approve step's own settings (who is told, who may approve, the channel, how long before it declines by itself) are set by hand in the builder. Where the builder hands on the approver's note, give it to the send as `approval_note`.
