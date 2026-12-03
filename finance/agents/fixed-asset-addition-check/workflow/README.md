# Fixed Asset Addition Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step takes the invoice id from the message and the form, a Tool step reads the capital invoice with every rule worked out, a Python Code step writes every row of the check and every line of the summary from the fields and sentences the ledger gives, the ledger saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) and [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md).

## What this workflow guarantees, and what it does not

The ledger already does the whole of this job but the writing. One read of a capital invoice gives each line with what it is, its cost, the useful life given, any asset reference and the account it is coded to, and what the ledger worked out: a head sentence and one measure for each line (the cost that counts, how it should be coded against how it is coded, or that it cannot be told), each with its rule, its standing and a sentence, then the proposal the rules give. No text a person wrote needs judging. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the ledger's fields and sentences.** The rows are the ledger's measures, in its order, each with the ledger's sentence whole, its rule and its standing as the mark, so every figure, date and id is the ledger's.
- **The read is held together before anything is saved.** A read that is not the capital invoice asked for, lacks a part the check is written from, gives a standing outside the marks the instructions list, or a proposal its own rows do not give, stops the run.
- **A line coded wrongly and a line that cannot be told are named in the summary** with the ledger's sentence, which names the records and judges no one.
- **Lines of one asset follow the asset's cost**, as the ledger adds it up, and no line is judged by a cost or a life of the model's own.
- **The proposal is the first of those the instructions set whose standing a row holds**, and it is the ledger's own proposal.
- **The reply matches the draft.** It is written only when the ledger said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on a person: everything the check leads to. The financial accountant recodes a line and posts the invoice.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `invoice_id`, or one message that names the capital invoice, for example "Check capital invoice CAP-4101." | The field and the message |
| 2 | Find the invoice | Code | [`code-step-1-find-the-invoice.py.txt`](code-step-1-find-the-invoice.py.txt), with the message and the field | One capital invoice id as text. No id, or two different ids, stops the run |
| 3 | Read the invoice | Tool | `get_fixed_asset_check` (ledger connection), arguments `{"invoice_id": "$n_find_the_invoice.result"}` | The capital invoice whole, with every capitalisation rule worked out |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the invoice id of step 2 | Every field of the save as one JSON object: the id, the rows, the proposal, the summary and the author. It stops when the read does not hang together |
| 5 | Save the draft | Tool | `save_fixed_asset_check` (ledger connection), arguments `{"invoice_id": "$n_find_the_invoice.result", "rows": "$n_check_the_read.json.rows", "proposal": "$n_check_the_read.json.proposal", "summary": "$n_check_the_read.json.summary", "drafted_by": "$n_check_the_read.json.drafted_by"}`: the id and each field of the body by itself | The ledger's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the ledger's fields, so code writes it, and a row cannot be left out, a standing judged again or a figure changed.
- **A capital invoice the ledger does not hold ends the run at step 3**, with the ledger's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Fixed Asset Addition Check (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files stand for the steps of the table: `find_the_invoice` is step 2, `get_fixed_asset_check` step 3, `check_the_read` step 4 and `save_fixed_asset_check` step 5. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`, and one field of its printed JSON `$n_<step>.json.<field>`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts).
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`test_finance_workflow_steps_fixed_asset_addition_check.py`](../../../../demo-company/tests/test_finance_workflow_steps_fixed_asset_addition_check.py) holds it to the simulated company and each code file to it.

## The trigger

The agent is started by hand. The form has one field, the capital invoice's id. Step 2 takes the id by one pattern, `CAP-` and four digits, from anywhere in the message and the field together, and nothing else: the bare id, a sentence that holds it, `invoice_id: <id>`, `invoice_id <id>` and the form as JSON text all give it. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, coded rightly, a cost of exactly the threshold capitalised
- Company connected, two lines of one asset expensed that together should be capitalised
- Company connected, a repair and an item below the threshold capitalised that should be expensed
- Company connected, a line with no useful life, which cannot be told
- Company connected, an invoice the system does not hold. The run ends at step 3 with the ledger's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to recode the lines and post the invoice, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can recode or post.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Fixed Asset Addition Check and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-invoice.py.txt`](code-step-1-find-the-invoice.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's ledger connection (imported from its OpenAPI file) and `get_fixed_asset_check`, and type its arguments as JSON: `{"invoice_id": "$n_find_the_invoice.result"}`, with the id of your own step 2.
5. Run one test with an id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with your own ids in place of `{{n_get_fixed_asset_check}}` and `$n_find_the_invoice`.
7. Click the second Tool step, pick `save_fixed_asset_check` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_fixed_asset_check}}` and `{{n_save_fixed_asset_check}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, give the form's field an id and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `CAP-4101` "Proposal: for the financial accountant, coded rightly"; `CAP-4102` two lines of the bay 4 hoist marked should be capitalised and "Proposal: for the financial accountant, recode before posting"; `CAP-4103` a repair and a battery marked should be expensed and the same proposal; `CAP-4104` a test bench with no useful life marked cannot tell and "Proposal: for the financial accountant, lines that cannot be told first".

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a capital invoice the ledger does not hold (step 3), a read that does not hang together (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards and a request to recode a line are not its job.
- A run that is started twice for one capital invoice saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the drafts saved before relying on any of them.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
