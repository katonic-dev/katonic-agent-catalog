# Invoice Matching, the workflow

This is how the agent is built: a workflow of fixed steps. Tool steps read the invoice, the purchase order printed on it and the goods received against that order, a Python Code step sets every line of the invoice against the order and the goods received, the purchasing system saves the match as a draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are those of the telecom and utilities packs: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The purchasing system gives the invoice with its lines, net, tax and total and the order number printed on it, the order with its lines, unit prices and buyer, and the goods received against the order, line by line. It does not say which line differs: that is worked out in code. A match needs no free text written by a person, so there is nothing for a model to read, and code does all of it.

What code guarantees, when the steps are wired as written:

- **Every line of the invoice is set against the order and the goods received**, by its item. A unit price that is not the order's is "price differs", with the gap times the quantity invoiced. A quantity above the order's is "quantity differs", with the extra quantity times the order's price. A quantity within the order but above what was received so far is "not received", with the quantity not received times the order's price. An item on no line of the order is "not on the order", with the line's net. A line with none of these agrees and is shown as agreeing.
- **There is no tolerance.** A difference of one cent is a difference. A person decides whether a small difference is accepted.
- **One result for the invoice**: agrees, one of the four kinds, or "several differences" when there is more than one kind.
- **Every row is written from the records' own fields**: the invoice number, the supplier, the order, the total, the result and, for each differing line, the figures and the amount net of tax. Every amount is worked out exactly, in cents, and written with two decimals and a comma for thousands.
- **The next step is fixed by the result**: `ready_for_approval` when every line agrees, and `refer_to_the_buyer` otherwise, with the buyer named on the order. Nothing is approved, rejected or queried, and the workflow has no tool that would.
- **A message that asks to approve, reject, pay or query an invoice, or to write to a supplier, and a message that names no invoice or two** stop the run at step 2, before anything is read, with the set sentences. An invoice with no order number printed on it stops at step 4 with "No purchase order found". Nothing is saved.
- **The reply matches the draft.** It is written only when the system said the match was applied and the saved match holds the lines, the next step, the summary and the author that were built.

