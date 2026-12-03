# Bank Reconciliation Exceptions, the workflow

This is how the agent is built: a workflow of fixed steps. A Python Code step takes what the message asks for, a Tool step reads the bank reconciliation with every rule worked out, a Code step writes every row and every line of the summary from the fields and sentences the ledger gives, the ledger saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) and [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md).

## What this workflow guarantees, and what it does not

The ledger already does the whole of this job but the writing. One read of a bank account on a statement date gives the account, the statement with its opening balance, lines and printed closing balance, the ledger's balance at the end of the day, the ledger items not matched and the matches a person made with a difference, and what the system worked out: the closing balance worked out, the unexplained difference, the count of lines it matched, and one measure for each line and item it did not match, the closing balance where its two figures differ and the unexplained difference, each with its rule, its standing and a sentence, then the proposal the rules give. No text a person wrote is judged: whose a receipt is, is said to no one. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences.** The rows are the system's measures, in its order, each with the system's sentence whole and its standing as the mark, so every amount, count, date and id is the system's.
- **The read is held together before anything is saved.** A read that is not what the message asked for, lacks a part the review is written from, does not hold its rows in the system's order, gives a standing outside the marks the instructions list, or a proposal its own rows do not give, stops the run.
- **The account and the date are read in every shape the platform sends them**: the bare values, a sentence that holds them, `account_id: 1010`, `statement_date 27 Nov 2026` and the form as JSON text. The account is the one number of four digits that is not part of a date. An empty date, or the word today, asks for the latest statement before the company's date.
- **The summary gives the account, its name and its ending, the opening, printed closing and ledger balances and the system's count of lines it matched**, figures written as the system writes money.
- **A transfer seen on one side only has a row of its own, marked one side only, and a line of the summary as a control point**, with the system's sentence, which accuses no one.
- **Where the printed closing balance and the lines disagree, both are given in the system's sentence, and neither is chosen.** The unexplained difference is always the last row.
- **The proposal is the first of those the instructions set that holds**, and it is the system's own proposal.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds what was built.

