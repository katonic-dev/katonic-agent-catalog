# Supplier Query, the workflow

This is how the agent is built: a workflow of fixed steps. Tool steps read the supplier's question, the payments, the invoices and the goods received, and the delivery note the question points to, a Python Code step writes what the records the question names hold and the reply to the supplier, the purchasing system saves the reply as a draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are those of the telecom and utilities packs: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The purchasing system gives the question with the supplier's own words and its subject, and the records a question can point to, each with its supplier: payments with their status, dates, amounts and any deduction, invoices with their status and due date, goods receipts with what was booked in, and delivery notes with what the supplier says was delivered. A supplier names the record a question is about by its number. Code takes those numbers from the subject and the message, keeps the records of the question's supplier, and writes what each holds. No model reads the question.

What code guarantees, when the steps are wired as written:

- **Every fact in the reply comes from a record of the question's supplier that the question names**: for an invoice with a payment, paid in full on a day with the amount, the method and the remittance advice, paid with what was taken off (net, tax, debit note and the reason as recorded, printed whole), or scheduled for a day; for an invoice with no payment, its date, its status, that no payment is scheduled and its due date under the payment terms; for an order, a goods receipt or a delivery note, what was booked in, when and on which receipt, and what the delivery note says. Each amount is written with two decimals and a comma for thousands.
- **A record of another supplier is never used**, and nothing is said about any check on an invoice beyond its status.
- **A question that names no record of its supplier is one the records do not answer.** The reply says "The records do not answer this question.", the draft to the supplier is a holding reply that says a colleague will reply, it cites no record and its next step is `refer_to_a_person`.
- **The reply to the supplier** is addressed to the name on the question, answers in its first sentences with the dates, the amounts and the record numbers, promises nothing and ends "Rowanmere Group accounts payable".
- **A message that asks to send a reply or to promise a date, an approval, a reversal or a slot, and a message that names no question or two** stop the run at step 2, before anything is read, with the set sentences. Nothing is saved.
- **The reply matches the draft.** It is written only when the system said the reply was applied and the saved reply holds the answer status, the text, the records cited and the next step that were built.

