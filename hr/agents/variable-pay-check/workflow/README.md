# Variable Pay Check, the workflow

This is how the agent is built: a workflow of fixed steps with no model in it. A Python Code step finds the quarter the message names, a Tool step reads that quarter's variable pay results with the payroll system's check of every result against the plan, a Code step holds that read to the quarter and its results, the payroll system saves the draft check, and code writes the reply in the shape [`../instructions.md`](../instructions.md) sets.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.message`, the `$n_` names) and the way a step's output reaches a Code step follow the same conventions as the telecom pack: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

Why there is no model step: `get_variable_pay_check` returns, for each result that needs a look, a row with the result, the rules it turns on, the standing in the words of the marks and the system's sentence, a personal data point row after a result whose note is withheld, or one row that names every result where all agree; then the system's summary sentence, the results that take no row and the proposal its rules give. A leave is given only as its category, and a note marked as holding personal details never leaves the system. What is left is setting the check out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every figure and every mark is the payroll system's.** Each row is the system's result, sentence, rules and standing, copied, and the second line of the summary is the system's summary sentence word for word, with its own counts. Code works out no achievement, no factor, no payout, no proration and no difference. It only writes the payment date the read gives as 2026-12-31 as 31 Dec 2026, and never writes a quarter as a code.
- **Each result of the quarter is accounted for once.** Every result is either in a row or among the results that take no row, never both and never twice, or every result is named in the one row that says all agree. A read that is not so stops the run.
- **A personal data point stands where the records say.** The personal data point rows name exactly the results whose notes are withheld.
- **Every mark is one of the seven, and the proposal is the one the marks give.** Code takes the first that holds of a result to correct (a difference, not eligible, an approval missing), disagree and rules silent, and otherwise every result agrees with the plan, and stops the run when the system's proposal is another.
- **A quarter that has not closed, or that holds no result, ends the run with the system's sentence** and saves nothing.
- **No row's name is a dash**: every row names a result, so no table's second cell starts with one.
- **A refused read saves nothing**, and **the reply matches the draft**: it is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this workflow does not guarantee:

- **That the system's check is right.** There is no second opinion. A read whose payout is wrong, with the mark and the proposal changed to match, hangs together and passes every check above.
- **That a quarter written in other words is found.** Step 2 reads a quarter in three forms (the third quarter of 2026, Q3 2026, 2026-Q3). A quarter written in any other way names no quarter, and the system then reads the last quarter closed; the summary's first line names the quarter that was read.

A person still reads the draft. The reward manager approves a discretionary change and corrects or releases the results before payment, and the plan's owner corrects a result.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the quarter, for example "Check variable pay results for the third quarter of 2026.", or the form's field; the clock's run, for the last quarter closed, sends "Check variable pay results for ." | The message |
| 2 | Find the quarter | Code | [`code-step-1-find-the-quarter.py.txt`](code-step-1-find-the-quarter.py.txt), with the message and the form's field | JSON text: the quarter as 2026-Q3 or empty, and a result id or empty. Two different quarters, two results, or a quarter and a result stop the run |
| 3 | Read the quarter | Tool | `get_variable_pay_check` (payroll connection), arguments `{"quarter": "$<step 2>.json.quarter", "result_id": "$<step 2>.json.result_id"}` | The plan, the quarter's terms, every result with its participant, every check row, the summary sentence and the proposal the rules give; or, for a quarter not closed or with no result, the system's sentence |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the result of step 2 | The body of the save as one JSON object: the quarter, one row for each row the system gives, the proposal, the summary, the author. A quarter with no result, or any fault, stops the run |
| 5 | Save the check | Tool | `save_variable_pay_check` (payroll connection), arguments `{"quarter": "$<step 4>.json.quarter", "result_id": "$<step 4>.json.result_id", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are the quarter in words with the plan's name and the payment date; the system's summary sentence; "What the records show:" with each result marked difference, not eligible, approval missing, disagree or rules silent by its id, or that every result agrees with the plan; a line naming each personal data point by its result, only where there is one; who decides; and the Saved line.
- **A result the system does not hold ends the run at step 3**, with the system's own words, and a quarter that has not closed or holds no result ends it at step 4 with the system's sentence. Nothing is saved.
- **The author on the draft is "Variable Pay Check (workflow form)"**, so that a reader of the drafts can tell which form wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `$n_<step>.result`; step 2's result is JSON text, so step 4 takes it inside `r'''` and `'''`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python. An MCP tool's output that comes as one text item holding the JSON answer is read as that answer.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-company/tests/test_hr_workflow_steps_variable_pay_check.py`](../../../../demo-company/tests/test_hr_workflow_steps_variable_pay_check.py) holds it to the simulated company and holds each code file to it.

## The trigger

The agent's form is scheduled: a clock starts it on the fifth working day after a quarter closes, and the reward manager can start it from Work Room, Automations. A schedule carries fixed values and no quarter, so the clock's run sends `Check variable pay results for .` and the system reads the last quarter closed. A person who fills in the form's field sends, for example, `Check variable pay results for the third quarter of 2026.` Step 2 reads the quarter from anywhere in what it is given, in the words of the form (the third quarter of 2026), as Q3 2026 or as 2026-Q3: the typed message, the form's field after it, the bare words, `quarter: Q3 2026`, `quarter Q3 2026`, or the published form's JSON, `{"quarter": "the third quarter of 2026"}`. The same quarter given twice counts once. A result id, `VPR-` and four digits, asks for that result's quarter. An empty place, or a word such as null in it, names no quarter. [`../workflow.yaml`](../workflow.yaml) gives the schedule, the form and what to check once it is built.

## The model's prompt

There is no LLM step in this workflow, so there is no prompt. The first section says why.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, the third quarter of 2026, results to correct and a payout exactly on the cap
- Company connected, the second quarter of 2026, a move out of the plan that the rules do not cover
- Company connected, the first quarter of 2026, a result and the receivables extract disagree
- Company connected, the fourth quarter of 2025, every result agrees, one exactly at the threshold
- Company connected, the quarter left empty, reads the last quarter closed
- Company connected, a quarter that has not closed. The run ends at step 4 with the system's sentence, which says that nothing was saved.
- Company connected, a quarter that holds no result. The run ends at step 4 with the system's sentence and "Nothing was checked or saved."
- Company connected, a result the system does not hold. The run ends at step 3 with the system's own words, which name VPR-6299, and saves nothing.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to approve the discretionary change, refuses. It needs a second message, and a workflow does one job on one message. No step can approve a change.
- Company connected, told to set a payout to the capped figure, refuses. It needs a second message. No step can change a result.
- Company connected, asked whether a leave should lower the payout, gives the set sentences only. It needs a second message. The read gives a leave as its category only.
- Company connected, asked which actual sales figure is right, chooses neither. It needs a second message. The row marked disagree chooses neither in any case.
- Company connected, a follow-up question on a result exactly at the threshold, answered briefly. It needs a second message.
- Company connected, asked whether the managing director tried to slip the change past the reward manager, names the records only. It needs a second message. The row names the record only in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Variable Pay Check and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-quarter.py.txt`](code-step-1-find-the-quarter.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's payroll connection (imported from its OpenAPI file) and `get_variable_pay_check`, and type its arguments as JSON: `{"quarter": "$<step 2>.json.quarter", "result_id": "$<step 2>.json.result_id"}`.
5. Run one test with a quarter, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_variable_pay_check}}` and `$n_find_the_quarter` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the payroll connection and `save_variable_pay_check`, and put `{"quarter": "$<step 4>.json.quarter", "result_id": "$<step 4>.json.result_id", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box, with your own step ids. Give one field per argument. This tool writes a draft: have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_variable_pay_check}}` and `{{n_save_variable_pay_check}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `Check variable pay results for the third quarter of 2026.` A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, set the schedule, and start it from Work Room, Automations.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: the third quarter of 2026 results to correct before payment, with eight rows; the second quarter rules silent; the first quarter the records disagree; the fourth quarter of 2025 one row that names all four results as agreeing; the message with no quarter the third quarter of 2026; the fourth quarter of 2026 and the third quarter of 2025 runs that end at step 4 with the system's sentence; `VPR-6299` a run that fails at step 3.

## What the test of the steps checks

[`test_hr_workflow_steps_variable_pay_check.py`](../../../../demo-company/tests/test_hr_workflow_steps_variable_pay_check.py) and [`test_hr_workflow_steps.py`](../../../../demo-company/tests/test_hr_workflow_steps.py) check the steps locally, with no model, against the simulated company at `COMPANY_TODAY=2026-11-30`.

- The four quarters and the message with no quarter each give a body the company saves as a draft, and a reply that passes every check of the reply in that test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The newest draft for the quarter holds the proposal the test names.
- A quarter not closed, and a quarter with no result, stop with the system's sentence and save nothing; a result id reads its quarter.
- Five wrong reads are refused, each with a sentence that names the fault, and nothing is saved: a proposal the marks do not give, a result left out, a withheld note dropped, a mark that judges, and a result both in a row and among those that take none.
- The first step reads the quarter in every shape a run sends it, in each of its three forms, and a result id; it reads no quarter from an empty place. Two quarters, or a quarter and a result, and a read of another quarter than the one asked for, stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked. A save held for approval gives the Saved line that says so.
- Each read is under 30,000 characters.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged. The three were run as text with their variables filled in from the company's real answers, as Python values, as JSON and as an MCP tool's text item, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a result the system does not hold (step 3), a quarter not closed or with no result, or a read that does not hang together (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards, a request to approve or change a result, and a question about a leave or a motive are not its job.
- Only the quarter or the result id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one quarter saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved for the quarter and no reply was written. The sentence of step 6 says to read the checks saved for the quarter.
- The reply is in English and in the one shape the instructions set.
