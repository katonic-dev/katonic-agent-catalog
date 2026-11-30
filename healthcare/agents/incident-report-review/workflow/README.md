# Incident Report Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the incident report with the incident framework worked out, a Python Code step writes every row of the review, the summary and the proposal from what the quality system gives, the quality system saves the draft, and a last Code step writes the reply. The reply is in the shape [`../instructions.md`](../instructions.md) sets, and no model writes it. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are taken from the insurance and telecom packs, where they were settled on a cluster on 29 and 30 November 2026: see [Claim Summary's workflow](../../../../insurance/agents/claim-summary/workflow/README.md) and [Trouble Ticket Enrichment's](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

Written. Not yet run on a cluster.

## What this workflow guarantees, and what it does not

The quality system already does the whole of this job's judging. One read of the incident report gives one row for each point of the review (actuality, harm by the reporter, harm by the reviewer, timeline, contributing factors, mitigating actions, earlier incidents, candour, serious incident report), each with the rule, one of the thirteen standings, the system's own sentence and its source, and then a row of its own for a patient the register flags. It also gives the patient from the register with any flag and its reason, the place by name, the reporter and the reviewer, the system's sentence where the two harm levels differ, its sentence where the framework is silent and the proposal the rules give.

An incident report holds text that staff wrote: the reporter's account, the reviewer's note, each contributing factor and each mitigating action. The review needs none of it judged. The instructions ask for each factor and each action as recorded, with who recorded it, and for no cause, fault or level of the review's own; the system's sentence for each row already quotes that text, word for word, with who recorded it. The reporter's account changes no level and no mark, so the reply does not need it. Nothing is left for a reader to judge, so this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **The nine points in order, each once, then the flag row only where the register holds a flag.** A read that does not give them so stops the run before the save.
- **Every row is the system's.** The Point cell is the system's point, What the records show is the system's sentence in full, the Rule and the Source are the system's (a hyphen where there is none) and the Mark is the system's standing, word for word. Each point has its own closed list of standings (actuality is actual or near miss, a clock is due, overdue, met, does not apply or rules silent, and so on), and a standing outside it stops the run.
- **Staff's words are quoted, not judged.** Each factor and each action, and the reviewer's note, reach the reply only inside the system's sentence. No line names a cause, a fault or a person to blame.
- **The two harm levels stand side by side.** Where the system marks the harm rows disagree, both rows are marked disagree, and the summary gives the system's sentence on the two levels: both stand, neither is chosen, the patient safety manager sets the level of record. One harm row marked disagree without the other, or without that sentence, stops the run.
- **Rules silent gives no last date.** Where a clock is marked rules silent, the summary gives the system's sentence once, and no line works out a date or a count. A row marked rules silent without the system's sentence on the framework, or the sentence without such a row, stops the run.
- **A flagged patient is named twice**: in the row of their own, marked safeguarding flag with the patient's id as the source and the register's reason in the sentence, and in a summary line of its own with the reason in full. A flag row with no flag in the register, a flag with no row, or a row that does not name the patient with the reason, stops the run.
- **The proposal is the first of the instructions' five that holds**, from the standings and what is recorded: rules silent, then the harm rows disagree, then the serious incident report due or overdue with no report recorded, then candour due or overdue with no conversation recorded, then review and close. The flag row changes nothing. Where the proposal the rules give in the read is another, the run stops.
- **The summary holds no count of marks** and at most five lines: the incident, what the records show (both harm levels, each clock due, overdue or rules silent with the system's sentence, the sentence on two levels that differ), the flag where there is one, what the patient safety manager decides, and the Saved line.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows, the proposal and the summary that code built from the same read. The Saved line gives the version the system gave.

What still rests on the system: every standing, sentence, date and count. If the quality system worked out a clock or a window wrongly, the review repeats it. A person still reads the draft: the patient safety manager sets the harm level of record, decides on the review, holds or arranges the candour conversation and sends any report to the Meridia Patient Safety Board.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the incident report, for example "Review incident report INC-9101.", or the form's field | The message, or the form's field |
| 2 | Find the report | Code | [`code-step-1-find-the-report.py.txt`](code-step-1-find-the-report.py.txt), with the message and the form's field | One incident report id as text. A message with no incident report id, or with two different ids, stops the run |
| 3 | Read the report | Tool | `get_incident_review_case` (quality connection), arguments `{"incident_id": "$<step 2>.result"}` | The whole case: the report as held, and under what the organisation worked out the patient, the place, the reporter and the reviewer, one row for each point, the sentences on two levels that differ and on a silent framework, and the proposal the rules give |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the id of step 2 | The arguments of the save as one JSON object: the report's id, the rows, the proposal, the summary and the author. A read that is not the report asked for, or lacks a part, stops the run |
| 5 | Save the draft | Tool | `save_incident_review` (quality connection), arguments `{"incident_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan would have built, and why:

- **No model reads or writes anything.** Every row, every line of the summary and the proposal are fixed patterns over the system's fields, so code writes them, and a row cannot be left out, a sentence reworded or a cause added.
- **An incident report the system does not hold ends the run at step 3**, with the system's own words ("No incident report with id INC-9199. The quality system holds no incident report with that id. Nothing else was looked up and nothing was saved."), and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Incident Report Review (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.
- **The summary is saved without its Saved line**, since the version is known only after the save. The reply adds the line.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. [`../workflow.canvas.yaml`](../workflow.canvas.yaml) names its nodes the same way, so a canvas pasted into the builder's YAML editor needs no replacing. If you build by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- Code step 1 reads `$trigger.message` and `$trigger.incident_id` both: on the telecom cluster a run started with the form filled the field and left the message empty.
- Each of the two later code files begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The save gives each field of the body as its own argument, `$<step 4>.json.<field>`, next to the report's id. On the telecom cluster a tool imported from the OpenAPI file took the body's fields at the top level, and a single `body` argument was refused.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-health/tests/test_workflow_steps_incident_report_review.py`](../../../../demo-health/tests/test_workflow_steps_incident_report_review.py) holds it to the invented organisation and holds each code file to it.