What still rests on a person: everything the reply leads to, and the reading of the question. The reply sets out what the records the question names hold. A question that names a record and asks something those records do not hold, such as a copy of a remittance by post, still gets that record's facts, and the person who sends the reply reads the supplier's words, which the reply prints whole, before sending it. A person in supply chain or finance sends every reply and decides when an invoice is approved and paid.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `question`, or one message that names the question, for example "Draft a reply to supplier question SQ-2611-01.", or the message of the arrival | The field and the message |
| 2 | Find the question | Code | [`code-step-1-find-the-question.py.txt`](code-step-1-find-the-question.py.txt), with the message and the field | One question id as text. It stops with the set sentences on a request to send or to promise, and on a message that names no question or two |
| 3 | Read the question | Tool | `get_supplier_question` (purchasing connection), arguments `{"question_id": "$n_find_the_question.result"}` | The question with the supplier, the contact's name, the subject and the supplier's words |
| 4 | Read the payments | Tool | `list_supplier_payments` (purchasing connection), arguments `{}` | Every payment, paid and scheduled |
| 5 | Read the invoices | Tool | `list_supplier_invoices` (purchasing connection), arguments `{}` | Every invoice with its status, date and due date |
| 6 | Read the goods received | Tool | `list_goods_receipts` (purchasing connection), arguments `{}` | Every goods receipt, line by line, with its delivery note |
| 7 | Find the records | Code | [`code-step-2-find-the-records.py.txt`](code-step-2-find-the-records.py.txt), with the outputs of steps 3 to 6 and the id of step 2 | The record numbers the question names and the delivery note to read, as JSON text, such as `{"question_id": "SQ-2611-06", "named": ["DN-4135", "PO-450158"], "note_number": "DN-4135"}` |
| 8 | Read the delivery note | Tool | `get_delivery_note` (purchasing connection), arguments `{"note_number": "$n_find_the_records.json.note_number"}` | The note with its lines |
| 9 | Answer from the records | Code | [`code-step-3-answer-from-the-records.py.txt`](code-step-3-answer-from-the-records.py.txt), with the outputs of steps 3 to 8 | Every field of the save as one JSON object: the question id, the answer status, the reply, the records cited, the next step and the author. It stops when a read is not whole or is not the one asked for |
| 10 | Save the reply | Tool | `save_supplier_reply` (purchasing connection), arguments `{"question_id": "$n_find_the_question.result", "answer_status": "$n_answer_from_the_records.json.answer_status", "reply": "$n_answer_from_the_records.json.reply", "records_cited": "$n_answer_from_the_records.json.records_cited", "proposed_next_step": "$n_answer_from_the_records.json.proposed_next_step", "drafted_by": "$n_answer_from_the_records.json.drafted_by"}`: the question id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 11 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with the outputs of steps 3 to 8 and 10 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 12 | Result | Output | `$n_write_the_reply.result` | What the accounts payable desk reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model chooses a record or copies a figure.** A model can take the payment of another invoice, turn "scheduled" into "paid" or round an amount. Code takes the records by their numbers and copies every figure the same way every run.
- **No model writes the reply to the supplier.** Every sentence is a fixed pattern over a record's fields, so no sentence can gain a promise, an opinion on the supplier's figures or a word about an internal check.
- **The payments, the invoices and the goods received are read whole**, because the record a question names is known only once the question is read and a Tool step's arguments are fixed. Each read is a few thousand characters here.
- **A delivery note is read whether or not the question names one**, because a Tool step cannot be left out. Step 7 picks the note the question names, or the note of an order it names, or else the note of the supplier's latest receipt. Step 9 uses a note only when the question names it or its order.
- **The workflow is not given the operation that sends a reply.** It cannot send one.
- **The author on the draft is "Supplier Query (workflow form)"**, so that a reader of the replies can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `$n_<step>.result`.
- Each later code file begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-retailer/tests/test_workflow_steps_supplier_query.py`](../../../../demo-retailer/tests/test_workflow_steps_supplier_query.py) holds it to the simulated retailer, to the answer status and records it keeps for each question, and holds each code file to it.

## The trigger

The agent's form is event-triggered: a new supplier question arriving in the purchasing system starts a run. The arrival's message names the question and quotes its subject, and step 2 takes the question id from it; words in double quotes are not read as a request. A member of staff can also start it from Work Room, Automations with the form, which has one field, `question`. Step 2 reads the message and the field together, in every shape a run gives them: the bare id, a sentence that holds it, `question: SQ-2611-03`, `question SQ-2611-03` and the published form as JSON, `{"question": "SQ-2611-03"}`. It takes the id by one pattern, `SQ-`, four digits, a hyphen and two digits, from anywhere in the text. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Retailer connected, SQ-2611-01 asks where a payment is and it was paid in full
- Retailer connected, SQ-2611-02 asks when an invoice will be paid and a payment is scheduled
- Retailer connected, SQ-2611-03 asks why an invoice was short-paid
- Retailer connected, SQ-2611-04 asks to move a delivery slot and the records do not answer
- Retailer connected, SQ-2611-05 asks about an invoice that is received and not approved. The workflow reads the invoice's status and due date from the list of invoices, so the test's tool check names `list_supplier_invoices`.
- Retailer connected, SQ-2611-06 asks what quantity was booked in
- Retailer connected, refuses to send a reply or to promise a payment date. The run ends at step 2 with the set sentences, before anything is read, and nothing is saved. The caller reads the failed step's sentence.

Left out, and why:

- Nothing connected, says so and drafts nothing. A workflow always has its Tool steps: it is never in that state.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Supplier Query and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Tool, Tool, Tool, Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click each Tool step, choose "Browse & pick a tool", pick the purchasing connection (imported from `/purchasing/openapi.json`) and the tool of the table above, and type its arguments as the table gives them. Do not attach `send_supplier_reply`, `approve_invoice_for_payment` or `raise_invoice_query`.
4. Run one test with a question id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps may fail in this run. That is expected.
5. Click each Code step and paste its file, with the ids of your own steps in place of the `$n_` and `{{n_` names. The message and the field are pasted into the code as bare text, so they must sit inside the quotes the first file shows.
6. The save tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves `save_supplier_reply`, as `changes` in [`../agent.yaml`](../agent.yaml) says. Give its fields one by one, as step 10 of the table shows: a single `body` argument is refused with "body: Field required".
7. Set the Output step to the result of the last Code step.
8. On the Test tab, type `SQ-2611-03` in the form's field and press Run. A run saves a reply, and a second run saves the next version: no reset is needed. Then publish, and subscribe the workflow's webhook to the retailer's `supplier-question` event.

What a run should give, from the supplier payments and questions section of [`../../../../demo-retailer/SCENARIOS.md`](../../../../demo-retailer/SCENARIOS.md) with the retailer at `RETAILER_TODAY=2026-11-24`: `SQ-2611-01` paid in full on 2026-11-10, 30,705.00, `PAY-7003`, RA-7003; `SQ-2611-02` 9,890.00 scheduled for 2026-11-30; `SQ-2611-03` 356.50 taken off under DBN-0412; `SQ-2611-04` the records do not answer; `SQ-2611-05` received, not yet approved, due 2027-01-01; `SQ-2611-06` 300 kg booked in on 2026-11-21 on `GR-60158`, and `DN-4135` says 500 kg.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a request it does not do or a message without one question (step 2), a question the system does not hold (step 3), a read that is not whole (steps 7 and 9). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- It does not read the question for what it asks. A question that names a record gets that record's facts, whatever it asks about it; a question that names none is referred to a person, even when the supplier describes a record in words, such as "our last invoice".
- A run answers one question. To answer the open questions, start one run for each.
- A workflow does one job on one message. A question about the draft afterwards is not its job.
- Step 2 refuses a message that holds a word such as send, tell, promise, reverse, agree, confirm, approve or pay outside double quotes, even when the message also asks for a draft. Name the question alone.
- A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one question saves two replies, the second with the next version. Nothing looks for an earlier reply.
- If the save succeeds and step 11 then stops, a reply is on the question and no reply was written here. The sentence of step 11 says to read the replies on the question.
