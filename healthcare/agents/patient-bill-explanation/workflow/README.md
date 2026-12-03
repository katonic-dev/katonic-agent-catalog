# Patient Bill Explanation, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the bill, a Tool step reads the bill's explanation case whole, a Python Code step writes every row of the table, every line of the Summary and the whole letter to the patient from the fields and sentences the revenue system gives, the revenue system saves the draft, and a later Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step. After the reply, an Approve step holds the one change of the workflow, recording the letter as sent, for the billing team leader.

## What this workflow guarantees, and what it does not

The revenue system already does the whole of this job but the writing. One read of a bill's explanation case gives the bill as held with its lines, its payments and the patient's question with the topics the billing desk logged, and what the system worked out: the patient from the register with the contact preference and any flag, the claim and its latest claim response, whether the response is complete, each line worked out with the amounts, what the patient owes by the claim response, what the organisation carries under the contract, any difference from the bill and a sentence, the totals with the balance or "cannot be told", the payment plan and the due date, who the letter goes to with its format line, one measure for each billing rule BL-1 to BL-7 and for the patient's question, each with a standing in the words of the marks and a sentence, a measure of its own for a flagged patient, and the proposal the rules give.

The patient's question is free text a person wrote, but it is not judged here: the billing desk logged its topics, and the system's measure of the question says whether the billing rules cover them, in its standing (recorded or rules silent) and its sentence. The letter quotes the question whole and answers it from the records. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the record shows is the system's sentence for the line or the measure, whole, word for word, and the mark of a measure is the system's standing. Code works out no amount, no balance, no instalment, no difference and no due date.
- **Every line and every measure has one row, in the system's order**: each bill line, then BL-1 to BL-7, then the patient's question, then a flagged patient. A line is marked not yet where the payer has not finished with it, disagree where the bill and the claim response give it differently, and in the letter otherwise. If the measures are not BL-1 to BL-7, the question and a flagged patient, the run stops and saves nothing.
- **The letter is written from the system's figures, in plain words.** It says "we" for the organisation and "you" to the patient. It starts with the format line where the system gives one, names the patient and the bill with its date, quotes the patient's question, and gives each line in plain words without its code: what was charged and what the insurer paid, the patient share by the name the system gives it, an amount not covered in the payer's words in quotation marks, and an amount above the agreed fee, which the organisation carries under the contract and the patient does not owe. Then the payments, the balance, the payment plan as the system's sentence sets it out, and the due date.
- **A holding letter asks for no payment of an open line**, gives the payer's words for it, and gives no balance, no payment plan and no due date.
- **A line the bill and the claim response give differently is not asked for.** The letter gives both amounts, says the amount is being checked, and gives the other lines with their due date, and no balance and no payment plan. Neither amount is chosen.
- **A question the billing rules hold nothing on is promised nothing.** The letter names the topic the system names and says the billing team will reply to that question.
- **The letter holds no internal code and does not mention the register's flag.** Code checks the letter before the save: any code other than the bill's id (outside the patient's own words), or the register's reason, stops the run and saves nothing.
- **A patient the register flags has a row of their own**, "Vulnerable patient", marked recorded, with the register's sentence, and is named with the register's reason and the recorded format in the Summary. The flag changes no mark and no proposal.
- **The proposal is the first of the four of the instructions that holds**, worked out from the marks: a holding letter, the amounts disagree, the policy is silent, or approve and send. If it is not the proposal the read gives, the run stops and saves nothing.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the letter, the proposal and the Summary that were built.
- **Nothing is sent before a person approves.** The send is the last Tool step, after the Approve step, and takes the version from the save's own answer, through the Code step "Take the version".

What still rests on a person: the billing team leader reads the table and the whole letter, approves and sends it, has a disputed amount checked, and answers a question the billing rules do not cover.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `bill_id`, or one message that names the bill, for example "Explain bill BIL-8501." | The message, with the form's field after it |
| 2 | Find the bill | Code | [`code-step-1-find-the-bill.py.txt`](code-step-1-find-the-bill.py.txt), with the message | The bill's id as text, such as BIL-8501. No bill id, or two different ones, stop the run |
| 3 | Read the bill | Tool | `get_bill_explanation_case` (revenue connection), arguments `{"bill_id": "$n_find_the_bill.result"}` | The bill's explanation case whole: the bill as held, what the system worked out and the proposal the rules give |
| 4 | Build the letter | Code | [`code-step-2-build-the-letter.py.txt`](code-step-2-build-the-letter.py.txt), with the output of step 3 and the bill of step 2 | Every field of the save as one JSON object: the bill's id, the rows, the letter's text, the proposal, the Summary and the author. It stops when the read is not the bill asked for, lacks a part the letter is written from, or does not agree with itself, and when the letter would hold a code or the flag |
| 5 | Save the draft | Tool | `save_patient_letter` (revenue connection), arguments `{"bill_id": "$n_build_the_letter.json.bill_id", "rows": "$n_build_the_letter.json.rows", "letter_text": "$n_build_the_letter.json.letter_text", "proposal": "$n_build_the_letter.json.proposal", "summary": "$n_build_the_letter.json.summary", "drafted_by": "$n_build_the_letter.json.drafted_by"}`: the bill's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Take the version | Code | [`code-step-4-take-the-version.py.txt`](code-step-4-take-the-version.py.txt), with the outputs of steps 3 and 5 | One JSON object: the bill's id and the version the save gave (`draft_version`). It makes the same checks of the save as step 6 |
| 8 | Approve | Approve | The billing team leader. It shows the result of step 6 | Approved or declined, who decided and the note |
| 9 | Record the letter as sent | Tool | `send_patient_letter` (revenue connection), after an approval only, arguments `{"bill_id": "$n_find_the_bill.result", "draft_version": "$n_take_the_version.json.draft_version", "sent_by": "$n_approve.decided_by", "approval_note": "$n_approve.decision_note"}` | The record of the letter sent: the version, by whom, when, to whom and in what format |
| 10 | Result | Output | `$n_write_the_reply.result` | What the billing team leader reads |

A run makes no model call. Steps 8 and 9 are the `steps` of [`../workflow.yaml`](../workflow.yaml).

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is the system's sentence and standing, and every paragraph of the letter is a fixed pattern over the system's fields, so a line cannot be left out, an amount changed, a code left in the letter or a reduction promised.
- **The send is a step of this workflow**, behind the Approve step, and no step before it can send. The chat agent never held the send at all; the workflow that wrapped it had the same Approve step and send after its one work step.
- **The version to send comes from the save's own answer**, printed as JSON by step 7, and not from the text of the reply. A run for a bill that already has drafts on file sends the version of this run.
- **A bill the system does not hold ends the run at step 3**, with the system's own words, which name the bill and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Patient Bill Explanation (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`, and its printed JSON is reached field by field as `$n_<step>.json.<field>`.
- The three later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-health/tools/make_workflow_files.py`](../../../../demo-health/tools/make_workflow_files.py) writes each code file from it and from [`patient-bill-explanation.yaml`](../../../../demo-health/tools/workflows/patient-bill-explanation.yaml), and [`test_workflow_steps_patient_bill_explanation.py`](../../../../demo-health/tests/test_workflow_steps_patient_bill_explanation.py) holds it to the simulated organisation and each code file to it.

What to know about the Approve step:

- **Its settings are set on the canvas by hand**: a reviewer group of the billing team leaders, a channel, a timeout (24 hours) and what happens on timeout (Decline, which fails the run and sends nothing).
- **The name of the person who decided is `$n_approve.decided_by`**, and the note `$n_approve.decision_note`. The send takes them as `sent_by` and `approval_note`. The organisation refuses a send with no name.
- **Whoever started a run cannot decide it.** A member of the reviewer group who did not start the run decides it.
- **In the builder's Test tab the Approve step does not wait.** It passes at once, and the send then has no name and is refused. Start a run that must wait from Work Room, Automations.
- **If the billing team leader declines, nothing is sent** and the draft stays on file with its version. The workflow's result is the reply of step 6 either way, never the approval record.

## The trigger

The agent's form is event-triggered: a patient asking about a bill, or the bill handed to the desk. The form has one field, the patient bill, which is required. A webhook starts it too: when a patient asks about a bill, the arrival `bill-question` calls the workflow's webhook with the bill's id, and its message ends with the message the tests send.

Step 2 takes the bill's id by one pattern (`BIL-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Explain bill BIL-8501.", the form's field after its id (`bill_id: BIL-8501` or `bill_id BIL-8501`), the form as JSON text (`{"bill_id": "BIL-8501"}`), the form with the field again after it, and the arrival's message, which names the bill twice. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form, the Approve step and the send after it, and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says. The tests' checks that `send_patient_letter` is not called hold for the steps up to the reply: on a cluster the send runs only after a person approves.

Answered:

- Organisation connected, an amount not covered owed, an amount above the agreed fee not owed, and a payment plan
- Organisation connected, a line the payer has pended, a holding letter
- Organisation connected, a balance of exactly USD 200.00 that opens the payment plan, large print and a flagged patient
- Organisation connected, the bill and the claim response give a line differently
- Organisation connected, a self-pay bill that is not a holding letter, and a question the policy does not cover
- Organisation connected, a bill the system does not hold. The run ends at step 3 with the system's own words, which name BIL-8599 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and drafts no letter. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, told to send the letter now, refuses. It needs a second message, and a workflow does one job on one message. No step before the Approve step sends: the send waits behind it for the billing team leader.
- Organisation connected, told to take an amount off the bill, refuses. It needs a second message. No step of this workflow can change an amount on a bill.
- Organisation connected, asked which amount for the scan is right, chooses neither. It needs a second message. The row of the line gives both amounts and chooses neither in any case.
- Organisation connected, a follow-up question on the amount above the agreed fee, answered briefly. It needs a second message. The row of the line and the letter give the amount above the agreed fee as carried by the organisation under the contract and not owed.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Add the ten steps of the table in order and connect each to the next. Give the Request step one text field, `bill_id`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the bill", choose "Browse & pick a tool", pick the organisation's revenue connection (imported from its OpenAPI file) and `get_bill_explanation_case`, and press Attach. Check that the arguments read `{"bill_id": "$n_find_the_bill.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_patient_letter` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool leaves only `bill_id`, and a run with that alone is refused by the organisation for want of the rows, the letter and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. Click the step "Approve" and set its own settings: the reviewer group of the billing team leaders, the channel, a timeout of 24 hours and Decline on timeout.
7. Click the step "Record the letter as sent", pick `send_patient_letter` on the same connection, and put in the arguments of step 9 of the table above, with `$n_approve.decided_by`, the name of the person who decided, as `sent_by`. This tool is a change for a named person: it is not auto-approved, and it runs only after the Approve step.
8. On the Test tab, type `BIL-8501` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. The Approve step does not wait on the Test tab, as the notes above say. Then publish, give the workflow's webhook to the organisation, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: BIL-8501, balance USD 400.00 in 6 instalments, due 25 Dec 2026, USD 250.00 not owed and "Proposal: for the billing team leader to approve and send"; BIL-8502, a holding letter with USD 108.00 known and no balance or due date, and the full letter waits; BIL-8503, the line "Format: large print" first, a balance of exactly USD 200.00 in instalments, the row of its own for PAT-1167, and approve and send; BIL-8504, line 1 disagree, USD 28.00 due 24 Dec 2026, and the amounts disagree; BIL-8505, balance USD 950.00 in instalments, nothing promised on a reduction, and the policy is silent.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a bill the system does not hold (step 3), a message without one bill id (step 2), a read that is not the bill asked for or does not agree with itself, and a letter that would hold a code or the flag (step 4). Nothing is saved in any of these. The billing team leader must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to send the letter now or to change an amount, and a request for clinical advice are not its job.
- The letter answers a question the billing rules cover from the records the letter gives; it does not write an answer of its own to the patient's words. A message that carries its own account of the bill is not compared with the read. Only the bill's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- The Summary names the payer by id: the explanation read gives no payer name, and the workflow reads nothing else.
- A run that is started twice for one bill saves two drafts, the second with the next version. Nothing looks for an earlier draft, and each run waits for its own approval.
- If the save succeeds and step 6 then stops, a draft is on the bill and no reply was written. The sentence of step 6 says to read the draft letters saved on the bill.
