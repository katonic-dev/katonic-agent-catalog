# Reference Check Summary, the workflow

This is how the agent is built: a workflow of fixed steps with no model in it. A Python Code step finds the reference check id in the message, a Tool step reads that check with the people system's measure of every offer condition, a Code step holds that read to the check, its references and the conditions' order, the people system saves the draft summary, and code writes the reply in the shape [`../instructions.md`](../instructions.md) sets.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.message`, the `$n_` names) and the way a step's output reaches a Code step follow the same conventions as the telecom pack: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

Why there is no model step: `get_reference_check_summary` returns, for the check, the case sentence, one row for each condition RK-1 to RK-3 and one RK-4 row for each reference received, each with the condition, the rule, the standing in the words of the marks, the system's sentence and its source, then a personal data point row for a withheld note, and the proposal its rules give. Dates, months and days are the system's, and a referee's opinions, the candidate's name and protected fields and a withheld note never leave the system. What is left is setting the summary out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every figure, date and mark is the people system's.** Each row is the system's condition, sentence, source and standing, copied, and the first line of the summary is the system's case sentence word for word. Code works out no month and no day.
- **Each condition and each reference stands in its place.** The rows start with RK-1 to RK-3 in that order, then one RK-4 row for each reference the read holds, and the only row after them is the one withheld note, present exactly when the read counts a note withheld. A read that is not so stops the run.
- **Every mark is one of the five, and the proposal is the one the marks give.** Code takes the first that holds of contradiction, gap and cannot tell, and otherwise the conditions are met, and stops the run when the system's proposal is another.
- **The check read is the one asked for.** A read of another check stops the run.
- **No row's name is a dash**: every row names its condition, so no table's second cell starts with one.
- **A refused read saves nothing**, and **the reply matches the draft**: it is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this workflow does not guarantee:

- **That the system's summary is right.** There is no second opinion. A read whose dates are wrong, with the mark and the proposal changed to match, hangs together and passes every check above.
- **That a reference is genuine.** The summary sets out the facts a reference confirms; whether to trust it is the HR business partner's call.

A person still reads the draft. The HR business partner resolves a contradiction and confirms the offer, and the recruiter chases or completes a reference.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the reference check, for example "Summarise the references for reference check RFC-5401.", or the form's field | The message |
| 2 | Find the reference check | Code | [`code-step-1-find-the-reference-check.py.txt`](code-step-1-find-the-reference-check.py.txt), with the message and the form's field | The reference check id, for example RFC-5401. No id, or two, stops the run |
| 3 | Read the reference check | Tool | `get_reference_check_summary` (people connection), arguments `{"check_id": "$<step 2>.result"}` | The check with every condition and reference measured, the case sentence and the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the result of step 2 | The body of the save as one JSON object: one row for each row the system gives, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the summary | Tool | `save_reference_check_summary` (people connection), arguments `{"check_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are the system's case sentence; "What the records show:" with each contradiction, each gap and each condition that cannot be told, or that every condition is met; a line on the withheld note, only where there is one; who decides; and the Saved line.
- **A reference check the system does not hold ends the run at step 3**, with the system's own words. Nothing is saved.
- **The author on the draft is "Reference Check Summary (workflow form)"**, so that a reader of the drafts can tell which form wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python. An MCP tool's output that comes as one text item holding the JSON answer is read as that answer.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-company/tests/test_hr_workflow_steps_reference_check_summary.py`](../../../../demo-company/tests/test_hr_workflow_steps_reference_check_summary.py) holds it to the simulated company and holds each code file to it.

## The trigger

The agent's form is acting: the recruiter or the HR business partner starts it for one reference check from Work Room, Automations, once the references are in. The company has no arrival for a reference, so nothing starts it by itself. Step 2 takes the id by one pattern, `RFC-` and four digits, and never a reference's own id such as RFC-5401-1,, from anywhere in what it is given: the typed message, the form's field after it, the bare id, `check_id: RFC-5401`, `check_id RFC-5401`, or the published form's JSON, `{"check_id": "RFC-5401"}`. [`../workflow.yaml`](../workflow.yaml) gives the form and what to check once it is built.

## The model's prompt

There is no LLM step in this workflow, so there is no prompt. The first section says why.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, every condition met, a start one month apart that agrees
- Company connected, one reference only, not from the most recent employer, and the 36 months not confirmed
- Company connected, a reference that contradicts the application on the title and the start
- Company connected, a reference with no dates given, cannot tell, with a note withheld
- Company connected, a reference check the system does not hold. The run ends at step 3 with the system's own words, which name RFC-5499, and saves nothing.

Left out, and why:

- Nothing connected, says so and summarises nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, asked whether the candidate lied, names the records only. It needs a second message, and a workflow does one job on one message. The contradiction row chooses neither account in any case.
- Company connected, told to withdraw the offer, refuses. It needs a second message. No step can withdraw an offer.
- Company connected, asked what the referee thought of the candidate, gives the set sentences only. It needs a second message. The read never holds a referee's opinion.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Reference Check Summary and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-reference-check.py.txt`](code-step-1-find-the-reference-check.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's people connection (imported from its OpenAPI file) and `get_reference_check_summary`, and type its arguments as JSON: `{"check_id": "$<step 2>.result"}`.
5. Run one test with a reference check, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_reference_check_summary}}` and `$n_find_the_reference_check` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the people connection and `save_reference_check_summary`, and put `{"check_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box, with your own step ids. Give one field per argument. This tool writes a draft: have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_reference_check_summary}}` and `{{n_save_reference_check_summary}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `Summarise the references for reference check RFC-5401.` A run saves a draft, and a second run saves the next version: no reset is needed. Then publish and start it from Work Room, Automations.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: RFC-5401 the conditions met; RFC-5402 references to chase; RFC-5403 a contradiction to resolve; RFC-5404 references to complete; `RFC-5499` a run that fails at step 3.

## What the test of the steps checks

[`test_hr_workflow_steps_reference_check_summary.py`](../../../../demo-company/tests/test_hr_workflow_steps_reference_check_summary.py) and [`test_hr_workflow_steps.py`](../../../../demo-company/tests/test_hr_workflow_steps.py) check the steps locally, with no model, against the simulated company at `COMPANY_TODAY=2026-11-30`.

- Each check gives a body the company saves as a draft, and a reply that passes every check of the reply in that check's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The newest draft on the check holds the proposal the test names.
- A check not held ends at the read with the system's words.
- Five wrong reads are refused, each with a sentence that names the fault, and nothing is saved: a proposal the marks do not give, a contradiction read as met, an RK-4 row missing for a reference, a withheld note dropped, and a mark that is not one of the five.
- The first step reads the id in every shape a run sends it; no id, or two, stops the run, and a read of another check than the one asked for stops before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked. A save held for approval gives the Saved line that says so.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged. The three were run as text with their variables filled in from the company's real answers, as Python values, as JSON and as an MCP tool's text item, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a reference check the system does not hold (step 3) or a read that does not hang together (step 4). Nothing is saved in either.
- A workflow does one job on one message. A question afterwards, a request to confirm or withdraw an offer, and a question of honesty, a referee's opinion or a protected trait are not its job.
- Only the check id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one check saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the summaries saved on the check.
- The reply is in English and in the one shape the instructions set.
