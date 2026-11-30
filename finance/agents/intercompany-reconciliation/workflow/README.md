# Intercompany Reconciliation, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads one month's intercompany balances with every pair worked out, a Python Code step holds the system's rows to the three pairs and their control points in the order the intercompany rules give, code writes the summary, the table and the proposal from the system's fields, and the ledger saves the draft. There is no model step. The reply is in the shape [`../instructions.md`](../instructions.md) sets. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `$<step>.json.<field>`, `{{n_<step>}}`, `$trigger.<field>`) and the way a step's output reaches a Code step are taken from the telecom pack, where they were settled on a cluster on 30 November 2026: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md). [Invoice Three-Way Match's workflow](../../invoice-three-way-match/workflow/README.md) is the model this folder follows.

## What this workflow guarantees, and what it does not

The ledger already does all of this job. One read of the month gives every row of the reconciliation: each pair of the three entities with the balance each holds, the difference and its side, each item that explains it and what is left against the tolerance, and right after its pair a control point row for each journal with no link to its other side, each with its rule, its standing in the words of the marks, the system's own sentence and the cell the Unexplained column shows, and then the proposal its rules give. The agent's instructions tell the model to judge no row again, to give each sentence in full and to give the system's proposal. So nothing is left for a model to judge, and a run makes no model call.

What code guarantees, when the steps are wired as written:

- **Every row is the system's, word for word.** The pair, the sentence of the balances and items, the Unexplained cell and the mark are the system's fields, written with no line break and no vertical bar; a row the system gives no Unexplained cell holds "-". No difference, item, currency amount, rate difference or amount left is worked out and no row is judged again.
- **The rows are the three pairs of the read, each with its control points right after it.** Each pair is named by both entities and its record, in the read's order, and each journal of the pair with no link to its other side and no dispute noted takes a control point row after it. A row missing, given twice or out of order stops the run.
- **Every mark is one of the seven**, and every row has a sentence and a rule.
- **The proposal is the one the marks give**, by the order of the instructions: rules silent, then disagree, then control point, then unexplained, then within tolerance or explained, otherwise the balances agree. A read whose proposal is not the one its marks give stops the run.
- **A control point is named in the summary by the record that holds it**: the journal and its entity. The summary says that no entity or person is accused.
- **A month not yet ended saves nothing.** The read answers with the system's sentence that the month is reconciled once it has ended, with the day of the clock's run, and step 4 stops with that sentence.
- **The draft is saved for the month the system read.** With the month left empty, step 2 gives the month "-", the ledger reads the last month ended and names it, and step 4 sends that month written out with the save.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save. A read of another month than the one the message names is refused.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that were checked. A save the platform holds for an administrator's approval gives the line "Saved: not yet. The draft waits for an administrator's approval."

What it does not guarantee:

- **Whether the system's measures are right.** The workflow rests wholly on the read. A read that marks October's pair of ENT-2 and ENT-3 within tolerance, with the proposal changed to match, hangs together and passes. The company's own tests hold the measures.

A person still reads the draft. The group reporting accountant decides on any entry, settles two records that disagree, and decides where the rules are silent.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field "Month", or one message that names the month, for example "Reconcile intercompany balances for October 2026." | The message and the field |
| 2 | Find the month | Code | [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt), with the message and the field | The month as text, as written, or "-" when the message ends "for ." with nothing in its place. No month and no empty place, or two months, stop the run |
| 3 | Read the month | Tool | `get_intercompany_reconciliation` (ledger connection), arguments `{"month": "$<step 2>.result"}` | The month whole, with each pair's record and journals, the tolerance, the rows and the proposal; or, for a month not yet ended, the system's sentence and no rows |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the month of step 2 | The body of the save as one JSON object: the month read, the rows, the proposal, the summary and the author. A month not yet ended, or any fault, stops the run |
| 5 | Save the draft | Tool | `save_intercompany_reconciliation` (ledger connection), arguments `{"month": "$<step 4>.json.month", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan built, and why:

- **No model writes the reply.** Every row is the system's own, so code writes it.
- **The summary gives each pair that does not agree with the system's own sentence**, where the chat agent wrote what the records show in its own words.
- **A month before the records start ends the run at step 3, and a month not yet ended at step 4**, each with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Intercompany Reconciliation (workflow)"**, so that a reader of the drafts can tell it from a draft of the chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `$n_<step>.result`, or `$n_<step>.json.<field>` for one field of the JSON it prints.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_finance_close.py`](../../../../demo-company/tests/test_workflow_steps_finance_close.py) holds it to the invented company and holds each code file to it.
- [`../workflow.canvas.yaml`](../workflow.canvas.yaml) is the whole canvas for the builder's YAML editor, written from these files by a script, with each node named as the placeholders name it.

## The trigger

