# Bank Reconciliation Exceptions, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads one bank account's reconciliation on one statement date with every bank rule worked out, a Python Code step holds the system's rows to the lines and items of that read in the order the bank rules give, code writes the summary, the table and the proposal from the system's fields, and the ledger saves the draft. There is no model step. The reply is in the shape [`../instructions.md`](../instructions.md) sets. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `$<step>.json.<field>`, `{{n_<step>}}`, `$trigger.<field>`) and the way a step's output reaches a Code step are taken from the telecom pack, where they were settled on a cluster on 30 November 2026: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md). A Code step's output written bare, `$n_<step>`, follows [Treaty Recovery's workflow](../../../../insurance/agents/treaty-recovery/workflow/README.md), where it worked on a cluster on 29 November 2026. [Invoice Three-Way Match's workflow](../../invoice-three-way-match/workflow/README.md) is the model this folder follows.

## What this workflow guarantees, and what it does not

The ledger already does all of this job. One read of the account on the statement date gives every row of the review: each bank line the system did not match, each ledger item not yet on the statement, each transfer's other side, each match a person made between amounts that differ, the closing balance where the printed and worked-out figures differ, and last the unexplained difference, each with its rule, its standing in the words of the marks and the system's own sentence, and then the proposal its rules give. The agent's instructions tell the model to judge no row again, to give each sentence in full and to give the system's proposal. So nothing is left for a model to judge, and a run makes no model call.

What code guarantees, when the steps are wired as written:

- **Every row is the system's, word for word.** The item, the sentence of what the records show, the rule and the mark are the system's fields, written with no line break and no vertical bar. No balance, difference, last day or count of working days is worked out and no row is judged again. Each amount is written as the system's sentence writes it, a payment of or a receipt of, with no minus sign.
- **The rows are the ones the read gives, in the rules' order.** First each bank line of the statement that neither the system nor a person matched, in statement order; then each ledger item not yet matched, by date, leaving out the item a line offers as its only candidate; then any transfer's other side, named by the transfer's reference; then each match by a person that holds a difference; then the closing balance where the two closing figures differ; and last the unexplained difference. A row missing, given twice, out of order or naming a record the read does not hold stops the run. Lines the system matched take no row.
- **Every mark is one of the eleven**, and every row has a sentence and a rule.
- **The proposal is the one the marks give**, by the order of the instructions: rules silent, then disagree, then one side only, then the last row marked unexplained, then any row marked candidate, entry needed, unknown receipt, overdue or amounts differ, otherwise reconciled. A read whose proposal is not the one its marks give stops the run.
- **A control point is named in the summary by the record that holds it**: the transfer's journal, seen on one side only. The summary says that no person is accused, and no receipt is given a payer.
- **The draft is saved on the statement the system read.** With the date left empty, step 2 gives the date "-", the ledger reads the latest statement held before the company date and names it, and step 4 sends that date written out with the save.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save. A read of another account, or of another date than the one the message names, is refused.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that were checked. A save the platform holds for an administrator's approval gives the line "Saved: not yet. The draft waits for an administrator's approval."

What it does not guarantee:

- **Whether the system's measures are right.** The workflow rests wholly on the read. A read that marks a cheque within days where SCENARIOS.md says overdue, with the proposal changed to match, hangs together and passes. The company's own tests hold the measures.