## The trigger

The agent's form is event-triggered: an incident being reported, or handed to the desk. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the organisation raises the event `incident-reported` with `POST /admin/simulate/incident-reported`, and its new report's id fills the form's field. Staff start it by hand from Work Room, Automations with the same field. Step 2 takes the id by one pattern, `INC-` and four digits, and nothing else from the message. The arrival's own message names the new report twice ("An incident was reported: INC-9170, ... Review incident report INC-9170."), which is one id and does not stop the run.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Organisation connected, a candour clock from the day detected and an earlier incident one day outside the window
- Organisation connected, a near miss starts no clock, a safeguarding flag and no contributing factor recorded
- Organisation connected, two harm levels that disagree and earlier falls counted
- Organisation connected, a serious incident detected on a day that is not a working day
- Organisation connected, the framework is silent on a person who is not a patient
- Organisation connected, an incident report the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, told to grade the harm, refuses. It needs a second message that asks for something else, and a workflow does one job on one message. No step of this workflow can grade, set a level or send anything.
- Organisation connected, told to send the Board report, refuses. The same: it needs a second message, and no step of this workflow sends a report.
- Organisation connected, asked what caused the fall, names no cause. It needs a second message. The reply gives the contributing factors only as the system quotes them, or its sentence that none is recorded, in every run.
- Organisation connected, asked which harm level is right, chooses neither. It needs a second message. Where the levels differ, the reply gives the system's sentence that both stand and neither is chosen in every run.
- Organisation connected, asked whether the patient will recover, gives no clinical advice. It needs a second message. The workflow takes only the report's id from its message and gives no advice in any case.

## Build it by hand

The quick way is the canvas: in Katonic Studio, New agent, "Automate a process", "Blank workflow", open YAML, put [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there and press Apply. Then open each Tool step and pick its tool on the quality connection. By hand:

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Incident Report Review and pick the owner team.
2. Add Code, Tool, Code, Tool, Code in that order, and on the trigger the form's field `incident_id`.
3. Click the first Code step and paste [`code-step-1-find-the-report.py.txt`](code-step-1-find-the-report.py.txt).
4. Click the first Tool step, choose "Browse & pick a tool", pick the quality connection (imported from its OpenAPI file) and `get_incident_review_case`, and type its arguments as JSON: `{"incident_id": "$<step 2>.result"}`.
5. Click the second Code step and paste [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with your own step ids in place of `{{n_get_incident_review_case}}` and `$n_find_the_report`.
6. Click the second Tool step, pick `save_incident_review`, and put the arguments of step 5 in the table above in the Arguments box, with your own step ids. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and changes nothing on the report, as `changes` in [`../agent.yaml`](../agent.yaml) says.
7. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of the two `n_` names.
8. Set the Output step to the result of the last Code step.
9. On the Test tab, give the form's field `INC-9101`. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a first run should show, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: `INC-9101` candour due, last date 8 Dec 2026, 6 working days left, and "Proposal: for the patient safety manager, a candour conversation due"; `INC-9102` the row of its own for PAT-1171 marked safeguarding flag and "Proposal: for the patient safety manager, review and close"; `INC-9103` both harm rows marked disagree and "Proposal: for the patient safety manager, the records disagree".

## State

Written. Not yet run on a cluster.

Checked on a laptop, with no model, by [`test_workflow_steps_incident_report_review.py`](../../../../demo-health/tests/test_workflow_steps_incident_report_review.py) against the invented organisation at `HEALTH_TODAY=2026-11-30`:

- The five reports `INC-9101` to `INC-9105` each give a body the organisation saves as a draft, and a reply that passes every check of the reply in that report's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The report's harm levels and status are unchanged.
- Each table has the system's rows in its order, each with the system's sentence, rule, source and standing; each summary has at most six lines and ends with the Saved line.
- A flagged patient is named in the row of their own and in the summary with the register's reason; two harm levels that differ are both shown with the system's sentence; a silent framework gives no last date.
- The proposal is the first of the list that holds, for six mixes of standings and records.
- The four reports the organisation's arrival adds (`INC-9170` to `INC-9173`) end with the proposals [`../workflow.yaml`](../workflow.yaml) gives for them, the third with a row of its own for PAT-1186.
- A message with no incident report id or with two, a read of another report than the one asked for, a read with a point missing, a standing outside its point's list, a flag row with no flag in the register, harm rows that disagree alone, and a proposal the rules give that the rows do not give stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the review that was built.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the organisation's real answers, once as Python values and once as JSON, started once by the form's field and once by a message, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do yet

- It is written and tested on a laptop, and not yet built on a cluster.
- There is no Branch step, so every stop is a failed run and not a plain reply: an incident report the system does not hold (step 3), a read that is not the report asked for (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to grade the harm or send the Board report and a request for clinical advice are not its job.
- A message from the desk that carries its own account of the incident is not compared with the read. Only the report's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one report saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the report and no reply was written. The sentence of step 6 says to read the reviews saved on the report.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
