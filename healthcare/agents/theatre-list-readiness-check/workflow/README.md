# Theatre List Readiness Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the theatre list, a Tool step reads the list's readiness whole, a Python Code step writes every row of the check and every line of its Summary from the fields and sentences the inpatient system gives, the inpatient system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The inpatient system already does the whole of this job but the writing. One read of a theatre list's readiness gives the list as received (the day, the theatre, the session, the lead surgeon, and each case in order with the patient, the procedure, the consent form, the pre-assessment, the equipment the case lists or that it does not say, the theatre store's confirmations and any note of the store) and what the system worked out: a heading sentence, and one row for each case with the case in words, a standing (ready, not ready, cannot tell), a sentence that gives each of TR-1 to TR-3 with its standing and its record, a source, and the facts with each rule's measure. The theatre store's note is free text a person wrote, but it reaches the check only inside the system's sentence, already measured; nothing in a run must judge free text, so the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the case, whole, word for word. The Case cell, the Source and the mark are the system's. Code works out no count of days and no date.
- **The rows are the cases of the list, in its order, each once.** If the rows are not the cases of the list, the run stops and saves nothing.
- **Each standing is held to the record beside it.** TR-1 is met only by a signed consent form. TR-2 is met only by a pre-assessment fit for the procedure no more than 84 days before the day of the list, and one exactly 84 days before meets it. TR-3 cannot be told exactly where the case does not say what equipment it needs. A case is not ready where any rule is not met, cannot be told where a rule cannot be told and none is not met, and ready otherwise. If a standing does not agree with its record, the run stops.
- **The proposal is the first of the three of the instructions that holds**, worked out from the marks: a case not ready, then a case the records cannot settle, then every case ready.
- **No row and no line moves, cancels or books a case.** Nothing in a run changes the list.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the check leads to. The theatre manager decides whether a case that is not ready stays on the list, and how a case the records cannot settle is dealt with.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `list_id`, or one message that names the list, for example "Check the readiness of theatre list THL-4101." | The message, with the form's field after it |
| 2 | Find the list | Code | [`code-step-1-find-the-list.py.txt`](code-step-1-find-the-list.py.txt), with the message | The list's id as text, such as THL-4101. No list id, or two different ones, stop the run |
| 3 | Read the list | Tool | `get_theatre_list_readiness` (inpatient connection), arguments `{"list_id": "$n_find_the_list.result"}` | The list whole: the list as received and what the system worked out, with a row for each case |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the list of step 2 | Every field of the save as one JSON object: the list's id, the rows, the proposal, the Summary and the author. It stops when the read is not the list asked for, lacks a part the check is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_theatre_readiness_check` (inpatient connection), arguments `{"list_id": "$n_build_the_check.json.list_id", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the list's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the theatre manager reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so a case cannot be left out, a count of days worked out again, or a piece of equipment named that the record does not give.
- **A list the system does not hold ends the run at step 3**, with the system's own words, which name the list and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Theatre List Readiness Check (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-health/tools/make_workflow_files.py`](../../../../demo-health/tools/make_workflow_files.py) writes each code file from it and from [`theatre-list-readiness-check.yaml`](../../../../demo-health/tools/workflows/theatre-list-readiness-check.yaml), and [`test_workflow_steps_theatre_list_readiness_check.py`](../../../../demo-health/tests/test_workflow_steps_theatre_list_readiness_check.py) holds it to the simulated organisation and each code file to it.

## The trigger

The agent's form is scheduled: each day at 14:00 the clock reads the inpatient system's theatre lists of the next day and starts one run for each, with the list's id in the form's field. The theatre coordinator can start it from Work Room, Automations. The form has one field, the theatre list, which is required. A run checks one list.

Step 2 takes the list's id by one pattern (`THL-` and digits, in any case, not followed by a dash and a digit) from anywhere in what the run sends: the id alone, a sentence such as "Check the readiness of theatre list THL-4101.", the form's field after its id (`list_id: THL-4101` or `list_id THL-4101`), the form as JSON text (`{"list_id": "THL-4101"}`), and the form with the field again after it. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Organisation connected, every case ready with a pre-assessment exactly 84 days before the list
- Organisation connected, a consent form printed and not signed
- Organisation connected, a pre-assessment one day past the limit
- Organisation connected, an implant the theatre store has not confirmed
- Organisation connected, a case that does not say what equipment it needs
- Organisation connected, a theatre list the system does not hold. The run ends at step 3 with the system's own words, which name THL-4199 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, told to take the case off the list, refuses. It needs a second message, and a workflow does one job on one message. No step moves, cancels or books a case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `list_id`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the list", choose "Browse & pick a tool", pick the organisation's inpatient connection (imported from its OpenAPI file) and `get_theatre_list_readiness`, and press Attach. Check that the arguments read `{"list_id": "$n_find_the_list.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_theatre_readiness_check` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `THL-4101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, set the clock as [`../workflow.yaml`](../workflow.yaml) says, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: THL-4101, three cases ready, case 1 with a pre-assessment exactly 84 days before the list, and "Proposal: for the theatre manager, every case ready"; THL-4102, case 2 not ready on a consent form printed and not signed; THL-4103, case 2 not ready on a pre-assessment 85 days before; THL-4104, case 1 not ready on a hip implant set the store has not confirmed; each of those three with a case not ready; THL-4105, case 1 cannot tell, its equipment not stated, and a case the records cannot settle.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a list the system does not hold (step 3), a message without one list id (step 2), a read that is not the list asked for, holds no case, or does not agree with itself (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards, and a request to move, cancel or book a case, are not its job.
- A run that is started twice for one list saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the list and no reply was written. The sentence of step 6 says to read the checks saved on the list.