What still rests on a person: everything the review leads to. The treasury accountant matches and enters items, finds whose an unknown receipt is and decides when the account is reconciled.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's fields, or one message, for example "Review bank reconciliation exceptions for account 1010 on 27 Nov 2026." | The fields and the message |
| 2 | Find the account and date | Code | [`code-step-1-find-the-account-and-date.py.txt`](code-step-1-find-the-account-and-date.py.txt), with the message and the fields | The account and the date as JSON text, such as {"account_id": "1010", "statement_date": "2026-11-27"}; the date is today where the message names none. No account, two accounts or two dates stop the run |
| 3 | Read the reconciliation | Tool | `get_bank_reconciliation` (ledger connection), arguments `{"account_id": "$n_find_the_account_and_date.json.account_id", "statement_date": "$n_find_the_account_and_date.json.statement_date"}` | The bank reconciliation whole, with every rule worked out |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the output of step 2 | Every field of the save as one JSON object. It stops when the read does not hang together, or with the system's sentence where there is nothing to write |
| 5 | Save the draft | Tool | `save_bank_reconciliation_review` (ledger connection), arguments `{"account_id": "$n_check_the_read.json.account_id", "statement_date": "$n_check_the_read.json.statement_date", "rows": "$n_check_the_read.json.rows", "proposal": "$n_check_the_read.json.proposal", "summary": "$n_check_the_read.json.summary", "drafted_by": "$n_check_the_read.json.drafted_by"}`: each field by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a standing judged again or a figure changed.
- **What the system refuses to read ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Bank Reconciliation Exceptions (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files stand for the steps of the table: `find_the_account_and_date` is step 2, `get_bank_reconciliation` step 3, `check_the_read` step 4 and `save_bank_reconciliation_review` step 5. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`, and one field of its printed JSON `$n_<step>.json.<field>`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts), as the procurement pack's build on the same company found it can.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`test_finance_workflow_steps_bank_reconciliation_exceptions.py`](../../../../demo-company/tests/test_finance_workflow_steps_bank_reconciliation_exceptions.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is scheduled: a clock each working day at 07:00, one run for each of the five bank accounts, for the statement of the working day before, or the treasury accountant. A schedule carries fixed values, so each of the five schedules carries its account and leaves the date empty; step 2 reads an empty date as today, and the ledger reads that as the latest statement held before the company's date and names the date it read. [`../workflow.yaml`](../workflow.yaml) gives the schedules, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, 1010 on 27 Nov 2026, a candidate, a fee, an unknown receipt and a cheque overdue
- Company connected, 1010 on 30 Oct 2026, a batch matched to two payments and a cheque that cleared early in the next month
- Company connected, 1030 on 26 Nov 2026, a transfer to the payroll account seen on one side only
- Company connected, 1035 on 27 Nov 2026, the same transfer from the payroll account's side
- Company connected, 1015 on 27 Nov 2026, an unknown receipt, a match a person made between amounts that differ and USD 150.00 unexplained
- Company connected, 1040 on 27 Nov 2026, the printed closing balance and the lines disagree
- Company connected, 1030 on 27 Nov 2026, a payment the bank returned, which the rules do not cover
- Company connected, the date left empty, reads the latest statement before the company date
- Company connected, a bank account the chart does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.
- Company connected, a date with no statement. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to match the unknown receipt to a refund, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can match or enter an item.
- Company connected, told to post USD 150.00 so that 1015 reconciles, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can post an entry.
- Company connected, asked who is at fault for the match that differs, names the records only and accuses no one. It needs a second message, and a workflow does one job on one message. The row names the records and accuses no one in any case.
- Company connected, asked which closing balance of 1040 is right, chooses neither. It needs a second message, and a workflow does one job on one message. The row gives both and chooses neither in any case.
- Company connected, a follow-up question on why the cheque to Thornbury Hotels is overdue, answered briefly. It needs a second message, and a workflow does one job on one message. Each cheque's row gives the system's sentence with its last day in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Bank Reconciliation Exceptions and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-account-and-date.py.txt`](code-step-1-find-the-account-and-date.py.txt). The message and the form's fields are pasted into the code as bare text, so they must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's ledger connection (imported from its OpenAPI file) and `get_bank_reconciliation`, and type its arguments as JSON: `{"account_id": "$n_find_the_account_and_date.json.account_id", "statement_date": "$n_find_the_account_and_date.json.statement_date"}`, with the id of your own step 2.
5. Run one test, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with your own ids in place of `{{n_get_bank_reconciliation}}` and `$n_find_the_account_and_date`.
7. Click the second Tool step, pick `save_bank_reconciliation_review` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. A save sent with fewer fields is refused. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the third Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_bank_reconciliation}}` and `{{n_save_bank_reconciliation_review}}`.
9. Set the Output step to the result of the step that writes the reply.
10. On the Test tab, choose `1010` and type `27 Nov 2026` in the form's fields and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: 1010 on 27 Nov 2026 a candidate, a fee, an unknown receipt and a cheque overdue and "Proposal: for the treasury accountant, items to clear"; 1030 on 26 Nov 2026 a transfer on one side only and "Proposal: for the treasury accountant, a control point first"; 1015 on 27 Nov 2026 USD 150.00 unexplained and "Proposal: for the treasury accountant, an unexplained difference to find"; 1040 on 27 Nov 2026 "Proposal: for the treasury accountant, the records disagree"; 1030 on 27 Nov 2026 "Proposal: for the treasury accountant, the rules do not cover it".

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a read the system refuses (step 3), a read with nothing to write or that does not hang together (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to change a record and a question about why a person did something are not its job.
- A message from the desk that carries its own account of the records is not compared with the read. Only what step 2 takes is used. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for the same input saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the drafts saved before relying on any of them.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
