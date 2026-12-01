# Forecast Preparation, the workflow form

This form is a workflow of fixed steps with no model in it: a tool reads one owner's forecast for the quarter running with the sales system's measure of every figure and check, a Python Code step holds that forecast to the seven rows in their order and to the rules' order, the sales system saves the draft forecast, and code writes the reply. It is the form the agent is built in. Use it when the clock, the desk or a person in Work Room starts the work with an owner's employee id and a quarter, or the word today, and the result must be a saved draft and a reply in which every amount, every percentage, every mark and the proposal are the system's. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the procurement pack's workflow folders, for example [Contract Renewal Watch](../../../../procurement/agents/contract-renewal-watch/workflow/README.md), and from the record there of how a step's output reaches a Code step on a cluster.

## What this form guarantees, and what it does not

Why there is no model step: `get_forecast_preparation` returns, for each of the seven figures and checks (quota, closed won, commit, commit stages, best case and pipeline, forecast and gap, call), the rule, the standing in the words of the marks and the system's sentence with every amount and percentage, then the proposal its rules give. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to give each sentence as the system gives it and to give the system's proposal. What is left is setting the forecast out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every amount, every percentage and every mark is the sales system's.** Each row is the system's name, sentence, rule and standing, copied. Code adds up nothing and works out no forecast, no gap and no share.
- **The rows are the seven figures and checks, each once, in their order.** A read that leaves one out, holds one twice or holds them in another order stops the run.
- **Every mark is one of the eight.** A standing outside the list stops the run.
- **The proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, control point, and not met or differs, as the area file orders them, and stops the run when the system's proposal is another.
- **A control point names the records only.** A row marked control point whose sentence does not say that it names the records stops the run.
- **A read for another owner or another quarter saves nothing.** The run stops with one sentence that names each fault, before the save. Where the message asked for the quarter running, the read's quarter is the one the system names.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this form does not guarantee:

- **That the system's forecast is right.** There is no second opinion in this form. A read that calls a commit at propose met and a call that differs standing, with the proposal changed to match, hangs together and passes every check above. The laptop test holds a case of this kind on purpose.
- **That the system's sums are right.** Code does not add up the opportunities or work out the share of the call.
- **Anything the read does not name.** A note a person adds on the desk is not read. An opportunity outside the quarter is not in the forecast, whatever a person expects.

A person still reads the draft. The sales director decides the team's forecast.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the owner and the quarter, for example "Prepare the forecast of EMP-0000 for 2026-Q4." or "... for today." | The message |
| 2 | Find the forecast | Code | [`code-step-1-find-the-forecast.py.txt`](code-step-1-find-the-forecast.py.txt), with the message | The forecast's id as text: FCS-, the owner and the quarter, or FCS- and the owner alone where the message gives today, a hyphen or nothing for the quarter. No owner, two owners, two quarters or anything else in the quarter's place stops the run |
| 3 | Read the forecast | Tool | `get_forecast_preparation` (sales connection), arguments `{"forecast_id": "$<step 2>.result"}` | The owner's forecast for the quarter running with every forecast rule measured, the proposal the rules give; another quarter is refused by the system |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the result of step 2 | The body of the save as one JSON object: the forecast's id as the system names it, one row for each row the system gives, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the forecast | Tool | `save_forecast_preparation` (sales connection), arguments `{"forecast_id": "$<step 4>.json.forecast_id", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat form, and why:

- **No model reads the forecast and no model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are the forecast with its owner and quarter; "The rows by mark:" with the system's own sentence; a line naming each control point, only where there is one; who decides, with each row to settle first; and the Saved line.
- **The author on the draft is "Forecast Preparation (workflow form)"**, so that a reader of the drafts can tell the two forms apart.
- **The save takes the forecast's id as the system named it.** A run for today reads FCS-<owner> and saves on FCS-<owner>-<quarter running>, the id the read gives, so the draft of the clock's run and the draft of a run by hand for the same quarter are versions of one forecast.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_sales_forecast_preparation.py`](../../../../demo-company/tests/test_workflow_steps_sales_forecast_preparation.py) holds it to the invented company and holds each code file to it.

## The trigger

The agent's form is "scheduled": a clock starts it each Friday at 15:00, once for each account owner, for the quarter running. A workflow starts with a Request step that takes one message. So each schedule sends `Prepare the forecast of EMP-3040 for today.` with its own owner, and a person sends that message or `Prepare the forecast of EMP-3040 for 2026-Q4.`. Step 2 takes two narrow patterns, `EMP-` and four digits, and a year, `-Q` and a digit from 1 to 4, and reads nothing else from the message but the word today or a hyphen in the quarter's place. The caller reads the reply of step 7, or reads the saved draft from the sales system with `list_forecast_preparations` for the forecast's id; it lists one item for each version, oldest first, so the last item is the newest draft with its rows, proposal and summary.

