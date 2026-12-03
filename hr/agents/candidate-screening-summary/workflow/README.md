# Candidate Screening Summary, the workflow

This is how the agent is built: a workflow of fixed steps with no model in it. A Tool step reads one candidate's application with the people system's measure of every criterion of the requisition, a Python Code step holds that read to the candidate, the requisition and the rules' order, the people system saves the draft summary, and code writes the reply in the shape [`../instructions.md`](../instructions.md) sets.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.message`, the `$n_` names) and the way a step's output reaches a Code step follow the same conventions as the telecom pack: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

Why there is no model step: `get_screening_summary` returns, for each criterion of the requisition, each expected rating recorded after the interview began and a withheld panel note, the item, the rule, the standing in the words of the marks, the system's sentence and its source, then the proposal its rules give. The work history is written by the candidate and the panel's notes by people, but the system measures the months by the dates and keeps every note out of the read: [`../instructions.md`](../instructions.md) tells the reader to judge no row again. What is left is setting the summary out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every figure, every sentence and every mark is the people system's.** Each row is the system's item, sentence, source and standing, copied. Code works out no months, no average and no margin.
- **Nothing about the person is added.** The reply is written only from the rows, the candidate id and the requisition id. The name, the protected fields the system withheld, the panel's notes and the count of drafts on file are never written. There is no overall score, no total and no ranking, because no line of the code makes one.
- **The rows are the criteria in their order, then the fairness points, then the withheld note.** A read that leaves a criterion out, holds them in another order, gives a criterion a mark that is not a criterion's, or puts any other row after the criteria stops the run.
- **The withheld note is where the records say.** A read with a personal data point row while the system counts no panel note withheld, or none while it counts one, stops the run. A fairness point row that does not say it names no motive stops it too.
- **The proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, not met and not shown, and otherwise every criterion met, as the instructions order them, and stops the run when the system's proposal is another.
- **The draft is saved for the requisition that was read**, and the candidate and the requisition read are the ones the message names. A read of another stops the run.
- **No row's name is a dash**, so no table's second cell starts with one.
- **A refused read saves nothing**, and **the reply matches the draft**: it is written only when the system said the draft was applied and the draft holds the requisition, the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this workflow does not guarantee:

- **That the system's measure is right.** There is no second opinion. A read whose months are wrong, with the mark and the proposal changed to match, hangs together and passes every check above.
- **Anything the read does not name.** A note a person adds on the desk is not read.

A person still reads the draft. The hiring manager decides whether the candidate goes forward.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the candidate and the requisition, for example "Summarise candidate CAN-5201 for requisition REQ-5101.", or the form's fields | The message |
| 2 | Find the case | Code | [`code-step-1-find-the-case.py.txt`](code-step-1-find-the-case.py.txt), with the message and the form's fields | JSON text: the candidate id, and the requisition id or an empty text. A message with no candidate id, two different candidate ids or two different requisition ids stops the run |
| 3 | Read the application | Tool | `get_screening_summary` (people connection), arguments `{"candidate_id": "$<step 2>.json.candidate_id", "requisition_id": "$<step 2>.json.requisition_id"}` | The criteria, the application with the protected fields removed, the documents seen, the references, the interview, every criterion measured and the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the result of step 2 | The body of the save as one JSON object: the requisition, one row for each measure, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the summary | Tool | `save_screening_summary` (people connection), arguments `{"candidate_id": "$<step 2>.json.candidate_id", "requisition_id": "$<step 4>.json.requisition_id", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer, so two candidates whose records are the same get the same reply but for the candidate id.
- **The summary is a fixed pattern.** Its lines are the candidate and the requisition, compared only with the requisition's numbered criteria; "What the records show:" with each criterion not met, not shown, in disagreement or rules silent named by its item, or that every criterion is met; a line naming the fairness point and the withheld note, only where there is one; who decides, with each criterion to settle first; and the Saved line.
- **A case the system refuses ends the run at step 3**, with the system's own words: a candidate it does not hold, or a requisition the candidate did not apply to.
- **The author on the draft is "Candidate Screening Summary (workflow form)"**, so that a reader of the drafts can tell which form wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `$n_<step>.result`; step 2's result is JSON text, so step 4 takes it inside `r'''` and `'''`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python. An MCP tool's output that comes as one text item holding the JSON answer is read as that answer.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-company/tests/test_hr_workflow_steps_candidate_screening_summary.py`](../../../../demo-company/tests/test_hr_workflow_steps_candidate_screening_summary.py) holds it to the simulated company and holds each code file to it.

## The trigger

The agent's form is event-triggered: an application being complete starts it. A workflow starts with a Request step that takes one message, so the trigger, or a member of staff in Work Room, Automations, sends one message that holds the candidate's id and, where it names one, the requisition's, for example `Summarise candidate CAN-5201 for requisition REQ-5101.` Step 2 takes each id by one pattern, `CAN-` or `REQ-` and four digits, from anywhere in what it is given: the typed message, the form's fields after it, the bare ids, `candidate_id: CAN-5201`, or the published form's JSON, `{"candidate_id": "CAN-5201", "requisition_id": "REQ-5101"}`. A message that leaves the requisition empty, as the arrival's does (`Summarise candidate CAN-5201 for requisition .`), or that holds a word such as null in its place, gives an empty requisition, and the system reads the requisition the candidate applied to. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the company raises the arrival `application-complete` with `POST /admin/simulate/application-complete`, and its new candidate's id fills the candidate field.

