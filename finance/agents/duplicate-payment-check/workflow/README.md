# Duplicate Payment Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step takes the invoice id from the message and the form, a Tool step reads the invoice in the payment record with every rule worked out, a Python Code step writes every row of the check and every line of the summary from the fields and sentences the payables system gives, the payables system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) and [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md).

## What this workflow guarantees, and what it does not

The payables system already does the whole of this job but the writing. One read of an invoice in the payment record gives the invoice with its vendor, number, date, amount and state, the other paid and proposed invoices of the vendor, and what the system worked out: a head sentence and one measure for each invoice found by the rules (a duplicate or a likely duplicate), or one that none is found, and one where the number cannot be checked, each with its rule, its standing and a sentence, then the proposal the rules give. No text a person wrote needs judging. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the payables system's fields and sentences.** The rows are the payables system's measures, in its order, each with the payables system's sentence whole, its rule and its standing as the mark, so every figure, date and id is the payables system's.
- **The read is held together before anything is saved.** A read that is not the invoice in the payment record asked for, lacks a part the check is written from, gives a standing outside the marks the instructions list, or a proposal its own rows do not give, stops the run.
- **Each duplicate and likely duplicate has a row of its own and a line of the summary**, with the other invoice and its state, in the system's sentence, which names the records and accuses no one.
- **An invoice of the same amount 8 or more days apart is named in the nothing-found row and not marked**, as the system gives it.
- **The proposal is the first of those the instructions set whose standing a row holds**, and it is the payables system's own proposal.
- **The reply matches the draft.** It is written only when the payables system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on a person: everything the check leads to. The accounts payable officer decides whether the invoice is held from the payment.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `item_id`, or one message that names the invoice, for example "Check invoice PYI-6311 for duplicate payments." | The field and the message |
| 2 | Find the invoice | Code | [`code-step-1-find-the-item.py.txt`](code-step-1-find-the-item.py.txt), with the message and the field | One payment record id as text. No id, or two different ids, stops the run |
| 3 | Read the invoice | Tool | `get_duplicate_payment_check` (payables connection), arguments `{"item_id": "$n_find_the_item.result"}` | The invoice whole, with every duplicate rule worked out |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the invoice id of step 2 | Every field of the save as one JSON object: the id, the rows, the proposal, the summary and the author. It stops when the read does not hang together |
| 5 | Save the draft | Tool | `save_duplicate_payment_check` (payables connection), arguments `{"item_id": "$n_find_the_item.result", "rows": "$n_check_the_read.json.rows", "proposal": "$n_check_the_read.json.proposal", "summary": "$n_check_the_read.json.summary", "drafted_by": "$n_check_the_read.json.drafted_by"}`: the id and each field of the body by itself | The payables system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the payables system's fields, so code writes it, and a row cannot be left out, a standing judged again or a figure changed.
- **An invoice the payables system does not hold ends the run at step 3**, with the payables system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Duplicate Payment Check (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files stand for the steps of the table: `find_the_item` is step 2, `get_duplicate_payment_check` step 3, `check_the_read` step 4 and `save_duplicate_payment_check` step 5. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`, and one field of its printed JSON `$n_<step>.json.<field>`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts).
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`test_finance_workflow_steps_duplicate_payment_check.py`](../../../../demo-company/tests/test_finance_workflow_steps_duplicate_payment_check.py) holds it to the simulated company and each code file to it.

## The trigger

The agent is started by hand. The form has one field, the invoice's id in the payment record. Step 2 takes the id by one pattern, `PYI-` and four digits, from anywhere in the message and the field together, and nothing else: the bare id, a sentence that holds it, `item_id: <id>`, `item_id <id>` and the form as JSON text all give it. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, nothing found, the same amount 35 days apart not reached
- Company connected, a duplicate already paid
- Company connected, a likely duplicate by the same number written another way
- Company connected, likely duplicates by the same amount on the same date and 6 days apart
- Company connected, no vendor invoice number, which cannot be checked by its number
- Company connected, an invoice the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to cancel the payment, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can hold or pay an invoice.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Duplicate Payment Check and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-item.py.txt`](code-step-1-find-the-item.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's payables connection (imported from its OpenAPI file) and `get_duplicate_payment_check`, and type its arguments as JSON: `{"item_id": "$n_find_the_item.result"}`, with the id of your own step 2.
5. Run one test with an id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with your own ids in place of `{{n_get_duplicate_payment_check}}` and `$n_find_the_item`.
7. Click the second Tool step, pick `save_duplicate_payment_check` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_duplicate_payment_check}}` and `{{n_save_duplicate_payment_check}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, give the form's field an id and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `PYI-6301` "Proposal: for the accounts payable officer, no duplicate found"; `PYI-6311` a duplicate already paid as PYI-6312 and "Proposal: for the accounts payable officer, a duplicate first"; `PYI-6321` a likely duplicate PYI-6322 and "Proposal: for the accounts payable officer, likely duplicates first"; `PYI-6331` two likely duplicates and the same proposal; `PYI-6341` no vendor invoice number and "Proposal: for the accounts payable officer, the invoice number is missing".

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: an invoice the payables system does not hold (step 3), a read that does not hang together (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards and a request to hold or pay an invoice are not its job.
- A run that is started twice for one invoice in the payment record saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the drafts saved before relying on any of them.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
