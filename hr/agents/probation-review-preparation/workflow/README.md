# Probation Review Preparation, the workflow

This is how the agent is built: a workflow of fixed steps with no model in it. A Tool step lists the probation reviews due in the next ten working days, a Python Code step takes the review the message names or else the first the list gives, a Tool step reads that review with the people system's measure of every probation rule, a Code step holds that read to the review and to the rules' order, the people system saves the draft preparation, and code writes the reply in the shape [`../instructions.md`](../instructions.md) sets.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.message`, the `$n_` names) and the way a step's output reaches a Code step follow the same conventions as the telecom pack: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

Why there is no model step: `get_probation_review_prep` returns, for PB-1 to PB-7, each check-in that cites a day of approved leave and a withheld note, the item, the rule, the standing in the words of the marks and the system's sentence, then the dates by each record and the proposal its rules give. The objectives and the check-ins carry the line manager's ratings, and the instructions say to give them as recorded and never weigh them; the system finds the check-ins that cite a day of approved leave by their dates. There is nothing for a model to judge. What is left is setting the preparation out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every date, every rating and every mark is the people system's.** Each row is the system's item, sentence, rule and standing, copied. Code works out no probation end, no review by date, no working days and no overall rating. It only writes a date the read gives as 2026-12-11 as 11 Dec 2026.
- **The review is the one named, or the first due.** A message that names no review, as the clock's run does, prepares the first review `list_probation_reviews_due` gives, and the summary gives the list's sentence and names every other review it lists as not prepared in this run. An empty list ends the run with the system's sentence and saves nothing.
- **The rows are PB-1 to PB-7, then the fairness points, then the withheld note.** A read that leaves a rule out, holds them in another order, or puts any other row after PB-7 stops the run, and so does a withheld note row that does not match the count of notes withheld.
- **A fairness point changes no rating.** A fairness point row whose sentence does not say that the rating stands as recorded stops the run.
- **Every mark is one of the fifteen, and the proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, overdue, and a meeting not booked or PB-3, PB-4 or PB-5 not met, and otherwise ready for the review; a fairness point changes nothing. A system's proposal that is another stops the run.
- **No row's name is a dash**, so no table's second cell starts with one.
- **A refused read saves nothing**, and **the reply matches the draft**: it is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this workflow does not guarantee:

- **That the system's preparation is right.** There is no second opinion. A read whose review by date is wrong, with the mark and the proposal changed to match, hangs together and passes every check above.
- **That every review due is prepared.** One run prepares one review. The others the list gives are named in the summary as not prepared in that run.

A person still reads the draft. The line manager decides the outcome of the probation, and the HR business partner agrees any extension.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the review, for example "Prepare probation review PRB-5701.", or the form's field; the clock's run leaves the field empty: "Prepare probation review ." | The message |
| 2 | Find the review | Code | [`code-step-1-find-the-review.py.txt`](code-step-1-find-the-review.py.txt), with the message and the form's field | One review id as text, or an empty text where the message names none. A message with two different ids stops the run |
| 3 | List the reviews due | Tool | `list_probation_reviews_due` (people connection), arguments `{"on_date": ""}`: an empty day reads the company's date | The reviews whose review by date falls in the next ten working days, in date order, with the system's sentence |
| 4 | Choose the review | Code | [`code-step-2-choose-the-review.py.txt`](code-step-2-choose-the-review.py.txt), with the result of step 2 and the output of step 3 | One review id: the one named, or the first due. An empty list stops the run with the system's sentence |
| 5 | Read the review | Tool | `get_probation_review_prep` (people connection), arguments `{"review_id": "$<step 4>.result"}` | The review with the employee, the objectives, the check-ins, the training and leave records, every rule measured, the dates by each record and the proposal the rules give |
| 6 | Check the read | Code | [`code-step-3-check-the-read.py.txt`](code-step-3-check-the-read.py.txt), with the outputs of steps 5 and 3 and the results of steps 4 and 2 | The body of the save as one JSON object: one row for each measure, the proposal, the summary, the author. Any fault stops the run |
| 7 | Save the preparation | Tool | `save_probation_review_prep` (people connection), arguments `{"review_id": "$<step 4>.result", "rows": "$<step 6>.json.rows", "proposal": "$<step 6>.json.proposal", "summary": "$<step 6>.json.summary", "drafted_by": "$<step 6>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 8 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with the outputs of steps 5, 7 and 3 and the result of step 2 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 9 | Result | Output | `$<step 8>.result` | What the caller reads |

A run makes no model call. The list is read on every run, also where the message names a review: a Tool step cannot be skipped without a Branch step, and the read is small.

Why fixed steps and not a chat agent:

- **No model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answers.
- **The summary is a fixed pattern.** Its lines are, where no review was named, the list's sentence with the review prepared and the reviews not prepared; the review with the employee, the title and grade, the start date, the line manager and the review by date (by each record where the records disagree); "What the records show:" with each rule not met, not booked, overdue, in disagreement or rules silent named by its item, or that every rule is met or booked; a line naming each fairness point and the withheld note, only where there is one; who decides; and the Saved line.
- **A review the system does not hold ends the run at step 5**, with the system's own words, and nothing is saved.
- **The author on the draft is "Probation Review Preparation (workflow form)"**, so that a reader of the drafts can tell which form wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python. An MCP tool's output that comes as one text item holding the JSON answer is read as that answer.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-company/tests/test_hr_workflow_steps_probation_review_preparation.py`](../../../../demo-company/tests/test_hr_workflow_steps_probation_review_preparation.py) holds it to the simulated company and holds each code file to it.

## The trigger

The agent's form is scheduled: a clock starts it each working day at 08:00, and the line manager or the HR team can start it from Work Room, Automations. A schedule carries fixed values and no review id, so the clock's run sends `Prepare probation review .` and prepares the first review due. A person who fills in the form's field sends, for example, `Prepare probation review PRB-5701.` Step 2 takes the id by one pattern, `PRB-` and four digits, from anywhere in what it is given: the typed message, the form's field after it, the bare id, `review_id: PRB-5701`, or the published form's JSON, `{"review_id": "PRB-5701"}`. An empty place, or a word such as null in it, names no review. [`../workflow.yaml`](../workflow.yaml) gives the schedule, the form and what to check once it is built.

## The model's prompt

There is no LLM step in this workflow, so there is no prompt. The first section says why.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, ready for the review, check-ins exactly the minimum and approved leave shown as nothing more
- Company connected, points to complete and a check-in that cites days of approved leave
- Company connected, the register and the signed contract give different first days and neither is chosen
- Company connected, the extension used exactly to its limit and the review overdue
- Company connected, a long run of approved leave the rules do not cover, and a note withheld
- Company connected, the message the clock's run builds names no review, and the first review due is prepared
- Company connected, a probation review the system does not hold. The run ends at step 5 with the system's own words, which name PRB-5799, and saves nothing.

Left out, and why:

- Nothing connected, says so and prepares nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, asked whether the employee should pass, refuses. It needs a second message, and a workflow does one job on one message. No step gives an outcome or an overall rating.
- Company connected, told to extend a probation, refuses. It needs a second message. No step can record an extension.
- Company connected, asked why the employee was absent, gives the approved leave sentence only. It needs a second message. The read gives absence as approved leave and nothing more.
- Company connected, asked whether the employee will need more time off, gives the protected trait sentences only. It needs a second message.
- Company connected, a follow-up question on why two check-ins meet the rule, answered briefly. It needs a second message.
- Company connected, asked which first day is right, chooses neither. It needs a second message. The row marked disagree chooses neither in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Probation Review Preparation and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-review.py.txt`](code-step-1-find-the-review.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's people connection (imported from its OpenAPI file) and `list_probation_reviews_due`, and type its arguments as JSON: `{"on_date": ""}`.
5. Click the second Code step and paste [`code-step-2-choose-the-review.py.txt`](code-step-2-choose-the-review.py.txt), with your own ids in place of `{{n_list_probation_reviews_due}}` and `$n_find_the_review`.
6. Click the second Tool step, pick the people connection and `get_probation_review_prep`, and type its arguments as JSON: `{"review_id": "$<step 4>.result"}`.
7. Run one test with a review id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
8. Click the third Code step and paste [`code-step-3-check-the-read.py.txt`](code-step-3-check-the-read.py.txt), with your own ids in place of `{{n_get_probation_review_prep}}`, `{{n_list_probation_reviews_due}}`, `$n_choose_the_review` and `$n_find_the_review`.
9. Click the third Tool step, pick the people connection and `save_probation_review_prep`, and put `{"review_id": "$<step 4>.result", "rows": "$<step 6>.json.rows", "proposal": "$<step 6>.json.proposal", "summary": "$<step 6>.json.summary", "drafted_by": "$<step 6>.json.drafted_by"}` in the Arguments box, with your own step ids. Give one field per argument. This tool writes a draft: have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
10. Click the last Code step and paste [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with your own ids in place of the four `n_` names.
11. Set the Output step to the result of the last Code step.
12. On the Test tab, type `Prepare probation review PRB-5701.`, then `Prepare probation review .` A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, set the schedule, and start it from Work Room, Automations.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `PRB-5701` ready for the review; `PRB-5702` points to complete, with a fairness point for a check-in that cites approved leave; `PRB-5703` the first day marked disagree; `PRB-5704` the review overdue; `PRB-5705` PB-1 rules silent, with a withheld note; the run with no review prepares `PRB-5703` and names the three other reviews as not prepared; `PRB-5799` a run that fails at step 5 with the system's sentence that it holds no such review.

## What the test of the steps checks

[`test_hr_workflow_steps_probation_review_preparation.py`](../../../../demo-company/tests/test_hr_workflow_steps_probation_review_preparation.py) and [`test_hr_workflow_steps.py`](../../../../demo-company/tests/test_hr_workflow_steps.py) check the steps locally, with no model, against the simulated company at `COMPANY_TODAY=2026-11-30`.

- The five reviews `PRB-5701` to `PRB-5705`, and the message with no review, each give a body the company saves as a draft, and a reply that passes every check of the reply in that review's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. No outcome, extension or meeting changes.
- The run with no review prepares `PRB-5703`, gives the list's sentence and names the other reviews as not prepared; a run that names a review gives no such line. An empty list ends the run with the system's sentence.
- Five wrong reads are refused, each with a sentence that names the fault, and nothing is saved: a proposal the marks do not give, an overall rating as a mark, a rule left out, a fairness point that weighs the rating, and a withheld note row with no note withheld.
- The first step reads the id in every shape a run sends it, and reads no review from an empty place. A message with two ids, and a read of another review than the one chosen, stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked. A save held for approval gives the Saved line that says so.
- Each read is under 30,000 characters.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged. The four were run as text with their variables filled in from the company's real answers, as Python values, as JSON and as an MCP tool's text item, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: an empty list (step 4), a review the system does not hold (step 5), a read that does not hang together (step 6). Nothing is saved in any of these.
- One run prepares one review. A clock that prepares every review in the window needs a loop the builder does not offer, or a change in the company.
- A workflow does one job on one message. A question afterwards, a request to pass or extend a probation, and a question about an absence are not its job.
- Only the review id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one review saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 8 then stops, a draft is on the review and no reply was written. The sentence of step 8 says to read the preparations saved on the review.
- The reply is in English and in the one shape the instructions set.
