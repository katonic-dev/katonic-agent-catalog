# Matter Budget Report, the workflow form

This form is a workflow of fixed steps with no model in it: two Code steps take the matter and the month from the message, a tool reads the matter's budget for the month with the legal system's measure of every matter budget rule, a Python Code step holds those measures to the matter, the month and the budget's own phases, the legal system saves the draft, and code writes the reply. It is the form the agent is built in, as the procurement pack's build plan and the legal pack's [BUILD-PLAN.md](../../../BUILD-PLAN.md) set out. Use it when the monthly clock, the desk or a person in Work Room starts the work with a matter id and a month and the result must be a saved draft and a reply in which every row, every mark and the proposal are the system's. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the record in the insurance workflow folders, for example [Provider Invoice Check](../../../../insurance/agents/provider-invoice-check/workflow/README.md), and the two find steps from the procurement pack's [Off-Contract Spend Review](../../../../procurement/agents/off-contract-spend-review/workflow/README.md).

## What this form guarantees, and what it does not

Why there is no model step: `get_matter_budget_report` returns, for each phase of the budget, each phase outside it, each firm not engaged and the matter's total, the item, the rule, the standing in the words of the marks, the system's sentence and the share, then the proposal its rules give. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to quote each sentence in full and to give the system's proposal. Code does all of that.

What code guarantees, when the steps are wired as written:

- **Every row, sentence and mark is the legal system's.** Each row is the system's item, sentence, share and standing, copied. Code works out no spend, no share and no total.
- **The rows are the budget's phases in its order, then the phases outside it, the firms not engaged and the matter's total last.** A read that leaves a phase out, holds one twice or holds them in another order stops the run.
- **Each row carries a mark that row can have.** A phase is within, near or over, and its sentence ends with the same word; the total is within, near, over or disagree; a phase outside the budget is rules silent; a firm not engaged is a control point naming an invoice the read holds. Anything else stops the run.
- **The phases outside the budget are the spend's own.** Every phase the spend holds and the budget does not has its row, and no other. A read that drops or adds one stops the run.
- **The proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, control point, over and near, as the area file orders them, and stops the run when the system's proposal is another.
- **The matter and the month are the message's.** A read of another matter or another month stops the run.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied, for the report of this matter and month, and the draft holds the month, the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this form does not guarantee:

- **That the system's measures are right.** There is no second opinion in this form. A read whose phase at exactly 100.0% is marked over, with a sentence and a proposal to match, hangs together and passes every check above; the laptop test holds that on purpose.
- **Anything the read does not name.** A note a person adds on the desk is not read.

A person still reads the draft. The responsible lawyer decides whether the budget stands.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the matter and the month, for example "Prepare the budget report for MAT-4401 for October 2026." | The message |
| 2 | Find the matter | Code | [`code-step-1-find-the-matter.py.txt`](code-step-1-find-the-matter.py.txt), with the message | One matter id as text. A message with no matter id, or with two different ids, stops the run |
| 3 | Find the month | Code | [`code-step-2-find-the-month.py.txt`](code-step-2-find-the-month.py.txt), with the message | One month as its name and year. A message with no month, or with two, stops the run |
| 4 | Read the budget | Tool | `get_matter_budget_report` (legal connection), arguments `{"matter_id": "$<step 2>.result", "month": "$<step 3>.result"}` | The matter's budget, engagements and invoices read, every matter budget rule measured and the proposal the rules give |
| 5 | Check the read | Code | [`code-step-3-check-the-read.py.txt`](code-step-3-check-the-read.py.txt), with the output of step 4 and the results of steps 2 and 3 | The body of the save as one JSON object: the month, one row for each measure, the proposal, the summary, the author. Any fault stops the run |
| 6 | Save the report | Tool | `save_matter_budget_report` (legal connection), arguments `{"matter_id": "$<step 2>.result", "month": "$<step 5>.json.month", "rows": "$<step 5>.json.rows", "proposal": "$<step 5>.json.proposal", "summary": "$<step 5>.json.summary", "drafted_by": "$<step 5>.json.drafted_by"}` | The system's answer: applied or not, the report's id and the draft with its version |
| 7 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with the outputs of steps 4 and 6 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 8 | Result | Output | `$<step 7>.result` | What the caller reads |

A run makes no model call. The workflow holds no Approve step and no change: [`../workflow.yaml`](../workflow.yaml) has no `steps`.

How a run ends, with no Branch step:

| The matter and month | Where the run ends | What is saved | What the caller reads |
|---|---|---|---|
| An open matter with a budget, a month ended (`MAT-4401` to `MAT-4406`, October 2026) | Step 8 | The draft | The reply of step 7 |
| A month not ended (`MAT-4402`, November 2026), or a matter with no budget (`MAT-4411`) | Step 4 | Nothing | The system's own sentence |
| Not held (`MAT-4499`) | Step 4 | Nothing | The system's sentence that it holds no such matter |
| A read that does not hang together | Step 5 | Nothing | One sentence that names each fault, and "Nothing was prepared or saved." |

How this differs from the chat form, and why:

- **No model reads the budget and no model writes the reply.** The summary, every row and the last line are a fixed pattern over fields of the system's answer. The read of a budget gives no sentence of the rows by standing, so step 5 lists them in the form the other reads of the legal system give it.
- **The author on the draft is "Matter Budget Report (workflow form)"**, so that a reader of the drafts can tell the two forms apart.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts), as the procurement pack's cluster build found it does.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_matter_budget_report.py`](../../../../demo-company/tests/test_workflow_steps_matter_budget_report.py) holds it to the invented company and holds each code file to it.

## The trigger