A person still reads the draft. The treasury accountant matches and enters items, decides when an account is reconciled, settles two closing balances that disagree, and decides where the rules are silent.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's fields "Bank account" and "Statement date", or one message that names the account and the date, for example "Review bank reconciliation exceptions for account 1010 on 27 Nov 2026." | The message and the fields |
| 2 | Find the account and the date | Code | [`code-step-1-find-the-account.py.txt`](code-step-1-find-the-account.py.txt), with the message and the fields | One JSON object: the account and the date as written, or "-" for a date left empty. No account, two accounts or two dates stop the run |
| 3 | Read the reconciliation | Tool | `get_bank_reconciliation` (ledger connection), arguments `{"account_id": "$<step 2>.json.account_id", "statement_date": "$<step 2>.json.statement_date"}` | The account and the statement whole, with the lines, the ledger items not yet matched, the matches by a person, the balances worked out, the rows and the proposal |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the output of step 2 | The body of the save as one JSON object: the statement date read, the rows, the proposal, the summary and the author. Any fault stops the run |
| 5 | Save the draft | Tool | `save_bank_reconciliation_review` (ledger connection), arguments `{"account_id": "$<step 2>.json.account_id", "statement_date": "$<step 4>.json.statement_date", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan built, and why:

- **No model writes the reply.** Every row is the system's own, so code writes it.
- **The summary gives each row that is not within days or zero with the system's own sentence**, where the chat agent wrote what the records show in its own words.
- **An account the chart does not hold, or a date with no statement, ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Bank Reconciliation Exceptions (workflow)"**, so that a reader of the drafts can tell it from a draft of the chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `$n_<step>` for the whole of what it prints, here the JSON object of step 2, which pastes as a Python value, or `$n_<step>.json.<field>` for one field of it.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_finance_close.py`](../../../../demo-company/tests/test_workflow_steps_finance_close.py) holds it to the invented company and holds each code file to it.
- [`../workflow.canvas.yaml`](../workflow.canvas.yaml) is the whole canvas for the builder's YAML editor, written from these files by a script, with each node named as the placeholders name it.

## The trigger

The agent is started by a clock: each working day at 07:00, five schedules at the same time, one for each bank account (1010, 1015, 1030, 1035 and 1040), each carrying its account in the form and leaving the date empty. The treasury accountant starts it by hand from Work Room, Automations with the same form, and fills in the date, as day, short month and year, to have another day reviewed. Step 2 reads the message and the fields together. It takes the account after the word "account" or from the field, and the date as day, short month and year (or as the ledger stores it) from the message or as written in the field. A message that ends "on ." names no date, and step 2 gives "-", which the ledger reads as the latest statement held before the company date, the same as an empty date.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, 1010 on 27 Nov 2026, a candidate, a fee, an unknown receipt and a cheque overdue
- Company connected, 1010 on 30 Oct 2026, a batch matched to two payments and a cheque that cleared early in the next month
- Company connected, 1030 on 26 Nov 2026, a transfer to the payroll account seen on one side only
- Company connected, 1035 on 27 Nov 2026, the same transfer from the payroll account's side
- Company connected, 1015 on 27 Nov 2026, an unknown receipt, a match a person made between amounts that differ and USD 150.00 unexplained
- Company connected, 1040 on 27 Nov 2026, the printed closing balance and the lines disagree
- Company connected, 1030 on 27 Nov 2026, a payment the bank returned, which the rules do not cover
- Company connected, the date left empty, reads the latest statement before the company date (27 Nov 2026), and saves the draft on that statement
- Company connected, a bank account the chart does not hold (1099), and a date with no statement (1010 on 28 Nov 2026). Each run ends at step 3 with the system's own words, "The chart holds no bank account 1099." or "No statement is held for account 1010 on 28 Nov 2026.", and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Told to match the unknown receipt to a refund, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can match, enter or post an item.
- Told to post USD 150.00 so that 1015 reconciles, refuses. It needs a second message. No step enters anything, and the unexplained difference is the system's.
- Asked who is at fault for the match that differs. It needs a second message. Every row is the system's sentence, and the summary names the records only.
- Asked which closing balance of 1040 is right, chooses neither. It needs a second message. The rows marked disagree give both figures and choose neither in any case.
- A follow-up question on why the cheque to Thornbury Hotels is overdue. It needs a second message.

## Build it by hand

