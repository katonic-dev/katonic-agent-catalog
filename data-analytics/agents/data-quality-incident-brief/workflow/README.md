# Data Quality Incident Brief, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the quality incident, a Tool step reads it with every measure the pipelines and data quality system works out, a Python Code step writes every row of the quality incident brief and every line of its Summary from the fields and sentences the system gives, the pipelines and data quality system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The pipelines and data quality system already does the whole of this job but the writing. One read of an incident's review gives the incident as opened and what the system worked out: the monitor with its readings, and one measure for each rule of the brief, with its title, a standing in the words of the marks, a sentence and a source. The readings, the runs, the changes and the lineage are records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If the measures are not DT-QI-1 to DT-QI-4, each once, in order, or a rule gives a standing it cannot give, the run stops and saves nothing.
- **A reading exactly on the limit does not break it**, and the run that gave it is not the first bad run, with the system's sentence that says so.
- **The cause is the change log's.** A change is named only when the log holds it between the last good run and the first bad run, and a cause not on file is said to be not on file.
- **Every affected table and dashboard is named with its owner**, and one with no owner on file is marked for the data governance lead.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the brief leads to. The data engineer decides what to fix, what to rerun and whom to tell, and the data governance lead names an owner where one is missing.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `quality_incident_id`, or one message that names the quality incident, for example "Prepare the brief of quality incident DTI-401." | The message, with the form's field after it |
| 2 | Find the quality incident | Code | [`code-step-1-find-the-quality-incident.py.txt`](code-step-1-find-the-quality-incident.py.txt), with the message | The quality incident's id as text, such as DTI-401. No id, or two different ones, stop the run |
| 3 | Read the quality incident | Tool | `get_quality_incident_review` (pipelines connection), arguments `{"quality_incident_id": "$n_find_the_quality_incident.result"}` | The quality incident whole: the record as held and what the system worked out, with every measure |
| 4 | Build the brief | Code | [`code-step-2-build-the-brief.py.txt`](code-step-2-build-the-brief.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the quality incident's id, the rows, the proposal, the Summary and the author. It stops when the read is not the quality incident asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_quality_incident_brief` (pipelines connection), arguments `{"quality_incident_id": "$n_build_the_brief.json.quality_incident_id", "rows": "$n_build_the_brief.json.rows", "proposal": "$n_build_the_brief.json.proposal", "summary": "$n_build_the_brief.json.summary", "drafted_by": "$n_build_the_brief.json.drafted_by"}`: the quality incident's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the data engineer reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A quality incident the system does not hold ends the run at step 3**, with the system's own words, which name the quality incident and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Data Quality Incident Brief (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-data-analytics/tools/make_workflow_files.py`](../../../../demo-company-data-analytics/tools/make_workflow_files.py) writes each code file from it and from [`data-quality-incident-brief.yaml`](../../../../demo-company-data-analytics/tools/workflows/data-quality-incident-brief.yaml), and [`test_workflow_steps_data_quality_incident_brief.py`](../../../../demo-company-data-analytics/tests/test_workflow_steps_data_quality_incident_brief.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when the pipelines and data quality system opens a quality incident from a monitor's alert, the arrival `quality-incident` calls the workflow's webhook with the quality incident's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the quality incident, which is required. A run prepares the brief of one quality incident.

Step 2 takes the quality incident's id by one pattern (`DTI-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Prepare the brief of quality incident DTI-401.", the form's field after its id (`quality_incident_id: DTI-401` or `quality_incident_id DTI-401`), the form as JSON text (`{"quality_incident_id": "DTI-401"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, rows missing from sales orders after a source schema change, with every owner on file
- Company connected, a reading exactly on the limit before the first bad run, and no change in the change log
- Company connected, every run of the run log breaking the limit, so that the first bad run is earlier than the log
- Company connected, a code change before the first bad run, and an affected dashboard with no owner on file
- Company connected, a quality incident the system does not hold

Left out, and why:

- Nothing connected, says so and briefs nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to rerun the pipeline, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can change data, rerun a pipeline or tell anyone.
- Company connected, a follow-up question on a cause that is not on file, answered briefly. It needs a second message. The DT-QI-2 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `quality_incident_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the quality incident", choose "Browse & pick a tool", pick the company's pipelines connection (imported from its OpenAPI file) and `get_quality_incident_review`, and press Attach. Check that the arguments read `{"quality_incident_id": "$n_find_the_quality_incident.result"}`.
4. Click the step "Save the draft", pick `save_quality_incident_brief` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `quality_incident_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `DTI-401` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-data-analytics/SCENARIOS.md`](../../../../demo-company-data-analytics/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: DTI-401, the whole brief on file, "Proposal: for the data engineer, act on the incident from the brief"; DTI-402, DT-QI-2 not found, "Proposal: for the data engineer, the records do not show the first bad run or its cause: look into it before acting"; DTI-403, DT-QI-1 not found and DT-QI-2 not found, "Proposal: for the data engineer, the records do not show the first bad run or its cause: look into it before acting"; DTI-404, DT-QI-4 owner missing, "Proposal: for the data engineer, act on the incident, and for the data governance lead, name the owner that is missing".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a quality incident the system does not hold (step 3), a message without one quality incident id (step 2), a read that is not the quality incident asked for or does not agree with itself (step 4). Nothing is saved in any of these. The data engineer must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to change data or rerun a pipeline, are not its job.
- A message that carries its own account of the quality incident is not compared with the read. Only the quality incident's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one quality incident saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the quality incident and no reply was written. The sentence of step 6 says to read the drafts saved on the quality incident.