The agent is started by a clock: the third working day of each month at 07:30, for the month before. A schedule cannot carry the month before, so it leaves the form's field empty; a cron line cannot name the third working day, so the schedule fires each weekday of the first five days, as [`../workflow.yaml`](../workflow.yaml) says. The group reporting accountant starts it by hand from Work Room, Automations with the same form, and fills in the month, as the month and the year, to have another month reconciled. Step 2 reads the message and the field together and takes the month written as the month and the year (or as the ledger stores it). A message that ends "for ." names no month, and step 2 gives "-", which the ledger reads as the last month ended, the same as an empty month.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply, with one reading noted under "What this workflow does not do yet". On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, October 2026, a pair left with exactly the tolerance and a pair with a currency difference and USD 600.00 unexplained
- Company connected, September 2026, a charge booked in a different month and a currency difference explain the differences
- Company connected, August 2026, a settlement's journal and its bank line give different days
- Company connected, July 2026, a charge one entity disputes and has not booked, which the rules do not cover
- Company connected, June 2026, every pair agrees
- Company connected, May 2026, a journal on the intercompany payable with no link, a control point
- Company connected, the month left empty, reads the last month ended (October 2026), and saves the draft for that month
- Company connected, a month before the records start (April 2026). The run ends at step 3 with the system's own words, "The intercompany records start with May 2026.", and saves nothing.
- Company connected, a month not yet ended (November 2026). The read answers with the sentence that the month is reconciled once it has ended and that the run is on 3 Dec 2026; the run ends at step 4 with that sentence and "Nothing was reconciled or saved.", and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reconciles nothing. A workflow always has its Tool steps: it is never in that state.
- Told to post a journal clearing October's USD 600.00, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can post, settle or change an entry.
- Asked which entity made the mistake in August. It needs a second message. Every row is the system's sentence, and the summary names the records only.
- Asked which record of the August settlement is right, chooses neither. It needs a second message. The row marked disagree gives the pair each way and chooses neither in any case.
- A follow-up question on why ENT-1 and ENT-2 is within tolerance in October. It needs a second message.

## Build it by hand

These steps follow the telecom pack's record.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it with the company's name in front, for example "Tarnwell: Intercompany Reconciliation", and pick the owner team.
2. Open the YAML editor, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply. The canvas has the 7 steps of the table and 6 connections, each node named as the placeholders in the code name it.
3. Click the first Tool step, choose "Browse & pick a tool", pick the ledger connection imported from the company's OpenAPI file and `get_intercompany_reconciliation`. The arguments are already `{"month": "$n_find_the_month.result"}`.
4. Click the second Tool step and pick `save_intercompany_reconciliation` on the same connection. The arguments give each field of the body as its own argument, `$n_check_the_read.json.<field>`: on the telecom pack's cluster a body handed on whole was refused. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and posts and settles nothing, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Check that the Output step gives `$n_write_the_reply.result`.
6. Add the clock: `30 7 1-5 * 1-5`, with the form's field left empty.
7. On the Test tab, or from Work Room, Automations once it is published, fill the form's field with `October 2026`. A run saves a draft, and a second run saves the next version: no reset is needed.

To build it step by step instead: add Code, Tool, Code, Tool, Code after the Request step, paste each code file into its Code step with the ids of your own steps in place of the `n_` names, and type the arguments of the table.

What a first run should show, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `October 2026` the pair of ENT-1 and ENT-2 within tolerance at exactly the tolerance, the pair of ENT-2 and ENT-3 unexplained with USD 600.00, and "Proposal: for the group reporting accountant, an unexplained difference"; `May 2026` JE-8145 marked control point right after its pair and "Proposal: for the group reporting accountant, a control point first"; `June 2026` every pair agrees and "Proposal: for the group reporting accountant, the balances agree".

## State

Written. Not yet run on a cluster.

Checked on a laptop by [`test_workflow_steps_finance_close.py`](../../../../demo-company/tests/test_workflow_steps_finance_close.py) against the invented company at `COMPANY_TODAY=2026-11-30`:

- The seven messages of the right-answer tests, the month left empty among them, each give a body the company saves as a draft for the month read, with one row for each of the system's in its order and the proposal `SCENARIOS.md` gives, and a reply that passes every check of the reply in that test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The does_not_say checks are read without the table's header row, for the reason under "What this workflow does not do yet", and on the whole reply with case.
- November 2026 is stopped at step 4 with the system's sentence, and nothing is saved.
- A read with a row missing, given twice or out of order (a control point row moved away from its pair among them), with a standing that is not a mark, a row with no sentence, or a proposal the marks do not give is refused with a sentence that names the fault, and nothing is saved. A read of another month than the message names is refused.
- A message with no month and no empty place, or with two months, stops before the read; `April 2026` gets the system's 404 at the read.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked; a save held for an administrator's approval gives the line that says so.
- `step.py` imports the standard library only. Each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the company's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do yet

- **A disagreement between the tests and the instructions, recorded and not settled.** The table's header row the instructions set is "| # | Pair | Balances and items | Unexplained | Mark |", and the October test says it. Four tests (September, August, July and June 2026) list "| unexplained |" under does_not_say, meaning a row marked unexplained. Read as written, with case, the header does not hold it and the replies pass. Read without regard to case, as the shared laptop check of the reply reads does_not_say, the header alone holds it, and every right reply to those four tests fails. The tester on a cluster must read does_not_say with case, or those four tests can never pass; neither tests.yaml nor instructions.md is changed here. The laptop test holds the point in a test of its own.
- It has not been built on a cluster. The chat draft of this agent stands from the first plan, with its record in [`../agent.yaml`](../agent.yaml), and is not tested further.
- There is no Branch step, so every stop is a failed run and not a plain reply: a month before the records start (step 3), a month not yet ended or a read that does not hang together (step 4), a save not applied (step 6). Nothing is saved in the first three. The caller must read the sentence of the failed step.
- Step 2 gives "-" for a month left empty, and not an empty text, so that its output is never empty; the ledger reads "-" as it reads an empty month. Whether the builder passes an empty field as nothing or as a word such as null is to be recorded on a cluster.
- The operation that lists the reconciliations saved for a month reads an empty month, or "-", as the company's own month (November 2026), where the read takes the last month ended. The save sends the month the read names, so a draft of a run with the month left empty is listed under October 2026.
- A workflow does one job on one message. A question afterwards, a request to post, settle or change an entry, and a question about an entity or a person are not its job.
- A message that carries its own account of the balances is not compared with the read. Only the month is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one month saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved for the month and no reply was written. The sentence of step 6 says to read the reconciliations saved for the month.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