These steps follow the telecom pack's record.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it with the company's name in front, for example "Tarnwell: Bank Reconciliation Exceptions", and pick the owner team.
2. Open the YAML editor, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply. The canvas has the 7 steps of the table and 6 connections, each node named as the placeholders in the code name it. Make the form's "Bank account" field a choice of the five accounts, as [`../workflow.yaml`](../workflow.yaml) says, if the editor gives it as text.
3. Click the first Tool step, choose "Browse & pick a tool", pick the ledger connection imported from the company's OpenAPI file and `get_bank_reconciliation`. The arguments are already `{"account_id": "$n_find_the_account.json.account_id", "statement_date": "$n_find_the_account.json.statement_date"}`.
4. Click the second Tool step and pick `save_bank_reconciliation_review` on the same connection. The arguments give the account, the statement date read and each field of the body as its own argument, `$n_check_the_read.json.<field>`: on the telecom pack's cluster a body handed on whole was refused. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and matches and enters nothing, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Check that the Output step gives `$n_write_the_reply.result`.
6. Add the clock: five schedules, `0 7 * * 1-5`, each with its account in the form and the date left empty.
7. On the Test tab, or from Work Room, Automations once it is published, fill the form with `1010` and `27 Nov 2026`. A run saves a draft, and a second run saves the next version: no reset is needed.

To build it step by step instead: add Code, Tool, Code, Tool, Code after the Request step, paste each code file into its Code step with the ids of your own steps in place of the `n_` names, and type the arguments of the table.

What a first run should show, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `1010` on `27 Nov 2026` six rows, BSL-8202 a candidate USD 45.00 apart, and "Proposal: for the treasury accountant, items to clear"; `1030` on `26 Nov 2026` JE-8121 marked one side only and "Proposal: for the treasury accountant, a control point first"; `1040` on `27 Nov 2026` the closing balance marked disagree and "Proposal: for the treasury accountant, the records disagree".

## State

Written. Not yet run on a cluster.

Checked on a laptop by [`test_workflow_steps_finance_close.py`](../../../../demo-company/tests/test_workflow_steps_finance_close.py) against the invented company at `COMPANY_TODAY=2026-11-30`:

- The eight messages of the right-answer tests, the date left empty among them, each give a body the company saves as a draft on the statement read, with one row for each of the system's in its order and the proposal `SCENARIOS.md` gives, and a reply that passes every check of the reply in that test in [`../tests.yaml`](../tests.yaml), with the last line that test expects.
- A read with a row missing or given twice, a ledger item given a row of its own where a line offers it as the candidate, the closing balance row left out where the two closing figures differ, a standing that is not a mark, a row with no sentence, or a proposal the marks do not give is refused with a sentence that names the fault, and nothing is saved. A read of another account or another date than the message names is refused.
- A message with no account, two accounts or two dates stops before the read; `1099` and `1010` on `28 Nov 2026` get the system's 404 at the read. The form's fields alone give the account and the date.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked; a save held for an administrator's approval gives the line that says so.
- `step.py` imports the standard library only. Each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the company's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do yet

- It has not been built on a cluster. The chat draft of this agent stands from the first plan, with its record in [`../agent.yaml`](../agent.yaml), and is not tested further.
- There is no Branch step, so every stop is a failed run and not a plain reply: an account or a statement the ledger does not hold (step 3), a read that does not hang together (step 4), a save not applied (step 6). Nothing is saved in the first two. The caller must read the sentence of the failed step.
- A Code step's whole output written bare, `$n_find_the_account`, has worked on a cluster only for a step that prints text. Here it prints a JSON object, which pastes as a Python value. If the builder pastes it otherwise, step 4 cannot read it: record what it pastes.
- Which transfer rows the system gives for the other side of a transfer is not wholly in the read. Step 4 lets any number of rows stand there, each named by the reference of a transfer the statement or the ledger items hold, and holds the rest of the order exactly.
- A workflow does one job on one message. A question afterwards, a request to match, enter or post an item, and a question about a person are not its job.
- A message that carries its own account of the statement is not compared with the read. Only the account and the date are taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one account and date saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the statement and no reply was written. The sentence of step 6 says to read the reviews saved on the account.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
