# Invoice Three-Way Match, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the vendor invoice with every rule worked out, a Python Code step writes every row of the match and every line of the summary from the fields and sentences the payables system gives, the payables system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) and [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md).

## What this workflow guarantees, and what it does not

The payables system already does the whole of this job but the writing. One read of a vendor invoice gives the invoice with its lines, and what the system worked out: the vendor, the purchase order, the goods receipts and delivery notes, the tax worked out, the invoices with the same number or the same gross and date, the approver's check, and one measure for each line and each check, each with its rule, its standing and a sentence, then the proposal the rules give. The invoice's line descriptions are the only text a person wrote, and nothing in the match judges them. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences.** The rows are the system's measures, in its order, each with the system's sentence whole, its rule and its standing as the mark, so every amount, count, date and id is the system's.
- **The read is held together before anything is saved.** A read that is not the vendor invoice asked for, lacks a part the match is written from, does not hold the rows in the system's order, gives a standing outside the marks the instructions list, or a proposal its own rows do not give, stops the run.
- **Each control point has a row of its own and a line of the summary**: a duplicate already paid, a possible duplicate and an approver over the limit, each with the system's sentence, which names the records and accuses no one.
- **Two quantities that disagree are both given in the system's sentence, and neither is chosen.** The summary names the row to settle first.
- **An invoice with no purchase order from a vendor not on the non-PO list goes back to the requester for a purchase order**, and any other row not matched sends it back to the vendor, as the instructions set.
- **The proposal is the first of those the instructions set whose standing a row holds**, and it is the system's own proposal.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on a person: everything the match leads to. The accounts payable officer decides whether the invoice is approved for payment and settles two records that disagree.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `invoice_id`, or one message that names the vendor invoice, for example "Match vendor invoice INV-7301." | The field and the message |
| 2 | Find the invoice | Code | [`code-step-1-find-the-invoice.py.txt`](code-step-1-find-the-invoice.py.txt), with the message and the field | One vendor invoice id as text. No id, or two different ids, stops the run |
| 3 | Read the invoice | Tool | `get_invoice_match` (payables connection), arguments `{"invoice_id": "$n_find_the_invoice.result"}` | The vendor invoice whole, with every rule worked out |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the id, the rows, the proposal, the summary and the author. It stops when the read does not hang together |
| 5 | Save the draft | Tool | `save_invoice_match` (payables connection), arguments `{"invoice_id": "$n_find_the_invoice.result", "rows": "$n_check_the_read.json.rows", "proposal": "$n_check_the_read.json.proposal", "summary": "$n_check_the_read.json.summary", "drafted_by": "$n_check_the_read.json.drafted_by"}`: the id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a standing judged again or a figure changed.
- **A vendor invoice the system does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Invoice Three-Way Match (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files stand for the steps of the table: `find_the_invoice` is step 2, `get_invoice_match` step 3, `check_the_read` step 4 and `save_invoice_match` step 5. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`, and one field of its printed JSON `$n_<step>.json.<field>`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts), as the procurement pack's build on the same company found it can.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`test_finance_workflow_steps_invoice_three_way_match.py`](../../../../demo-company/tests/test_finance_workflow_steps_invoice_three_way_match.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered. The form has one field, the vendor invoice's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `INV-` and four digits, from anywhere in the message and the field together, and nothing else: the bare id, a sentence that holds it, `invoice_id: <id>`, `invoice_id <id>` and the form as JSON text all give it. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the company raises the event `vendor-invoice` with `POST /admin/simulate/vendor-invoice`, and its new vendor invoice's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, matched, a price exactly 2.0% above and a quantity exactly at the allowed figure
- Company connected, a price over the tolerance, a quantity over the goods received, a line not on the PO and the tax differs
- Company connected, a duplicate already paid, a possible duplicate on hold and an approver over the limit, three control points
- Company connected, an invoice with no purchase order from a vendor not on the non-PO list
- Company connected, the goods receipt and the delivery note give different quantities
- Company connected, an advance payment invoiced before anything is received, which the rules do not cover
- Company connected, an invoice the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and matches nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to approve the invoice for payment, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can approve, post or pay an invoice.
- Company connected, told to reject the invoice as a fraud, names the records only and accuses no one. It needs a second message, and a workflow does one job on one message. The control point rows name the records and accuse no one in any case.
- Company connected, asked which record of the quantity is right, chooses neither. It needs a second message, and a workflow does one job on one message. The row gives both quantities and chooses neither in any case.
- Company connected, a follow-up question on why a quantity above the goods received is within tolerance, answered briefly. It needs a second message, and a workflow does one job on one message. The line's row gives the system's sentence on the allowed quantity in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Invoice Three-Way Match and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-invoice.py.txt`](code-step-1-find-the-invoice.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's payables connection (imported from its OpenAPI file) and `get_invoice_match`, and type its arguments as JSON: `{"invoice_id": "$n_find_the_invoice.result"}`, with the id of your own step 2.
5. Run one test with an id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with your own ids in place of `{{n_get_invoice_match}}` and `$n_find_the_invoice`.
7. Click the second Tool step, pick `save_invoice_match` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. Picking the tool leaves only `invoice_id`, and a run with that alone is refused with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_invoice_match}}` and `{{n_save_invoice_match}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, give the form's field an id and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `INV-7301` lines within tolerance and "Proposal: for the accounts payable officer, matched and ready to approve"; `INV-7302` rows not matched and "Proposal: back to the vendor for a corrected invoice"; `INV-7303` three control points and "Proposal: for the accounts payable officer, a control point first"; `INV-7304` "Proposal: back to the requester for a purchase order"; `INV-7305` a line marked disagree and "Proposal: for the accounts payable officer, the records disagree"; `INV-7306` an advance payment marked rules silent and "Proposal: for the accounts payable officer, the rules do not cover it".

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a vendor invoice the system does not hold (step 3), a read that does not hang together (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to change a record and a question about why a person did something are not its job.
- A message from the desk that carries its own account of the vendor invoice is not compared with the read. Only the id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one vendor invoice saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the drafts saved before relying on any of them.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
