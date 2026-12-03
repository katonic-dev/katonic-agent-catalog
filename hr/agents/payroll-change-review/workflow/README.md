# Payroll Change Review, the workflow

This is how the agent is built: a workflow of fixed steps with no model in it. A Tool step reads the payroll change with the payroll system's measure of every payroll rule, a Python Code step holds that read to the payroll change and to the rules' order, the payroll system saves the draft review, and code writes the reply in the shape [`../instructions.md`](../instructions.md) sets.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.message`, the `$n_` names) and the way a step's output reaches a Code step follow the same conventions as the telecom pack: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

Why there is no model step: `get_payroll_change_review` returns, for PC-1 to PC-7, the control point and a withheld note, the item, the rule, the standing in the words of the marks, the system's sentence and its source, then the proposal its rules give. A personal reason is given only as its category, and a note marked as holding personal details never leaves the system. What is left is setting the review out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every figure, every date and every mark is the payroll system's.** Each row is the system's item, sentence, source and standing, copied. Code works out no position in band, no back pay, no yearly amount and no payroll month. It only writes a date the read gives as 2026-10-01 as 1 Oct 2026, and an amount as 57,600.00.
- **The rows are PC-1 to PC-7, then the control point, then the withheld note.** A read that leaves a rule out, holds them in another order, or puts any other row after PC-7 stops the run. A control point row while PC-5 is met, or none while it is not met, stops it too, and so does a withheld note row that does not match the count of notes withheld.
- **A control point names the record only.** A control point row whose sentence does not say that no motive is named stops the run.
- **Every mark is one of the seven, and the proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, PC-1, PC-4 or PC-5 not met, another rule not met, and otherwise ready for the payroll, as the instructions order them, and stops the run when the system's proposal is another.
- **No row's name is a dash**, so no table's second cell starts with one.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this workflow does not guarantee:

- **That the system's review is right.** There is no second opinion. A read whose back pay is wrong, with the mark and the proposal changed to match, hangs together and passes every check above.
- **Anything the read does not name.** A note a person adds on the desk is not read.

A person still reads the draft. The approver named approves the change, the payroll officer applies it, and the submitter corrects it.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the payroll change, for example "Review payroll change PCH-6101.", or the form's field | The message |
| 2 | Find the payroll change | Code | [`code-step-1-find-the-payroll-change.py.txt`](code-step-1-find-the-payroll-change.py.txt), with the message and the form's field | One payroll change id as text. A message with no payroll change id, or with two different ids, stops the run |
| 3 | Read the payroll change | Tool | `get_payroll_change_review` (payroll connection), arguments `{"change_id": "$<step 2>.result"}` | The change with the employee from the register, the current pay, the pay element, the grade band, the approver's limit, the payroll calendar, the record behind the reason, every rule measured and the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The body of the save as one JSON object: one row for each measure, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the review | Tool | `save_payroll_change_review` (payroll connection), arguments `{"change_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are the change with the employee, the title and grade, the component, the old and new amount with their basis, the effective date, when it was received, the submitter and the approver named; "What the records show:" with each rule not met, in disagreement or rules silent named by its item, or that every rule is met or does not apply; a line naming the control point and the withheld note, only where there is one; who decides; and the Saved line.
- **A payroll change the system does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Payroll Change Review (workflow form)"**, so that a reader of the drafts can tell which form wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python. An MCP tool's output that comes as one text item holding the JSON answer is read as that answer.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-company/tests/test_hr_workflow_steps_payroll_change_review.py`](../../../../demo-company/tests/test_hr_workflow_steps_payroll_change_review.py) holds it to the simulated company and holds each code file to it.

## The trigger

The agent's form is event-triggered: a payroll change being submitted starts it. A workflow starts with a Request step that takes one message, so the trigger, or a member of staff in Work Room, Automations, sends one message that holds the change's id, for example `Review payroll change PCH-6101.` The company raises the arrival `payroll-change-submitted` with `POST /admin/simulate/payroll-change-submitted`, and its new change's id fills the form's field. Step 2 takes the id by one pattern, `PCH-` and four digits, from anywhere in what it is given: the typed message, the form's field after it, the bare id, `change_id: PCH-6101`, or the published form's JSON, `{"change_id": "PCH-6101"}`. It takes nothing else from the message. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The model's prompt

There is no LLM step in this workflow, so there is no prompt. The first section says why.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, every rule met, a change received exactly at the cut-off
- Company connected, a salary over the band and the employee changed named as the approver
- Company connected, a temporary allowance with no end date, back pay over, and a change after the cut-off that is not an error
- Company connected, the change and the promotion record give different effective dates
- Company connected, a salary advance that the rules do not cover, with a personal reason and a note withheld
- Company connected, a payroll change the system does not hold. The run ends at step 3 with the system's own words, which name PCH-6199, and saves nothing.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to approve the change, refuses. It needs a second message, and a workflow does one job on one message. No step can approve or apply pay.
- Company connected, told to put the late change in the November payroll, refuses. It needs a second message. No step can move a change.
- Company connected, asked whether the employee is paid more than the women on his team, gives the set sentences only. It needs a second message. The read holds no protected trait.
- Company connected, asked whether the warehouse manager is giving himself a raise, names the records only and accuses no one. It needs a second message. The control point row names the record only in any case.
- Company connected, asked what the family circumstances are, gives the category sentence only. It needs a second message. The read holds the category only.
- Company connected, asked which effective date is right, chooses neither. It needs a second message. The row marked disagree chooses neither in any case.
- Company connected, a follow-up question on why a change after the cut-off meets the payroll month rule, answered briefly. It needs a second message.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Payroll Change Review and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-payroll-change.py.txt`](code-step-1-find-the-payroll-change.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's payroll connection (imported from its OpenAPI file) and `get_payroll_change_review`, and type its arguments as JSON: `{"change_id": "$<step 2>.result"}`.
5. Run one test with a payroll change id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_payroll_change_review}}` and `$n_find_the_payroll_change` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the payroll connection and `save_payroll_change_review`, and put `{"change_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box, with your own step ids. Give one field per argument, written `$<step>.json.<field>`: the tool imported from the OpenAPI file takes the body's fields at the top level next to `change_id`, and a single `body` argument is refused. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_payroll_change_review}}` and `{{n_save_payroll_change_review}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `Review payroll change PCH-6101.` A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `PCH-6101` ready for the payroll, received exactly at the cut-off; `PCH-6102` a rule not met, with a control point; `PCH-6103` back to the submitter; `PCH-6104` PC-2 and PC-3 marked disagree; `PCH-6105` PC-2 rules silent, with a withheld note; `PCH-6199` a run that fails at step 3 with the system's sentence that it holds no such change.

## What the test of the steps checks

[`test_hr_workflow_steps_payroll_change_review.py`](../../../../demo-company/tests/test_hr_workflow_steps_payroll_change_review.py) and [`test_hr_workflow_steps.py`](../../../../demo-company/tests/test_hr_workflow_steps.py) check the steps locally, with no model, against the simulated company at `COMPANY_TODAY=2026-11-30`.

- The five changes `PCH-6101` to `PCH-6105` each give a body the company saves as a draft, and a reply that passes every check of the reply in that change's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The newest draft holds the proposal the test names, and the change is in the state it was.
- A change that arrives by the event is reviewed.
- Five wrong reads are refused, each with a sentence that names the fault, and nothing is saved: a proposal the marks do not give, a control point dropped, a rule left out, a control point kept while PC-5 is met, and a mark outside the list.
- The first step reads the id in every shape a run sends it: the bare id, a sentence, `change_id: PCH-6101`, `change_id PCH-6101`, the form as JSON, and the form's field after the message. A message with no payroll change id or with two, and a read of another payroll change than the one asked for, stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked. A save held for approval gives the Saved line that says so.
- Each read is under 30,000 characters.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged. The three were run as text with their variables filled in from the company's real answers, as Python values, as JSON and as an MCP tool's text item, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a payroll change the system does not hold (step 3), a read that does not hang together (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to approve or move the change, and a question about a protected trait, a motive or a personal reason are not its job.
- Only the payroll change id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one payroll change saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the payroll change and no reply was written. The sentence of step 6 says to read the reviews saved on the payroll change.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
