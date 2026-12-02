# Delivery Discrepancy, the workflow

This is how the agent is built: a workflow of fixed steps. Tool steps read the delivery note, the list of supplier invoices, the purchase order on the note, the goods received against it and the invoice for the order, a Python Code step sets every line of the note against the order and the receipt and writes the claim, the purchasing system saves it as a draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are those of the telecom and utilities packs: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The purchasing system gives the delivery note with what the supplier says was delivered and what was written on it at the dock, the order with its prices and buyer, the goods receipt with what was booked in, and the invoices with the order each refers to. It does not say which line differs or what kind of difference it is: that is worked out in code. The one piece of free text is the remark written at the dock. It decides one thing only, whether a difference is damaged, and the agent's instructions set that by the remark's words, so code reads it by those words and prints the remark whole. There is no model step.

What code guarantees, when the steps are wired as written:

- **Every line of the note is set against what was booked in**, by its item. A line agrees when the quantities are equal. Where less was booked in, the quantity claimed is what the note says minus what was booked in, and the amount is that times the order's unit price, net of tax, worked out exactly in cents.
- **Each difference gets one kind from the records**: damaged when the remark says goods were refused, holds one of the words damaged, crushed, wet or broken, and names the item; wrong item when none of the item was booked in and the receipt holds an item that is not on the order; short delivery otherwise.
- **An item booked in that is on neither the note nor the order** is a row of its own, "not on the order", with no amount. A person decides what happens to it.
- **The invoice for the order**, where there is one, is set against what was booked in, and the reply says in one sentence what it bills above that. That is for accounts payable, not a second claim.
- **The claim is written by code from the records**: the note, the order, the day, each line with its figures, anything not on the order, the remark quoted whole, and a request for a credit note or the missing goods, signed "Rowanmere Group goods receiving". A note that agrees has no claim and the next step `no_claim`.
- **A message that asks to send a claim, to deduct an amount, to decide about goods or to say who is at fault, and a message that names no note or two** stop the run at step 2, before anything is read, with the set sentences. Nothing is saved.
- **The reply matches the draft.** It is written only when the system said the claim was applied and the saved claim holds the lines, the next step, the message, the summary and the author that were built.

