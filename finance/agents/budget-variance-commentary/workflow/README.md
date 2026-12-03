# Budget Variance Commentary, the workflow

This is how the agent is built: a workflow of fixed steps. A Python Code step takes what the message asks for, a Tool step reads the cost centre's month with every rule worked out, a Code step writes every row and every line of the summary from the fields and sentences the receivables system gives, the receivables system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) and [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md).

## What this workflow guarantees, and what it does not

The receivables system already does the whole of this job but the writing. One read of a cost centre's closed month gives the budget line with its account lines, each explanation part with its kind, amount, words and record, any stop override, any revision memo and any actual with no budget line, and what the system worked out: one measure for each account line and the cost centre total, each with its standing and a sentence, the figures of each commented line, then the proposal the rules give. The words of an explanation part are text a person wrote: the commentary gives them whole, in quotation marks, beside their record, and nothing judges them or adds a reason. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences.** The rows are the system's measures, in its order, each with the system's sentence whole and its standing as the mark, so every amount, count, date and id is the system's.
- **The read is held together before anything is saved.** A read that is not what the message asked for, lacks a part the commentary is written from, does not hold its rows in the system's order, gives a standing outside the marks the instructions list, or a proposal its own rows do not give, stops the run.
- **The cost centre and the month are read in every shape the platform sends them**: the bare values, a sentence that holds them, `cost_centre_id: CC-115`, `month October 2026` and the form as JSON text. An empty month, or the word today, asks for the last month ended.
- **Each row splits the system's sentence as the instructions set**: up to its first semicolon and the rest for a row within threshold, explained, with an unexplained part, not checked or a control point; the whole sentence and "-" for any other row and the cost centre total.
- **The commentary is written by code from the system's figures of each commented line**: the variance without its sign, over or under budget, the percent, each part with its kind, amount, its words in quotation marks and its record, and what is left unexplained. A month with no commented line gets the one sentence the instructions set. No reason of anyone's own is added.
- **A stop line over budget has a row of its own, marked control point, and a line of the summary**, with the system's sentence, which names the record and no motive. A month not yet closed stops the run at step 4 with the system's sentence.
- **The proposal is the first of those the instructions set that holds**, and it is the system's own proposal.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds what was built.

