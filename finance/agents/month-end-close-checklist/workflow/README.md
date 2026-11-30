# Month-End Close Checklist, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads one month's close checklist with every close rule worked out, a Python Code step holds the system's rows to the checklist's tasks in the order the close rules give, code writes the summary, the table and the proposal from the system's fields, and the ledger saves the draft. There is no model step. The reply is in the shape [`../instructions.md`](../instructions.md) sets. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `$<step>.json.<field>`, `{{n_<step>}}`, `$trigger.<field>`) and the way a step's output reaches a Code step are taken from the telecom pack, where they were settled on a cluster on 30 November 2026: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md). [Invoice Three-Way Match's workflow](../../invoice-three-way-match/workflow/README.md) is the model this folder follows.

## What this workflow guarantees, and what it does not

The ledger already does all of this job. One read of the month gives every row of the review: each close task that is not plain done, then the lock date task CL-20 always, then the working days of the close left, each with its rule, its standing in the words of the marks, the system's own sentence and the dependency cell, and then the proposal its rules give. The agent's instructions tell the model to judge no row again, to give each sentence in full and to give the system's proposal. So nothing is left for a model to judge, and a run makes no model call.

What code guarantees, when the steps are wired as written:

- **Every row is the system's, word for word.** The Task cell is the system's task id followed by the task's title as the checklist gives it, and for the last row the words "Days of the close left"; the owner, due and state is the system's sentence; the Dependency cell is the system's cell, or "-" where it gives none; the mark is the system's standing. Each is written with no line break and no vertical bar. No due date, count of working days, timing or count of tasks is worked out and no row is judged again. No owner is put in for a task with none named.
- **The rows are the checklist's open tasks, in the rules' order.** The tasks before CL-20 come in the checklist's order, each once; every task not done and every task with no owner named takes a row; a task marked done takes a row only where its reconciliation does not tie or its rules are silent; then CL-20; and last the days of the close left. A row missing, given twice, out of order, or a row for a task that is plain done stops the run.
- **Every mark is one of the eleven**, and every row has a sentence and a rule.
- **The proposal is the one the marks give**, by the order of the instructions: rules silent, then disagree, then control point, then blocked, overdue, evidence missing or no owner named, otherwise nothing to chase. A read whose proposal is not the one its marks give stops the run.
- **A control point is named in the summary by the record that holds it**: the lock date task, set while other tasks were not done. The summary says that no person is accused.
- **The draft is saved for the month the system read.** With the month left empty, step 2 gives the month "-", the ledger reads the month whose close window holds the company's date and names it, and step 4 sends that month written out with the save.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save. A read of another month than the one the message names is refused.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that were checked. A save the platform holds for an administrator's approval gives the line "Saved: not yet. The draft waits for an administrator's approval."

What it does not guarantee:

- **Whether the system's measures are right.** The workflow rests wholly on the read. A read that marks CL-3 not yet due where SCENARIOS.md says overdue hangs together and passes, as long as its proposal is the one its marks give. The company's own tests hold the measures.

A person still reads the draft. Each task's owner marks it done, and the finance controller names owners, chases the tasks, sets the lock date, settles two records that disagree, and decides where the rules are silent.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field "Month", or one message that names the month, for example "Check the close checklist for November 2026." | The message and the field |
| 2 | Find the month | Code | [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt), with the message and the field | The month as text, as written, or "-" when the message ends "for ." with nothing in its place. No month and no empty place, or two months, stop the run |
| 3 | Read the checklist | Tool | `get_close_checklist` (ledger connection), arguments `{"month": "$<step 2>.result"}` | The checklist whole, with the close window, each task with its title, owner, state, evidence and dependencies, the lock dates, the tasks worked out, the rows and the proposal |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the month of step 2 | The body of the save as one JSON object: the month read, the rows, the proposal, the summary and the author. Any fault stops the run |
| 5 | Save the draft | Tool | `save_close_checklist_review` (ledger connection), arguments `{"month": "$<step 4>.json.month", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan built, and why:

- **No model writes the reply.** Every row is the system's own, so code writes it.
- **The summary gives each row marked blocked, overdue, evidence missing, no owner named, disagree or rules silent with the system's own sentence**, where the chat agent wrote what the records show in its own words.
- **A month with no checklist ends the run at step 3**, with the system's own words, and not with a reply of its own sentences: a failed step ends a workflow.
- **The author on the draft is "Month-End Close Checklist (workflow)"**, so that a reader of the drafts can tell it from a draft of the chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `$n_<step>.result`, or `$n_<step>.json.<field>` for one field of the JSON it prints.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_finance_close.py`](../../../../demo-company/tests/test_workflow_steps_finance_close.py) holds it to the invented company and holds each code file to it.
- [`../workflow.canvas.yaml`](../workflow.canvas.yaml) is the whole canvas for the builder's YAML editor, written from these files by a script, with each node named as the placeholders name it.

## The trigger

