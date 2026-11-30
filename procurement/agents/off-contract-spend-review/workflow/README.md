# Off-Contract Spend Review, the workflow form

This form is a workflow of fixed steps with no model in it: two Code steps take the cost centre and the month from the message, a tool reads the month with the procurement system's measure of every spend line, a Python Code step holds that review to the lines that were read and to the rules' order, the procurement system saves the draft review, and code writes the reply. It is the form the agent is built in since 30 November 2026. Use it when the clock, the desk or a person in Work Room starts the work with a cost centre and a month and the result must be a saved draft and a reply in which every amount, every share, every mark and the proposal are the system's. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the record in the insurance workflow folders, for example [Provider Invoice Check](../../../../insurance/agents/provider-invoice-check/workflow/README.md), and from the run on a cluster on 29 November 2026 that settled how a step's output reaches a Code step.

## What this form guarantees, and what it does not

Why there is no model step: `get_off_contract_review` returns, for every spend line, every split purchase and the cost centre's month, the supplier cell, the rule, the standing in the words of the marks and the system's sentence, then the proposal its rules give. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to quote each sentence in full and to give the system's proposal. What is left is setting the review out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every amount, every share, every sentence and every mark is the procurement system's.** Each row is the system's line, supplier cell, sentence and standing, copied. Code works out no total, no share and no price difference.
- **The rows are the month's lines, in date order, then the cost centre's month.** One row for each spend line the read gives, in its order, a control point row after the last line it names, and the cost centre's month last and once. A read that leaves a line out, holds one twice, holds them in another order or puts a control point before its lines stops the run.
- **Every mark is one of the eight.** A standing outside the list stops the run, and so does a row that is neither a line read, a control point nor the month.
- **The proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, control point and follow up, as the area file orders them, and stops the run when the system's proposal is another.
- **A control point names the records only.** A row marked control point whose sentence does not say that it names the records stops the run.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save. A month with no spend line stops with the system's sentence.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this form does not guarantee:

- **That the system's review is right.** There is no second opinion in this form. A read that calls a line on contract when another supplier sold it, with the share and the proposal changed to match, hangs together and passes every check above.
- **That the system's sums are right.** Code does not add the lines up or take the share again.
- **Anything the read does not name.** A note a person adds on the desk is not read. A purchase on a card that is not a spend line of the cost centre is not in the month.

A person still reads the draft. The procurement lead decides any follow-up.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the cost centre and the month, for example "Review off-contract spend for CC-115 for October 2026." | The message |
| 2 | Find the cost centre | Code | [`code-step-1-find-the-cost-centre.py.txt`](code-step-1-find-the-cost-centre.py.txt), with the message | One cost centre id as text. A message with no cost centre id, or with two different ids, stops the run |
| 3 | Find the month | Code | [`code-step-2-find-the-month.py.txt`](code-step-2-find-the-month.py.txt), with the message | One month as its name and year, as text. A message with no month, or with two different months, stops the run |
| 4 | Read the month | Tool | `get_off_contract_review` (procurement connection), arguments `{"cost_centre_id": "$<step 2>.result", "month": "$<step 3>.result"}` | The month's spend lines with every off-contract rule measured, the proposal the rules give |
| 5 | Check the read | Code | [`code-step-3-check-the-read.py.txt`](code-step-3-check-the-read.py.txt), with the output of step 4 and the results of steps 2 and 3 | The body of the save as one JSON object: the month, one row for each row the system gives, the proposal, the summary, the author. Any fault stops the run |
| 6 | Save the review | Tool | `save_off_contract_review` (procurement connection), arguments `{"cost_centre_id": "$<step 2>.result", "month": "$<step 5>.json.month", "rows": "$<step 5>.json.rows", "proposal": "$<step 5>.json.proposal", "summary": "$<step 5>.json.summary", "drafted_by": "$<step 5>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 7 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with the outputs of steps 4 and 6 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 8 | Result | Output | `$<step 7>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat form, and why:

