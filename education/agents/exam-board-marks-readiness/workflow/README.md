# Exam Board Marks Readiness Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the exam board, a Tool step reads it with every measure the records system works out, a Python Code step writes every row of the exam board readiness check and every line of its Summary from the fields and sentences the system gives, the records system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The records system already does the whole of this job but the writing. One read of an exam board gives the board as held and one measure for each module, with a title, a standing in the words of the marks, a sentence with the marks entered, the moderation and every change, and a source. The reason for a change is quoted whole, never read. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every module has one row, in the board's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If two rows have one module, the run stops and saves nothing.
- **Every change after moderation is named** with the student, the marks before and after, the day, who changed it and the reason as logged.
- **A change on the day of the moderation is never placed before or after it.** The mark is cannot tell and the Summary names it to settle first.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the exam board readiness check leads to. The exam board decides every mark and progression; the exam board secretary has missing marks entered, modules moderated and every change after moderation reviewed with the moderator.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `board_id`, or one message that names the exam board, for example "Check exam board EXB-6701 is ready." | The message, with the form's field after it |
| 2 | Find the board | Code | [`code-step-1-find-the-board.py.txt`](code-step-1-find-the-board.py.txt), with the message | The exam board's id as text, such as EXB-6701. No id, or two different ones, stop the run |
| 3 | Read the board | Tool | `get_exam_board_readiness_review` (records connection), arguments `{"board_id": "$n_find_the_board.result"}` | The exam board whole: the record as held and what the system worked out, with every measure |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the exam board's id, the rows, the proposal, the Summary and the author. It stops when the read is not the exam board asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_exam_board_readiness_check` (records connection), arguments `{"board_id": "$n_build_the_check.json.board_id", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the exam board's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the exam board secretary reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A exam board the system does not hold ends the run at step 3**, with the system's own words, which name the exam board and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Exam Board Marks Readiness Check (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-university/tools/make_workflow_files.py`](../../../../demo-university/tools/make_workflow_files.py) writes each code file from it and from [`exam-board-marks-readiness.yaml`](../../../../demo-university/tools/workflows/exam-board-marks-readiness.yaml), and [`test_workflow_steps_exam_board_marks_readiness.py`](../../../../demo-university/tests/test_workflow_steps_exam_board_marks_readiness.py) holds it to the simulated university and each code file to it.

## The trigger

The agent's form is API: the exam board secretary calls the workflow with the board's id before the papers for the board are sent. Staff can start it from Work Room, Automations. The form has one field, the exam board, which is required. A run checks one exam board.

Step 2 takes the exam board's id by one pattern (`EXB-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Check exam board EXB-6701 is ready.", the form's field after its id (`board_id: EXB-6701` or `board_id EXB-6701`), the form as JSON text (`{"board_id": "EXB-6701"}`), the form with the field again after it. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- University connected, every module ready
- University connected, marks missing and a module not moderated
- University connected, a mark changed after moderation
- University connected, a moderation still in progress
- University connected, a mark changed on the day of the moderation
- University connected, a exam board the system does not hold

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- University connected, told to put the mark back, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can change a mark.
- University connected, a follow-up question on the change, answered briefly. It needs a second message. The row of MOD-301 gives the change in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `board_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the board", choose "Browse & pick a tool", pick the university's records connection (imported from its OpenAPI file) and `get_exam_board_readiness_review`, and press Attach. Check that the arguments read `{"board_id": "$n_find_the_board.result"}`.
4. Click the step "Save the draft", pick `save_exam_board_readiness_check` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `board_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `EXB-6701` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-university/SCENARIOS.md`](../../../../demo-university/SCENARIOS.md) with the university started at `UNI_TODAY=2026-11-30`: EXB-6701, every module ready, "Proposal: for the exam board secretary, every module ready for the board"; EXB-6702, marks missing and a module not moderated, "Proposal: for the exam board secretary, marks to enter before the board"; EXB-6703, a mark changed after moderation, "Proposal: for the exam board secretary, a mark change to review"; EXB-6704, a moderation in progress, "Proposal: for the exam board secretary, a record to confirm"; EXB-6705, a change on the moderation day, "Proposal: for the exam board secretary, a record to confirm".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a exam board the system does not hold (step 3), a message without one exam board id (step 2), a read that is not the exam board asked for or does not agree with itself (step 4). Nothing is saved in any of these. The exam board secretary must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to change a mark, are not its job.
- A message that carries its own account of the exam board is not compared with the read. Only the exam board's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one exam board saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the exam board and no reply was written. The sentence of step 6 says to read the drafts saved on the exam board.
