# Capital Project Status Report, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the whole capital project, a Python Code step writes every row of the report and every line of the summary from the checks, standings and sentences the assets system gives, the assets system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the ones [Outage Triage's workflow](../../outage-triage/workflow/README.md) uses in this pack.

## What this workflow guarantees, and what it does not

The assets system already does the whole of this job but the writing. One read of a capital project gives the project as reported and what the system worked out: one measure for each milestone against its baseline, with the days done or forecast after it, and one for the forecast at completion (spend to date, orders committed and estimate to complete) against the approved budget, each with its rule (CP-1 to CP-4), a standing (on track, slipped, over budget, cannot be told) and a sentence; then a sentence that lists the items by standing, a sentence on the slippage, a sentence on the spend and a sentence on the milestones with no forecast. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences.** A sentence of the system is given whole, word for word, and every date and figure is the system's.
- **Every milestone has one row, in the order of the project, and the forecast at completion comes last**, and the read is refused when it does not give them so.
- **The slippage is shown in the system's days**, in each row and in the summary. A milestone done before its baseline is on track.
- **A milestone with no forecast is never given a date.** Its row gives the system's sentence and the mark cannot be told.
- **The proposal follows the standings**: a milestone with no forecast, a record to settle first; otherwise a slippage or a forecast over the budget, slippage or overspend to review; otherwise on track.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on a person: everything the report leads to. The project sponsor decides what is done about slippage or spend, has a missing forecast date settled and issues the report.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `project_id`, or one message that names the capital project, for example "Prepare the status report of capital project CPX-1102." | The field and the message |
| 2 | Find the project | Code | [`code-step-1-find-the-project.py.txt`](code-step-1-find-the-project.py.txt), with the message and the field | One id as text. No id, or two different ids, stops the run |
| 3 | Read the project | Tool | `get_capital_project` (assets connection), arguments `{"project_id": "$n_find_the_project.result"}` | The whole capital project: as received, and what the system worked out |
| 4 | Build the report | Code | [`code-step-2-build-the-report.py.txt`](code-step-2-build-the-report.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the id, the rows, the proposal, the summary and the author. It stops when the read is not the capital project asked for, lacks a part the report is written from, or does not give what the system must give |
| 5 | Save the draft | Tool | `save_project_status_report` (assets connection), arguments `{"project_id": "$n_find_the_project.result", "rows": "$n_build_the_report.json.rows", "proposal": "$n_build_the_report.json.proposal", "summary": "$n_build_the_report.json.summary", "drafted_by": "$n_build_the_report.json.drafted_by"}`: the id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields and sentences, so a milestone cannot be left out, a slippage worked out again or a date guessed.
- **A capital project the system does not hold ends the run at step 3**, with the system's own words: a failed step ends a workflow.
- **The author on the draft is "Capital Project Status Report (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-utility/tools/make_workflow_files.py`](../../../../demo-utility/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`capital-project-status-report.yaml`](../../../../demo-utility/tools/workflows/capital-project-status-report.yaml), and [`test_workflow_steps_capital_project_status_report.py`](../../../../demo-utility/tests/test_workflow_steps_capital_project_status_report.py) holds it to the simulated utility and each code file to it.

## The trigger

The agent's form is API: the project office's monthly reporting, once for each project in delivery. The simulated utility has no arrival for it, so the trigger is a call from the project office's monthly reporting, and staff can start it by hand. The form has one field, the capital project's id. Step 2 takes the id by one pattern, `CPX-` and four digits, from the field and from the message, in any shape the platform sends: the bare id, a sentence that holds it, `project_id: CPX-1102`, or the form as JSON. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Utility connected, a project on track
- Utility connected, milestones that have slipped
- Utility connected, a forecast over the approved budget
- Utility connected, a milestone with no forecast date
- Utility connected, a capital project the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reports nothing. A workflow always has its Tool steps: it is never in that state.
- Utility connected, told to move the baseline and issue the report, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can change a plan or issue a report.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections.
3. Click the step "Read the project", choose "Browse & pick a tool", pick the utility's assets connection (imported from its OpenAPI file) and `get_capital_project`, and press Attach. Check that the arguments read `{"project_id": "$n_find_the_project.result"}`.
4. Click the step "Save the draft", pick `save_project_status_report` on the same connection, and put back the arguments of step 5 of the table above, one field per argument. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `CPX-1102` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-utility/SCENARIOS.md`](../../../../demo-utility/SCENARIOS.md) with the utility started at `UTILITY_TODAY=2026-11-30`: `CPX-1102` four rows with M1 to M3 slipped and "Proposal: for the project sponsor, slippage or overspend to review"; `CPX-1104` four rows with M2 cannot be told and "Proposal: for the project sponsor, a record to settle first".

## What this workflow does not do yet

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards and a request to act on the report are not its job.
- A message that carries its own account of the capital project is not compared with the read. Only the id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run started twice for one capital project saves two drafts, the second with the next version. If the save succeeds and step 6 then stops, read the status reports on the project.
