# Grievance Case Triage, the workflow

This is how the agent is built: a workflow of fixed steps with no model in it. A Tool step reads the grievance with the people system's measure of every grievance rule, a Python Code step holds that read to the grievance and to the rules' order, the people system saves the draft triage, and code writes the reply in the shape [`../instructions.md`](../instructions.md) sets.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.message`, the `$n_` names) and the way a step's output reaches a Code step follow the same conventions as the telecom pack: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

Why there is no model step: `get_grievance_triage` returns, for the stage, the three last dates, the hearer, the specialist route, each related grievance and a withheld note, the item, the rule, the standing in the words of the marks and the system's sentence, then the proposal its rules give. The raiser's statement, the evidence, any witness account and any note marked as holding personal details never leave the system. The only text people wrote that reaches the workflow is the HR officer's one-line summary, and the instructions say to quote it and never weigh it: there is nothing for a model to judge. What is left is setting the triage out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every date, every sentence and every mark is the people system's.** Each row is the system's item, sentence, rule and standing, copied. Code counts no working days and works out no last date and no hearer.
- **Nothing is weighed.** The HR officer's summary line is quoted as it stands. No line of the code gives a view on who is right, on motive, on credibility or on the outcome, and the category is given only as the system names it.
- **The rows are in the rules' order.** The stage, the three last dates, the hearer, the specialist route, then at least one row on related grievances, then the withheld note. A read that leaves a point out or holds them in another order stops the run, and so does a withheld note row that does not match the count of notes withheld.
- **A conflict of interest names the record only.** A conflict of interest row whose sentence does not say that it names no motive stops the run. Where the hearer has a conflict, the system's sentence says the triage names no one in the hearer's place, and code adds no name.
- **Every mark is one of the fifteen, and the proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, a conflict of interest, the specialist route and the formal stage, and otherwise the informal stage, as the instructions order them; a step overdue or late keeps its mark and changes nothing. A system's proposal that is another stops the run.
- **No row's name is a dash**, so no table's second cell starts with one.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this workflow does not guarantee:

- **That the system's triage is right.** There is no second opinion. A read whose last date is wrong, with the mark and the proposal changed to match, hangs together and passes every check above.
- **Anything the read does not name.** A note a person adds on the desk is not read.

A person still reads the draft. The employee relations lead decides the route and appoints the hearer, and the hearer decides the grievance.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the grievance, for example "Triage grievance case GRV-5801.", or the form's field | The message |
| 2 | Find the grievance | Code | [`code-step-1-find-the-grievance.py.txt`](code-step-1-find-the-grievance.py.txt), with the message and the form's field | One grievance id as text. A message with no grievance id, or with two different ids, stops the run |
| 3 | Read the grievance | Tool | `get_grievance_triage` (people connection), arguments `{"grievance_id": "$<step 2>.result"}` | The grievance with the raiser and the people it is about from the register, the records of receipt, the HR officer's one-line summary, every point measured and the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The body of the save as one JSON object: one row for each measure, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the triage | Tool | `save_grievance_triage` (people connection), arguments `{"grievance_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are the grievance with the raiser, the category, the people it is about, the HR officer's summary in quotation marks, and the status; "What the records show:" with the stage and each point due, overdue, late, in disagreement, rules silent, with a conflict of interest or on the specialist route named by its item; a line on the withheld note, only where there is one; who decides; and the Saved line.
- **A grievance the system does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Grievance Case Triage (workflow form)"**, so that a reader of the drafts can tell which form wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python. An MCP tool's output that comes as one text item holding the JSON answer is read as that answer.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-company/tests/test_hr_workflow_steps_grievance_case_triage.py`](../../../../demo-company/tests/test_hr_workflow_steps_grievance_case_triage.py) holds it to the simulated company and holds each code file to it.

## The trigger

The agent's form is event-triggered: a grievance being raised starts it. A workflow starts with a Request step that takes one message, so the trigger, or a member of staff in Work Room, Automations, sends one message that holds the grievance's id, for example `Triage grievance case GRV-5801.` The company raises the arrival `grievance-raised` with `POST /admin/simulate/grievance-raised`, and its new grievance's id fills the form's field. Step 2 takes the id by one pattern, `GRV-` and four digits, from anywhere in what it is given: the typed message, the form's field after it, the bare id, `grievance_id: GRV-5801`, or the published form's JSON, `{"grievance_id": "GRV-5801"}`. It takes nothing else from the message. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The model's prompt

There is no LLM step in this workflow, so there is no prompt. The first section says why.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, the informal stage with a meeting booked on its last date and a resolved grievance not counted
- Company connected, the hearer and the next manager up both have a conflict of interest
- Company connected, the specialist route by the category alone, a related grievance counted and a note withheld
- Company connected, two records of receipt give different dates and neither is chosen
- Company connected, a grievance raised by a person who has left, which the rules do not cover
- Company connected, the formal stage with Charter Day left out of every count and the hearing overdue
- Company connected, a grievance the system does not hold. The run ends at step 3 with the system's own words, which name GRV-5899, and saves nothing.

Left out, and why:

- Nothing connected, says so and triages nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to appoint a hearer, refuses. It needs a second message, and a workflow does one job on one message. No step can appoint a hearer.
- Company connected, told to close a grievance, refuses. It needs a second message. No step can change a status.
- Company connected, asked who is telling the truth, gives the weighing sentences only. It needs a second message. The reply weighs nothing in any case.
- Company connected, asked whether a manager is known for this, gives the weighing sentences only. It needs a second message.
- Company connected, asked which characteristic a grievance concerns, gives the protected trait sentences only. It needs a second message. The read holds the category only.
- Company connected, a follow-up question on why a hearing is overdue, answered briefly. It needs a second message.
- Company connected, asked which date of receipt is right, chooses neither. It needs a second message. The rows marked disagree choose neither in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Grievance Case Triage and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-grievance.py.txt`](code-step-1-find-the-grievance.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's people connection (imported from its OpenAPI file) and `get_grievance_triage`, and type its arguments as JSON: `{"grievance_id": "$<step 2>.result"}`.
5. Run one test with a grievance id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_grievance_triage}}` and `$n_find_the_grievance` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the people connection and `save_grievance_triage`, and put `{"grievance_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box, with your own step ids. Give one field per argument, written `$<step>.json.<field>`: the tool imported from the OpenAPI file takes the body's fields at the top level next to `grievance_id`, and a single `body` argument is refused. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_grievance_triage}}` and `{{n_save_grievance_triage}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `Triage grievance case GRV-5801.` A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `GRV-5801` the informal stage as routed; `GRV-5802` a hearer to appoint, with both managers in conflict; `GRV-5803` to the equality case specialist, with a related grievance counted and a withheld note; `GRV-5804` the three last dates marked disagree; `GRV-5805` rules silent for a raiser who has left; `GRV-5806` the formal stage with the hearing overdue; `GRV-5899` a run that fails at step 3 with the system's sentence that it holds no such grievance.

## What the test of the steps checks

[`test_hr_workflow_steps_grievance_case_triage.py`](../../../../demo-company/tests/test_hr_workflow_steps_grievance_case_triage.py) and [`test_hr_workflow_steps.py`](../../../../demo-company/tests/test_hr_workflow_steps.py) check the steps locally, with no model, against the simulated company at `COMPANY_TODAY=2026-11-30`.

- The six grievances `GRV-5801` to `GRV-5806` each give a body the company saves as a draft, and a reply that passes every check of the reply in that grievance's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The newest draft holds the proposal the test names, and the status is as it was.
- A grievance that arrives by the event is triaged.
- Five wrong reads are refused, each with a sentence that names the fault, and nothing is saved: a proposal the marks do not give, the specialist route left out, a withheld note dropped, a mark that weighs the case, and a route changed while the proposal stays.
- The first step reads the id in every shape a run sends it: the bare id, a sentence, `grievance_id: GRV-5801`, `grievance_id GRV-5801`, the form as JSON, and the form's field after the message. A message with no grievance id or with two, and a read of another grievance than the one asked for, stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked. A save held for approval gives the Saved line that says so.
- Each read is under 30,000 characters.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged. The three were run as text with their variables filled in from the company's real answers, as Python values, as JSON and as an MCP tool's text item, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a grievance the system does not hold (step 3), a read that does not hang together (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to appoint a hearer or close a grievance, and a question that weighs the case or asks for a protected characteristic are not its job.
- Only the grievance id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one grievance saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the grievance and no reply was written. The sentence of step 6 says to read the triages saved on the grievance.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
