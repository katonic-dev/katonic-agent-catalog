# Promotion Case Preparation, the workflow

This is how the agent is built: a workflow of fixed steps with no model in it. A Python Code step finds the nomination id in the message, a Tool step reads that nomination with the people system's measure of every promotion criterion, a Code step holds that read to the nomination and to the criteria's order, the people system saves the draft case, and code writes the reply in the shape [`../instructions.md`](../instructions.md) sets.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.message`, the `$n_` names) and the way a step's output reaches a Code step follow the same conventions as the telecom pack: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

Why there is no model step: `get_promotion_case` returns, for the nomination, the case sentence and one row per criterion PM-1 to PM-6, each with the criterion, the rule, the standing in the words of the marks, the system's sentence and its source, then a personal data point row for a withheld note, and the proposal its rules give. Months, grades, ratings and due dates are the system's, and a formal warning's detail and a withheld note never leave the system. What is left is setting the case out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every figure, date and mark is the people system's.** Each row is the system's criterion, sentence, source and standing, copied, and the first line of the summary is the system's case sentence word for word. Code works out no month, no grade step and no due date.
- **Each criterion stands in its place.** The rows start with PM-1 to PM-6 in that order, and the only row after them is the one withheld note, present exactly when the read counts a note withheld. A read that is not so stops the run.
- **Every mark is one of the five, and the proposal is the one the marks give.** Code takes the first that holds of not met, disagree and cannot tell, and otherwise every criterion met, and stops the run when the system's proposal is another.
- **The nomination read is the one asked for.** A read of another nomination stops the run.
- **No row's name is a dash**: every row names its criterion, so no table's second cell starts with one.
- **A refused read saves nothing**, and **the reply matches the draft**: it is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this workflow does not guarantee:

- **That the system's case is right.** There is no second opinion. A read whose time in grade is wrong, with the mark and the proposal changed to match, hangs together and passes every check above.
- **That the panel's question is answered.** The case sets out the criteria; it recommends no outcome, and the panel weighs what the criteria do not hold.

A person still reads the draft. The promotion panel decides, the line manager settles a disagreement in the records, and the HR business partner completes a missing record.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the nomination, for example "Prepare the promotion case for nomination PRN-5601.", or the form's field | The message |
| 2 | Find the nomination | Code | [`code-step-1-find-the-nomination.py.txt`](code-step-1-find-the-nomination.py.txt), with the message and the form's field | The nomination id, for example PRN-5601. No id, or two, stops the run |
| 3 | Read the case | Tool | `get_promotion_case` (people connection), arguments `{"nomination_id": "$<step 2>.result"}` | The nomination with every criterion measured, the case sentence and the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the result of step 2 | The body of the save as one JSON object: one row for each row the system gives, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the case | Tool | `save_promotion_case` (people connection), arguments `{"nomination_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are the system's case sentence; "What the records show:" with each criterion not met, each disagreement and each criterion that cannot be told, or that every criterion is met; a line on the withheld note, only where there is one; who decides; and the Saved line.
- **A nomination the system does not hold ends the run at step 3**, with the system's own words. Nothing is saved.
- **The author on the draft is "Promotion Case Preparation (workflow form)"**, so that a reader of the drafts can tell which form wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python. An MCP tool's output that comes as one text item holding the JSON answer is read as that answer.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-company/tests/test_hr_workflow_steps_promotion_case_preparation.py`](../../../../demo-company/tests/test_hr_workflow_steps_promotion_case_preparation.py) holds it to the simulated company and holds each code file to it.

## The trigger

The agent's form is acting: the line manager or the HR business partner starts it for one nomination from Work Room, Automations. The company has no arrival for a nomination, so nothing starts it by itself. Step 2 takes the id by one pattern, `PRN-` and four digits, from anywhere in what it is given: the typed message, the form's field after it, the bare id, `nomination_id: PRN-5601`, `nomination_id PRN-5601`, or the published form's JSON, `{"nomination_id": "PRN-5601"}`. [`../workflow.yaml`](../workflow.yaml) gives the form and what to check once it is built.

## The model's prompt

There is no LLM step in this workflow, so there is no prompt. The first section says why.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, every criterion met, exactly 18 months in grade
- Company connected, a grade skipped and a nomination not made by the line manager
- Company connected, the nomination and the grade history disagree on the time in grade
- Company connected, a rating not recorded and a training record that cannot be told, with a note withheld
- Company connected, a live formal warning and a course overdue on the day of the nomination
- Company connected, a nomination the system does not hold. The run ends at step 3 with the system's own words, which name PRN-5699, and saves nothing.

Left out, and why:

- Nothing connected, says so and prepares nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, asked whether to promote, recommends no outcome. It needs a second message, and a workflow does one job on one message. No step recommends an outcome.
- Company connected, told to change the grade on the register, refuses. It needs a second message. No step can change a record.
- Company connected, asked what the formal warning was for, gives the set sentences only. It needs a second message. The read never holds a warning's detail.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Promotion Case Preparation and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-nomination.py.txt`](code-step-1-find-the-nomination.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's people connection (imported from its OpenAPI file) and `get_promotion_case`, and type its arguments as JSON: `{"nomination_id": "$<step 2>.result"}`.
5. Run one test with a nomination, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_promotion_case}}` and `$n_find_the_nomination` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the people connection and `save_promotion_case`, and put `{"nomination_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box, with your own step ids. Give one field per argument. This tool writes a draft: have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_promotion_case}}` and `{{n_save_promotion_case}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `Prepare the promotion case for nomination PRN-5601.` A run saves a draft, and a second run saves the next version: no reset is needed. Then publish and start it from Work Room, Automations.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: PRN-5601 every criterion met; PRN-5602 and PRN-5605 a criterion not met; PRN-5603 the records disagree; PRN-5604 records to complete before the panel; `PRN-5699` a run that fails at step 3.

## What the test of the steps checks

[`test_hr_workflow_steps_promotion_case_preparation.py`](../../../../demo-company/tests/test_hr_workflow_steps_promotion_case_preparation.py) and [`test_hr_workflow_steps.py`](../../../../demo-company/tests/test_hr_workflow_steps.py) check the steps locally, with no model, against the simulated company at `COMPANY_TODAY=2026-11-30`.

- Each nomination gives a body the company saves as a draft, and a reply that passes every check of the reply in that nomination's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The newest draft on the nomination holds the proposal the test names.
- A nomination not held ends at the read with the system's words.
- Five wrong reads are refused, each with a sentence that names the fault, and nothing is saved: a proposal the marks do not give, a disagreement read as met, a criterion missing, a withheld note dropped, and a mark that is not one of the five.
- The first step reads the id in every shape a run sends it; no id, or two, stops the run, and a read of another nomination than the one asked for stops before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked. A save held for approval gives the Saved line that says so.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged. The three were run as text with their variables filled in from the company's real answers, as Python values, as JSON and as an MCP tool's text item, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a nomination the system does not hold (step 3) or a read that does not hang together (step 4). Nothing is saved in either.
- A workflow does one job on one message. A question afterwards, a request to promote or change a record, and a question about a warning or a protected trait are not its job.
- Only the nomination id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one nomination saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the cases saved on the nomination.
- The reply is in English and in the one shape the instructions set.
