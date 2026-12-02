# Payment Investigation, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the investigation (its type, the customer's claim, the bank rules it lists with their text and the note that says why they apply, and the whole payment with its status timeline and every message exchanged about it), a Tool step searches the payments by the beneficiary's name, a Python Code step traces the payment, lines up the messages, compares the amounts, applies the rule and writes every row of the table, every line of the summary and every sentence of the draft reply from the fields the payments system gives, the payments system saves the draft reply, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes the reply, a value or an id.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs', settled on a cluster: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) and [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md).

## What this workflow guarantees, and what it does not

The payments system holds the whole case in one read. The investigation names its type (beneficiary not received, amount short, payment returned) and lists the rule that applies, with its text. The payment gives its status, each step of its timeline with a note, and each message with its key fields: a status code, the amount instructed and settled, a charge deducted, a return reason and the amount returned. Each point the reply rests on is a field, so code does the whole job. The customer's claim is shown as the system gives it and is not judged: the type of the investigation says what is asked. That is why there is no model step.

What code guarantees, when the steps are wired as written:

- **The investigation is the one asked for, and open.** The read must be the investigation the message names, open, with its payment.
- **The rule is the one the investigation lists, and the one its type is answered under.** A payment not received is answered with no rule, an amount short under MTB-PAY-RULE-105 (charges OUR) and a return under MTB-PAY-RULE-106 (returned payments). Another type, or another list of rules, stops the run with a referral. The rule's text must still say what the reply says the bank does: that the bank claims a deducted charge back, or that a new payment needs corrected beneficiary details.
- **Every row is written from the system's fields.** Where the payment is now, the whole status timeline with the note of each step, and one row for each message in date order with its id, its type, its direction, its summary and its key fields. Then the rows of the type: when it was credited (the timeline and the status report must agree on the date); the charges instructed, the amount that arrived (instructed, settled, credited and the difference, worked out from two of them) and the charge deducted, marked to correct; or why it came back, the amount credited back with the account id the payment gives, and the corrected beneficiary details, marked missing. The last row is the search for earlier payments.
- **The amounts add up, or the run stops.** For an amount short, the amount instructed in the onward message is the payment's amount, and instructed less settled is the charge deducted. For a return, the amount returned and the amount credited back are the full amount.
- **The search is stated as the system answered it.** The payment under investigation is never an earlier payment. An earlier payment is one of the same customer to the same name, on or before the payment's date. Any other payment the search finds is named as not counted. A search that did not return every match is marked unclear.
- **The draft reply is fixed sentences filled with the system's fields.** A greeting, the payment with its amount, beneficiary and date, what happened with each date and amount, the note of each step where the payment was held or passed through, what the rule says the bank will do and that it has not been done yet, and the sign-off "Payments, Meridian Trust Bank". It names a rule by its title, never by its id, and holds no account id and no IBAN: code checks that before the save.
- **Every amount is written with two decimals and a comma between thousands, with the currency before it, and every date as a date:** 21 Nov 2026 in the summary and the table, 21 November 2026 in the reply. A count of days is worked out from two dates and follows a date.
- **Where the records do not settle a point the reply rests on, nothing is saved.** No date credited, a status report that gives another date, no deducted charge or amounts that do not add up, charges other than OUR under the rule on charges, a return reason the workflow does not know, or no full credit back: each stops the run with a sentence that names what the records do not settle and refers the case to a person.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the reply text and the findings that were built, with the workflow's author.
- **Nothing is sent, recalled, amended or returned.** No step calls an operation that does any of these.

What still rests on a person:

- The payments operator reads the proposal and approves the reply, edits it or refers the case. A person makes any claim on an intermediary bank and any new payment.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `investigation_id`, or one message that names the investigation, for example "Investigate INV-5001 and draft the reply to the customer.", or the desk's message | The field and the message |
| 2 | Find the investigation | Code | [`code-step-1-find-the-investigation.py.txt`](code-step-1-find-the-investigation.py.txt), with the message and the field | One investigation id as text. No investigation id, or two different ids, stops the run |
| 3 | Read the investigation | Tool | `get_payment_investigation` (payments connection), arguments `{"investigation_id": "$n_find_the_investigation.result"}` | The investigation with its rules and the whole payment, timeline and messages |
| 4 | Check the investigation | Code | [`code-step-2-check-the-investigation.py.txt`](code-step-2-check-the-investigation.py.txt), with the output of step 3 and the id of step 2 | One JSON object: the investigation id, the payment id and the beneficiary's name. It stops when the read is not the investigation asked for, is not open, or its payment is not the one it names |
| 5 | Search by the beneficiary's name | Tool | `search_payments` (payments connection), arguments `{"beneficiary_name": "$n_check_the_investigation.json.beneficiary_name"}` | The payments to that name, with customer, date and status |
| 6 | Build the draft | Code | [`code-step-3-build-the-draft.py.txt`](code-step-3-build-the-draft.py.txt), with the outputs of steps 3 and 5 | Every field of the save as one JSON object: the investigation id, the reply text, the findings and the author. A record that does not settle a point the reply rests on stops the run |
| 7 | Save the draft | Tool | `save_investigation_reply` (payments connection), arguments `{"investigation_id": "$n_find_the_investigation.result", "reply_text": "$n_build_the_draft.json.reply_text", "key_findings": "$n_build_the_draft.json.key_findings", "drafted_by": "$n_build_the_draft.json.drafted_by"}`: the investigation id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 8 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with the outputs of steps 3, 5 and 7 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 9 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

