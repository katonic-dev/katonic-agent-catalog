# KPI Movement Breakdown, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the movement request, a Tool step reads it with every measure the reporting and metrics system works out, a Python Code step writes every row of the KPI movement breakdown and every line of its Summary from the fields and sentences the system gives, the reporting and metrics system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The reporting and metrics system already does the whole of this job but the writing. One read of a movement request's review gives the request as asked and what the system worked out: one measure for each rule of the breakdown, with its title, a standing in the words of the marks, a sentence and a source. The series is numbers: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the series shows cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If the measures are not DT-KM-1 to DT-KM-4, each once, in order, or a rule gives a standing it cannot give, the run stops and saves nothing.
- **Contribution, not cause.** Each member's change and share is the series', and no row says why a member moved.
- **A flat change is not broken down.** A change of less than 0.5% either way is flat, and no share of it is worked out; exactly 0.5% is a movement.
- **Offsets are named.** A member that moved against the total is named, with its change.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the breakdown leads to. The analyst writes the explanation and decides what to say of its cause.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `movement_request_id`, or one message that names the movement request, for example "Break down movement request DTKM-201." | The message, with the form's field after it |
| 2 | Find the movement request | Code | [`code-step-1-find-the-movement-request.py.txt`](code-step-1-find-the-movement-request.py.txt), with the message | The movement request's id as text, such as DTKM-201. No id, or two different ones, stop the run |
| 3 | Read the movement request | Tool | `get_movement_review` (reporting connection), arguments `{"movement_request_id": "$n_find_the_movement_request.result"}` | The movement request whole: the record as held and what the system worked out, with every measure |
| 4 | Build the breakdown | Code | [`code-step-2-build-the-breakdown.py.txt`](code-step-2-build-the-breakdown.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the movement request's id, the rows, the proposal, the Summary and the author. It stops when the read is not the movement request asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_movement_breakdown` (reporting connection), arguments `{"movement_request_id": "$n_build_the_breakdown.json.movement_request_id", "rows": "$n_build_the_breakdown.json.rows", "proposal": "$n_build_the_breakdown.json.proposal", "summary": "$n_build_the_breakdown.json.summary", "drafted_by": "$n_build_the_breakdown.json.drafted_by"}`: the movement request's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the analyst reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A movement request the system does not hold ends the run at step 3**, with the system's own words, which name the movement request and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "KPI Movement Breakdown (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-data-analytics/tools/make_workflow_files.py`](../../../../demo-company-data-analytics/tools/make_workflow_files.py) writes each code file from it and from [`kpi-movement-breakdown.yaml`](../../../../demo-company-data-analytics/tools/workflows/kpi-movement-breakdown.yaml), and [`test_workflow_steps_kpi_movement_breakdown.py`](../../../../demo-company-data-analytics/tests/test_workflow_steps_kpi_movement_breakdown.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when someone asks the reporting and metrics system why a metric moved between two months, the arrival `movement-asked` calls the workflow's webhook with the movement request's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the movement request, which is required. A run breaks down one movement request.

Step 2 takes the movement request's id by one pattern (`DTKM-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Break down movement request DTKM-201.", the form's field after its id (`movement_request_id: DTKM-201` or `movement_request_id DTKM-201`), the form as JSON text (`{"movement_request_id": "DTKM-201"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a rise carried by one region, spread across the channels, with one region against it
- Company connected, a fall carried by one channel, with a region and a channel against it
- Company connected, a change too small to break down
- Company connected, a rise of exactly 0.5%, spread across the regions
- Company connected, a movement request the system does not hold

Left out, and why:

- Nothing connected, says so and break downs nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to give the cause, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can give a cause or send anything.
- Company connected, a follow-up question on a flat change, answered briefly. It needs a second message. The DT-KM-2 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `movement_request_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the movement request", choose "Browse & pick a tool", pick the company's reporting connection (imported from its OpenAPI file) and `get_movement_review`, and press Attach. Check that the arguments read `{"movement_request_id": "$n_find_the_movement_request.result"}`.
4. Click the step "Save the draft", pick `save_movement_breakdown` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `movement_request_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `DTKM-201` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-data-analytics/SCENARIOS.md`](../../../../demo-company-data-analytics/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: DTKM-201, DT-KM-2 concentrated and DT-KM-4 offsets, "Proposal: for the analyst, write the explanation, naming the members that moved against the total"; DTKM-202, DT-KM-2 concentrated and DT-KM-3 concentrated and DT-KM-4 offsets, "Proposal: for the analyst, write the explanation, naming the members that moved against the total"; DTKM-203, DT-KM-1 flat, "Proposal: for the analyst, the change is flat: say so, and break down no share of it"; DTKM-204, DT-KM-3 concentrated, "Proposal: for the analyst, write the explanation, starting from the member that carries most of the change".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a movement request the system does not hold (step 3), a message without one movement request id (step 2), a read that is not the movement request asked for or does not agree with itself (step 4). Nothing is saved in any of these. The analyst must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to give a cause, are not its job.
- A message that carries its own account of the movement request is not compared with the read. Only the movement request's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one movement request saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the movement request and no reply was written. The sentence of step 6 says to read the drafts saved on the movement request.
