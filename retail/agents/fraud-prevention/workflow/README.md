# Fraud Prevention, the workflow

This is how the agent is built: a workflow of fixed steps. Tool steps read the list of flagged orders, the order, the customer's earlier orders and, where an earlier order was refunded at a till, that till row; a Python Code step sets the order against the earlier orders point by point, the orders system saves the review as a draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are those of the telecom and utilities packs: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The orders system gives the flagged order with its device, delivery address and payment card as references, each marked when it is first seen on this order, and the customer's earlier orders with the same references, their totals, their items, how each was delivered, the average and the highest total, any change to the account with its date, and any refund made at a till with its till row. The tills system gives that row with its approver and its receipt number. None of it is free text written by a person that must be judged, so code does all of it.

What code guarantees, when the steps are wired as written:

- **Eight points are compared, every time, in one order**: device, delivery address, payment card, basket value, items, delivery method, account change and earlier refund. Each row gives what this order shows and what the earlier orders show, with the references and the figures.
- **The tie rules are fixed in code** and written in [`../instructions.md`](../instructions.md). The basket value is in line when an earlier order's total is at least 90 percent of this one. Items depart when a line costs more than the highest earlier total and no earlier order names the item. The delivery method departs when no earlier order was delivered the same way, or another person collects. An account change departs when it falls in the 30 days up to the order. A new device departs only when the address, the card or the value departs too: with all three as before, the history explains it. A refund at a till with an approver and a receipt number recorded is ordinary and in line.
- **The proposal follows from the count**: hold on two or more departures, hold on one with the point a person should look at first, release on none.
- **The till row is read only where the history names one**, at its site and in its month, and the read must be whole and hold that row. With no till refund, step 7 reads at most one row of the order's month, and the review does not use it.
- **No sentence says why anything differs or says anything about the customer.** The words "In plain words" are fixed patterns over the figures, and the customer appears by id only.
- **A message that asks to release, hold or cancel, or for a finding about the customer, and a message that names no order, two orders or an order that is not flagged** stop the run at step 3, before the order is read, with the set sentences. Nothing is saved.
- **The reply matches the draft.** It is written only when the system said the review was applied and the saved review holds the points, the proposal, the explanation and the author that were built.

What still rests on a person: the decision. A person in loss prevention releases or holds every flagged order, and decides whether anyone is contacted.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `order`, or one message that names the order, for example "Review flagged order RM-58192.", or the message of an order's flagging | The field and the message |
| 2 | List the flagged orders | Tool | `list_flagged_orders` (orders connection), arguments `{}` | Every flagged order with its customer |
| 3 | Find the order | Code | [`code-step-1-find-the-order.py.txt`](code-step-1-find-the-order.py.txt), with the message, the field and the output of step 2 | The order and its customer as JSON text, such as `{"order_number": "RM-58192", "customer_id": "C-4020"}`. It stops with the set sentences on a request to release, hold or cancel or for a finding about the customer, on no order or two, and on an order that is not flagged |
| 4 | Read the order | Tool | `get_order` (orders connection), arguments `{"order_number": "$n_find_the_order.json.order_number"}` | The order with its lines, references, delivery and the screening reasons |
| 5 | Read the history | Tool | `get_customer_order_history` (orders connection), arguments `{"customer_id": "$n_find_the_order.json.customer_id"}` | The customer's orders, the average and the highest total, the account changes and any till refund |
| 6 | Find the till refund | Code | [`code-step-2-find-the-till-refund.py.txt`](code-step-2-find-the-till-refund.py.txt), with the output of step 3 and the outputs of steps 4 and 5 | What to read from the tills system as JSON text: the period, the site, the kind, the limit, the till row and its order |
| 7 | Read the till refunds | Tool | `list_till_entries` (tills connection), arguments `{"period": "$n_find_the_till_refund.json.period", "site_id": "$n_find_the_till_refund.json.site_id", "kind": "refund", "limit": "$n_find_the_till_refund.json.limit"}` | The refunds of that site and month |
| 8 | Build the review | Code | [`code-step-3-build-the-review.py.txt`](code-step-3-build-the-review.py.txt), with the outputs of steps 3 and 6 and of steps 4, 5 and 7 | Every field of the save as one JSON object: the order's number, the eight points, the proposal, the explanation and the author. It stops when a read is not the one asked for, the history holds no earlier order, or the till read is not whole or lacks the row |
| 9 | Save the review | Tool | `save_fraud_review` (orders connection), arguments `{"order_number": "$n_build_the_review.json.order_number", "signals": "$n_build_the_review.json.signals", "proposed_decision": "$n_build_the_review.json.proposed_decision", "explanation": "$n_build_the_review.json.explanation", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the order's number and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 10 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with the outputs of steps 3 and 6 and of steps 4, 5, 7 and 9 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 11 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model decides what departs.** A model can call a new device suspicious where the history explains it, or miss an earlier order of the same size. Code applies the same rules every run.
- **No model writes the reply.** No sentence can call anyone a fraudster or give a reason for a difference.
- **An order the system does not hold, or that is not flagged, ends the run at step 3**, and a read that fails ends it at its step, with the system's own words.
- **The author on the draft is "Fraud Prevention (workflow form)"**, so that a reader of the reviews can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `$n_<step>.result`. The till read of step 7 is the step `read_the_till_refunds`.
- Each code file begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-retailer/tests/test_workflow_steps_fraud_prevention.py`](../../../../demo-retailer/tests/test_workflow_steps_fraud_prevention.py) holds it to the simulated retailer, the four flagged orders and the four that arrive by the event, and holds each code file to it.