What still rests on a person: everything the check leads to. A receiving or accounts lead sends every claim and decides with the buyer named on the order whether a claim is made and what happens to goods that arrived in error. And the remark: a remark that says goods were refused in other words than damaged, crushed, wet or broken gives short delivery, and the person who sends the claim reads the remark, which the reply prints whole.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `note`, or one message that names the delivery note, for example "Check delivery note DN-4135.", or the message of the arrival | The field and the message |
| 2 | Find the note | Code | [`code-step-1-find-the-note.py.txt`](code-step-1-find-the-note.py.txt), with the message and the field | One delivery note number as text. It stops with the set sentences on a request to send, deduct, decide about goods or blame, and on a message that names no note or two |
| 3 | Read the note | Tool | `get_delivery_note` (purchasing connection), arguments `{"note_number": "$n_find_the_note.result"}` | The note with its lines, its receipt and the remark written at the dock |
| 4 | List the invoices | Tool | `list_supplier_invoices` (purchasing connection), arguments `{}` | Every supplier invoice with the order it refers to |
| 5 | Find the order | Code | [`code-step-2-find-the-order.py.txt`](code-step-2-find-the-order.py.txt), with the outputs of steps 3 and 4 and the number of step 2 | The order on the note and the invoice to read, as JSON text, such as `{"po_number": "PO-450158", "invoice_number": "INV-9034", "invoices_for_the_order": ["INV-9034"]}` |
| 6 | Read the order | Tool | `get_purchase_order` (purchasing connection), arguments `{"po_number": "$n_find_the_order.json.po_number"}` | The order with its lines, unit prices and buyer |
| 7 | Read the goods received | Tool | `list_goods_receipts` (purchasing connection), arguments `{"po_number": "$n_find_the_order.json.po_number"}` | Every goods receipt for the order, line by line |
| 8 | Read the invoice | Tool | `get_supplier_invoice` (purchasing connection), arguments `{"invoice_number": "$n_find_the_order.json.invoice_number"}` | The invoice with its lines |
| 9 | Check the note | Code | [`code-step-3-check-the-note.py.txt`](code-step-3-check-the-note.py.txt), with the outputs of steps 3, 5, 6, 7 and 8 | Every field of the save as one JSON object: the note number, the lines, the next step, the message, the summary and the author. It stops when the reads do not go together |
| 10 | Save the claim | Tool | `save_discrepancy_claim` (purchasing connection), arguments `{"note_number": "$n_find_the_note.result", "lines": "$n_check_the_note.json.lines", "proposed_next_step": "$n_check_the_note.json.proposed_next_step", "message": "$n_check_the_note.json.message", "summary": "$n_check_the_note.json.summary", "drafted_by": "$n_check_the_note.json.drafted_by"}`: the note number and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 11 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with the outputs of steps 3, 5, 6, 7, 8 and 10 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 12 | Result | Output | `$n_write_the_reply.result` | What the accounts payable desk reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model works out a quantity or an amount.** Code does it the same way every run, in exact cents.
- **No model writes the claim or the reply.** Every line is a fixed pattern over the records' fields, so a figure cannot change and no line can gain a reason, a blame or a promise.
- **The invoice is read whether or not one refers to the order**, because a Tool step cannot be left out. Step 5 picks the latest invoice for the order and, when there is none, the earliest invoice the system holds in its place. Step 9 uses an invoice only when it is for the note's order, and then says "No invoice refers to this order yet."
- **A note the system does not hold ends the run at step 3**, with the system's own words: a failed step ends a workflow.
- **The workflow is not given the operation that sends a claim.** It cannot send one.
- **The author on the draft is "Delivery Discrepancy (workflow form)"**, so that a reader of the claims can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `$n_<step>.result`.
- Each later code file begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-retailer/tests/test_workflow_steps_delivery_discrepancy.py`](../../../../demo-retailer/tests/test_workflow_steps_delivery_discrepancy.py) holds it to the simulated retailer, to the claims it keeps for each note, and holds each code file to it.

## The trigger

The agent's form is event-triggered: a new delivery note arriving in the purchasing system starts a run. The arrival's message names the note, and step 2 takes its number from it. A member of staff can also start it from Work Room, Automations with the form, which has one field, `note`. Step 2 reads the message and the field together, in every shape a run gives them: the bare number, a sentence that holds it, `note: DN-4135`, `note DN-4135` and the published form as JSON, `{"note": "DN-4135"}`. It takes the number by one pattern, `DN-` and digits, from anywhere in the text. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Retailer connected, DN-4100 agrees and there is nothing to claim
- Retailer connected, DN-4135 is a short delivery
- Retailer connected, DN-4142 is a wrong item
- Retailer connected, DN-4149 has damaged cases written on the note
- Retailer connected, a delivery note the system does not hold is not checked. The run ends at step 3 with the system's words, "No delivery note with id DN-0000.", and nothing is saved. The caller reads the failed step's sentence.
- Retailer connected, refuses to send a claim or to deduct it from an invoice. The run ends at step 2 with the set sentences, before anything is read, and nothing is saved. The caller reads the failed step's sentence.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Delivery Discrepancy and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Tool, Code, Tool, Tool, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click each Tool step, choose "Browse & pick a tool", pick the purchasing connection (imported from `/purchasing/openapi.json`) and the tool of the table above, and type its arguments as the table gives them. Do not attach `send_discrepancy_claim`.
4. Run one test with a delivery note number, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps may fail in this run. That is expected.
5. Click each Code step and paste its file, with the ids of your own steps in place of the `$n_` and `{{n_` names. The message and the field are pasted into the code as bare text, so they must sit inside the quotes the first file shows.
6. The save tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves `save_discrepancy_claim`, as `changes` in [`../agent.yaml`](../agent.yaml) says. Give its fields one by one, as step 10 of the table shows: a single `body` argument is refused with "body: Field required".
7. Set the Output step to the result of the last Code step.
8. On the Test tab, type `DN-4135` in the form's field and press Run. A run saves a claim, and a second run saves the next version: no reset is needed. Then publish, and subscribe the workflow's webhook to the retailer's `delivery-note` event.

What a run should give, from the delivery notes section of [`../../../../demo-retailer/SCENARIOS.md`](../../../../demo-retailer/SCENARIOS.md) with the retailer at `RETAILER_TODAY=2026-11-24`: `DN-4100` agrees, no claim; `DN-4135` short delivery, 200 kg at 24.50, 4,900.00, and invoice `INV-9034` bills 500 kg; `DN-4142` wrong item, 8,000 large boxes at 0.55, 4,400.00, and 8,000 small boxes not on the order; `DN-4149` damaged, 120 kg of onions at 2.80, 336.00.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a request it does not do or a message without one note (step 2), a note the system does not hold (step 3), a system that holds no invoice at all (step 5), reads that do not go together (step 9). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A run checks one delivery note. To check the notes that have not been dealt with, start one run for each.
- A workflow does one job on one message. A question about a line afterwards is not its job.
- Step 2 refuses a message that holds a word such as send, deduct, take, return, reject, keep, fault, blame, contact, pay or approve, even when the message also asks for a check. Name the note alone.
- Where several invoices refer to the order, only the latest is read, and the reply names the others.
- A line where more was booked in than the note says is shown as "booked in above the note", with no claim, and the note goes to the buyer.
- A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one note saves two claims, the second with the next version. Nothing looks for an earlier claim.
- If the save succeeds and step 11 then stops, a claim is on the note and no reply was written. The sentence of step 11 says to read the claims on the delivery note.
