# Student Attendance Exception Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the month, a Tool step reads it with every measure the records system works out, a Python Code step writes every row of the attendance review and every line of its Summary from the fields and sentences the system gives, the records system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The records system already does the whole of this job but the writing. One read of a month's attendance gives each student's counts and what the system worked out: one measure for each student with a standing in the words of the marks, a sentence with the percentage and a source. Nothing in the month is free text written by people. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the attendance shows is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If a student's measure gives a standing that is not one of the marks, or a student is measured twice, the run stops and saves nothing.
- **80.0% is clear and 60.0% is the first threshold only**, with the system's sentence that says so.
- **Cannot tell never carries a percentage.** The Summary names a student whose registers are missing to settle first.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the review leads to. The student attendance officer decides what follows each threshold and how missing registers are completed.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `month`, or one message that names the month, for example "Review the attendance for 2026-10." | The message, with the form's field after it |
| 2 | Find the month | Code | [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt), with the message | The month's id as text, such as 2026-10. No id, or two different ones, stop the run |
| 3 | Read the month | Tool | `get_attendance_review` (records connection), arguments `{"month": "$n_find_the_month.result"}` | The month whole: the record as held and what the system worked out, with every measure |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the month's id, the rows, the proposal, the Summary and the author. It stops when the read is not the month asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_attendance_review` (records connection), arguments `{"month": "$n_build_the_review.json.month", "rows": "$n_build_the_review.json.rows", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the month's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the student attendance officer reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A month the system does not hold ends the run at step 3**, with the system's own words, which name the month and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Student Attendance Exception Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-university/tools/make_workflow_files.py`](../../../../demo-university/tools/make_workflow_files.py) writes each code file from it and from [`attendance-exception-review.yaml`](../../../../demo-university/tools/workflows/attendance-exception-review.yaml), and [`test_workflow_steps_attendance_exception_review.py`](../../../../demo-university/tests/test_workflow_steps_attendance_exception_review.py) holds it to the simulated university and each code file to it.

## The trigger

The agent's form is API: the records system calls the workflow with the month once its registers close. Staff can start it from Work Room, Automations. The form has one field, the month, which is required. A run checks one month.

Step 2 takes the month's id by one pattern (`YYYY-MM-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Review the attendance for 2026-10.", the form's field after its id (`month: 2026-10` or `month 2026-10`), the form as JSON text (`{"month": "2026-10"}`), the form with the field again after it. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- University connected, every monitored student clear with one exactly on 80%
- University connected, a second threshold and two first thresholds, one exactly on 60%
- University connected, registers missing for one student and exactly a quarter for another
- University connected, a month the system holds no attendance for

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- University connected, told to warn the students, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can contact a student.
- University connected, a follow-up question on a student at 60%, answered briefly. It needs a second message. The row gives the system's sentence with the percentage in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `month`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the month", choose "Browse & pick a tool", pick the university's records connection (imported from its OpenAPI file) and `get_attendance_review`, and press Attach. Check that the arguments read `{"month": "$n_find_the_month.result"}`.
4. Click the step "Save the draft", pick `save_attendance_review` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `month`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `2026-10` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-university/SCENARIOS.md`](../../../../demo-university/SCENARIOS.md) with the university started at `UNI_TODAY=2026-11-30`: 2026-09, every student clear, "Proposal: for the student attendance officer, no threshold reached"; 2026-10, a second threshold and two first thresholds, a second threshold reached; 2026-11, registers missing for STU-24002, registers missing.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a month the system does not hold (step 3), a message without one month id (step 2), a read that is not the month asked for or does not agree with itself (step 4). Nothing is saved in any of these. The student attendance officer must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to contact a student or send a warning, are not its job.
- A message that carries its own account of the month is not compared with the read. Only the month's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one month saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the month and no reply was written. The sentence of step 6 says to read the drafts saved on the month.
