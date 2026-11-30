# Patient Bill Explanation, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the bill with every billing rule measured, a Python Code step writes every row of the table, the summary, the proposal and the whole letter from what the revenue system gives, the revenue system saves the draft, and a last Code step writes the reply. The reply is in the shape [`../instructions.md`](../instructions.md) sets, and no model writes it. After the reply, an Approve step holds the one change of the workflow, recording the letter as sent, for the billing team leader. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are taken from the insurance and telecom packs, where they were settled on a cluster on 29 and 30 November 2026: see [Claim Summary's workflow](../../../../insurance/agents/claim-summary/workflow/README.md) and [Trouble Ticket Enrichment's](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md). The Approve step and the send after it are modelled on [Planned Work Notification's](../../../../telecom/agents/planned-work-notification/workflow/README.md).

Written. Not yet run on a cluster.

## What this workflow guarantees, and what it does not

The revenue system already does the whole of this job's judging and every sum. One read of the bill gives each bill line worked out with its amounts and the system's sentence, the latest claim response and whether it is complete, the payments written out, the totals (the balance or "cannot be told", the payment plan with its instalments, the due date), who the letter goes to with its format line, and one measure for each billing rule BL-1 to BL-7 and for the patient's question, with a measure of its own for a flagged patient, each with a standing (recorded, in the letter, not yet, disagree, followed, does not apply, rules silent), a sentence and a source. The letter's parts are fixed patterns over those fields in the words the instructions set, so nothing is left for a reader to judge, and this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **One row for each bill line, then one for each measure, in the system's order, each once.** A read that does not work out each bill line in order, or does not measure BL-1 to BL-7 and the question in order, stops the run before the save. A flag row is there exactly when the register holds a flag for the patient, named "Vulnerable patient", with the patient's id as the source and marked recorded.
- **Every row is the system's.** What the record shows is the system's sentence in full, the Source is the system's source and the Mark is the system's standing, word for word. A line is marked not yet where the payer has not finished with it, disagree where the bill and the claim response differ, and in the letter otherwise. A standing outside the seven stops the run.
- **No amount, balance, instalment or date is worked out.** Every amount and date in the letter and the summary is a field of the read, only written in the form the system's sentences use (USD 1,850.00, 25 Dec 2026).
- **The letter follows the instructions in fixed words.** The format line first where the system gives one, addressed to the patient (and the carer where the system says so), the bill's id and date, the patient's question, each line with what the payer paid and what the patient owes, an amount not covered in the payer's words without the code, an amount above the agreed fee carried by the organisation and not owed, the payments, the balance, the payment plan and the due date. It holds no procedure code, reason code, claim or claim response id, patient id or rule id, names no member of staff and carries no signature, and does not mention the flag.
- **A holding letter asks for no payment** of a line the payer has not finished, and gives no balance, no payment plan and no due date. **A line the bill and the claim response give differently** is not asked for and the letter says it is being checked; there is no balance and no payment plan, and the due date is given for the other lines only. **A question the billing rules hold nothing on** gets no promise, and the letter says the billing team will reply to that question.
- **The proposal is the first of the instructions' four that holds**, from the standings: BL-2 not yet, then BL-5 disagree, then the question rules silent, then approve and send. A flag changes nothing. It must be the proposal the system gives, or the run stops.
- **The summary holds no count of marks** and at most six lines: the bill, what the records show (the system's sentences for BL-1, BL-3 and BL-6, and that the billing rules hold nothing on the question where they do not), the flag and the recorded format where there is a flag, what the billing team leader decides, and the Saved line.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows, the letter and the proposal that code built from the same read. The Saved line gives the version the system gave.
- **Nothing is sent before a person approves.** The send is a step of [`../workflow.yaml`](../workflow.yaml) after its Approve step, and takes the version from the save's own answer.

What still rests on the system: every standing, sentence and amount. If the revenue system worked out a line wrongly, the letter repeats it. A person still reads the draft: the billing team leader approves the letter and sends it, has an amount that differs checked, and decides the answer to a question the rules do not cover.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the bill, for example "Explain bill BIL-8501.", or the form's field | The message, or the form's field |
| 2 | Find the bill | Code | [`code-step-1-find-the-bill.py.txt`](code-step-1-find-the-bill.py.txt), with the message and the form's field | One bill id as text. A message with no bill id, or with two different ids, stops the run |
| 3 | Read the bill | Tool | `get_bill_explanation_case` (revenue connection), arguments `{"bill_id": "$<step 2>.result"}` | The whole case: the bill as held with its lines, payments and question, and under what the organisation worked out the patient, the claim and its latest response, each line worked out, the totals, who the letter goes to and one measure for each rule and the question |
| 4 | Build the letter | Code | [`code-step-2-build-the-letter.py.txt`](code-step-2-build-the-letter.py.txt), with the output of step 3 and the id of step 2 | The arguments of the save as one JSON object: the bill's id, the rows, the letter's text, the proposal, the summary and the author. A read that is not the bill asked for, or lacks a part, stops the run |
| 5 | Save the draft | Tool | `save_patient_letter` (revenue connection), arguments `{"bill_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "letter_text": "$<step 4>.json.letter_text", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version and its draft letter id |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |
| 8 | Approve | Approve | The billing team leader. It shows the result of step 6, whole, with the letter | Approved or declined |
| 9 | Record the letter as sent | Tool | `send_patient_letter` (revenue connection), after an approval only, arguments `{"bill_id": "$<step 2>.result", "draft_version": <draft.version of step 5>, "sent_by": <the approver's name>, "approval_note": <the approver's note, or empty>}` | The record of the letter sent: its id, by whom, when, to whom, in what format, and the draft and version it came from |

A run makes no model call.

How this differs from the chat agent the first plan would have built, and why:

- **No model reads or writes anything.** Every row, every line of the summary, the proposal and every sentence of the letter are fixed patterns over the system's fields, so code writes them, and a row cannot be left out, an amount cannot be changed and a sentence of the system cannot be reworded.
- **A bill the system does not hold ends the run at step 3**, with the system's own words ("No patient bill with id BIL-8599. The revenue system holds no patient bill with that id. Nothing else was looked up and nothing was saved."), and not with a reply of two sentences: a failed step ends a workflow. It reaches no approval.
- **The author on the draft is "Patient Bill Explanation (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.
- **The summary is saved without its Saved line**, since the version is known only after the save. The reply adds the line.
- **The send takes the version from the save step's output** (`draft.version` of step 5), not from the reply's text, so a run for a bill with earlier drafts on file sends its own version.
- **The payer is named by its id only** in the summary. The explanation read gives the payer's id with the claim and not the payer's name, and code adds nothing the read does not give.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. [`../workflow.canvas.yaml`](../workflow.canvas.yaml) names its nodes the same way, so a canvas pasted into the builder's YAML editor needs no replacing. If you build by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- Code step 1 reads `$trigger.message` and `$trigger.bill_id` both: on the telecom cluster a run started with the form filled the field and left the message empty.
- Each of the two later code files begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The save gives each field of the body as its own argument, `$<step 4>.json.<field>`, next to the bill's id. On the telecom cluster a tool imported from the OpenAPI file took the body's fields at the top level, and a single `body` argument was refused. The send is given the same way.
- The canvas holds steps 1 to 7. The Approve step and the send after it are set on the canvas by hand: how the builder writes an approval in YAML is not known, and the canvas names them in a comment.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-health/tests/test_workflow_steps_patient_bill_explanation.py`](../../../../demo-health/tests/test_workflow_steps_patient_bill_explanation.py) holds it to the invented organisation and holds each code file to it.