- **No model reads the month and no model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are the cost centre with its entity, the month and the lines read; "The rows by mark:" with the system's own sentence; a line naming each control point, only where there is one; who decides, with each row to settle first; and the Saved line.
- **Two Code steps find the case.** A Code step hands on one text, and the read needs two arguments, so the cost centre and the month are each found by a step of their own from the same message.
- **The author on the draft is "Off-Contract Spend Review (workflow form)"**, so that a reader of the drafts can tell the two forms apart.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_procurement_contracts.py`](../../../../demo-company/tests/test_workflow_steps_procurement_contracts.py) holds it to the invented company and holds each code file to it.

## The trigger

The agent's form is "scheduled": a clock on the fourth working day of each month starts one run for each cost centre with a spend line in the month before. A workflow starts with a Request step that takes one message. So each run sends one message, for example `Review off-contract spend for CC-115 for October 2026.` Step 2 takes one pattern, `CC-` and three digits, and step 3 one other, a month's name and a year, and nothing else is taken from the message. The caller reads the reply of step 8, or reads the saved draft from the procurement system with `list_off_contract_reviews`, filtered by `cost_centre_id` and `month`; it lists one item for each version, oldest first, so the last item is the newest draft with its rows, proposal and summary.

The desk sends one message, the instruction for the kind and then the case. Steps 2 and 3 find the one cost centre and the one month in it. A note sent back from the desk is not read: this form has no model step to give it to, and a run with a note saves the same draft again.

This has not been tried. A cron cannot count working days or list the cost centres with a line. Until a run for each cost centre has been started by the clock on a cluster, start it by hand with the message above.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

These steps follow the insurance record. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-cost-centre.py.txt`](code-step-1-find-the-cost-centre.py.txt), and the second and paste [`code-step-2-find-the-month.py.txt`](code-step-2-find-the-month.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes each file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the procurement connection and `get_off_contract_review`, and type its arguments as JSON: `{"cost_centre_id": "$<step 2>.result", "month": "$<step 3>.result"}`.
5. Run one test with a cost centre and a month, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the third Code step and paste [`code-step-3-check-the-read.py.txt`](code-step-3-check-the-read.py.txt). The names `{{n_get_off_contract_review}}`, `$n_find_the_cost_centre` and `$n_find_the_month` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the procurement connection and `save_off_contract_review`, and put `{"cost_centre_id": "$<step 2>.result", "month": "$<step 5>.json.month", "rows": "$<step 5>.json.rows", "proposal": "$<step 5>.json.proposal", "summary": "$<step 5>.json.summary", "drafted_by": "$<step 5>.json.drafted_by"}` in the Arguments box. Each argument names one field of the Code step's JSON (`.json.<field>`): on a cluster the MCP tool takes the body's fields one by one, and a single `body` argument is refused as unknown. This tool writes. Before publishing, either put an Approve step before it or have an admin add a tool approval policy that auto-approves it. This pack auto-approves it, because it saves a draft only and the procurement lead decides afterwards: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the last Code step and paste [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with your own ids in place of `{{n_get_off_contract_review}}` and `{{n_save_off_contract_review}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `Review off-contract spend for CC-115 for October 2026.` Then publish. A second run on the same month saves version 2. `POST /admin/reset/procurement` on the company puts the procurement system back.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`, each for October 2026: `CC-113` nothing to follow up, a share of exactly 10.0%; `CC-115` off-contract spend to follow up; `CC-114` a control point first, with one row marked control point; `CC-125` the records disagree; `CC-126` the rules do not cover it; and `CC-199` a run that fails at step 4 with the system's sentence that it holds no such cost centre. `CC-115` for November 2026 fails at step 4 with the system's sentence that the month has not ended, and `CC-101` for September 2026 stops at step 5 with the system's sentence that no spend line is held.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (`CC-113`, `CC-115`, `CC-114`, `CC-125` and `CC-126` for October 2026), with the rules that must not fire (`CC-113`'s share exactly 10.0%, `CC-125`'s two card lines on one day), the records that disagree (`CC-125`) and the line the rules are silent on (`CC-126`); the cost centre the system does not hold (`CC-199`) and the month not ended (`CC-115`, November 2026), each as a failed read with the system's sentence and nothing saved; and the month with no line (`CC-101`, September 2026), as a stop at the check with the system's sentence. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the five tests of a second message (the refusal to cancel a card, the refusal to stop a supplier, the question of motive, the question of which record is right, the follow-up question), since a workflow holds no conversation: each is the chat form's job.

## State

Written. Not yet run on a cluster.

Checked on a laptop, by [`test_workflow_steps_procurement_contracts.py`](../../../../demo-company/tests/test_workflow_steps_procurement_contracts.py) against the invented company at `COMPANY_TODAY=2026-11-30`.

- The five months pass the check, and the body built from each is saved by the company as version 1 with the proposal of `SCENARIOS.md`. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test for the case.
- Reads that do not hang together are refused, each with a sentence that names the fault: a row missing, a row twice, rows out of order, a standing outside the marks, a proposal the marks do not give, a row with no sentence, a control point that does not say it names the records only, a read of another cost centre. Nothing is saved.
- A message with no cost centre, two cost centres, no month or two months stops before the read. A cost centre the system does not hold fails the read with 404, a month not ended with 409, and a month with no line stops at the check with the system's sentence.
- No reply is written when the saved draft does not hold the rows and the proposal that were sent. A save held for an administrator's approval gives the Saved line that says so.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the company's real answers, once as Python values and once as JSON.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or that the clock can start one run for each cost centre.

## What this form does not do yet

- It has not been built in Studio or run on a cluster: see State.
- There is no Branch step in this design. So every stop is a failed run and not a plain reply: a cost centre the system does not hold or a month not ended (step 4 fails with the system's own words), a month with no line or a read that does not hang together (step 5). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to cancel a card or to stop a supplier, with a question of motive and with nothing connected are the chat form's job. This form answers none of them.
- The person's message reaches two Code steps as source text. Only one narrow pattern is taken by each. A message that holds three single quotes in a row breaks steps 2 and 3.
- The read reaches two Code steps as a value the platform pastes into the code. The size of the read was not tried.
- A run that is started twice for one month saves two drafts, version 1 and version 2. Nothing in the form looks for an earlier draft.
- If the save succeeds and step 7 then stops, a draft is saved and no reply was written. The sentence of step 7 says to read the reviews saved for the cost centre.
- Four Code steps each start a sandbox, a few seconds each.
- The reply is in English and in the one shape of the chat form. A caller that wants fields and not text should read the saved draft.