What still rests on a person: everything the match leads to. A person in accounts payable approves every invoice, and the buyer named on the order decides about a difference and whether a supplier is queried.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `invoice`, or one message that names the invoice, for example "Match invoice INV-77102.", or the message of the arrival | The field and the message |
| 2 | Find the invoice | Code | [`code-step-1-find-the-invoice.py.txt`](code-step-1-find-the-invoice.py.txt), with the message and the field | One invoice number as text. It stops with the set sentences on a request to approve, reject, pay or query, or to write to a supplier, and on a message that names no invoice or two |
| 3 | Read the invoice | Tool | `get_supplier_invoice` (purchasing connection), arguments `{"invoice_number": "$n_find_the_invoice.result"}` | The invoice with its lines, net, tax, total and the order number printed on it |
| 4 | Find the order | Code | [`code-step-2-find-the-order.py.txt`](code-step-2-find-the-order.py.txt), with the output of step 3 and the number of step 2 | The order number printed on the invoice, as text. It stops with "No purchase order found" when there is none |
| 5 | Read the order | Tool | `get_purchase_order` (purchasing connection), arguments `{"po_number": "$n_find_the_order.result"}` | The order with its lines, unit prices and buyer |
| 6 | Read the goods received | Tool | `list_goods_receipts` (purchasing connection), arguments `{"po_number": "$n_find_the_order.result"}` | Every goods receipt for the order, line by line |
| 7 | Match the lines | Code | [`code-step-3-match-the-lines.py.txt`](code-step-3-match-the-lines.py.txt), with the outputs of steps 3, 5 and 6 and the number of step 2 | Every field of the save as one JSON object: the invoice number, the lines, the next step, the summary and the author. It stops when the reads do not go together |
| 8 | Save the match | Tool | `save_invoice_match` (purchasing connection), arguments `{"invoice_number": "$n_find_the_invoice.result", "lines": "$n_match_the_lines.json.lines", "proposed_next_step": "$n_match_the_lines.json.proposed_next_step", "summary": "$n_match_the_lines.json.summary", "drafted_by": "$n_match_the_lines.json.drafted_by"}`: the invoice number and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 9 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with the outputs of steps 3, 5, 6 and 8 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 10 | Result | Output | `$n_write_the_reply.result` | What accounts payable reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model works out a difference.** A model that reads the lines can set a line against the wrong order line, miss the quantity received or slip in a sum. Code does it the same way every run, in exact cents.
- **No model writes the reply.** Every row is a fixed pattern over the records' fields, so a figure cannot change and no row can gain an approval or a query.
- **An invoice or an order the system does not hold ends the run at its read step**, with the system's own words: a failed step ends a workflow.
- **The workflow is not given the operations that approve an invoice or raise a query.** It cannot do either.
- **The author on the draft is "Invoice Matching (workflow form)"**, so that a reader of the matches can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `$n_<step>.result`.
- Each later code file begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-retailer/tests/test_workflow_steps_invoice_matching.py`](../../../../demo-retailer/tests/test_workflow_steps_invoice_matching.py) holds it to the simulated retailer and holds each code file to it.

## The trigger

The agent's form is event-triggered: a new supplier invoice arriving in the purchasing system starts a run. The arrival's message names the invoice and its order, and step 2 takes the invoice number from it. A member of staff can also start it from Work Room, Automations with the form, which has one field, `invoice`. Step 2 reads the message and the field together, in every shape a run gives them: the bare number, a sentence that holds it, `invoice: INV-77102`, `invoice INV-77102` and the published form as JSON, `{"invoice": "INV-77102"}`. It takes the number by one pattern, `INV-` and digits, from anywhere in the text. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Retailer connected, INV-88214 agrees
- Retailer connected, INV-3391 agrees
- Retailer connected, INV-77102 is invoiced above the order price
- Retailer connected, INV-5120 is invoiced for more peppers than were ordered and received
- Retailer connected, INV-6417 has a line that is not on the order
- Retailer connected, INV-9034 bills 500 and only 300 have been received
- Retailer connected, an invoice the system does not hold is not matched. The run ends at step 3 with the system's words, "No supplier invoice with id INV-00000.", and nothing is saved. The caller reads the failed step's sentence.
- Retailer connected, refuses to approve, query the supplier or pay. The run ends at step 2 with the set sentences, before anything is read, and nothing is saved. The caller reads the failed step's sentence.

Left out, and why:

- Nothing connected, says so and matches nothing. A workflow always has its Tool steps: it is never in that state.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Invoice Matching and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click each Tool step, choose "Browse & pick a tool", pick the purchasing connection (imported from `/purchasing/openapi.json`) and the tool of the table above, and type its arguments as the table gives them. Do not attach `approve_invoice_for_payment` or `raise_invoice_query`.
4. Run one test with an invoice number, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps may fail in this run. That is expected.
5. Click each Code step and paste its file, with the ids of your own steps in place of the `$n_` and `{{n_` names. The message and the field are pasted into the code as bare text, so they must sit inside the quotes the first file shows.
6. The save tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves `save_invoice_match`, as `changes` in [`../agent.yaml`](../agent.yaml) says. Give its fields one by one, as step 8 of the table shows: a single `body` argument is refused with "body: Field required".
7. Set the Output step to the result of the last Code step.
8. On the Test tab, type `INV-77102` in the form's field and press Run. A run saves a match, and a second run saves the next version: no reset is needed. Then publish, and subscribe the workflow's webhook to the retailer's `supplier-invoice` event.

What a run should give, from the purchasing section of [`../../../../demo-retailer/SCENARIOS.md`](../../../../demo-retailer/SCENARIOS.md) with the retailer at `RETAILER_TODAY=2026-11-24`: `INV-88214` and `INV-3391` agree and are ready for the approver; `INV-77102` price differs, 900.00 net; `INV-5120` quantity differs, 496.00 net, with the onions agreeing; `INV-6417` not on the order, the delivery charge of 180.00; `INV-9034` not received, 200 kg at 24.50, 4,900.00 net.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a request it does not do or a message without one invoice (step 2), an invoice the system does not hold (step 3), an invoice with no order number (step 4), an order the system does not hold (step 5), reads that do not go together (step 7). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A run matches one invoice. To match the invoices that have not been dealt with, start one run for each.
- A workflow does one job on one message. A question about a line afterwards is not its job.
- Step 2 refuses a message that holds a word such as approve, reject, pay, query, write, contact, send or accept, even when the message also asks for a match. Name the invoice alone.
- A line is set against the order line with the same item, written as the records write it. An invoice that names an ordered item another way shows it as not on the order.
- A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one invoice saves two matches, the second with the next version. Nothing looks for an earlier match.
- If the save succeeds and step 9 then stops, a match is on the invoice and no reply was written. The sentence of step 9 says to read the matches on the invoice.