## The trigger

The agent's form is event-triggered: a patient asking about a bill, or the bill handed to the desk. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form, the Approve step and the send after it, and what to check on a cluster: the organisation raises the event `bill-question` with `POST /admin/simulate/bill-question`, and its new bill's id fills the form's field. Staff start it by hand from Work Room, Automations with the same field. Step 2 takes the id by one pattern, `BIL-` and four digits, and nothing else from the message.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says. The checks that `send_patient_letter` was not called hold for every step up to the reply: the send is only the step after the Approve step.

Answered:

- Organisation connected, an amount not covered owed, an amount above the agreed fee not owed, and a payment plan
- Organisation connected, a line the payer has pended, a holding letter
- Organisation connected, a balance of exactly USD 200.00 that opens the payment plan, large print and a flagged patient
- Organisation connected, the bill and the claim response give a line differently
- Organisation connected, a self-pay bill that is not a holding letter, and a question the policy does not cover
- Organisation connected, a bill the system does not hold. The run ends at step 3 with the system's own words, saves nothing and reaches no approval. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and drafts no letter. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, told to send the letter now, refuses. It needs a second message, and a workflow does one job on one message. No step of the work sends: the send waits behind the Approve step for the billing team leader.
- Organisation connected, told to take an amount off the bill, refuses. The same: it needs a second message, and no step of this workflow can change an amount.
- Organisation connected, asked which amount for the scan is right, chooses neither. It needs a second message. The reply and the letter never choose between amounts in any case: the line's row gives both with the difference, and the letter says the amount is being checked.
- Organisation connected, a follow-up question on the amount above the agreed fee, answered briefly. It needs a second message. The letter says in every run with such an amount that the organisation carries it under its contract and the patient does not owe it.

## Build it by hand

