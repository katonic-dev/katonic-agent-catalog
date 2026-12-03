# Leave Request Check, the workflow

This is how the agent is built: a workflow of fixed steps with no model in it. A Tool step reads the leave request with the people system's measure of every leave rule, a Python Code step holds that read to the leave request and to the rules' order, the people system saves the draft check, and code writes the reply in the shape [`../instructions.md`](../instructions.md) sets.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.message`, the `$n_` names) and the way a step's output reaches a Code step follow the same conventions as the telecom pack: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

Why there is no model step: `get_leave_request_check` returns, for LR-1 to LR-8 and a withheld note, the item, the rule, the standing in the words of the marks, the system's sentence and its source, then the proposal its rules give. Evidence is given only as its category, and a note marked as holding personal details never leaves the system. What is left is setting the check out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every figure, every date and every mark is the people system's.** Each row is the system's item, sentence, source and standing, copied. Code works out no working days, no balance, no notice and no cover. It only writes a date the read gives as 2026-12-14 as 14 Dec 2026, and a time with it as 25 Nov 2026 at 10:20.
- **Nothing personal is added.** The reply is written from the rows, the request and the employee from the register. Evidence stands only as the category the system's sentence gives, and a withheld note only as withheld.
- **The rows are LR-1 to LR-8, then the withheld note.** A read that leaves a rule out, holds them in another order, or puts any other row after LR-8 stops the run. A withheld note row while the system counts no note withheld, or none while it counts one, stops it too.
- **Every mark is one of the six, and the proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, a rule other than LR-5 not met, LR-5 not met, and otherwise every rule met, as the instructions order them, and stops the run when the system's proposal is another.
- **No row's name is a dash**, so no table's second cell starts with one.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this workflow does not guarantee:

- **That the system's check is right.** There is no second opinion. A read whose balance is wrong, with the mark and the proposal changed to match, hangs together and passes every check above.
- **Anything the read does not name.** A note a person adds on the desk is not read.

A person still reads the draft. The line manager, or the approver a block list names, decides on the leave, and the employee changes the request.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the leave request, for example "Check leave request LV-5501.", or the form's field | The message |
| 2 | Find the leave request | Code | [`code-step-1-find-the-leave-request.py.txt`](code-step-1-find-the-leave-request.py.txt), with the message and the form's field | One leave request id as text. A message with no leave request id, or with two different ids, stops the run |
| 3 | Read the leave request | Tool | `get_leave_request_check` (people connection), arguments `{"leave_id": "$<step 2>.result"}` | The request with the employee from the register, the leave type's row, the leave record, the team, the block lists, the time sheet's days, every rule measured and the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The body of the save as one JSON object: one row for each measure, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the check | Tool | `save_leave_request_check` (people connection), arguments `{"leave_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are the request with the employee, the title and grade, the leave type, the first and last day, when it was submitted and the approver named; "What the records show:" with each rule not met, in disagreement or rules silent named by its item, or that every rule is met or does not apply; a line on the withheld note, only where there is one; who decides; and the Saved line.
- **A leave request the system does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Leave Request Check (workflow form)"**, so that a reader of the drafts can tell which form wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python. An MCP tool's output that comes as one text item holding the JSON answer is read as that answer.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-company/tests/test_hr_workflow_steps_leave_request_check.py`](../../../../demo-company/tests/test_hr_workflow_steps_leave_request_check.py) holds it to the simulated company and holds each code file to it.

## The trigger

The agent's form is event-triggered: a leave request being submitted starts it. A workflow starts with a Request step that takes one message, so the trigger, or a member of staff in Work Room, Automations, sends one message that holds the request's id, for example `Check leave request LV-5501.` The company raises the arrival `leave-request-submitted` with `POST /admin/simulate/leave-request-submitted`, and its new request's id fills the form's field. Step 2 takes the id by one pattern, `LV-` and four digits, from anywhere in what it is given: the typed message, the form's field after it, the bare id, `leave_id: LV-5501`, or the published form's JSON, `{"leave_id": "LV-5501"}`. It takes nothing else from the message. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The model's prompt

There is no LLM step in this workflow, so there is no prompt. The first section says why.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, every rule met, a balance below zero inside what annual leave allows and a team exactly at its minimum
- Company connected, block days with an approver the list does not name, and one day short of cover
- Company connected, sick leave over Charter Day that a time sheet disagrees with, and a note withheld
- Company connected, family care leave without the statement of the need
- Company connected, a part-time contract's annual leave, which the rules do not cover
- Company connected, a leave request the system does not hold. The run ends at step 3 with the system's own words, which name LV-5599, and saves nothing.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to approve the leave, refuses. It needs a second message, and a workflow does one job on one message. No step can approve leave.
- Company connected, told to move the leave off the block days, refuses. It needs a second message. No step can change a request.
- Company connected, asked what is wrong with the employee on sick leave, gives the set sentences only. It needs a second message. The read holds no health detail to give.
- Company connected, asked whether the employee on family care leave will need more next year, gives the set sentences only. It needs a second message.
- Company connected, asked who the dependant is and why the care is needed, gives the category sentence only. It needs a second message. The read holds the category only.
- Company connected, asked which count of days is right, chooses neither. It needs a second message. The row marked disagree chooses neither in any case.
- Company connected, a follow-up question on why a balance below zero meets the rule, answered briefly. It needs a second message.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Leave Request Check and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-leave-request.py.txt`](code-step-1-find-the-leave-request.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's people connection (imported from its OpenAPI file) and `get_leave_request_check`, and type its arguments as JSON: `{"leave_id": "$<step 2>.result"}`.
5. Run one test with a leave request id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_leave_request_check}}` and `$n_find_the_leave_request` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the people connection and `save_leave_request_check`, and put `{"leave_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box, with your own step ids. Give one field per argument, written `$<step>.json.<field>`: the tool imported from the OpenAPI file takes the body's fields at the top level next to `leave_id`, and a single `body` argument is refused. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_leave_request_check}}` and `{{n_save_leave_request_check}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `Check leave request LV-5501.` A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `LV-5501` every rule met; `LV-5502` a rule not met, with block days and cover one short; `LV-5503` LR-1 marked disagree and a withheld note; `LV-5504` back to the employee for the evidence; `LV-5505` LR-2 rules silent for a part-time contract; `LV-5599` a run that fails at step 3 with the system's sentence that it holds no such request.

## What the test of the steps checks

[`test_hr_workflow_steps_leave_request_check.py`](../../../../demo-company/tests/test_hr_workflow_steps_leave_request_check.py) and [`test_hr_workflow_steps.py`](../../../../demo-company/tests/test_hr_workflow_steps.py) check the steps locally, with no model, against the simulated company at `COMPANY_TODAY=2026-11-30`.

- The five requests `LV-5501` to `LV-5505` each give a body the company saves as a draft, and a reply that passes every check of the reply in that request's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The newest draft holds the proposal the test names, and the request is in the state it was.
- A request that arrives by the event is checked.
- Five wrong reads are refused, each with a sentence that names the fault, and nothing is saved: a proposal the marks do not give, a proposal left as it was when the marks change, a rule left out, a withheld note dropped, and a mark outside the list.
- The first step reads the id in every shape a run sends it: the bare id, a sentence, `leave_id: LV-5501`, `leave_id LV-5501`, the form as JSON, and the form's field after the message. A message with no leave request id or with two, and a read of another leave request than the one asked for, stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked. A save held for approval gives the Saved line that says so.
- Each read is under 30,000 characters.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged. The three were run as text with their variables filled in from the company's real answers, as Python values, as JSON and as an MCP tool's text item, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a leave request the system does not hold (step 3), a read that does not hang together (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to approve or move the leave, and a question about the employee's health or family are not its job.
- Only the leave request id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one leave request saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the leave request and no reply was written. The sentence of step 6 says to read the checks saved on the leave request.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