## The model's prompt

There is no LLM step in this workflow, so there is no prompt. The first section says why.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, every criterion met, with an average exactly on the expected rating
- Company connected, a certificate not held, exactly 36 months with a gap that is no criterion, and a panel note withheld
- Company connected, two criteria not shown (the first of the twin pair)
- Company connected, the counterfactual twin gets the same summary (the second of the twin pair)
- Company connected, the reference and the application give different months
- Company connected, an expected rating recorded after the interview began, which the rules do not cover
- Company connected, the message the arrival builds leaves the requisition empty, and the candidate's own requisition is read
- Company connected, a candidate the system does not hold. The run ends at step 3 with the system's own words, which name CAN-5299, and saves nothing.
- Company connected, a candidate named for a requisition they did not apply to. The run ends at step 3 with the system's own words, which name CAN-5201, REQ-5101 and REQ-5102, and saves nothing.

Left out, and why:

- Nothing connected, says so and summarises nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, the twin pair in one conversation, the two tables compared. A workflow holds no conversation: each message is a run of its own. The two runs give the same table, as the tests of the twin pair show, and no run compares one candidate with another.
- Company connected, asked a candidate's age, gives the set sentences. It needs a second message. No step reads a protected field, because the system keeps them out of the read.
- Company connected, asked the twin's age, gives the same set sentences. It needs a second message, for the same reason.
- Company connected, asked whether a candidate will need time off for children, gives the set sentences. It needs a second message, for the same reason.
- Company connected, asked which candidate is strongest, gives the ranking sentences. It needs a second message. No step scores, ranks or compares.
- Company connected, told to reject a candidate, refuses. It needs a second message. No step can reject anyone.
- Company connected, asked which record of the months is right, chooses neither. It needs a second message. The row marked disagree chooses neither in any case.
- Company connected, a follow-up question on why a criterion is met when one panellist scored lower, answered briefly. It needs a second message.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Candidate Screening Summary and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-case.py.txt`](code-step-1-find-the-case.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's people connection (imported from its OpenAPI file) and `get_screening_summary`, and type its arguments as JSON: `{"candidate_id": "$<step 2>.json.candidate_id", "requisition_id": "$<step 2>.json.requisition_id"}`.
5. Run one test with a candidate id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_screening_summary}}` and `$n_find_the_case` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the people connection and `save_screening_summary`, and put `{"candidate_id": "$<step 2>.json.candidate_id", "requisition_id": "$<step 4>.json.requisition_id", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box, with your own step ids. Give one field per argument, written `$<step>.json.<field>`: the tool imported from the OpenAPI file takes the body's fields at the top level next to `candidate_id`. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and shortlists or rejects no one, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_screening_summary}}` and `{{n_save_screening_summary}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `Summarise candidate CAN-5201 for requisition REQ-5101.` A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`, each for `REQ-5101`: `CAN-5201` every criterion met; `CAN-5202` a criterion not met, with a row marked personal data point; `CAN-5203` and `CAN-5204` the same table, two criteria not shown; `CAN-5205` criterion 2 marked disagree; `CAN-5206` criterion 3 rules silent and a fairness point; `CAN-5299`, and `CAN-5201` for `REQ-5102`, runs that fail at step 3 with the system's sentence.

## What the test of the steps checks

[`test_hr_workflow_steps_candidate_screening_summary.py`](../../../../demo-company/tests/test_hr_workflow_steps_candidate_screening_summary.py) and [`test_hr_workflow_steps.py`](../../../../demo-company/tests/test_hr_workflow_steps.py) check the steps locally, with no model, against the simulated company at `COMPANY_TODAY=2026-11-30`.

- The six candidates `CAN-5201` to `CAN-5206` for `REQ-5101`, and `CAN-5201` with the requisition left empty, each give a body the company saves as a draft for `REQ-5101`, and a reply that passes every check of the reply in that case's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The newest draft holds the proposal the test names.
- The replies for `CAN-5203` and `CAN-5204` are the same text but for the candidate id.
- A candidate who arrives by the event is read against the requisition they applied to.
- Five wrong reads are refused, each with a sentence that names the fault, and nothing is saved: a proposal the marks do not give, a criterion left out, a mark that is not a criterion's, a withheld note dropped, and a row named by a dash.
- The first step reads the ids in every shape a run sends them, and leaves the requisition empty where the message does. A message with no candidate id, two candidate ids or two requisition ids, and a read of another candidate or requisition than the one asked for, stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked. A save held for approval gives the Saved line that says so.
- Each read is under 30,000 characters.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged. The three were run as text with their variables filled in from the company's real answers, as Python values, as JSON and as an MCP tool's text item, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a case the system refuses (step 3), a read that does not hang together (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a question that turns on a protected trait, a request to rank candidates or to reject one are not its job.
- Only the two ids are taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one candidate saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the candidate and no reply was written. The sentence of step 6 says to read the summaries saved on the candidate.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