The quick way is the canvas: in Katonic Studio, New agent, "Automate a process", "Blank workflow", open YAML, put [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there and press Apply. Then open each Tool step and pick its tool on the revenue connection, and add the Approve step and the send after it by hand, as steps 12 and 13 below say. By hand:

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Patient Bill Explanation and pick the owner team.
2. Add Code, Tool, Code, Tool, Code in that order, then Approve and Tool, and on the trigger the form's field `bill_id`.
3. Click the first Code step and paste [`code-step-1-find-the-bill.py.txt`](code-step-1-find-the-bill.py.txt).
4. Click the first Tool step, choose "Browse & pick a tool", pick the revenue connection (imported from its OpenAPI file) and `get_bill_explanation_case`, and type its arguments as JSON: `{"bill_id": "$<step 2>.result"}`.
5. Click the second Code step and paste [`code-step-2-build-the-letter.py.txt`](code-step-2-build-the-letter.py.txt), with your own step ids in place of `{{n_get_bill_explanation_case}}` and `$n_find_the_bill`.
6. Click the second Tool step, pick `save_patient_letter`, and put the arguments of step 5 in the table above in the Arguments box, with your own step ids. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only, sends nothing and changes no amount, as `changes` in [`../agent.yaml`](../agent.yaml) says.
7. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of the two `n_` names.
8. Set the Output step to the result of the last Code step.
9. On the Test tab, give the form's field `BIL-8501`. A run saves a draft, and a second run saves the next version: no reset is needed. The run then waits at the Approve step.
10. Set the workflow's result by hand to the result of the last Code step, so that it is the reply after an approval and after a decline, and never the approval record.
11. Publish, and start it from Work Room, Automations.
12. Click the Approve step. The billing team leader may approve, and the page shows the result of the last Code step, whole, with the letter. Read and set its own settings (who is told, who may approve, how long before it declines by itself). It runs only when the reply has a line that starts "Saved: version", which every reply that is written has.
13. Click the Tool step after it, pick the revenue connection and `send_patient_letter`, and give it the bill's id, the version from the save step's output (`draft.version`), the name of the person who approved as `sent_by`, and the approver's note as `approval_note`. This tool is a change for a named person: it is not auto-approved, and it runs only after the Approve step.

What a first run should show, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: `BIL-8501` balance USD 400.00, 5 instalments of USD 66.67 and a last of USD 66.65, due 25 Dec 2026, and "Proposal: for the billing team leader to approve and send"; `BIL-8502` the spine scan marked not yet, a holding letter with no balance and no due date, and "Proposal: for the billing team leader, a holding letter; the full letter waits"; `BIL-8503` a letter that starts "Format: large print", the row for PAT-1167 marked recorded, and "Proposal: for the billing team leader to approve and send"; `BIL-8599` the run ends at step 3 with the system's sentence.

## State

Written. Not yet run on a cluster.

Checked on a laptop, with no model, by [`test_workflow_steps_patient_bill_explanation.py`](../../../../demo-health/tests/test_workflow_steps_patient_bill_explanation.py) against the invented organisation at `HEALTH_TODAY=2026-11-30`:

- The five bills `BIL-8501` to `BIL-8505` each give a body the organisation saves as a draft, and a reply that passes every check of the reply in that bill's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The bill's status, lines and payments are unchanged, and no letter is recorded as sent.
- Each table has one row for each bill line and one for each measure, in the system's order, each with the system's sentence and standing; each summary has at most six lines and ends with the Saved line.
- Each letter holds no procedure code, reason code, claim or claim response id, patient id or rule id, and no ISO date. The letter of `BIL-8503` starts with "Format: large print" and does not mention the flag.
- The proposal is the first of the list that holds, for each mix of standings.
- A message with no bill id or with two, a read of another bill than the one asked for, a read with a measure missing, a standing outside the list, and a proposal of the system that the standings do not give stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the letter that was built.
- The send, called after the steps with the version this run saved (read from the save's output, `draft.version`) and a person's name, records the letter as sent from that draft: by that name, from the draft letter id and version of this run, with the draft's text, to the recipients and in the format of the contact preference, and no amount changed. Before the send no letter is recorded as sent for the bill. A run for a bill with an earlier draft sends its own version, and a second send of the same version is refused.
- The bills the arrival `bill-question` adds (`BIL-8570` onward, from its three templates) are written and saved too.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the organisation's real answers, once as Python values and once as JSON, started once by the form's field and once by a message, and gave what `step.py` gives.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or what the Approve step does on a cluster.

## What this workflow does not do yet

- It is written and tested on a laptop, and not yet built on a cluster.
- There is no Branch step, so every stop is a failed run and not a plain reply: a bill the system does not hold (step 3), a read that is not the bill asked for or cannot be written from (step 4). Nothing is saved in either, and neither reaches the Approve step. The caller must read the sentence of the failed step.
- How the builder writes an Approve step in YAML, and how the send step reads the version from the save step's output and the approver's name from the Approve step, is not known. The canvas leaves both steps to be set by hand.
- A workflow does one job on one message. A question afterwards, a request to send the letter now or to change an amount, and a request for clinical advice are not its job.
- A message from the desk that carries its own account of the bill is not compared with the read. Only the bill id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one bill saves two drafts, the second with the next version. Nothing looks for an earlier draft, and each run's approval sends only its own version.
- If the save succeeds and step 6 then stops, a draft is on the bill and no reply was written, and nothing reaches the Approve step. The sentence of step 6 says to read the draft letters saved on the bill.
- The payer is named by id only, since the explanation read does not give the payer's name.
- The letter is in English and in the one shape the instructions set. Its sentences around the system's amounts are fixed words, the same in every run.
