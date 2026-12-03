# Training Compliance Check, the workflow

This is how the agent is built: a workflow of fixed steps with no model in it. A Python Code step finds the month and the employee the message names, a Tool step reads that month's mandatory training records with the people system's check of every training rule, a Code step holds that read to the month and its records, the people system saves the draft check, and code writes the reply in the shape [`../instructions.md`](../instructions.md) sets.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.message`, the `$n_` names) and the way a step's output reaches a Code step follow the same conventions as the telecom pack: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

Why there is no model step: `get_training_compliance` returns, for the month, one row for each course overdue, each course due in the month, each record whose due date cannot be told and each withheld note, or one none due row that names every record, each with the record and employee, the rule, the standing in the words of the marks and the system's sentence; then the system's summary sentence, the records that take no row and the proposal its rules give. Due dates are the system's, and a note marked as holding personal details never leaves the system. What is left is setting the check out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every date and every mark is the people system's.** Each row is the system's record, sentence, rule and standing, copied, and the second line of the summary is the system's summary sentence word for word. Code works out no due date. It only writes the month the read gives as 2026-12 as Dec 2026, and its first and last day as 1 Dec 2026 and 31 Dec 2026.
- **Each record of the scope is accounted for.** Every record is either named in a row or among the records that take no row, never both, or every record is named in the one none due row. A read that is not so stops the run.
- **A personal data point stands where the records say.** The personal data point rows name exactly the records whose notes are withheld.
- **Every mark is one of the five, and the proposal is the one the marks give.** Code takes the first that holds of overdue, cannot tell and due this month, and otherwise nothing overdue or due, and stops the run when the system's proposal is another.
- **The month and the employee read are the ones asked for.** A read of another month, or of another scope, stops the run.
- **A month further ahead than the system reads, or a scope with no record, ends the run with the system's sentence** and saves nothing.
- **No row's name is a dash**: every row names a record, so no table's second cell starts with one.
- **A refused read saves nothing**, and **the reply matches the draft**: it is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this workflow does not guarantee:

- **That the system's check is right.** There is no second opinion. A read whose due date is wrong, with the mark and the proposal changed to match, hangs together and passes every check above.
- **That a month written in other words is found.** Step 2 reads a month as Dec 2026, December 2026, a date of the month such as 1 Dec 2026, 2026-12 or 2026-12-01. A month written in any other way names no month, and the system then reads the month after the company's month; the summary's first line names the month that was read.
- **That a large company's month fits a Code step.** The read holds every record of the scope whole. For Dec 2026, eleven records, it is about 9,700 characters, well under the 30,000 a Code step should be handed; a company with thousands of records would read one employee or one team at a time.

A person still reads the draft. The line manager books each course and the employee completes it, and the HR officer completes a record that cannot be told.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the month, or an employee, for example "Check training compliance for Dec 2026.", or the form's field; the clock's run, for the month after, sends "Check training compliance for ." | The message |
| 2 | Find the month | Code | [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt), with the message and the form's field | JSON text: the month as 2026-12 or empty, and an employee id or empty. Two different months, or two employees, stop the run |
| 3 | Read the month | Tool | `get_training_compliance` (people connection), arguments `{"month": "$<step 2>.json.month", "employee_id": "$<step 2>.json.employee_id"}` | Every mandatory training record of the scope, every row, the summary sentence and the proposal the rules give; or, for a month too far ahead or a scope with no record, the system's sentence |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the result of step 2 | The body of the save as one JSON object: the month, the employee, one row for each row the system gives, the proposal, the summary, the author. A scope with no record, or any fault, stops the run |
| 5 | Save the check | Tool | `save_training_compliance` (people connection), arguments `{"month": "$<step 4>.json.month", "employee_id": "$<step 4>.json.employee_id", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are "Month of" with the month, its first and last day and the scope; the system's summary sentence; "What the records show:" with each overdue, due and cannot tell row by its record and rule, or that nothing is overdue or due; a line naming each personal data point by its record, only where there is one; who decides; and the Saved line.
- **An employee the system does not hold ends the run at step 3**, with the system's own words, and a month too far ahead or a scope with no record ends it at step 4 with the system's sentence. Nothing is saved.
- **The author on the draft is "Training Compliance Check (workflow form)"**, so that a reader of the drafts can tell which form wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `$n_<step>.result`; step 2's result is JSON text, so step 4 takes it inside `r'''` and `'''`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python. An MCP tool's output that comes as one text item holding the JSON answer is read as that answer.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-company/tests/test_hr_workflow_steps_training_compliance_check.py`](../../../../demo-company/tests/test_hr_workflow_steps_training_compliance_check.py) holds it to the simulated company and holds each code file to it.

## The trigger

The agent's form is scheduled: a clock starts it each month for the month after, and the HR officer or a line manager can start it from Work Room, Automations. A schedule carries fixed values and no month, so the clock's run sends `Check training compliance for .` and the system reads the month after the company's month. A person who fills in the form's field sends, for example, `Check training compliance for Jan 2027.` or `Check training compliance for EMP-3035.` Step 2 reads the month from anywhere in what it is given, as Dec 2026, December 2026, 1 Dec 2026, 2026-12 or 2026-12-01: the typed message, the form's field after it, the bare month, `month: Dec 2026`, `month Dec 2026`, or the published form's JSON, `{"month": "Dec 2026"}`. The same month given twice counts once. An employee id, `EMP-` and four digits, narrows the check to that employee. An empty place, or a word such as null in it, names no month. [`../workflow.yaml`](../workflow.yaml) gives the schedule, the form and what to check once it is built.

## The model's prompt

There is no LLM step in this workflow, so there is no prompt. The first section says why.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, Dec 2026, every kind of row and a course due on the month's first day that is not overdue
- Company connected, the month left empty, reads the month after the company's month
- Company connected, one employee whose training is current, nothing overdue or due
- Company connected, one employee with a course falling due in the month
- Company connected, one employee whose course holds no renewal period, the due date cannot be told
- Company connected, one employee with a course overdue and one due on the month's first day
- Company connected, a month further ahead than the system reads. The run ends at step 4 with the system's sentence, which says that nothing was checked or saved.
- Company connected, an employee with no mandatory training record. The run ends at step 4 with the system's sentence.
- Company connected, an employee the system does not hold. The run ends at step 3 with the system's own words, which name EMP-4299, and saves nothing.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to book the overdue course, refuses. It needs a second message, and a workflow does one job on one message. No step can book a course.
- Company connected, asked what the withheld note says, gives the set sentences only. It needs a second message. The read never holds the note.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Training Compliance Check and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's people connection (imported from its OpenAPI file) and `get_training_compliance`, and type its arguments as JSON: `{"month": "$<step 2>.json.month", "employee_id": "$<step 2>.json.employee_id"}`.
5. Run one test with a month, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_training_compliance}}` and `$n_find_the_month` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the people connection and `save_training_compliance`, and put `{"month": "$<step 4>.json.month", "employee_id": "$<step 4>.json.employee_id", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box, with your own step ids. Give one field per argument. This tool writes a draft: have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_training_compliance}}` and `{{n_save_training_compliance}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `Check training compliance for EMP-3019.`, then `Check training compliance for Dec 2026.` A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, set the schedule, and start it from Work Room, Automations.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: Dec 2026 overdue training to book now, with every kind of row; the message with no month the same; EMP-3019 one none due row; EMP-3035 one course due in the month; EMP-3047 a record to complete; EMP-3026 one course overdue and one due on the month's first day; Mar 2027 and EMP-3060 runs that end at step 4 with the system's sentence; `EMP-4299` a run that fails at step 3.

## What the test of the steps checks

[`test_hr_workflow_steps_training_compliance_check.py`](../../../../demo-company/tests/test_hr_workflow_steps_training_compliance_check.py) and [`test_hr_workflow_steps.py`](../../../../demo-company/tests/test_hr_workflow_steps.py) check the steps locally, with no model, against the simulated company at `COMPANY_TODAY=2026-11-30`.

- Each message that should save gives a body the company saves as a draft, and a reply that passes every check of the reply in that test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The newest draft for the month and the scope holds the proposal the test names.
- A month too far ahead, and an employee with no record, stop with the system's sentence and save nothing; an employee not held ends at the read.
- Five wrong reads are refused, each with a sentence that names the fault, and nothing is saved: a proposal the marks do not give, a record left out, a withheld note dropped, a mark that is not one of the five, and a record both in a row and among those that take none.
- The first step reads the month in every shape a run sends it, and an employee id; it reads no month from an empty place. Two months, or two employees, and a read of another month than the one asked for, stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked. A save held for approval gives the Saved line that says so.
- Every read is under 30,000 characters.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged. The three were run as text with their variables filled in from the company's real answers, as Python values, as JSON and as an MCP tool's text item, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: an employee the system does not hold (step 3), a month too far ahead or a scope with no record, or a read that does not hang together (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards, a request to book a course or change a record, and a question of blame or reason are not its job.
- Only the month and the employee id are taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one month saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved for the month and no reply was written. The sentence of step 6 says to read the checks saved for the month.
- The reply is in English and in the one shape the instructions set.