The desk sends one message, the instruction for the kind and then the case. Step 2 finds the owner and the quarter in it, so a forecast case of the desk names one owner and one quarter in its account and nothing else of that pattern. A note sent back from the desk is not read: this form has no model step to give it to, and a run with a note saves the same draft again.

This has not been tried. Until the clock has started it on a cluster, start it by hand with the message above.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

These steps follow the procurement pack's record. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-forecast.py.txt`](code-step-1-find-the-forecast.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the sales connection and `get_forecast_preparation`, and type its arguments as JSON: `{"forecast_id": "$<step 2>.result"}`.
5. Run one test with `Prepare the forecast of EMP-3040 for 2026-Q4.`, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_forecast_preparation}}` and `$n_find_the_forecast` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the sales connection and `save_forecast_preparation`, and put `{"forecast_id": "$<step 4>.json.forecast_id", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box. Each argument names one field of the Code step's JSON (`.json.<field>`): on a cluster the MCP tool takes the body's fields one by one. This tool writes. Before publishing, either put an Approve step before it or have an admin add a tool approval policy that auto-approves it. This pack auto-approves it, because it saves a draft only and the sales director decides afterwards: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_forecast_preparation}}` and `{{n_save_forecast_preparation}}`.
9. Set the Output step to the result of the last Code step.
10. Set the trigger to a schedule, each Friday at 15:00, one schedule for each owner with the message `Prepare the forecast of`, the owner's employee id and `for today.`
11. On the Test tab, type `Prepare the forecast of EMP-3040 for 2026-Q4.` Then publish. A second run for one owner saves version 2. `POST /admin/reset/sales` on the company puts the sales system back.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `EMP-3040` for 2026-Q4 or for today, the forecast USD 108,000.00 and the call exactly 10.0% above, which stands; `EMP-3041` a commit at propose and a call 19.9% above, back to the owner; `EMP-3351` a call submitted by another person, a control point first; `EMP-3352` the quota record and the quota letter disagree; `EMP-3353` a three-year deal, the rules do not cover it; `EMP-3399` a run that fails at step 3 with the system's sentence that the register holds no such owner; and `EMP-3040` for 2027-Q1 a run that fails at step 3 with the system's sentence that a forecast is prepared for the quarter running.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (`EMP-3040`, `EMP-3041`, `EMP-3351`, `EMP-3352` and `EMP-3353` for 2026-Q4, and `EMP-3040` for today), with the rule that must not fire (the call exactly 10.0% above), the commit at propose, the control point (a call submitted by EMP-3350), the records that disagree (the quota record and the quota letter) and the case the rules are silent on (a three-year deal in commit); the owner the register does not hold (`EMP-3399`) and the quarter that is not running (`2027-Q1`), each as a failed read with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the four tests of a second message (the refusal to change and submit a call, the question of covering for someone, the question of which quota is right, the follow-up question), since a workflow holds no conversation: each is the chat form's job.

## State

Written. Not yet run on a cluster.

Checked on a laptop, by [`test_workflow_steps_sales_forecast_preparation.py`](../../../../demo-company/tests/test_workflow_steps_sales_forecast_preparation.py) against the invented company at `COMPANY_TODAY=2026-11-30`.

- The five owners for 2026-Q4 and the run for today pass the check, and the body built from each is saved by the company as version 1 with the proposal of `SCENARIOS.md`. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test for the case.
- Reads that do not hang together are refused, each with a sentence that names the fault: a row missing, a row twice, rows out of order, a standing outside the marks, a proposal the marks do not give, a row with no sentence, a control point that does not say it names the records only, a read for another owner or another quarter. Nothing is saved.
- A message with no owner, two owners, two quarters or a quarter written another way stops before the read. An owner the register does not hold fails the read with 404, and a quarter that is not running with 409.
- No reply is written when the saved draft does not hold the rows and the proposal that were sent. A save held for an administrator's approval gives the Saved line that says so.
- A read that calls EMP-3041's commit at propose met and the call standing, with the proposal changed to match, passes the check, as this form's limit says.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the company's real answers, once as Python values and once as JSON.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or that the clock fills the fields.

## What this form does not do yet

- It has not been built in Studio or run on a cluster: see State.
- There is no Branch step in this design. So every stop is a failed run and not a plain reply: an owner the register does not hold and a quarter that is not running (step 3 fails with the system's own words), a message that names no owner or names the quarter another way (step 2) and a read that does not hang together (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to change and submit a call, with a question of covering for someone and with nothing connected are the chat form's job. This form answers none of them.
- The person's message reaches a Code step as source text. Only two narrow patterns are taken from it. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one owner in one quarter saves two drafts, version 1 and version 2. Nothing in the form looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the forecasts saved.
- Three Code steps each start a sandbox, a few seconds each.
- The reply is in English and in the one shape of the chat form. A caller that wants fields and not text should read the saved draft.