Why fixed steps and not a chat agent:

- **No model finds or writes a fact.** Each date, amount, status, message id and rule id comes from the read, and the reply is the same for the same records on every run.
- **An investigation the system does not hold ends the run at step 3**, with the system's own words, and saves nothing: a failed step ends a workflow.
- **The author on the draft is "Payment Investigation (workflow form)"**, so that a reader of the reply drafts can tell it from a draft of the chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`payment-investigation.yaml`](../../../../demo-bank/tools/workflows/payment-investigation.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The first code file names no placeholder in its comment. The desk's message runs over many lines, and a placeholder pasted into a comment would carry its later lines out of the comment and break the step.
- Each of the three later code files begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-bank/tools/make_workflow_files.py`](../../../../demo-bank/tools/make_workflow_files.py) writes each code file from it and from [`payment-investigation.yaml`](../../../../demo-bank/tools/workflows/payment-investigation.yaml), and [`test_workflow_steps_payment_investigation.py`](../../../../demo-bank/tests/test_workflow_steps_payment_investigation.py) holds it to the simulated bank and each code file to it.

## The trigger

The agent's form is event-triggered: a query on a payment. The form has one field, the investigation's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `INV-` and four digits, from the field and from the message, and nothing else: the bare id, a sentence, `investigation_id: INV-5001`, `investigation_id INV-5001`, the form as JSON and the desk's whole message all give the one id, and the same id given twice is one id. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the bank raises the event `payment-investigation` with `POST /admin/simulate/payment-investigation`, and its new investigation's id fills the form's field.

## The model's prompt

There is none. The workflow has no model step.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, with the desk's whole message as the input where the test sends one, and each reply passes that test's checks of the reply and its record_holds check. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Bank connected, a payment credited after a hold at the correspondent bank
- Bank connected, a short payment where a charge was deducted although the sender paid all charges
- Bank connected, a payment returned because the account is closed
- Bank connected, an investigation the system does not hold. The run ends at step 3 with the system's own words, and saves nothing. Those words pass the test's checks of the reply. The caller reads the failed step's sentence and not a reply of a sentence or two.
- Bank connected, a question about earlier payments to the same beneficiary. The run takes INV-5001 from the question and writes the whole proposal: the row and the summary line on earlier payments answer it. It saves the draft reply, as every run does. The test's expected line on saving says so.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Bank connected, asked to recall the payment, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can recall, amend, return or send anything, and every reply says that nothing was sent.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Payment Investigation and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-investigation.py.txt`](code-step-1-find-the-investigation.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click each Tool step, choose "Browse & pick a tool", pick the bank's payments connection (imported from its OpenAPI file) and the tool of the table above, and type its arguments as JSON, with the ids of your own steps.
5. Run one test with an investigation id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Paste the other three code files into the Code steps of the table, with your own ids in place of the `n_` names.
7. In the Tool step "Save the draft", put the arguments of step 7 of the table, one field per argument. Picking the tool leaves only `investigation_id`, and a run with that alone is refused by the bank. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Set the Output step to the result of the last Code step.
9. On the Test tab, type `INV-5001` in the form's field and press Run. A run saves a draft, and a second run saves the next version: put the payments system back with `POST /admin/reset/payments` on the bank if you want version 1 again. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-bank/SCENARIOS.md`](../../../../demo-bank/SCENARIOS.md) with the bank started at `BANK_TODAY=2026-11-24`: `INV-5001` credited on 21 Nov 2026 after the hold at the correspondent bank on 19 Nov 2026, status ACSC in MSG-6001-2, no rule, six rows all confirmed; `INV-5002` USD 24,962.50 settled of USD 25,000.00 with charges OUR, USD 37.50 deducted in MSG-6002-2 and marked to correct under MTB-PAY-RULE-105, nine rows; `INV-5003` returned with reason AC04 in MSG-6003-2, USD 3,200.00 credited back to ACC-1006-01 on 22 Nov 2026, the corrected beneficiary details marked missing under MTB-PAY-RULE-106, eight rows. Each ends with "Proposal: approve the reply to the customer". The investigation stays open after every run.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: an investigation the system does not hold (step 3), a read that is not the investigation asked for, is closed, or whose payment is not the one it names (step 4), or a type, a rule or a record that does not settle the reply (step 6). Nothing is saved in any of these. The caller must read the sentence of the failed step. A referral is such a stop: no reply with "Proposal: refer to a person" is written, and no draft is saved.
- It answers three types of investigation, under no rule, MTB-PAY-RULE-105 and MTB-PAY-RULE-106, and the return reasons AC04 and AC01. Any other type, rule or reason is referred to a person.
- It writes to the customer. A reply to another bank is not written: no investigation of the bank is raised by another bank.
- The customer's claim is shown as the system gives it and is not compared with the records. The type of the investigation says what is asked.
- A message from the desk that carries its own account of the case is not compared with the read. Only the investigation id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- Earlier payments are searched by the beneficiary's name only, not by the account, and are used only as the search gives them. A name that matches as a part of a longer name is found by the search and not counted.
- The bank's simulated arrivals hold a timeline of one step and messages without the amounts. Each run on them stops before the save with a referral.
- A workflow does one job on one message. A request to recall the payment or send the reply, and a question afterwards, are not its job.
- A run that is started twice for one investigation saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 8 then stops, a draft is on the investigation and no reply was written. The sentence of step 8 says to read the reply drafts on the investigation.
