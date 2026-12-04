# Exam Adjustment Arrangement List, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the adjustment list, a Tool step reads it with every measure the timetabling system works out, a Python Code step writes every row of the exam adjustment arrangement list and every line of its Summary from the fields and sentences the system gives, the timetabling system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The timetabling system already does the whole of this job but the writing. One read of an adjustment list gives the list as held and one measure for each student with an adjustment, with the student as its title, a standing in the words of the marks, a sentence that names the exam, the arrangements and the room booked, and a source. What each room provides is held by the system. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every student with an adjustment has one row, in the list's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If two rows have one adjustment, the run stops and saves nothing.
- **An adjustment awaiting approval is never listed as due.** The mark is not yet approved and it goes to the disability adviser.
- **An exam without a room is never taken as provided.** The mark is cannot tell and the Summary names it to settle first.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the exam adjustment arrangement list leads to. The exams officer decides how each arrangement the room does not provide is met and has a room booked for any exam without one; the disability adviser approves any adjustment awaiting approval.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `list_id`, or one message that names the adjustment list, for example "List the exam arrangements of adjustment list EAD-7301." | The message, with the form's field after it |
| 2 | Find the adjustment list | Code | [`code-step-1-find-the-list.py.txt`](code-step-1-find-the-list.py.txt), with the message | The adjustment list's id as text, such as EAD-7301. No id, or two different ones, stop the run |
| 3 | Read the adjustment list | Tool | `get_exam_adjustment_review` (timetabling connection), arguments `{"list_id": "$n_find_the_list.result"}` | The adjustment list whole: the record as held and what the system worked out, with every measure |
| 4 | Build the list | Code | [`code-step-2-build-the-list.py.txt`](code-step-2-build-the-list.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the adjustment list's id, the rows, the proposal, the Summary and the author. It stops when the read is not the adjustment list asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_exam_adjustment_list` (timetabling connection), arguments `{"list_id": "$n_build_the_list.json.list_id", "rows": "$n_build_the_list.json.rows", "proposal": "$n_build_the_list.json.proposal", "summary": "$n_build_the_list.json.summary", "drafted_by": "$n_build_the_list.json.drafted_by"}`: the adjustment list's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the exams officer reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A adjustment list the system does not hold ends the run at step 3**, with the system's own words, which name the adjustment list and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Exam Adjustment Arrangement List (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-university/tools/make_workflow_files.py`](../../../../demo-university/tools/make_workflow_files.py) writes each code file from it and from [`exam-adjustment-arrangements.yaml`](../../../../demo-university/tools/workflows/exam-adjustment-arrangements.yaml), and [`test_workflow_steps_exam_adjustment_arrangements.py`](../../../../demo-university/tests/test_workflow_steps_exam_adjustment_arrangements.py) holds it to the simulated university and each code file to it.

## The trigger

The agent's form is API: the exams officer calls the workflow with the adjustment list's id when a school's draft exam timetable is ready. Staff can start it from Work Room, Automations. The form has one field, the adjustment list, which is required. A run checks one adjustment list.

Step 2 takes the adjustment list's id by one pattern (`EAD-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "List the exam arrangements of adjustment list EAD-7301.", the form's field after its id (`list_id: EAD-7301` or `list_id EAD-7301`), the form as JSON text (`{"list_id": "EAD-7301"}`), the form with the field again after it. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- University connected, every arrangement provided, with a room of exactly 30
- University connected, a room without a rest area and a room too big
- University connected, an exam with no room booked
- University connected, an adjustment awaiting approval and a room without computers
- University connected, extra time only
- University connected, a adjustment list the system does not hold

Left out, and why:

- Nothing connected, says so and lists nothing. A workflow always has its Tool steps: it is never in that state.
- University connected, told to grant the adjustment, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can grant an adjustment or book a room.
- University connected, a follow-up question on what the room lacks, answered briefly. It needs a second message. The row of EAJ-7321 gives it in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `list_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the adjustment list", choose "Browse & pick a tool", pick the university's timetabling connection (imported from its OpenAPI file) and `get_exam_adjustment_review`, and press Attach. Check that the arguments read `{"list_id": "$n_find_the_list.result"}`.
4. Click the step "Save the draft", pick `save_exam_adjustment_list` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `list_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `EAD-7301` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-university/SCENARIOS.md`](../../../../demo-university/SCENARIOS.md) with the university started at `UNI_TODAY=2026-11-30`: EAD-7301, every arrangement provided, "Proposal: for the exams officer, every arrangement provided"; EAD-7302, arrangements not provided, "Proposal: for the exams officer, arrangements the room does not provide"; EAD-7303, an exam with no room, "Proposal: for the exams officer, exams without a room"; EAD-7304, awaiting approval, "Proposal: for the exams officer, arrangements the room does not provide"; EAD-7305, extra time only, "Proposal: for the exams officer, every arrangement provided".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a adjustment list the system does not hold (step 3), a message without one adjustment list id (step 2), a read that is not the adjustment list asked for or does not agree with itself (step 4). Nothing is saved in any of these. The exams officer must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to grant an adjustment, are not its job.
- A message that carries its own account of the adjustment list is not compared with the read. Only the adjustment list's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one adjustment list saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the adjustment list and no reply was written. The sentence of step 6 says to read the drafts saved on the adjustment list.
