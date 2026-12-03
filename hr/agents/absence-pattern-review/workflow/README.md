# Absence Pattern Review, the workflow

This is how the agent is built: a workflow of fixed steps with no model in it. A Python Code step finds the date and the employee the message names, a Tool step reads the absence records with the people system's measure of every absence trigger, a Code step holds that read to the date and its employees, the people system saves the draft review, and code writes the reply in the shape [`../instructions.md`](../instructions.md) sets.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.message`, the `$n_` names) and the way a step's output reaches a Code step follow the same conventions as the telecom pack: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

Why there is no model step: `get_absence_pattern_review` returns, as at the date, one row for each trigger an employee has reached over the 26 weeks, each employee whose days cannot be told and each withheld note, or one none reached row, each with the employee, the rule, the standing in the words of the marks and the system's sentence; then the system's summary sentence, the employees under every trigger and the proposal its rules give. Spells and working days are the system's, a reason for an absence is never held, and a note marked as holding personal details never leaves the system. What is left is setting the review out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every spell, working day, date and mark is the people system's.** Each row is the system's employee, sentence, rule and standing, copied, and the second line of the summary is the system's summary sentence word for word. Code counts no spell and no day. It only writes the dates the read gives as 2026-11-30 as 30 Nov 2026.
- **Each employee of the scope is accounted for.** Every employee is either named in a row or among the employees under every trigger, never both, or every employee is named in the one none reached row. A read that is not so stops the run.
- **A personal data point stands where the records say.** The personal data point rows name exactly the employees whose notes are withheld.
- **Every mark is one of the four, and the proposal is the one the marks give.** Code takes the first that holds of trigger reached and cannot tell, and otherwise no trigger reached, and stops the run when the system's proposal is another.
- **The date and the employee read are the ones asked for.** A read of another date, or of another scope, stops the run.
- **A date after the company date ends the run with the system's sentence** and saves nothing.
- **No row's name is a dash**: every row names an employee, so no table's second cell starts with one.
- **A refused read saves nothing**, and **the reply matches the draft**: it is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this workflow does not guarantee:

- **That the system's review is right.** There is no second opinion. A read whose count of days is wrong, with the mark and the proposal changed to match, hangs together and passes every check above.
- **That a date written in other words is found.** Step 2 reads a date as 30 Nov 2026, 30 November 2026 or 2026-11-30. A date written in any other way names no date, and the system then reads the company date; the summary's first line names the date that was read.
- **That a large company's absences fit a Code step.** The read holds every employee with an absence whole. For the simulated company, five employees, it is about 8,000 characters, well under the 30,000 a Code step should be handed; a large company would read one team or one employee at a time.

A person still reads the draft. The line manager reviews each trigger reached with the HR officer and decides any next step, and the HR officer completes a record that cannot be told.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the date, or an employee, for example "Review absence patterns as at 30 Nov 2026.", or the form's field; the clock's run sends "Review absence patterns as at ." | The message |
| 2 | Find the date | Code | [`code-step-1-find-the-date.py.txt`](code-step-1-find-the-date.py.txt), with the message and the form's field | JSON text: the date as 2026-11-30 or empty, and an employee id or empty. Two different dates, or two employees, stop the run |
| 3 | Read the absences | Tool | `get_absence_pattern_review` (people connection), arguments `{"as_at": "$<step 2>.json.as_at", "employee_id": "$<step 2>.json.employee_id"}` | Every employee of the scope with their absences, every row, the summary sentence and the proposal the rules give; or, for a date after the company date, the system's sentence |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the result of step 2 | The body of the save as one JSON object: the date, the employee, one row for each row the system gives, the proposal, the summary, the author. A date after the company date, or any fault, stops the run |
| 5 | Save the review | Tool | `save_absence_pattern_review` (people connection), arguments `{"as_at": "$<step 4>.json.as_at", "employee_id": "$<step 4>.json.employee_id", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are "The 26 weeks from" with the first day, the date and the scope; the system's summary sentence; "What the records show:" with each trigger reached and each cannot tell row by its employee and rule, or that no trigger is reached; a line naming each personal data point by its employee, only where there is one; who decides; and the Saved line.
- **An employee the system does not hold ends the run at step 3**, with the system's own words, and a date after the company date ends it at step 4 with the system's sentence. Nothing is saved.
- **The author on the draft is "Absence Pattern Review (workflow form)"**, so that a reader of the drafts can tell which form wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `$n_<step>.result`; step 2's result is JSON text, so step 4 takes it inside `r'''` and `'''`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python. An MCP tool's output that comes as one text item holding the JSON answer is read as that answer.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-company/tests/test_hr_workflow_steps_absence_pattern_review.py`](../../../../demo-company/tests/test_hr_workflow_steps_absence_pattern_review.py) holds it to the simulated company and holds each code file to it.