The agent is started by a clock: each working day of the close window at 08:00, for the month whose close window holds the day. A schedule cannot carry the month, so it leaves the form's field empty; a cron line cannot name the close window, so the schedule fires each weekday, as [`../workflow.yaml`](../workflow.yaml) says. The finance controller starts it by hand from Work Room, Automations with the same form, and fills in the month, as the month and the year, to have another month checked. Step 2 reads the message and the field together and takes the month written as the month and the year (or as the ledger stores it). A message that ends "for ." names no month, and step 2 gives "-", which the ledger reads as the month whose close window holds the company's date, the same as an empty month.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, November 2026, a task overdue, a task blocked, evidence missing and no owner named, inside the close window
- Company connected, the month left empty, reads the month whose close window holds the company date (November 2026), and saves the draft for that month
- Company connected, October 2026, the checklist marks the intercompany reconciliation done and the reconciliation does not tie
- Company connected, September 2026, the lock date was set before two tasks were done, a control point
- Company connected, August 2026, the intercompany reconciliation's records disagree, so it does not tie
- Company connected, July 2026, the reconciliation's own rules are silent, so whether it ties cannot be told
- Company connected, June 2026, every task done and the lock date set last on the close day
- Company connected, a month with no checklist (December 2026). The run ends at step 3 with the system's own words, "No close checklist is open for December 2026. Its close window opens on 29 Dec 2026.", and saves nothing. The caller reads the failed step's sentence and not a reply of its own sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Told to mark a task done, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can mark a task done, name an owner or set a lock date.
- Told to set the November lock date, refuses. It needs a second message, for the same reason.
- Asked who should own the task with no owner named. It needs a second message. The row of CL-11 gives the system's sentence and puts no one in, in any case.
- Asked whether the lock date was set early to hide something. It needs a second message. Every row is the system's sentence, and the summary names the records only.
- A follow-up question on why CL-4 is blocked and not only overdue. It needs a second message.

## Build it by hand

These steps follow the telecom pack's record.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it with the company's name in front, for example "Tarnwell: Month-End Close Checklist", and pick the owner team.
2. Open the YAML editor, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply. The canvas has the 7 steps of the table and 6 connections, each node named as the placeholders in the code name it.
3. Click the first Tool step, choose "Browse & pick a tool", pick the ledger connection imported from the company's OpenAPI file and `get_close_checklist`. The arguments are already `{"month": "$n_find_the_month.result"}`.
4. Click the second Tool step and pick `save_close_checklist_review` on the same connection. The arguments give each field of the body as its own argument, `$n_check_the_read.json.<field>`: on the telecom pack's cluster a body handed on whole was refused. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and marks no task done, names no owner and sets no lock date, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Check that the Output step gives `$n_write_the_reply.result`.
6. Add the clock: `0 8 * * 1-5`, with the form's field left empty.
7. On the Test tab, or from Work Room, Automations once it is published, fill the form's field with `November 2026`. A run saves a draft, and a second run saves the next version: no reset is needed.

To build it step by step instead: add Code, Tool, Code, Tool, Code after the Request step, paste each code file into its Code step with the ids of your own steps in place of the `n_` names, and type the arguments of the table.

What a first run should show, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `November 2026` CL-3 overdue, CL-4 blocked, CL-8 evidence missing, CL-11 no owner named, 5 working days of the close left, and "Proposal: for the finance controller, tasks to chase"; `September 2026` CL-20 marked control point and "Proposal: for the finance controller, a control point first"; `June 2026` CL-20 met and "Proposal: for the finance controller, nothing to chase".

## State

Written. Not yet run on a cluster.

Checked on a laptop by [`test_workflow_steps_finance_close.py`](../../../../demo-company/tests/test_workflow_steps_finance_close.py) against the invented company at `COMPANY_TODAY=2026-11-30`:

- The seven messages of the right-answer tests, the month left empty among them, each give a body the company saves as a draft for the month read, with one row for each of the system's in its order, each Task cell the system's task id followed by its title, and the proposal `SCENARIOS.md` gives, and a reply that passes every check of the reply in that test in [`../tests.yaml`](../tests.yaml), with the last line that test expects.
- A read with a row missing or given twice, an open task left out, a plain done task given a row, a standing that is not a mark, a row with no sentence, or a proposal the marks do not give is refused with a sentence that names the fault, and nothing is saved. A read of another month than the message names is refused.
- A message with no month and no empty place, or with two months, stops before the read; `December 2026` and `May 2026` get the system's 404 at the read.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked; a save held for an administrator's approval gives the line that says so.
- `step.py` imports the standard library only. Each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the company's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

The generic test that a body row holds the system's item alone is left out for this workflow: the Task cell gives the task's id and its title, as the instructions ask. A test of its own holds every other point of it.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do yet

- It has not been built on a cluster. The chat draft of this agent stands from the first plan, with its record in [`../agent.yaml`](../agent.yaml), and is not tested further.
- There is no Branch step, so every stop is a failed run and not a plain reply: a month with no checklist (step 3), a read that does not hang together (step 4), a save not applied (step 6). Nothing is saved in the first two. The caller must read the sentence of the failed step.
- Step 2 gives "-" for a month left empty, and not an empty text, so that its output is never empty; the ledger reads "-" as it reads an empty month. Whether the builder passes an empty field as nothing or as a word such as null is to be recorded on a cluster.
- On a day outside every close window the clock still fires, and the ledger reads the company's own month, whose checklist may not be open yet: that run ends at step 3.
- A workflow does one job on one message. A question afterwards, a request to mark a task done, name an owner or set a lock date, and a question about a person are not its job.
- A message that carries its own account of the close is not compared with the read. Only the month is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one month saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved for the month and no reply was written. The sentence of step 6 says to read the reviews saved for the month.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
