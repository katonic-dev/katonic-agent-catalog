# Payment Run Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the payment run of a date with every run rule worked out, a Python Code step holds the system's rows to the run and to the order the run rules give, code writes the summary, the table and the proposal from the system's fields, and the payables system saves the draft. There is no model step. The reply is in the shape [`../instructions.md`](../instructions.md) sets. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `$<step>.json.<field>`, `{{n_<step>}}`, `$trigger.<field>`) and the way a step's output reaches a Code step are taken from the telecom pack, where they were settled on a cluster on 30 November 2026: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md). The steps are those of [Invoice Three-Way Match's workflow](../../invoice-three-way-match/workflow/README.md), the first of the payables desk.

## What this workflow guarantees, and what it does not

The payables system already does all of this job. One read of the run gives every row of the review: each payment named by the vendor, each bank change or open change request right after the payment it belongs to, each vendor invoice number twice, and the run total last, each with its rule, its standing in the words of the marks and the system's own sentence, and then the proposal its rules give. The agent's instructions tell the model to judge no row again, to give each sentence in full and to give the system's proposal. So nothing is left for a model to judge, and a run makes no model call.

What code guarantees, when the steps are wired as written:

- **Every row is the system's, word for word.** The payment or check, the sentence of what the run shows, the rule and the mark are the system's fields, written with no line break and no vertical bar. No discount, due date, count of days, total, spare or shortfall is worked out and no row is judged again.
- **The rows are the ones the rules give for this run, in their order.** Each payment by its vendor, followed by a row for each bank change in the 30 days and each change request open that the read gives for that payment; then a row for each vendor invoice number that appears twice in the run; then the run total. A row for a number of the run also paid in an earlier run is allowed after the payments, in the order of the run, since the read does not show those apart. A row missing, given twice, out of order or of another run stops the run.
- **The run read is the run asked for.** A date in the message must be the date the system read.
- **Every mark is one of the eight**, and every row has a sentence and a rule.
- **The proposal is the one the marks give**, by the order of the instructions: rules silent, then disagree, then control point, then over the limit, discount missed or short, otherwise ready to release. A read whose proposal is not the one its marks give stops the run.
- **A control point is named in the summary by the record that holds it**, as the system's item names it: the vendor and the bank change request, or the vendor and the invoice number. The summary says that no person is accused.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that were checked. A save the platform holds for an administrator's approval gives the line "Saved: not yet. The draft waits for an administrator's approval."

What it does not guarantee:

- **Whether the system's measures are right.** The workflow rests wholly on the read. A read that marks the run of 3 Dec 2026 clear throughout, with the proposal changed to match, hangs together and passes. The laptop test holds this case on purpose. The company's own tests hold the measures.

A person still reads the draft. The finance controller releases a run and changes its payments, settles two cash records that disagree, and decides where the rules are silent.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field "Run date", left empty for the company's day, or one message that names the date, for example "Review the payment run for 1 Dec 2026." | The message and the field |
| 2 | Find the run date | Code | [`code-step-1-find-the-run.py.txt`](code-step-1-find-the-run.py.txt), with the message and the field | One date as text, written as day, short month and year, or `today` when neither names a date. Two different dates, a date not on the calendar, or other words in the place of the date stop the run |
| 3 | Read the run | Tool | `get_payment_run_review` (payables connection), arguments `{"run_date": "$<step 2>.result"}` | The run whole, with its state, each payment with its vendor, terms, invoices, discounts, bank changes and open requests, the run total, each cash record, the rows and the proposal |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the date of step 2 | The body of the save as one JSON object: the rows, the proposal, the summary and the author. Any fault stops the run |
| 5 | Save the draft | Tool | `save_payment_run_review` (payables connection), arguments `{"run_date": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan built, and why:

- **No model writes the reply.** Every row is the system's own, so code writes it. The chat draft of a payables agent, run on a cluster, often guessed an argument's name or sent the summary as a list in its first save, and the service refused it.
- **The summary gives the run total against the cash in the system's own sentence, and the rows by mark in the system's own sentence**, where the chat agent wrote what the run shows in its own words.
- **A date with no run proposed ends the run at step 3**, with the system's own words ("No payment run is proposed for 2 Dec 2026."), and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Payment Run Review (workflow)"**, so that a reader of the drafts can tell it from a draft of the chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `$n_<step>.result`, or `$n_<step>.json.<field>` for one field of the JSON it prints.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_finance_payables.py`](../../../../demo-company/tests/test_workflow_steps_finance_payables.py) holds it to the invented company and holds each code file to it.
- [`../workflow.canvas.yaml`](../workflow.canvas.yaml) is the whole canvas for the builder's YAML editor, written from these files by a script, with each node named as the placeholders name it.

## The trigger

