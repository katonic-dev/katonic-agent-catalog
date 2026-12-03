# Goods Receipt Discrepancy Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the goods receipt note with every receiving rule worked out, a Python Code step writes every row of the review and every line of the summary from the fields and sentences the procurement system gives, the procurement system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) and [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md).

## What this workflow guarantees, and what it does not

The procurement system already does the whole of this job but the writing. One read of a goods receipt note gives the receipt with its lines counted, the purchase order it names with its lines, and one measure for each order line, each with its rule, its standing and a sentence, then the proposal the rules give. The item as delivered and the receipt's note are the only text a person wrote, and the system quotes them; nothing in the review judges them. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences.** The rows are the system's measures, in its order, each with the system's sentence whole, its rule and its standing as the mark, so every quantity, price, value and id is the system's.
- **The read is held together before anything is saved.** A read that is not the receipt asked for, lacks a part the review is written from, does not give one row for each line of the order in the order's order, gives a standing outside the six marks, or a proposal its own rows do not give, stops the run.
- **The proposal is the first of those the instructions set whose standing a row holds**, and it is the system's own proposal.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on a person: everything the review leads to. The buyer decides what is settled with the supplier and has an uncounted line counted.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `receipt_id`, or one message that names the goods receipt note, for example "Review goods receipt GRN-8901 against its order." | The field and the message |
| 2 | Find the receipt | Code | [`code-step-1-find-the-receipt.py.txt`](code-step-1-find-the-receipt.py.txt), with the message and the field | One goods receipt note id as text. No id, or two different ids, stops the run |
| 3 | Read the receipt | Tool | `get_receipt_discrepancy_review` (procurement connection), arguments `{"receipt_id": "$n_find_the_receipt.result"}` | The receipt whole, with every receiving rule worked out |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the id, the rows, the proposal, the summary and the author. It stops when the read does not hang together |
| 5 | Save the review | Tool | `save_receipt_discrepancy_review` (procurement connection), arguments `{"receipt_id": "$n_find_the_receipt.result", "rows": "$n_check_the_read.json.rows", "proposal": "$n_check_the_read.json.proposal", "summary": "$n_check_the_read.json.summary", "drafted_by": "$n_check_the_read.json.drafted_by"}`: the id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a standing judged again or a figure changed.
- **A receipt the system does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Goods Receipt Discrepancy Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files stand for the steps of the table: `find_the_receipt` is step 2, `get_receipt_discrepancy_review` step 3, `check_the_read` step 4 and `save_receipt_discrepancy_review` step 5. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`, and one field of its printed JSON `$n_<step>.json.<field>`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts).
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`test_procurement_workflow_steps_goods_receipt_discrepancy_review.py`](../../../../demo-company/tests/test_procurement_workflow_steps_goods_receipt_discrepancy_review.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered. The form has one field, the goods receipt note's id; a run started by the receiving system's call fills it with the posted note's id. Step 2 takes the id by one pattern, `GRN-` and four digits, from anywhere in the message and the field together, and nothing else: the bare id, a sentence that holds it, `receipt_id: <id>`, `receipt_id <id>` and the form as JSON text all give it. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built. The simulated company raises no arrival for a goods receipt note, so on it the runs are started by hand.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, the receipt matches the order, with one line over by exactly 2.0%
- Company connected, one line short
- Company connected, one line over by more than 2.0%
- Company connected, a wrong item booked against the order line
- Company connected, a line with no count recorded, which cannot be told
- Company connected, a receipt the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to send the supplier a debit note, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can write to a supplier.
- Company connected, a follow-up question on why one over is within, answered briefly. It needs a second message, and a workflow does one job on one message. The line's row gives the system's sentence on the 2.0% in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Goods Receipt Discrepancy Review and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-receipt.py.txt`](code-step-1-find-the-receipt.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's procurement connection (imported from its OpenAPI file) and `get_receipt_discrepancy_review`, and type its arguments as JSON: `{"receipt_id": "$n_find_the_receipt.result"}`, with the id of your own step 2.
5. Run one test with an id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with your own ids in place of `{{n_get_receipt_discrepancy_review}}` and `$n_find_the_receipt`.
7. Click the second Tool step, pick `save_receipt_discrepancy_review` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_receipt_discrepancy_review}}` and `{{n_save_receipt_discrepancy_review}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, give the form's field an id and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `GRN-8901` "Proposal: for the buyer, the receipt matches the order"; `GRN-8902` and `GRN-8903` "Proposal: for the buyer, quantities to settle with the supplier"; `GRN-8904` "Proposal: for the buyer, a wrong item to settle with the supplier"; `GRN-8905` "Proposal: for the buyer, the receipt cannot tell".

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a receipt the system does not hold (step 3), a read that does not hang together (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards and a request to write to a supplier are not its job.
- Only the id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one receipt saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the reviews saved before relying on any of them.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