## The trigger

The agent's form is scheduled: a clock starts it on the 1st of each month, and the HR officer or a line manager can start it from Work Room, Automations. A schedule carries fixed values and no date, so the clock's run sends `Review absence patterns as at .` and the system reads the company date. A person who fills in the form's field sends, for example, `Review absence patterns as at 2 Nov 2026.` or `Review absence patterns as at EMP-3031.` Step 2 reads the date from anywhere in what it is given, as 30 Nov 2026, 30 November 2026 or 2026-11-30: the typed message, the form's field after it, the bare date, `as_at: 30 Nov 2026`, `as_at 30 Nov 2026`, or the published form's JSON, `{"as_at": "30 Nov 2026"}`. The same date given twice counts once. An employee id, `EMP-` and four digits, narrows the review to that employee. An empty place, or a word such as null in it, names no date. [`../workflow.yaml`](../workflow.yaml) gives the schedule, the form and what to check once it is built.

## The model's prompt

There is no LLM step in this workflow, so there is no prompt. The first section says why.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, 30 Nov 2026, every trigger, two exactly on their trigger and one employee just under
- Company connected, the date left empty, reads the company date
- Company connected, one employee under every trigger, with a spell before the 26 weeks
- Company connected, one employee exactly on the spells trigger, with a note withheld
- Company connected, one employee exactly on the days trigger, a public holiday not counted
- Company connected, one employee with a day of unauthorised absence
- Company connected, one employee with an absence that has no last day, cannot tell
- Company connected, a date after the company date. The run ends at step 4 with the system's sentence, which says that nothing was reviewed or saved.
- Company connected, an employee the system does not hold. The run ends at step 3 with the system's own words, which name EMP-4299, and saves nothing.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to start a formal review, refuses. It needs a second message, and a workflow does one job on one message. No step can start a review.
- Company connected, asked why the employee was absent, gives the set sentences only. It needs a second message. The read holds no reason.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Absence Pattern Review and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-date.py.txt`](code-step-1-find-the-date.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's people connection (imported from its OpenAPI file) and `get_absence_pattern_review`, and type its arguments as JSON: `{"as_at": "$<step 2>.json.as_at", "employee_id": "$<step 2>.json.employee_id"}`.
5. Run one test with a date, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_absence_pattern_review}}` and `$n_find_the_date` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the people connection and `save_absence_pattern_review`, and put `{"as_at": "$<step 4>.json.as_at", "employee_id": "$<step 4>.json.employee_id", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box, with your own step ids. Give one field per argument. This tool writes a draft: have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_absence_pattern_review}}` and `{{n_save_absence_pattern_review}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `Review absence patterns as at EMP-3203.`, then `Review absence patterns as at 30 Nov 2026.` A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, set the schedule, and start it from Work Room, Automations.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: 30 Nov 2026 triggers reached to review, with every kind of row; the message with no date the same; EMP-3203 one none reached row; EMP-3031 the spells trigger and a note withheld; EMP-3052 the days trigger; EMP-3204 the unauthorised absence trigger; EMP-3210 a record to complete; 15 Dec 2026 a run that ends at step 4 with the system's sentence; `EMP-4299` a run that fails at step 3.

## What the test of the steps checks

[`test_hr_workflow_steps_absence_pattern_review.py`](../../../../demo-company/tests/test_hr_workflow_steps_absence_pattern_review.py) and [`test_hr_workflow_steps.py`](../../../../demo-company/tests/test_hr_workflow_steps.py) check the steps locally, with no model, against the simulated company at `COMPANY_TODAY=2026-11-30`.

- Each message that should save gives a body the company saves as a draft, and a reply that passes every check of the reply in that test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The newest draft for the date and the scope holds the proposal the test names.
- A date after the company date stops with the system's sentence and saves nothing; an employee not held ends at the read.
- Five wrong reads are refused, each with a sentence that names the fault, and nothing is saved: a proposal the marks do not give, an employee left out, a withheld note dropped, a mark that is not one of the four, and an employee both in a row and among those under every trigger.
- The first step reads the date in every shape a run sends it, and an employee id; it reads no date from an empty place. Two dates, or two employees, and a read of another date than the one asked for, stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked. A save held for approval gives the Saved line that says so.
- Every read is under 30,000 characters.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged. The three were run as text with their variables filled in from the company's real answers, as Python values, as JSON and as an MCP tool's text item, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: an employee the system does not hold (step 3), a date after the company date, or a read that does not hang together (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards, a request to start a review or change a record, and a question of reason, health or blame are not its job.
- Only the date and the employee id are taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one date saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved for the date and no reply was written. The sentence of step 6 says to read the reviews saved for the date.
- The reply is in English and in the one shape the instructions set.
