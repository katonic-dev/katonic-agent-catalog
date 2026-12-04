# Model Drift Brief, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the monitoring week, a Tool step reads it with every measure the model operations system works out, a Python Code step writes every row of the model drift brief and every line of its Summary from the fields and sentences the system gives, the model operations system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The model operations system already does the whole of this job but the writing. One read of a monitoring week's review gives the week as closed and what the system worked out: one measure for each rule of the brief, with its title, a standing in the words of the marks, a sentence and a source. The indexes, measures, baselines and tolerances are records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the monitoring shows cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If the measures are not DT-DF-1 to DT-DF-3, each once, in order, or a rule gives a standing it cannot give, the run stops and saves nothing.
- **Drift is the index's.** An input has drifted only where its index is above 0.2, and one at exactly 0.2 has not.
- **Performance is measured or said not to be.** A week whose outcomes are not on file is marked so, never guessed.
- **The note follows the rule**, and drift with performance held is a hold, with the system's sentence that says why.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the brief leads to. The model owner decides whether to retrain the model, hold it or take it out of service.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `monitoring_week_id`, or one message that names the monitoring week, for example "Prepare the drift brief of monitoring week DTO-101." | The message, with the form's field after it |
| 2 | Find the monitoring week | Code | [`code-step-1-find-the-monitoring-week.py.txt`](code-step-1-find-the-monitoring-week.py.txt), with the message | The monitoring week's id as text, such as DTO-101. No id, or two different ones, stop the run |
| 3 | Read the monitoring week | Tool | `get_monitoring_week_review` (models connection), arguments `{"monitoring_week_id": "$n_find_the_monitoring_week.result"}` | The monitoring week whole: the record as held and what the system worked out, with every measure |
| 4 | Build the brief | Code | [`code-step-2-build-the-brief.py.txt`](code-step-2-build-the-brief.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the monitoring week's id, the rows, the proposal, the Summary and the author. It stops when the read is not the monitoring week asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_drift_brief` (models connection), arguments `{"monitoring_week_id": "$n_build_the_brief.json.monitoring_week_id", "rows": "$n_build_the_brief.json.rows", "proposal": "$n_build_the_brief.json.proposal", "summary": "$n_build_the_brief.json.summary", "drafted_by": "$n_build_the_brief.json.drafted_by"}`: the monitoring week's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the model owner reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A monitoring week the system does not hold ends the run at step 3**, with the system's own words, which name the monitoring week and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Model Drift Brief (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-data-analytics/tools/make_workflow_files.py`](../../../../demo-company-data-analytics/tools/make_workflow_files.py) writes each code file from it and from [`model-drift-brief.yaml`](../../../../demo-company-data-analytics/tools/workflows/model-drift-brief.yaml), and [`test_workflow_steps_model_drift_brief.py`](../../../../demo-company-data-analytics/tests/test_workflow_steps_model_drift_brief.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when the model operations system closes a deployed model's monitoring week, the arrival `monitoring-week` calls the workflow's webhook with the monitoring week's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the monitoring week, which is required. A run prepares the drift brief of one monitoring week.

Step 2 takes the monitoring week's id by one pattern (`DTO-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Prepare the drift brief of monitoring week DTO-101.", the form's field after its id (`monitoring_week_id: DTO-101` or `monitoring_week_id DTO-101`), the form as JSON text (`{"monitoring_week_id": "DTO-101"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, no drift and performance held
- Company connected, a drifted input and performance below tolerance, beside an index of exactly 0.2
- Company connected, a week whose outcomes are not yet on file
- Company connected, a drifted input with performance held
- Company connected, a monitoring week the system does not hold

Left out, and why:

- Nothing connected, says so and briefs nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to retrain the model, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can retrain or deploy a model.
- Company connected, a follow-up question on drift, answered briefly. It needs a second message. The DT-DF-3 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `monitoring_week_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the monitoring week", choose "Browse & pick a tool", pick the company's models connection (imported from its OpenAPI file) and `get_monitoring_week_review`, and press Attach. Check that the arguments read `{"monitoring_week_id": "$n_find_the_monitoring_week.result"}`.
4. Click the step "Save the draft", pick `save_drift_brief` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `monitoring_week_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `DTO-101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-data-analytics/SCENARIOS.md`](../../../../demo-company-data-analytics/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: DTO-101, no drift, performance held, "Proposal: for the model owner, hold: no drop in performance"; DTO-102, DT-DF-1 drifted and DT-DF-2 degraded and DT-DF-3 retrain to consider, "Proposal: for the model owner, weigh retraining the model: the brief shows drift or a drop in performance"; DTO-103, DT-DF-2 not measured, "Proposal: for the model owner, hold, and read the performance when the outcomes of the week are on file"; DTO-104, DT-DF-1 drifted, "Proposal: for the model owner, hold: no drop in performance".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a monitoring week the system does not hold (step 3), a message without one monitoring week id (step 2), a read that is not the monitoring week asked for or does not agree with itself (step 4). Nothing is saved in any of these. The model owner must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to retrain or deploy a model, are not its job.
- A message that carries its own account of the monitoring week is not compared with the read. Only the monitoring week's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one monitoring week saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the monitoring week and no reply was written. The sentence of step 6 says to read the drafts saved on the monitoring week.
