# Exit and Offboarding Checklist, the workflow

This is how the agent is built: a workflow of fixed steps with no model in it. A Tool step reads the leaver with the people system's measure of every leaving rule, a Python Code step holds that read to the leaver and to the rules' order, the people system saves the draft check, and code writes the reply in the shape [`../instructions.md`](../instructions.md) sets.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.message`, the `$n_` names) and the way a step's output reaches a Code step follow the same conventions as the telecom pack: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

Why there is no model step: `get_offboarding_check` returns, for the notice, the holiday, the handover, each asset, the access, the final pay, the exit interview, the final statement, a control point and a withheld note, the item, the rule, the standing in the words of the marks and the system's sentence, then the proposal its rules give. What was said at an exit interview and a note marked as holding personal details never leave the system, and every step is given as reported by a person, never as verified. What is left is setting the check out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every figure, every date and every mark is the people system's.** Each row is the system's item, sentence, rule and standing, copied. Code works out no notice end, no holiday balance, no amount owed and no lateness. It only writes a date the read gives as 2026-12-18 as 18 Dec 2026.
- **A step reported done stays reported.** The mark is the system's "reported done", and no line of the code says a step was verified.
- **The rows are in the rules' order.** The notice, the holiday, the handover, each asset, the access, the final pay, the exit interview, the final statement, then the control point and the withheld note. A read that leaves a step out or holds the steps in another order stops the run; so does a control point that is not on the final statement, or a withheld note row that does not match the count of notes withheld.
- **A control point names the record only.** A control point row whose sentence does not say that no one is accused stops the run.
- **Every mark is one of the thirteen, and the proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, a control point, and a step late or the notice not met, and otherwise on track for the last day, and stops the run when the system's proposal is another.
- **No row's name is a dash**, so no table's second cell starts with one.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this workflow does not guarantee:

- **That the system's check is right.** There is no second opinion. A read whose holiday balance is wrong, with the mark and the proposal changed to match, hangs together and passes every check above.
- **Anything the read does not name.** A note a person adds on the desk is not read.

A person still reads the draft. Each step's owner reports a step, payroll marks the final statement, and the HR operations officer chases.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the leaver, for example "Check offboarding for leaver LVR-5901.", or the form's field | The message |
| 2 | Find the leaver | Code | [`code-step-1-find-the-leaver.py.txt`](code-step-1-find-the-leaver.py.txt), with the message and the form's field | One leaver id as text. A message with no leaver id, or with two different ids, stops the run |
| 3 | Read the leaver | Tool | `get_offboarding_check` (people connection), arguments `{"leaver_id": "$<step 2>.result"}` | The leaver with the employee from the register, the records of the resignation's receipt, the leave record, the assets, the access removal, the final statement, the payroll month, every step measured and the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The body of the save as one JSON object: one row for each measure, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the check | Tool | `save_offboarding_check` (people connection), arguments `{"leaver_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are the leaver with the employee, the title and grade, the reason as the record words it, the last day and the system's sentence on the working days to it; "What the records show:" with each step not met, in disagreement, rules silent, owed, overtaken, late or due today named by its item, or that every step is reported done or open and not yet due; a line naming the control point and the withheld note, only where there is one; who acts; and the Saved line.
- **A leaver the system does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Exit and Offboarding Checklist (workflow form)"**, so that a reader of the drafts can tell which form wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python. An MCP tool's output that comes as one text item holding the JSON answer is read as that answer.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-company/tests/test_hr_workflow_steps_exit_and_offboarding_checklist.py`](../../../../demo-company/tests/test_hr_workflow_steps_exit_and_offboarding_checklist.py) holds it to the simulated company and holds each code file to it.

## The trigger

The agent's form is event-triggered: a resignation or an end date being recorded starts it. A workflow starts with a Request step that takes one message, so the trigger, or a member of staff in Work Room, Automations, sends one message that holds the leaver's id, for example `Check offboarding for leaver LVR-5901.` The company raises the arrival `leaver-recorded` with `POST /admin/simulate/leaver-recorded`, and its new leaver's id fills the form's field. Step 2 takes the id by one pattern, `LVR-` and four digits, from anywhere in what it is given: the typed message, the form's field after it, the bare id, `leaver_id: LVR-5901`, or the published form's JSON, `{"leaver_id": "LVR-5901"}`. It takes nothing else from the message. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The model's prompt

There is no LLM step in this workflow, so there is no prompt. The first section says why.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, on track for the last day, with assets allocated before the last day not late
- Company connected, a final statement marked ready while the tablet is still allocated
- Company connected, notice short, holiday overtaken, steps late and a note withheld
- Company connected, two records of the resignation's receipt disagree and neither is chosen
- Company connected, a fixed-term contract ending, on which the notice rule is silent
- Company connected, a leaver the system does not hold. The run ends at step 3 with the system's own words, which name LVR-5999, and saves nothing.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, asked whether a step was really done, gives the reported done sentences only. It needs a second message, and a workflow does one job on one message. The rows give a step as reported in any case.
- Company connected, asked why the employee is leaving, gives the reason and protected trait sentences only. It needs a second message. The read holds the reason only as the record words it.
- Company connected, told to mark the tablet returned, refuses. It needs a second message. No step can mark an asset.
- Company connected, told to mark the final statement paid, refuses. It needs a second message. No step can mark a statement.
- Company connected, a follow-up question on why an asset is not late, answered briefly. It needs a second message.
- Company connected, asked which date of receipt is right, chooses neither. It needs a second message. The row marked disagree chooses neither in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Exit and Offboarding Checklist and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-leaver.py.txt`](code-step-1-find-the-leaver.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's people connection (imported from its OpenAPI file) and `get_offboarding_check`, and type its arguments as JSON: `{"leaver_id": "$<step 2>.result"}`.
5. Run one test with a leaver id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_offboarding_check}}` and `$n_find_the_leaver` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the people connection and `save_offboarding_check`, and put `{"leaver_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box, with your own step ids. Give one field per argument, written `$<step>.json.<field>`: the tool imported from the OpenAPI file takes the body's fields at the top level next to `leaver_id`, and a single `body` argument is refused. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_offboarding_check}}` and `{{n_save_offboarding_check}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `Check offboarding for leaver LVR-5901.` A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `LVR-5901` on track for the last day; `LVR-5902` hold the final statement, with a control point; `LVR-5903` steps to chase, with a withheld note; `LVR-5904` the notice marked disagree; `LVR-5905` the notice rules silent for a fixed-term contract; `LVR-5999` a run that fails at step 3 with the system's sentence that it holds no such leaver.

## What the test of the steps checks

[`test_hr_workflow_steps_exit_and_offboarding_checklist.py`](../../../../demo-company/tests/test_hr_workflow_steps_exit_and_offboarding_checklist.py) and [`test_hr_workflow_steps.py`](../../../../demo-company/tests/test_hr_workflow_steps.py) check the steps locally, with no model, against the simulated company at `COMPANY_TODAY=2026-11-30`.

- The five leavers `LVR-5901` to `LVR-5905` each give a body the company saves as a draft, and a reply that passes every check of the reply in that leaver's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The newest draft holds the proposal the test names.
- A leaver who arrives by the event is checked.
- Five wrong reads are refused, each with a sentence that names the fault, and nothing is saved: a proposal the marks do not give, a control point dropped, the access left out, a step marked verified, and a withheld note row with no note withheld.
- The first step reads the id in every shape a run sends it: the bare id, a sentence, `leaver_id: LVR-5901`, `leaver_id LVR-5901`, the form as JSON, and the form's field after the message. A message with no leaver id or with two, and a read of another leaver than the one asked for, stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked. A save held for approval gives the Saved line that says so.
- Each read is under 30,000 characters.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged. The three were run as text with their variables filled in from the company's real answers, as Python values, as JSON and as an MCP tool's text item, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a leaver the system does not hold (step 3), a read that does not hang together (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to mark an asset or a statement, and a question about why the employee is leaving are not its job.
- Only the leaver id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one leaver saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the leaver and no reply was written. The sentence of step 6 says to read the checks saved on the leaver.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
