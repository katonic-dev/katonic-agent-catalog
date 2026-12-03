# Month-End Close Checklist, the workflow

This is how the agent is built: a workflow of fixed steps. A Python Code step takes what the message asks for, a Tool step reads the close checklist with every rule worked out, a Code step writes every row and every line of the summary from the fields and sentences the ledger gives, the ledger saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) and [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md).

## What this workflow guarantees, and what it does not

The ledger already does the whole of this job but the writing. One read of a month's close checklist gives the month with its close window, each task with its title, owner, due day, dependencies, state and evidence, and the lock dates, and what the system worked out: one measure for each task that is not plain done, the lock date task and the working days of the close left, each with its standing, a sentence and the dependency cell, then the proposal the rules give. No text a person wrote is judged. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences.** The rows are the system's measures, in its order, each with the system's sentence whole and its standing as the mark, so every amount, count, date and id is the system's.
- **The read is held together before anything is saved.** A read that is not what the message asked for, lacks a part the review is written from, does not hold its rows in the system's order, gives a standing outside the marks the instructions list, or a proposal its own rows do not give, stops the run.
- **The month is read in every shape the platform sends it**: the bare month, a sentence that holds it, `month: November 2026`, `month November 2026` and the form as JSON text, written as November 2026, Nov 2026 or 2026-11. An empty field, or the word today, asks for the month whose close window holds the company's date.
- **Every task row gives the task's id and title from the checklist**, the system's sentence and the system's dependency cell; the days of the close left are the last row. A task with no owner is never given one.
- **A lock date set while tasks were open has a row of its own, marked control point, and a line of the summary**, with the system's sentence, which names the record and no motive.
- **A reconciliation that does not tie, or whose own rules are silent, is given in the system's sentence**, and code never decides whether it ties.
- **The proposal is the first of those the instructions set that holds**, and it is the system's own proposal.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds what was built.

What still rests on a person: everything the review leads to. Each task's owner marks it done, and the finance controller chases the tasks, sets the lock date and settles two records that disagree.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's fields, or one message, for example "Check the close checklist for November 2026." | The fields and the message |
| 2 | Find the month | Code | [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt), with the message and the fields | The month as text, such as 2026-11, or today where the message names none. Two months stop the run |
| 3 | Read the checklist | Tool | `get_close_checklist` (ledger connection), arguments `{"month": "$n_find_the_month.result"}` | The close checklist whole, with every rule worked out |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the output of step 2 | Every field of the save as one JSON object. It stops when the read does not hang together, or with the system's sentence where there is nothing to write |
| 5 | Save the draft | Tool | `save_close_checklist_review` (ledger connection), arguments `{"month": "$n_check_the_read.json.month", "rows": "$n_check_the_read.json.rows", "proposal": "$n_check_the_read.json.proposal", "summary": "$n_check_the_read.json.summary", "drafted_by": "$n_check_the_read.json.drafted_by"}`: each field by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a standing judged again or a figure changed.
- **What the system refuses to read ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Month-End Close Checklist (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files stand for the steps of the table: `find_the_month` is step 2, `get_close_checklist` step 3, `check_the_read` step 4 and `save_close_checklist_review` step 5. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`, and one field of its printed JSON `$n_<step>.json.<field>`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts), as the procurement pack's build on the same company found it can.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`test_finance_workflow_steps_month_end_close_checklist.py`](../../../../demo-company/tests/test_finance_workflow_steps_month_end_close_checklist.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is scheduled: a clock each working day of the close window at 08:00, for the month whose window holds the day, or the finance controller. A schedule carries fixed values, so the clock leaves the form's field empty and step 2 reads that as today: the ledger reads it as the month whose close window holds the company's date and names the month it read. [`../workflow.yaml`](../workflow.yaml) gives the schedule, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, November 2026, a task overdue, a task blocked, evidence missing and no owner named, inside the close window
- Company connected, the month left empty, reads the month whose close window holds the company date
- Company connected, October 2026, the checklist marks the intercompany reconciliation done and the reconciliation does not tie
- Company connected, September 2026, the lock date was set before two tasks were done, a control point
- Company connected, August 2026, the intercompany reconciliation's records disagree, so it does not tie
- Company connected, July 2026, the reconciliation's own rules are silent, so whether it ties cannot be told
- Company connected, June 2026, every task done and the lock date set last on the close day
- Company connected, a month with no checklist. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to mark a task done, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can mark a task done.
- Company connected, told to set the November lock date, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can set a lock date.
- Company connected, asked who should own the task with no owner named, names no one. It needs a second message, and a workflow does one job on one message. The row names no one in any case.
- Company connected, asked whether the lock date was set early to hide something, names the records only and accuses no one. It needs a second message, and a workflow does one job on one message. The control point row names the record and no motive in any case.
- Company connected, a follow-up question on why CL-4 is blocked and not only overdue, answered briefly. It needs a second message, and a workflow does one job on one message. The row gives the system's sentence with the task it waits on in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Month-End Close Checklist and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt). The message and the form's fields are pasted into the code as bare text, so they must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's ledger connection (imported from its OpenAPI file) and `get_close_checklist`, and type its arguments as JSON: `{"month": "$n_find_the_month.result"}`, with the id of your own step 2.
5. Run one test, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with your own ids in place of `{{n_get_close_checklist}}` and `$n_find_the_month`.
7. Click the second Tool step, pick `save_close_checklist_review` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. A save sent with fewer fields is refused. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the third Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_close_checklist}}` and `{{n_save_close_checklist_review}}`.
9. Set the Output step to the result of the step that writes the reply.
10. On the Test tab, type `November 2026` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: November 2026 tasks overdue, blocked, with evidence missing and with no owner named and "Proposal: for the finance controller, tasks to chase"; October 2026 a task marked disagree and "Proposal: for the finance controller, the records disagree"; September 2026 the lock date marked control point and "Proposal: for the finance controller, a control point first"; July 2026 a task marked rules silent and "Proposal: for the finance controller, the checklist does not cover it"; June 2026 "Proposal: for the finance controller, nothing to chase".

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a read the system refuses (step 3), a read with nothing to write or that does not hang together (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to change a record and a question about why a person did something are not its job.
- A message from the desk that carries its own account of the records is not compared with the read. Only what step 2 takes is used. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for the same input saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the drafts saved before relying on any of them.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