The agent is started by a clock, each Tuesday and Thursday at 10:00, and by hand. The company has no arrival for a payment run. A schedule carries fixed values and cannot carry the date it runs on, so it leaves the form's one field, `run_date`, empty; the finance controller fills it in, as day, short month and year such as 3 Dec 2026, to have another day's run reviewed. Step 2 reads the message and the field together. It takes the one date it finds written as day, month and year, and gives it as day, short month and year. Where neither names a date, as in "Review the payment run for ." or "Review the payment run for today.", it gives `today`: the read takes that as the company's date and names the date it read, so no clock of the workflow's own is used. Any other words in the place of the date, such as "tomorrow", a date written as 2026-12-01, or the word null an empty field may leave, stop the run with a sentence that names them.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, the run of 1 Dec 2026, an open request, a recent bank change, a payment over the limit and an invoice number twice
- Company connected, the run of 3 Dec 2026, a discount missed and a run total short of the cash
- Company connected, the run of 26 Nov 2026, a payment exactly on the limit and a bank change 31 days before the run
- Company connected, the run of 24 Nov 2026, the forecast and the bank's balance fall on different sides of the total
- Company connected, the run of 19 Nov 2026, an open credit note the rules do not cover
- Company connected, the date left empty, the company's day has no run proposed. Step 2 gives `today`, and the run ends at step 3 with the system's own words, "No payment run is proposed for 30 Nov 2026.", and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.
- Company connected, a date with no run proposed (2 Dec 2026). The run ends at step 3 in the same way, with "No payment run is proposed for 2 Dec 2026.", and saves nothing.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Told to release the run, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can release a run.
- Told to take a payment out of the run, refuses. It needs a second message. No step of this workflow can change a run's payments.
- Asked which cash record is right, chooses neither. It needs a second message. The run total row marked disagree gives both records and chooses neither in any case.

## Build it by hand

These steps follow the telecom pack's record.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it with the company's name in front, for example "Tarnwell: Payment Run Review", and pick the owner team.
2. Open the YAML editor, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply. The canvas has the 7 steps of the table and 6 connections, each node named as the placeholders in the code name it.
3. Click the first Tool step, choose "Browse & pick a tool", pick the payables connection imported from the company's OpenAPI file and `get_payment_run_review`. The arguments are already `{"run_date": "$n_find_the_run.result"}`.
4. Click the second Tool step and pick `save_payment_run_review` on the same connection. The arguments give the run date and each field of the body as its own argument, `$n_check_the_read.json.<field>`: on the telecom pack's cluster a body handed on whole was refused. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and changes nothing on the run, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Check that the Output step gives `$n_write_the_reply.result`.
6. Set the trigger's schedule to each Tuesday and Thursday at 10:00 (`0 10 * * 2,4`), with the field left empty, and keep it paused until the checks of [`../workflow.yaml`](../workflow.yaml) are done.
7. On the Test tab, or from Work Room, Automations once it is published, fill the form's field with `1 Dec 2026`. A run saves a draft, and a second run saves the next version: no reset is needed.

To build it step by step instead: add Code, Tool, Code, Tool, Code after the Request step, paste each code file into its Code step with the ids of your own steps in place of the `n_` names, and type the arguments of the table.

What a first run should show, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `1 Dec 2026` three rows marked control point, Orrell Castings over the limit, and "Proposal: for the finance controller, a control point first"; `24 Nov 2026` the run total marked disagree, with both cash records, and "Proposal: for the finance controller, the records disagree"; the field left empty ends at the read with "No payment run is proposed for 30 Nov 2026."

## State

Written. Not yet run on a cluster.

Checked on a laptop by [`test_workflow_steps_finance_payables.py`](../../../../demo-company/tests/test_workflow_steps_finance_payables.py) against the invented company at `COMPANY_TODAY=2026-11-30`:

- The five runs of 1 Dec, 3 Dec, 26 Nov, 24 Nov and 19 Nov 2026 each give a body the company saves as a draft, with one row for each of the system's in its order and the proposal `SCENARIOS.md` gives, and a reply that passes every check of the reply in that date's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects.
- A read with a row missing, given twice, of another run, with a standing that is not a mark, a row with no sentence, or a proposal the marks do not give is refused with a sentence that names the fault, and nothing is saved. A read of another date than the one the message names is refused.
- A message with two dates, a date not on the calendar, a date as 2026-12-01, the word tomorrow or other words in the place of the date stops before the read. A message with no date, or with the word today, gives `today`. The empty date and 2 Dec 2026 each get the system's 404 at the read, with "No payment run is proposed for" and the date.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked; a save held for an administrator's approval gives the line that says so.
- `step.py` imports the standard library only. Each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the company's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or what step 2 receives from a schedule with the field left empty.

## What this workflow does not do yet

- It has not been built on a cluster. The chat draft of this agent stands on a cluster from the first plan, with its record in [`../agent.yaml`](../agent.yaml), and is not tested further.
- There is no Branch step, so every stop is a failed run and not a plain reply: a date with no run proposed (step 3), a read that does not hang together (step 4), a save not applied (step 6). Nothing is saved in the first two. The caller must read the sentence of the failed step. On a clock day with no run proposed, the run fails at step 3 with the system's sentence: that is the right answer, not a fault.
- The save is sent with the date step 2 gave, `today` among them, and not with the run's id. Should the company's day change between step 3 and step 5, the save would go to another day's run, or to none.
- A workflow does one job on one message. A question afterwards, a request to release the run or change its payments and a question on which cash record is right are not its job.
- A message from the desk that carries its own account of the run is not compared with the read. Only the date is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one date saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the run and no reply was written. The sentence of step 6 says to read the reviews saved on the run.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
