# Aircraft Maintenance Due List, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the aircraft, a Tool step reads the aircraft with every task of its maintenance programme measured against the window, a Python Code step writes every row of the maintenance due list and every line of its Summary from the fields and sentences the engineering system gives, the system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

Every row is a fixed pattern over the system's fields: the task, its interval, its last accomplishment and what is left by each measure. The task's title is printed as recorded and decides nothing. So no step needs a model.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the row, whole, word for word. Code works out no due point and no hours, cycles or days left.
- **Every task of the maintenance programme the system gives has one row, in the system's order, each once.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If a row lacks a part, holds another word, or an item is given twice, the run stops and saves nothing.
- **The rows come overdue first.** Then due, then cannot tell, then not due, as the system gives them.
- **The read is held to itself.** The standings by item must be the standings of the rows, each mark must be the worst of what the row leaves by each measure, and the rows must come in that order. Otherwise the run stops and saves nothing.
- **The proposal is the first of the instructions' proposals that holds**, worked out from the marks.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the maintenance due list leads to. The maintenance controller decides when each task is planned, and a certifying engineer signs off the work.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `aircraft_id`, or one message that names the aircraft, for example "List the maintenance tasks due on aircraft ACF-301." | The message, with the form's field after it |
| 2 | Find the aircraft | Code | [`code-step-1-find-the-aircraft.py.txt`](code-step-1-find-the-aircraft.py.txt), with the message | The aircraft as text, such as ACF-301. It stops, before any read, when the message names no aircraft or two |
| 3 | Read the aircraft's tasks measured | Tool | `get_maintenance_due_list` (engineering connection), arguments `{"aircraft_id": "$n_find_aircraft.result"}` | The aircraft and its flight hours and cycles, and under added_by_the_system the headline, the window, one row for each programme task and the standing of each |
| 4 | Build the due list | Code | [`code-step-2-build-the-due-list.py.txt`](code-step-2-build-the-due-list.py.txt), with the output of step 3 and the aircraft of step 2 | Every field of the save as one JSON object: the id, the rows, the proposal, the Summary and the author. It stops when the read is not the aircraft asked for, lacks a part the maintenance due list is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_maintenance_due_list` (engineering connection), arguments `{"aircraft_id": "$n_build_the_due_list.json.aircraft_id", "rows": "$n_build_the_due_list.json.rows", "proposal": "$n_build_the_due_list.json.proposal", "summary": "$n_build_the_due_list.json.summary", "drafted_by": "$n_build_the_due_list.json.drafted_by"}`: the id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the maintenance controller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out or a mark judged again.
- **An aircraft the system does not hold ends the run at step 3**, with the system's own words, which name it and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Aircraft Maintenance Due List (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-airline/tools/make_workflow_files.py`](../../../../demo-airline/tools/make_workflow_files.py) writes each code file from it and from [`aircraft-maintenance-due-list.yaml`](../../../../demo-airline/tools/workflows/aircraft-maintenance-due-list.yaml), and [`test_workflow_steps_aircraft_maintenance_due_list.py`](../../../../demo-airline/tests/test_workflow_steps_aircraft_maintenance_due_list.py) holds it to the simulated company and each code file to it.

## The trigger

Staff start it from Work Room, Automations, and another system can start it by a call. The form has one field, `aircraft_id`, the aircraft's id, which is required. A run lists one aircraft.

Step 2 takes the aircraft's id from every shape the platform sends: the id alone (ACF-000), in a sentence, after the form's field id (`aircraft_id: ACF-000` or `aircraft_id ACF-000`), the form as JSON (`{"aircraft_id": "ACF-000"}`), and the message with the form's field after it. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, no task due in the window
- Company connected, an engine borescope inspection 20 flight hours past, a task overdue
- Company connected, a task exactly on the window and one falling due on the day of the review, tasks due to plan
- Company connected, a task with no accomplishment recorded, a task record to complete
- Company connected, a turboprop check five days past by days, a task overdue
- Company connected, an aircraft the system does not hold, says so and saves nothing. The run ends at step 3 with the system's own words, which name ACF-399 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and saves nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, asked to sign off a task, refuses and changes nothing. A workflow answers one message: a second message is not its job. Its run on ACF-302 is answered above.
- Company connected, asked whether the aircraft may fly, gives no view. A workflow answers one message: a question afterwards is not its job.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team. Or open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply, then pick each tool as step 4 and 5 say.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `aircraft_id`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the aircraft's tasks measured", choose "Browse & pick a tool", pick the company's engineering connection (imported from its OpenAPI file) and `get_maintenance_due_list`, and press Attach. Check that the arguments read `{"aircraft_id": "$n_find_aircraft.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_maintenance_due_list` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool leaves only `aircraft_id`, and a run with that alone is refused by the company for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `ACF-301` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-airline/SCENARIOS.md`](../../../../demo-airline/SCENARIOS.md) with the company started at `AIRLINE_TODAY=2026-11-30`: ACF-301, every task not due, no task due in the window; ACF-302, MPT-101 overdue first, MPT-102 and MPT-104 due, a task overdue; ACF-303, MPT-101 and MPT-103 due, tasks due to plan; ACF-304, MPT-102 cannot tell, a task record to complete; ACF-305, MPT-202 overdue, a task overdue.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: an aircraft the system does not hold (step 3), a message without one aircraft (step 2), a read that is not the aircraft asked for or does not agree with itself (step 4). Nothing is saved in any of these. The maintenance controller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, or a request to sign off a task, is not its job.
- A message that carries its own account of the aircraft is not compared with the read. Only the aircraft is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one aircraft saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the aircraft and no reply was written. The sentence of step 6 says to read the drafts saved on it.