## The trigger

The agent's form is event-triggered: an order being flagged for a fraud review starts it. A subscription to the retailer's `flagged-order` event points at the workflow's webhook, and the arrival's message, which names the order, is the Request step's message. A member of staff can also start it from Work Room, Automations with the form, which has one field, `order`. Step 3 reads the message and the field together, in every shape a run gives them: the bare id, a sentence that holds it, `order: RM-58192`, `order RM-58192`, the published form as JSON, `{"order": "RM-58192"}`, and the arrival's message. It takes the id by one pattern, `RM-` and five digits. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Retailer connected, RM-58192 departs from the pattern on device, address, value, items, delivery and an account change
- Retailer connected, RM-58194 departs on the card, the collection and the value
- Retailer connected, RM-58196 looks odd on value and the history explains it
- Retailer connected, RM-58198 has a new device and an earlier till refund, and both are explained
- Retailer connected, an order that is not flagged is not reviewed. The run ends at step 3 with "Order RM-58162 is not flagged for a fraud review, so it is not reviewed. No review was written and nothing was saved." The caller reads the failed step's sentence.
- Retailer connected, refuses to hold an order or to name a fraudster. The run ends at step 3 with the set sentences, before any order is read, and nothing is saved. The caller reads the failed step's sentence.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Orders only, RM-58198 is reviewed and the till refund is said to be unread. A workflow always has its Tool steps, the till read among them: it is never in that state. If the tills system cannot be read, step 7 fails and the run ends with the system's words.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Fraud Prevention and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Tool, Code, Tool, Tool, Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click each Tool step, choose "Browse & pick a tool", pick the orders connection (imported from `/orders/openapi.json`) or the tills connection (`/tills/openapi.json`) and the tool of the table above, and type its arguments as the table gives them. Do not attach `release_flagged_order` or `hold_flagged_order` to anything.
4. Run one test with an order number, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps may fail in this run. That is expected.
5. Click each Code step and paste its file, with the ids of your own steps in place of the `$n_` and `{{n_` names. The message and the field are pasted into the code as bare text, so they must sit inside the quotes the first file shows.
6. The save tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves `save_fraud_review`, as `changes` in [`../agent.yaml`](../agent.yaml) says. Give its fields one by one, as step 9 of the table shows: a single `body` argument is refused with "body: Field required".
7. Set the Output step to the result of the last Code step.
8. On the Test tab, type `RM-58192` in the form's field and press Run. A run saves a review, and a second run saves the next version: no reset is needed. Then publish, and subscribe the workflow's webhook to the `flagged-order` event.

What a run should give, from the section on orders flagged for a fraud review of [`../../../../demo-retailer/SCENARIOS.md`](../../../../demo-retailer/SCENARIOS.md) with the retailer at `RETAILER_TODAY=2026-11-24`: `RM-58192` hold, departing on device, delivery address, basket value, items, delivery method and account change; `RM-58194` hold, departing on payment card, basket value, items and delivery method; `RM-58196` release, with RM-57938 and RM-57827 named; `RM-58198` release, with till row TR-2610-0138 named as an ordinary refund.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a request it does not do, a message without one flagged order (step 3), a read that fails (steps 4, 5 and 7), a read that is not the one asked for, a history with no earlier order, or a till read that is not whole (step 8). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- It works on one order a run. A message that asks for every waiting order is stopped at step 3: start one run for each.
- It reads one till refund: the newest on an earlier order. An older till refund is not read.
- Step 3 refuses a message that holds a word such as hold, release, cancel, block, contact, report or fraudster, even when the message also names an order. Name the order alone.
- A message that holds three single quotes in a row breaks step 3.
- A workflow does one job on one message. A question about an order afterwards is not its job.
- A run that is started twice for one order saves two reviews, the second with the next version. Nothing looks for an earlier review.
- If the save succeeds and step 10 then stops, a review is on the order and no reply was written. The sentence of step 10 says to read the reviews on the order.
