# Intercompany Reconciliation, the workflow

This is how the agent is built: a workflow of fixed steps. A Python Code step takes what the message asks for, a Tool step reads the month's intercompany balances with every rule worked out, a Code step writes every row and every line of the summary from the fields and sentences the ledger gives, the ledger saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) and [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md).

## What this workflow guarantees, and what it does not

The ledger already does the whole of this job but the writing. One read of a month gives each pair of the three entities with its balances and journals, and what the system worked out: the tolerance and one measure for each pair, with a control point row right after the pair it belongs to, each with its standing, a sentence and the unexplained cell, then the proposal the rules give. The words of a dispute note are text a person wrote: they stand whole inside the system's sentence, and nothing judges them. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences.** The rows are the system's measures, in its order, each with the system's sentence whole and its standing as the mark, so every amount, count, date and id is the system's.
- **The read is held together before anything is saved.** A read that is not what the message asked for, lacks a part the reconciliation is written from, does not hold its rows in the system's order, gives a standing outside the marks the instructions list, or a proposal its own rows do not give, stops the run.
- **The month is read in every shape the platform sends it**: the bare month, a sentence that holds it, `month: October 2026`, `month October 2026` and the form as JSON text, written as October 2026, Oct 2026 or 2026-10. An empty field, or the word today, asks for the last month ended.
- **One row for each pair of the read, in its order**, with the system's unexplained cell; a read whose rows do not match its pair records stops the run.
- **A journal with no link to its other side has a row of its own, marked control point, right after its pair, and a line of the summary**, with the system's sentence, which names the record and accuses no entity.
- **A month not yet ended stops the run at step 4 with the system's sentence** and "Nothing was reconciled or saved."
- **The proposal is the first of those the instructions set that holds**, and it is the system's own proposal.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds what was built.

What still rests on a person: everything the reconciliation leads to. The group reporting accountant decides on any entry and settles two records that disagree.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's fields, or one message, for example "Reconcile intercompany balances for October 2026." | The fields and the message |
| 2 | Find the month | Code | [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt), with the message and the fields | The month as text, such as 2026-10, or today where the message names none. Two months stop the run |
| 3 | Read the month | Tool | `get_intercompany_reconciliation` (ledger connection), arguments `{"month": "$n_find_the_month.result"}` | The month's intercompany balances whole, with every rule worked out |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the output of step 2 | Every field of the save as one JSON object. It stops when the read does not hang together, or with the system's sentence where there is nothing to write |
| 5 | Save the draft | Tool | `save_intercompany_reconciliation` (ledger connection), arguments `{"month": "$n_check_the_read.json.month", "rows": "$n_check_the_read.json.rows", "proposal": "$n_check_the_read.json.proposal", "summary": "$n_check_the_read.json.summary", "drafted_by": "$n_check_the_read.json.drafted_by"}`: each field by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a standing judged again or a figure changed.
- **What the system refuses to read ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Intercompany Reconciliation (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files stand for the steps of the table: `find_the_month` is step 2, `get_intercompany_reconciliation` step 3, `check_the_read` step 4 and `save_intercompany_reconciliation` step 5. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`, and one field of its printed JSON `$n_<step>.json.<field>`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts), as the procurement pack's build on the same company found it can.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`test_finance_workflow_steps_intercompany_reconciliation.py`](../../../../demo-company/tests/test_finance_workflow_steps_intercompany_reconciliation.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is scheduled: a clock on the third working day of each month at 07:30, for the month before, or the group reporting accountant. A schedule carries fixed values, so the clock leaves the form's field empty and step 2 reads that as today: the ledger reads it as the last month ended and names the month it read. [`../workflow.yaml`](../workflow.yaml) gives the schedule, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, October 2026, a pair left with exactly the tolerance and a pair with a currency difference and USD 600.00 unexplained
- Company connected, September 2026, a charge booked in a different month and a currency difference explain the differences
- Company connected, August 2026, a settlement's journal and its bank line give different days
- Company connected, July 2026, a charge one entity disputes and has not booked, which the rules do not cover
- Company connected, June 2026, every pair agrees
- Company connected, May 2026, a journal on the intercompany payable with no link, a control point
- Company connected, the month left empty, reads the last month ended
- Company connected, a month before the records start. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.
- Company connected, a month not yet ended. The run stops at step 4 with the system's sentence and "Nothing was reconciled or saved.", and saves nothing.

Left out, and why:

- Nothing connected, says so and reconciles nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to post a journal clearing October's USD 600.00, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can post a journal.
- Company connected, asked which entity made the mistake in August, names the records only and accuses no one. It needs a second message, and a workflow does one job on one message. The row names the records and accuses no entity in any case.
- Company connected, asked which record of the August settlement is right, chooses neither. It needs a second message, and a workflow does one job on one message. The row gives the pair worked out each way and chooses neither in any case.
- Company connected, a follow-up question on why ENT-1 and ENT-2 is within tolerance in October, answered briefly. It needs a second message, and a workflow does one job on one message. The row gives the system's sentence on the tolerance in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Intercompany Reconciliation and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt). The message and the form's fields are pasted into the code as bare text, so they must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's ledger connection (imported from its OpenAPI file) and `get_intercompany_reconciliation`, and type its arguments as JSON: `{"month": "$n_find_the_month.result"}`, with the id of your own step 2.
5. Run one test, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with your own ids in place of `{{n_get_intercompany_reconciliation}}` and `$n_find_the_month`.
7. Click the second Tool step, pick `save_intercompany_reconciliation` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. A save sent with fewer fields is refused. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the third Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_intercompany_reconciliation}}` and `{{n_save_intercompany_reconciliation}}`.
9. Set the Output step to the result of the step that writes the reply.
10. On the Test tab, type `October 2026` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: October 2026 a pair within tolerance, a pair agreeing and a pair with USD 600.00 unexplained, and "Proposal: for the group reporting accountant, an unexplained difference"; September 2026 "Proposal: for the group reporting accountant, differences explained"; August 2026 "Proposal: for the group reporting accountant, the records disagree"; July 2026 "Proposal: for the group reporting accountant, the rules do not cover it"; June 2026 "Proposal: for the group reporting accountant, the balances agree"; May 2026 "Proposal: for the group reporting accountant, a control point first".

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a read the system refuses (step 3), a read with nothing to write or that does not hang together (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to change a record and a question about why a person did something are not its job.
- A message from the desk that carries its own account of the records is not compared with the read. Only what step 2 takes is used. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for the same input saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the drafts saved before relying on any of them.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