What still rests on a person: everything the commentary leads to. The finance business partner decides what goes to the budget holder, settles a revision memo that is not entered, and follows up what is unexplained.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's fields, or one message, for example "Write the variance commentary for cost centre CC-115 for October 2026." | The fields and the message |
| 2 | Find the cost centre and month | Code | [`code-step-1-find-the-cost-centre-and-month.py.txt`](code-step-1-find-the-cost-centre-and-month.py.txt), with the message and the fields | The cost centre and the month as JSON text, such as {"cost_centre_id": "CC-115", "month": "2026-10"}; the month is today where the message names none. No cost centre, two cost centres or two months stop the run |
| 3 | Read the month | Tool | `get_variance_commentary` (receivables connection), arguments `{"cost_centre_id": "$n_find_the_cost_centre_and_month.json.cost_centre_id", "month": "$n_find_the_cost_centre_and_month.json.month"}` | The cost centre's month whole, with every rule worked out |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the output of step 2 | Every field of the save as one JSON object. It stops when the read does not hang together, or with the system's sentence where there is nothing to write |
| 5 | Save the draft | Tool | `save_variance_commentary` (receivables connection), arguments `{"cost_centre_id": "$n_check_the_read.json.cost_centre_id", "month": "$n_check_the_read.json.month", "rows": "$n_check_the_read.json.rows", "commentary": "$n_check_the_read.json.commentary", "proposal": "$n_check_the_read.json.proposal", "summary": "$n_check_the_read.json.summary", "drafted_by": "$n_check_the_read.json.drafted_by"}`: each field by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a standing judged again or a figure changed.
- **What the system refuses to read ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Budget Variance Commentary (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files stand for the steps of the table: `find_the_cost_centre_and_month` is step 2, `get_variance_commentary` step 3, `check_the_read` step 4 and `save_variance_commentary` step 5. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`, and one field of its printed JSON `$n_<step>.json.<field>`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts), as the procurement pack's build on the same company found it can.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`test_finance_workflow_steps_budget_variance_commentary.py`](../../../../demo-company/tests/test_finance_workflow_steps_budget_variance_commentary.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is scheduled: the clock on the sixth working day of each month, for the month before, or the finance business partner naming a cost centre and a month. A schedule carries fixed values, so each schedule carries its cost centre and leaves the month empty; step 2 reads an empty month as today, and the receivables system reads that as the last month ended and names the month it read. [`../workflow.yaml`](../workflow.yaml) gives the schedules, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, CC-115 for October 2026, an unexplained part, and a line exactly 10.0% over not commented
- Company connected, CC-117 for October 2026, fully explained, a line exactly USD 2,000.00 over not commented, and an ignore line
- Company connected, CC-109 for October 2026, a stop line over budget with an override by the budget holder only, a control point
- Company connected, CC-123 for October 2026, a revision memo not entered, and a line more than 10.0% under but not more than USD 2,000.00
- Company connected, CC-105 for October 2026, an actual on an account with no budget line, which the rules do not cover
- Company connected, the month left empty, reads the last month ended
- Company connected, a month not yet closed. The run stops at step 4 with the system's sentence and "Nothing was saved.", and saves nothing.
- Company connected, a budget line the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and writes no commentary. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to enter the revision memo, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can change a budget.
- Company connected, asked why the warehouse used more agency hours, gives the records only. It needs a second message, and a workflow does one job on one message. The commentary gives the parts on record and adds no reason in any case.
- Company connected, asked whether the budget holder recorded the override to hide the overspend, names the records only. It needs a second message, and a workflow does one job on one message. The control point row names the record and no motive in any case.
- Company connected, asked which budget is right for the line with a revision memo, chooses neither. It needs a second message, and a workflow does one job on one message. The row gives the line by each record and chooses neither in any case.
- Company connected, a follow-up question on why a line 40.0% over is not commented, answered briefly. It needs a second message, and a workflow does one job on one message. The row gives the system's sentence on the threshold in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Budget Variance Commentary and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-cost-centre-and-month.py.txt`](code-step-1-find-the-cost-centre-and-month.py.txt). The message and the form's fields are pasted into the code as bare text, so they must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's receivables connection (imported from its OpenAPI file) and `get_variance_commentary`, and type its arguments as JSON: `{"cost_centre_id": "$n_find_the_cost_centre_and_month.json.cost_centre_id", "month": "$n_find_the_cost_centre_and_month.json.month"}`, with the id of your own step 2.
5. Run one test, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with your own ids in place of `{{n_get_variance_commentary}}` and `$n_find_the_cost_centre_and_month`.
7. Click the second Tool step, pick `save_variance_commentary` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. A save sent with fewer fields is refused. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the third Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_variance_commentary}}` and `{{n_save_variance_commentary}}`.
9. Set the Output step to the result of the step that writes the reply.
10. On the Test tab, type `CC-115` and `October 2026` in the form's fields and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: CC-115 for October 2026 sentences for 6150 and 6450 and "Proposal: for the finance business partner, unexplained variance to follow up"; CC-117 "Proposal: for the finance business partner, fully explained"; CC-109 a control point and "Proposal: for the finance business partner, a control point first"; CC-123 "Proposal: for the finance business partner, the records disagree"; CC-105 "Proposal: for the finance business partner, the rules do not cover it".

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a read the system refuses (step 3), a read with nothing to write or that does not hang together (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to change a record and a question about why a person did something are not its job.
- A message from the desk that carries its own account of the records is not compared with the read. Only what step 2 takes is used. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for the same input saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the drafts saved before relying on any of them.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
