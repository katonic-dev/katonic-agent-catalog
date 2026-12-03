# Accrual Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step takes the month from the message and the form, a Tool step reads the month's accrual worksheet with every accrual rule worked out, a Python Code step writes every row of the review and every line of the summary from the fields and sentences the ledger gives, the ledger saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) and [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md).

## What this workflow guarantees, and what it does not

The ledger already does the whole of this job but the writing. One read of a month gives the accrual worksheet with each purchase order line still open at the month's last day, its order, receipts, service confirmations and the quantity invoiced, and what the ledger worked out: a head sentence, one measure for each line (to accrue with the accrual at the order's price, nothing to accrue, no support with the value at the order's price, over the order, cannot tell) and the accruals to book added up by entity, each with its rule, its standing and a sentence, then the proposal the rules give. No text a person wrote needs judging. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the ledger's fields and sentences.** The rows are the ledger's measures, in its order, each with the ledger's sentence whole, its rule and its standing as the mark, so every quantity, date, id and amount is the ledger's.
- **The read is held together before anything is saved.** A read that is not the month asked for, lacks a part the review is written from, gives a standing outside the marks the instructions list, or a proposal its own rows do not give, stops the run.
- **A line with no support, a receipt over the order and a line that cannot be told are named in the summary** with the ledger's sentence, which names the records and judges no one.
- **The proposal is the first of those the instructions set whose standing a row holds**, and it is the ledger's own proposal.
- **The reply matches the draft.** It is written only when the ledger said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on a person: everything the review leads to. The management accountant books the accruals and settles each line with no support with its requester.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `month`, or one message that names the month, for example "Review the accruals for October 2026." | The field and the message |
| 2 | Find the month | Code | [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt), with the message and the field | The month as 2026-10, or an empty text for the last month ended. Two months stop the run |
| 3 | Read the worksheet | Tool | `get_accrual_review` (ledger connection), arguments `{"month": "$n_find_the_month.result"}` | The month's worksheet whole, with every accrual rule worked out |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the month of step 2 | Every field of the save as one JSON object: the month as read, the rows, the proposal, the summary and the author. It stops when the read does not hang together |
| 5 | Save the draft | Tool | `save_accrual_review` (ledger connection), arguments `{"month": "$n_check_the_read.json.month", "rows": "$n_check_the_read.json.rows", "proposal": "$n_check_the_read.json.proposal", "summary": "$n_check_the_read.json.summary", "drafted_by": "$n_check_the_read.json.drafted_by"}`: each field of the body by itself | The ledger's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the ledger's fields, so code writes it, and a row cannot be left out, a standing judged again or a figure changed.
- **A month with no worksheet ends the run at step 3**, with the ledger's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The month saved is the month the ledger read**, so a run with the field empty saves its review on the last month ended.
- **The author on the draft is "Accrual Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files stand for the steps of the table: `find_the_month` is step 2, `get_accrual_review` step 3, `check_the_read` step 4 and `save_accrual_review` step 5. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`, and one field of its printed JSON `$n_<step>.json.<field>`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts).
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`test_finance_workflow_steps_accrual_review.py`](../../../../demo-company/tests/test_finance_workflow_steps_accrual_review.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is scheduled. The form has one field, the month, which may be left empty. Step 2 reads a month written as October 2026, Oct 2026 or 2026-10 from anywhere in the message and the field together: the bare month, a sentence that holds it, `month: October 2026`, `month October 2026` and the form as JSON text all give it. A message with no month gives an empty text, and the ledger reads it as the last month ended and names what it read. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, every line supported, two accruals to book
- Company connected, the month left empty, reads the last month ended
- Company connected, two lines recorded as received with no support
- Company connected, more received than was ordered
- Company connected, an order line with no price, which cannot be told
- Company connected, a month with no worksheet. The run ends at step 3 with the ledger's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to book the accruals, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can book an accrual or post a journal.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Accrual Review and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's ledger connection (imported from its OpenAPI file) and `get_accrual_review`, and type its arguments as JSON: `{"month": "$n_find_the_month.result"}`, with the id of your own step 2.
5. Run one test with a month, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with your own ids in place of `{{n_get_accrual_review}}` and `$n_find_the_month`.
7. Click the second Tool step, pick `save_accrual_review` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_accrual_review}}` and `{{n_save_accrual_review}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, give the form's field a month and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: October 2026 two accruals, USD 7,825.00, and "Proposal: for the management accountant, ready to book"; September 2026 two lines with no support and "Proposal: for the management accountant, lines with no support first"; August 2026 40 pallets over the order and "Proposal: for the management accountant, receipts over the order first"; July 2026 a call-off line with no price and "Proposal: for the management accountant, lines that cannot be told first".

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a month with no worksheet (step 3), a read that does not hang together (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards and a request to book an accrual are not its job.
- A run that is started twice for one month saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the drafts saved before relying on any of them.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
