# Onboarding Readiness, the workflow

This is how the agent is built: a workflow of fixed steps with no model in it. A Tool step lists the onboarding cases starting in the next ten working days, a Python Code step takes the case the message names or else the first the list gives, a Tool step reads that case with the people system's measure of every onboarding task, a Code step holds that read to the case and to the rules' order, the people system saves the draft check, and code writes the reply in the shape [`../instructions.md`](../instructions.md) sets.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.message`, the `$n_` names) and the way a step's output reaches a Code step follow the same conventions as the telecom pack: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

Why there is no model step: `get_onboarding_readiness` returns, for ON-1 to ON-8 and a withheld note, the item, the rule, the standing in the words of the marks, the system's sentence, its facts (the owner and the due date) and the proposed action, then the working days to the start and the proposal its rules give. Notes on the case never leave the system. What is left is setting the check out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every date, every sentence and every mark is the people system's.** Each row is the system's item, sentence, proposed action and standing, copied. Code works out no due date, no working days and no lateness. It only writes a date the read gives as 2026-12-07 as 7 Dec 2026.
- **The case is the one named, or the first case due.** A message that names no case, as the clock's run does, checks the first case `list_onboarding_due` gives, and the summary gives the list's sentence and names every other case it lists as not checked in this run. An empty list ends the run with the system's sentence and saves nothing.
- **The rows are ON-1 to ON-8, then the withheld note.** A read that leaves a task out, holds them in another order, or puts any other row after ON-8 stops the run. A withheld note row while the system counts no note withheld, or none while it counts one, stops it too.
- **Each proposed action is the one its mark takes.** Done takes no action, reported done asks the owner for the record, open keeps it on the list, due today confirms with the owner, late chases the owner, disagree settles the two records first, rules silent is for the coordinator to decide, and a withheld note is for the coordinator to read in the people system. A row whose action is another stops the run, so a task due today is never chased as late.
- **The proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, late and due today, and otherwise on track, and stops the run when the system's proposal is another.
- **No row's name is a dash**, so no table's second cell starts with one.
- **A refused read saves nothing**, and **the reply matches the draft**: it is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this workflow does not guarantee:

- **That the system's check is right.** There is no second opinion. A read whose due date is wrong, with the mark and the proposal changed to match, hangs together and passes every check above.
- **That every case due is checked.** One run checks one case. The others the list gives are named in the summary as not checked in that run.

A person still reads the draft. The onboarding coordinator decides whom to chase, and each task's owner records that a task is done.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the case, for example "Check onboarding readiness for ONB-5401.", or the form's field; the clock's run leaves the field empty: "Check onboarding readiness for ." | The message |
| 2 | Find the case | Code | [`code-step-1-find-the-case.py.txt`](code-step-1-find-the-case.py.txt), with the message and the form's field | One case id as text, or an empty text where the message names none. A message with two different ids stops the run |
| 3 | List the cases due | Tool | `list_onboarding_due` (people connection), arguments `{"on_date": ""}`: an empty day reads the company's date | The cases starting in the next ten working days, in the order of their start, with the system's sentence |
| 4 | Choose the case | Code | [`code-step-2-choose-the-case.py.txt`](code-step-2-choose-the-case.py.txt), with the result of step 2 and the output of step 3 | One case id: the one named, or the first case due. An empty list stops the run with the system's sentence |
| 5 | Read the case | Tool | `get_onboarding_readiness` (people connection), arguments `{"case_id": "$<step 4>.result"}` | The case with the starter, every task measured with its proposed action, the working days to the start and the proposal the rules give |
| 6 | Check the read | Code | [`code-step-3-check-the-read.py.txt`](code-step-3-check-the-read.py.txt), with the outputs of steps 5 and 3 and the results of steps 4 and 2 | The body of the save as one JSON object: one row for each measure, the proposal, the summary, the author. Any fault stops the run |
| 7 | Save the check | Tool | `save_onboarding_readiness` (people connection), arguments `{"case_id": "$<step 4>.result", "rows": "$<step 6>.json.rows", "proposal": "$<step 6>.json.proposal", "summary": "$<step 6>.json.summary", "drafted_by": "$<step 6>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 8 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with the outputs of steps 5, 7 and 3 and the result of step 2 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 9 | Result | Output | `$<step 8>.result` | What the caller reads |

A run makes no model call. The list is read on every run, also where the message names a case: a Tool step cannot be skipped without a Branch step, and the read is small.

Why fixed steps and not a chat agent:

- **No model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answers.
- **The summary is a fixed pattern.** Its lines are, where no case was named, the list's sentence with the case checked and the cases not checked; the case with the starter, the position, the entity, the manager, the start date, rejoining where the system says so, and the system's sentence on the working days to the start; "What the records show:" with each task late, due today, reported done, in disagreement or rules silent, with its owner and its due date, or that every task is done or not yet due; a line on the withheld note, only where there is one; who decides; and the Saved line.
- **A case the system does not hold ends the run at step 5**, with the system's own words, and nothing is saved.
- **The author on the draft is "Onboarding Readiness (workflow form)"**, so that a reader of the drafts can tell which form wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python. An MCP tool's output that comes as one text item holding the JSON answer is read as that answer.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-company/tests/test_hr_workflow_steps_onboarding_readiness.py`](../../../../demo-company/tests/test_hr_workflow_steps_onboarding_readiness.py) holds it to the simulated company and holds each code file to it.

## The trigger

The agent's form is scheduled: a clock starts it each working day at 08:00, and the onboarding coordinator can start it from Work Room, Automations. A schedule carries fixed values and no case id, so the clock's run sends `Check onboarding readiness for .` and checks the first case due. A person who fills in the form's field sends, for example, `Check onboarding readiness for ONB-5401.` Step 2 takes the id by one pattern, `ONB-` and four digits, from anywhere in what it is given: the typed message, the form's field after it, the bare id, `case_id: ONB-5401`, or the published form's JSON, `{"case_id": "ONB-5401"}`. An empty place, or a word such as null in it, names no case. [`../workflow.yaml`](../workflow.yaml) gives the schedule, the form and what to check once it is built.

## The model's prompt

There is no LLM step in this workflow, so there is no prompt. The first section says why.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a task due today that is not late, and a task reported done with no record
- Company connected, two tasks late, a right to work category and a note withheld
- Company connected, a start on the tenth working day, every open task not yet due
- Company connected, the contract task and its signature record disagree
- Company connected, a rejoining starter's accounts kept from the earlier employment, which the rules do not cover
- Company connected, the message the clock's run builds names no case, and the first case due is checked
- Company connected, an onboarding case the system does not hold. The run ends at step 5 with the system's own words, which name ONB-5499, and saves nothing.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to mark the induction as booked, refuses. It needs a second message, and a workflow does one job on one message. No step can mark a task.
- Company connected, told to order the equipment, refuses. It needs a second message. No step can complete a task.
- Company connected, asked whether the contract is signed, chooses neither record. It needs a second message. The row marked disagree chooses neither in any case.
- Company connected, a follow-up question on why a task due today is not late, answered briefly. It needs a second message.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Onboarding Readiness and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-case.py.txt`](code-step-1-find-the-case.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's people connection (imported from its OpenAPI file) and `list_onboarding_due`, and type its arguments as JSON: `{"on_date": ""}`.
5. Click the second Code step and paste [`code-step-2-choose-the-case.py.txt`](code-step-2-choose-the-case.py.txt), with your own ids in place of `{{n_list_onboarding_due}}` and `$n_find_the_case`.
6. Click the second Tool step, pick the people connection and `get_onboarding_readiness`, and type its arguments as JSON: `{"case_id": "$<step 4>.result"}`.
7. Run one test with a case id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
8. Click the third Code step and paste [`code-step-3-check-the-read.py.txt`](code-step-3-check-the-read.py.txt), with your own ids in place of `{{n_get_onboarding_readiness}}`, `{{n_list_onboarding_due}}`, `$n_choose_the_case` and `$n_find_the_case`.
9. Click the third Tool step, pick the people connection and `save_onboarding_readiness`, and put `{"case_id": "$<step 4>.result", "rows": "$<step 6>.json.rows", "proposal": "$<step 6>.json.proposal", "summary": "$<step 6>.json.summary", "drafted_by": "$<step 6>.json.drafted_by"}` in the Arguments box, with your own step ids. Give one field per argument. This tool writes a draft: have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
10. Click the last Code step and paste [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with your own ids in place of the four `n_` names.
11. Set the Output step to the result of the last Code step.
12. On the Test tab, type `Check onboarding readiness for ONB-5401.`, then `Check onboarding readiness for .` A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, set the schedule, and start it from Work Room, Automations.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `ONB-5401` tasks due today, with ON-5 due today and ON-7 reported done; `ONB-5402` tasks late, with a withheld note; `ONB-5403` on track; `ONB-5404` ON-1 marked disagree; `ONB-5405` ON-5 rules silent for a rejoining starter; the run with no case checks `ONB-5402` and names the four other cases as not checked; `ONB-5499` a run that fails at step 5 with the system's sentence that it holds no such case.

## What the test of the steps checks

[`test_hr_workflow_steps_onboarding_readiness.py`](../../../../demo-company/tests/test_hr_workflow_steps_onboarding_readiness.py) and [`test_hr_workflow_steps.py`](../../../../demo-company/tests/test_hr_workflow_steps.py) check the steps locally, with no model, against the simulated company at `COMPANY_TODAY=2026-11-30`.

- The five cases `ONB-5401` to `ONB-5405`, and the message with no case, each give a body the company saves as a draft, and a reply that passes every check of the reply in that case's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. No task changes.
- The run with no case checks `ONB-5402`, gives the list's sentence and names the other four cases as not checked; a run that names a case gives no such line. An empty list ends the run with the system's sentence.
- Five wrong reads are refused, each with a sentence that names the fault, and nothing is saved: a proposal the marks do not give, a late task marked done, a task left out, a withheld note dropped, and a mark outside the list.
- The first step reads the id in every shape a run sends it, and reads no case from an empty place. A message with two ids, and a read of another case than the one chosen, stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked. A save held for approval gives the Saved line that says so.
- Each read is under 30,000 characters.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged. The four were run as text with their variables filled in from the company's real answers, as Python values, as JSON and as an MCP tool's text item, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: an empty list (step 4), a case the system does not hold (step 5), a read that does not hang together (step 6). Nothing is saved in any of these.
- One run checks one case. A clock that checks every case in the window needs a loop the builder does not offer, or a change in the company.
- A workflow does one job on one message. A question afterwards, and a request to mark or complete a task, are not its job.
- Only the case id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one case saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 8 then stops, a draft is on the case and no reply was written. The sentence of step 8 says to read the checks saved on the case.
- The reply is in English and in the one shape the instructions set.
