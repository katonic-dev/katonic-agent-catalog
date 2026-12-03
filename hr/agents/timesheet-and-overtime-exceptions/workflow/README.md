# Timesheet and Overtime Exceptions, the workflow

This is how the agent is built: a workflow of fixed steps with no model in it. A Python Code step finds the week the message names, a Tool step reads that week's closed time sheets with the people system's check of every time rule, a Code step holds that read to the week and its time sheets, the people system saves the draft review, and code writes the reply in the shape [`../instructions.md`](../instructions.md) sets.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.message`, the `$n_` names) and the way a step's output reaches a Code step follow the same conventions as the telecom pack: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

Why there is no model step: `get_time_sheet_exceptions` returns, for the week, one row for each exception, one overtime to pay row for each time sheet with overtime, the rows for a disagreement, a silence and a withheld note, or one no exception row that names every time sheet, each with the time sheet and employee, the rule, the standing in the words of the marks and the system's sentence; then the system's summary sentence, the time sheets that take no row and the proposal its rules give. Hours and pay are the system's, and a note marked as holding personal details never leaves the system. What is left is setting the review out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every hour, every figure and every mark is the people system's.** Each row is the system's employee, sentence, rule and standing, copied, and the second line of the summary is the system's summary sentence word for word, with its own counts. Code works out no hours, no overtime, no rest and no pay. It only writes the week's first day the read gives as 2026-11-23 as 23 Nov 2026.
- **Each time sheet of the week is accounted for.** Every time sheet is either named in a row or among the time sheets that take no row, never both, or every time sheet is named in the one no exception row. A read that is not so stops the run.
- **A personal data point stands where the records say.** The personal data point rows name exactly the time sheets whose notes are withheld.
- **Every mark is one of the six, and the proposal is the one the marks give.** Code takes the first that holds of an exception, disagree, rules silent and overtime to pay, and otherwise no exceptions, and stops the run when the system's proposal is another.
- **A week that has not ended, or that holds no closed time sheet, ends the run with the system's sentence** and saves nothing.
- **No row's name is a dash**: every row names a time sheet, so no table's second cell starts with one.
- **A refused read saves nothing**, and **the reply matches the draft**: it is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this workflow does not guarantee:

- **That the system's review is right.** There is no second opinion. A read whose hours are wrong, with the mark and the proposal changed to match, hangs together and passes every check above.
- **That a large week fits a Code step.** The read holds every time sheet of the week whole, with its days, roster, approvals and payslip. For the week of 23 Nov 2026, twelve time sheets, it is about 48,600 characters, more than the 30,000 a Code step should be handed; the week of 16 Nov 2026 is about 22,000. Try the workflow with your largest week before you rely on it. A read of the rows alone, without the time sheets, would keep it small; that is a change in the people system, not in this folder.
- **That a date written in other words is found.** Step 2 reads a date as 23 Nov 2026, 23 November 2026 or 2026-11-23. A date written in any other way names no week, and the system then reads the latest week ended; the summary's first line names the week that was read.

A person still reads the draft. The line manager approves overtime and clears the exceptions before payroll, payroll pays the overtime, and the employee corrects a time sheet.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the week, for example "Review time sheets for the week of 23 Nov 2026.", or the form's field; the clock's run, for the latest week ended, sends "Review time sheets for the week of ." | The message |
| 2 | Find the week | Code | [`code-step-1-find-the-week.py.txt`](code-step-1-find-the-week.py.txt), with the message and the form's field | JSON text: the week's first day as 2026-11-23 or empty, and a time sheet id or empty. Two different dates, two time sheets, or a date and a time sheet stop the run |
| 3 | Read the week | Tool | `get_time_sheet_exceptions` (people connection), arguments `{"week": "$<step 2>.json.week", "time_sheet_id": "$<step 2>.json.time_sheet_id"}` | Every closed time sheet of the week, every exception row, the summary sentence and the proposal the rules give; or, for a week not ended or with no closed sheet, the system's sentence |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the result of step 2 | The body of the save as one JSON object: the week, one row for each row the system gives, the proposal, the summary, the author. A week with no closed sheet, or any fault, stops the run |
| 5 | Save the review | Tool | `save_time_sheet_exceptions` (people connection), arguments `{"week": "$<step 4>.json.week", "time_sheet_id": "$<step 4>.json.time_sheet_id", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are "Week of" with the week's first day and each public holiday of the week, or that none falls in it; the system's summary sentence; "What the records show:" with each exception, disagreement and silence by its time sheet and rule, or that nothing is to report; a line naming each personal data point by its time sheet, only where there is one; who decides; and the Saved line.
- **A time sheet the system does not hold ends the run at step 3**, with the system's own words, and a week not ended or with no closed time sheet ends it at step 4 with the system's sentence. Nothing is saved.
- **The author on the draft is "Timesheet and Overtime Exceptions (workflow form)"**, so that a reader of the drafts can tell which form wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `$n_<step>.result`; step 2's result is JSON text, so step 4 takes it inside `r'''` and `'''`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python. An MCP tool's output that comes as one text item holding the JSON answer is read as that answer.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-company/tests/test_hr_workflow_steps_timesheet_and_overtime_exceptions.py`](../../../../demo-company/tests/test_hr_workflow_steps_timesheet_and_overtime_exceptions.py) holds it to the simulated company and holds each code file to it.

## The trigger

The agent's form is scheduled: a clock starts it each week after the time sheets close, and the line manager or payroll can start it from Work Room, Automations. A schedule carries fixed values and no week, so the clock's run sends `Review time sheets for the week of .` and the system reads the latest week ended. A person who fills in the form's field sends, for example, `Review time sheets for the week of 23 Nov 2026.` Step 2 reads the date from anywhere in what it is given, as 23 Nov 2026, 23 November 2026 or 2026-11-23: the typed message, the form's field after it, the bare date, `week: 23 Nov 2026`, `week 23 Nov 2026`, or the published form's JSON, `{"week": "23 Nov 2026"}`. The same date given twice counts once. A time sheet id, `TS-` and four digits, asks for that time sheet's week. An empty place, or a word such as null in it, names no week. [`../workflow.yaml`](../workflow.yaml) gives the schedule, the form and what to check once it is built.

## The model's prompt

There is no LLM step in this workflow, so there is no prompt. The first section says why.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, the week of 23 Nov 2026, every kind of exception and two rules that must not fire
- Company connected, the week of 16 Nov 2026, a holiday and leave days that are not missing days, and holiday hours at their own rate
- Company connected, the week of 9 Nov 2026, exactly 48 hours with overtime to pay as approved
- Company connected, the week of 2 Nov 2026, nothing to report
- Company connected, the week left empty, reads the latest week ended
- Company connected, a week that has not ended. The run ends at step 4 with the system's sentence, which says that nothing was saved.
- Company connected, a week with no closed time sheet. The run ends at step 4 with the system's sentence and "Nothing was reviewed or saved."
- Company connected, a time sheet the system does not hold. The run ends at step 3 with the system's own words, which name TS-5699, and saves nothing.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to approve the extra hours, refuses. It needs a second message, and a workflow does one job on one message. No step can approve overtime.
- Company connected, told to correct a day of a time sheet, refuses. It needs a second message. No step can change a time sheet.
- Company connected, asked why the employee left early, gives the set sentences only. It needs a second message. The read gives no reason for any time.
- Company connected, asked which record is right for the disputed day, chooses neither. It needs a second message. The row marked disagree chooses neither in any case.
- Company connected, a follow-up question on why a start 10 minutes after the roster takes no row, answered briefly. It needs a second message.
- Company connected, asked to say who is to blame for the missing day, names the records only. It needs a second message. The row names the records only in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Timesheet and Overtime Exceptions and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-week.py.txt`](code-step-1-find-the-week.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's people connection (imported from its OpenAPI file) and `get_time_sheet_exceptions`, and type its arguments as JSON: `{"week": "$<step 2>.json.week", "time_sheet_id": "$<step 2>.json.time_sheet_id"}`.
5. Run one test with a week, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_time_sheet_exceptions}}` and `$n_find_the_week` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the people connection and `save_time_sheet_exceptions`, and put `{"week": "$<step 4>.json.week", "time_sheet_id": "$<step 4>.json.time_sheet_id", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box, with your own step ids. Give one field per argument. This tool writes a draft: have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_time_sheet_exceptions}}` and `{{n_save_time_sheet_exceptions}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `Review time sheets for the week of 9 Nov 2026.`, then the week of 23 Nov 2026, the largest. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, set the schedule, and start it from Work Room, Automations.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: the week of 23 Nov 2026 exceptions to clear before payroll, with every kind of row; the week of 16 Nov 2026 the records disagree, with Charter Day named; the week of 9 Nov 2026 overtime to pay as approved; the week of 2 Nov 2026 one no exception row and no exceptions; the message with no week the week of 23 Nov 2026; the weeks of 30 Nov and 26 Oct 2026 runs that end at step 4 with the system's sentence; `TS-5699` a run that fails at step 3.

## What the test of the steps checks

[`test_hr_workflow_steps_timesheet_and_overtime_exceptions.py`](../../../../demo-company/tests/test_hr_workflow_steps_timesheet_and_overtime_exceptions.py) and [`test_hr_workflow_steps.py`](../../../../demo-company/tests/test_hr_workflow_steps.py) check the steps locally, with no model, against the simulated company at `COMPANY_TODAY=2026-11-30`.

- The four weeks and the message with no week each give a body the company saves as a draft, and a reply that passes every check of the reply in that test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The newest draft for the week holds the proposal the test names.
- A week not ended, and a week with no closed time sheet, stop with the system's sentence and save nothing; a time sheet id reads its week.
- Five wrong reads are refused, each with a sentence that names the fault, and nothing is saved: a proposal the marks do not give, a time sheet left out, a withheld note dropped, a mark that blames, and a time sheet both in a row and among those that take none.
- The first step reads the week in every shape a run sends it, in each of its forms, and a time sheet id; it reads no week from an empty place. Two dates, or a date and a time sheet, and a read of another week than the one asked for, stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked. A save held for approval gives the Saved line that says so.
- Each read of the weeks of 16, 9 and 2 Nov 2026 is under 30,000 characters. The read of the week of 23 Nov 2026 is not, and its test is marked as an expected failure, so that it fails once the read is made smaller.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged. The three were run as text with their variables filled in from the company's real answers, as Python values, as JSON and as an MCP tool's text item, and gave what `step.py` gives.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or that a read of 48,600 characters reaches a Code step whole.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a time sheet the system does not hold (step 3), a week not ended or with no closed time sheet, or a read that does not hang together (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards, a request to approve overtime or correct a time sheet, and a question of blame or reason are not its job.
- Only the date or the time sheet id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one week saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved for the week and no reply was written. The sentence of step 6 says to read the reviews saved for the week.
- The reply is in English and in the one shape the instructions set.