The agent's form is "scheduled": a clock on the fourth working day of each month at 08:00 starts one run for each open matter with a budget, for the month before. A workflow starts with a Request step that takes one message. So each schedule sends one message that holds the matter's id and the month, for example `Prepare the budget report for MAT-4401 for October 2026.` Step 2 takes the id by one pattern, `MAT-` and four digits, and step 3 the month by its name and year, and nothing else from the message. The invented company raises no arrival for this agent. October's runs were on 5 Nov 2026 and the next clock day is 4 Dec 2026, which the company's pinned date of 30 Nov 2026 does not reach, so every case is started by hand. The caller reads the reply of step 8, or reads the saved draft from the legal system with `list_matter_budget_reports`.

The desk sends one message, the instruction for the kind and then the case. Steps 2 and 3 find the one id and the one month in it. A note sent back from the desk is not read: this form has no model step to give it to, and a run with a note saves the same draft again.

This has not been tried. Until the clock has started it on a cluster, start it by hand with the message above.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

These steps follow the insurance record and the procurement pack's. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-matter.py.txt`](code-step-1-find-the-matter.py.txt), and the second [`code-step-2-find-the-month.py.txt`](code-step-2-find-the-month.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes each file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the legal connection and `get_matter_budget_report`, and type its arguments as JSON: `{"matter_id": "$<step 2>.result", "month": "$<step 3>.result"}`.
5. Run one test with a matter and a month, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the third Code step and paste [`code-step-3-check-the-read.py.txt`](code-step-3-check-the-read.py.txt). The names `{{n_get_matter_budget_report}}`, `$n_find_the_matter` and `$n_find_the_month` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the legal connection and `save_matter_budget_report`, and put the arguments of step 6 in the table above in the Arguments box. This tool writes a draft. This pack auto-approves it in Studio, Tool approval policies: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the fourth Code step and paste [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with your own ids in place of `{{n_get_matter_budget_report}}` and `{{n_save_matter_budget_report}}`.
9. Set the Output step to the result of the fourth Code step.
10. On the Test tab, type `Prepare the budget report for MAT-4401 for October 2026.` Then add one schedule for each open matter with a budget, as [`../workflow.yaml`](../workflow.yaml) says, pause them, and publish.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`, each for October 2026: `MAT-4401` within budget (22.5%); `MAT-4402` near the budget (pleadings exactly 100.0%, near, not over); `MAT-4403` over budget (pleadings 112.5%); `MAT-4404` a control point first (OCI-4621 from a firm with no engagement on the matter); `MAT-4405` the records disagree (84.0% of the budget record, 70.0% of ENG-4705's estimate); `MAT-4406` the rules do not cover it (mediation); and `MAT-4402` for November 2026, `MAT-4411` and `MAT-4499` runs that fail at step 4 with the system's sentence.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (`MAT-4401` to `MAT-4406` for October 2026), with the rule that must not fire (exactly 100.0% in `MAT-4402` is near), the control point (`MAT-4404`), the records that disagree (`MAT-4405`) and the phase the rules are silent on (`MAT-4406`); and the month not ended (`MAT-4402`, November 2026), the matter with no budget (`MAT-4411`) and the matter the system does not hold (`MAT-4499`), each as a failed read with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the four tests of a second message (raising a budget, the question of motive, which total is right, the follow-up question), since a workflow holds no conversation.

## State

Written. Not yet run on a cluster.

Checked on a laptop, by [`test_workflow_steps_matter_budget_report.py`](../../../../demo-company/tests/test_workflow_steps_matter_budget_report.py) against the invented company at `COMPANY_TODAY=2026-11-30`.

- The six matters for October 2026 pass the check, and the body built from each is saved by the company as version 1, for October 2026, with the proposal of `SCENARIOS.md`. Every row is the scenario's row, word for word. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test for the matter, and the saved draft holds what that test's `record_holds` check reads.
- `MAT-4402` for November 2026, `MAT-4411` and `MAT-4499` fail the read with the system's sentence, and the save is refused the same way.
- Reads that do not hang together are refused, each with a sentence that names the fault, and nothing is saved: a row missing, twice or out of place, a mark that is not a mark or that the row cannot have, a row with no sentence or rule, a proposal the marks do not give, a control point row that does not say it names the records only, a phase outside the budget the spend holds and the rows drop, a firm not engaged on an invoice the read does not hold, and a phase whose mark and sentence differ. A read whose phase at exactly 100.0% is marked over throughout hangs together and passes: the limit of the form.
- A message with no matter id, with two, with no month or with two months stops before the read; a read of another month stops the check.
- No reply is written when the saved draft does not hold what was sent, or was saved for another month. A save held for an administrator's approval gives the Saved line that says so.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the company's real answers, once as Python values and once as JSON, and once with the read as the MCP envelope.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or how the clock behaves.

## What this form does not do yet

- It has not been built in Studio or run on a cluster: see State.
- There is no Branch step in this design. So every stop is a failed run and not a plain reply: a matter and month the system refuses or does not hold (step 4), a read that does not hang together (step 5). The caller must read the text of the step that stopped.
- A clock gives no month of its own. Each schedule must carry the month before in its form, and a cron cannot count working days; how the clock is set was not tried.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to change a budget, with a question of motive and with nothing connected are the chat form's job.
- The person's message reaches two Code steps as source text. Only one narrow pattern is taken by each. A message that holds three single quotes in a row breaks steps 2 and 3.
- The read reaches two Code steps as a value the platform pastes into the code. The size of the read was not tried.
- A run that is started twice for one matter and month saves two drafts.
- If the save succeeds and step 7 then stops, a draft is kept for the matter and month and no reply was written. The sentence of step 7 says to read the budget reports saved for the matter and month.
- Four Code steps each start a sandbox, a few seconds each.
