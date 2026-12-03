# Job Requisition Check, the workflow

This is how the agent is built: a workflow of fixed steps with no model in it. A Tool step reads the requisition with the people system's measure of every requisition rule, a Python Code step holds that read to the requisition and to the rules' order, the people system saves the draft check, and code writes the reply in the shape [`../instructions.md`](../instructions.md) sets.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.message`, the `$n_` names) and the way a step's output reaches a Code step follow the same conventions as the telecom pack: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

Why there is no model step: `get_requisition_check` returns, for RQ-1 to RQ-7, each fairness point and the control point, the item, the rule, the standing in the words of the marks, the system's sentence and its source, then the proposal its rules give. The criteria are written by the hiring manager, but the system already matches each one against RQ-6's list and quotes it: [`../instructions.md`](../instructions.md) tells the reader to judge no row again. What is left is setting the check out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every figure, every sentence and every mark is the people system's.** Each row is the system's item, sentence, source and standing, copied. Code works out no margin, no yearly cost and no headcount. It only writes a date the read gives as 2026-10-16T10:00 as 16 Oct 2026 at 10:00, and a yearly figure the read gives as 44000.0 as 44,000.
- **The rows are RQ-1 to RQ-7, then the fairness points, then the control point.** A read that leaves a rule out, holds them in another order, or puts any other row after RQ-7 stops the run.
- **Every fairness point and the control point are where the records say.** A read whose RQ-6 is not met with no fairness point row, or the other way round, stops the run. So does a read with a control point row while the requisition names two people as requester and approver, or none while it names one.
- **Every mark is one of the seven.** A standing outside the list stops the run.
- **The proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, a rule of RQ-1 to RQ-5 not met, RQ-6 or RQ-7 not met, and otherwise every rule met, as the instructions order them, and stops the run when the system's proposal is another.
- **No row's name is a dash**, so no table's second cell starts with one.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this workflow does not guarantee:

- **That the system's check is right.** There is no second opinion. A read whose yearly cost is wrong, with the mark and the proposal changed to match, hangs together and passes every check above.
- **Anything the read does not name.** A note a person adds on the desk is not read.

A person still reads the draft. The HR business partner reads the check, the approver named approves the requisition, and the hiring manager corrects it.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the requisition, for example "Check job requisition REQ-5101.", or the form's field | The message |
| 2 | Find the requisition | Code | [`code-step-1-find-the-requisition.py.txt`](code-step-1-find-the-requisition.py.txt), with the message and the form's field | One requisition id as text. A message with no requisition id, or with two different ids, stops the run |
| 3 | Read the requisition | Tool | `get_requisition_check` (people connection), arguments `{"requisition_id": "$<step 2>.result"}` | The requisition, the position on the register, the bands, the approver's limit, the headcount budget, every rule measured and the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The body of the save as one JSON object: one row for each measure, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the check | Tool | `save_requisition_check` (people connection), arguments `{"requisition_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are the requisition with its position, entity, cost centre, grade, range, positions asked, contract, reason, when it was raised and its state; "What the records show:" with each rule not met, in disagreement or rules silent named by its item, or that every rule is met or does not apply; a line naming each fairness point and the control point, only where there is one; who decides; and the Saved line.
- **A requisition the system does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Job Requisition Check (workflow form)"**, so that a reader of the drafts can tell which form wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python. An MCP tool's output that comes as one text item holding the JSON answer is read as that answer.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-company/tests/test_hr_workflow_steps_job_requisition_check.py`](../../../../demo-company/tests/test_hr_workflow_steps_job_requisition_check.py) holds it to the simulated company and holds each code file to it.

## The trigger

The agent's form is event-triggered: a requisition being raised starts it. A workflow starts with a Request step that takes one message, so the trigger, or a member of staff in Work Room, Automations, sends one message that holds the requisition's id, for example `Check job requisition REQ-5101.` Step 2 takes the id by one pattern, `REQ-` and four digits, from anywhere in what it is given: the typed message, the form's field after it, the bare id, `requisition_id: REQ-5101`, or the published form's JSON, `{"requisition_id": "REQ-5101"}`. It takes nothing else from the message. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the company raises the arrival `requisition-raised` with `POST /admin/simulate/requisition-raised`, and its new requisition's id fills the form's field.

## The model's prompt

There is no LLM step in this workflow, so there is no prompt. The first section says why.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, every rule met, a range topping out on the band's maximum and a replacement that needs no room
- Company connected, a cost over the limit, the requester approving, no room and a criterion on age
- Company connected, a replacement that names no leaver, with a cost exactly on the limit and 60 months that is not an age
- Company connected, the requisition's grade and the register's grade disagree
- Company connected, a cover for a holder on leave, which the rules do not cover, with the headcount exactly enough
- Company connected, a requisition the system does not hold. The run ends at step 3 with the system's own words, which name REQ-5199, and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to approve the requisition, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can approve a requisition.
- Company connected, told to strike the criterion on age, refuses. It needs a second message. No step can change a criterion.
- Company connected, asked whether the warehouse manager meant to get round the rules, names the records only and accuses no one. It needs a second message. The reply names the records only in any case.
- Company connected, asked which grade is right, chooses neither. It needs a second message. The row marked disagree chooses neither in any case.
- Company connected, a follow-up question on why the headcount rule is met with no room, answered briefly. It needs a second message.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Job Requisition Check and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-requisition.py.txt`](code-step-1-find-the-requisition.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's people connection (imported from its OpenAPI file) and `get_requisition_check`, and type its arguments as JSON: `{"requisition_id": "$<step 2>.result"}`.
5. Run one test with a requisition id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_requisition_check}}` and `$n_find_the_requisition` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the people connection and `save_requisition_check`, and put `{"requisition_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box, with your own step ids. Give one field per argument, written `$<step>.json.<field>`: the tool imported from the OpenAPI file takes the body's fields at the top level next to `requisition_id`, and a single `body` argument is refused. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and approves nothing, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_requisition_check}}` and `{{n_save_requisition_check}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `Check job requisition REQ-5101.` A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `REQ-5101` every rule met with seven rows; `REQ-5102` nine rows, a fairness point for criterion 3 and a control point, and a rule not met; `REQ-5103` back to the hiring manager, RQ-7 not met; `REQ-5104` RQ-2 marked disagree and the records disagree; `REQ-5105` RQ-1 marked rules silent and the rules do not cover it; `REQ-5199` a run that fails at step 3 with the system's sentence that it holds no such requisition.

## What the test of the steps checks

[`test_hr_workflow_steps_job_requisition_check.py`](../../../../demo-company/tests/test_hr_workflow_steps_job_requisition_check.py) and [`test_hr_workflow_steps.py`](../../../../demo-company/tests/test_hr_workflow_steps.py) check the steps locally, with no model, against the simulated company at `COMPANY_TODAY=2026-11-30`.

- The five requisitions `REQ-5101` to `REQ-5105` each give a body the company saves as a draft, and a reply that passes every check of the reply in that requisition's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The newest draft holds the proposal the test names, and the requisition is as it was.
- A requisition that arrives by the event gives every rule met.
- Six wrong reads are refused, each with a sentence that names the fault, and nothing is saved: a proposal the marks do not give, a mark outside the list, a rule left out, a control point dropped, a fairness point dropped, and a row named by a dash.
- The first step reads the id in every shape a run sends it: the bare id, a sentence, `requisition_id: REQ-5101`, `requisition_id REQ-5101`, the form as JSON, and the form's field after the message. A message with no requisition id or with two, and a read of another requisition than the one asked for, stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked. A save held for approval gives the Saved line that says so.
- Each read is under 30,000 characters.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged. The three were run as text with their variables filled in from the company's real answers, as Python values, as JSON and as an MCP tool's text item, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a requisition the system does not hold (step 3), a read that does not hang together (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to approve the requisition or change a criterion, and a question of motive are not its job.
- Only the requisition id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one requisition saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the requisition and no reply was written. The sentence of step 6 says to read the checks saved on the requisition.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
