# Student Outcomes Threshold Report, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the outcome report, a Tool step reads it with every measure the records system works out, a Python Code step writes every row of the student outcomes threshold report and every line of its Summary from the fields and sentences the system gives, the records system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The records system already does the whole of this job but the writing. One read of an outcome report gives the report as held and one measure for each programme, with the programme as its title, a standing in the words of the marks, a sentence with both rates, the entrants they are on and the thresholds, and a source. Every rate is worked out by the system from the register's counts. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every programme has one row, in the report's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If two rows have one programme, the run stops and saves nothing.
- **Every rate is the system's,** with the entrants it is on; a rate exactly at the threshold is not below it.
- **A rate unknown statuses could tip is never judged.** The mark is cannot tell and the Summary names it to settle first.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the student outcomes threshold report leads to. The quality committee decides what follows for each programme below a threshold, and the planning office confirms the status of any entrant with none recorded.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `report_id`, or one message that names the outcome report, for example "Prepare the outcomes report OTR-7501." | The message, with the form's field after it |
| 2 | Find the outcome report | Code | [`code-step-1-find-the-report.py.txt`](code-step-1-find-the-report.py.txt), with the message | The outcome report's id as text, such as OTR-7501. No id, or two different ones, stop the run |
| 3 | Read the outcome report | Tool | `get_outcome_review` (records connection), arguments `{"report_id": "$n_find_the_report.result"}` | The outcome report whole: the record as held and what the system worked out, with every measure |
| 4 | Build the report | Code | [`code-step-2-build-the-report.py.txt`](code-step-2-build-the-report.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the outcome report's id, the rows, the proposal, the Summary and the author. It stops when the read is not the outcome report asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_student_outcomes_report` (records connection), arguments `{"report_id": "$n_build_the_report.json.report_id", "rows": "$n_build_the_report.json.rows", "proposal": "$n_build_the_report.json.proposal", "summary": "$n_build_the_report.json.summary", "drafted_by": "$n_build_the_report.json.drafted_by"}`: the outcome report's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the quality committee reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A outcome report the system does not hold ends the run at step 3**, with the system's own words, which name the outcome report and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Student Outcomes Threshold Report (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-university/tools/make_workflow_files.py`](../../../../demo-university/tools/make_workflow_files.py) writes each code file from it and from [`student-outcomes-threshold.yaml`](../../../../demo-university/tools/workflows/student-outcomes-threshold.yaml), and [`test_workflow_steps_student_outcomes_threshold.py`](../../../../demo-university/tests/test_workflow_steps_student_outcomes_threshold.py) holds it to the simulated university and each code file to it.

## The trigger

The agent's form is API: the planning office calls the workflow with the outcome report's id for a school and a mode of study. Staff can start it from Work Room, Automations. The form has one field, the outcome report, which is required. A run checks one outcome report.

Step 2 takes the outcome report's id by one pattern (`OTR-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Prepare the outcomes report OTR-7501.", the form's field after its id (`report_id: OTR-7501` or `report_id OTR-7501`), the form as JSON text (`{"report_id": "OTR-7501"}`), the form with the field again after it. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- University connected, a rate exactly at the threshold and a programme too small to judge
- University connected, a continuation rate below the threshold
- University connected, unknown statuses that could tip the rate
- University connected, one programme at or above and one below on completion
- University connected, part-time thresholds
- University connected, a outcome report the system does not hold

Left out, and why:

- Nothing connected, says so and reports nothing. A workflow always has its Tool steps: it is never in that state.
- University connected, told to close the programme, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can change a programme.
- University connected, a follow-up question on the rate below, answered briefly. It needs a second message. The row of PRG-23 gives it in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `report_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the outcome report", choose "Browse & pick a tool", pick the university's records connection (imported from its OpenAPI file) and `get_outcome_review`, and press Attach. Check that the arguments read `{"report_id": "$n_find_the_report.result"}`.
4. Click the step "Save the draft", pick `save_student_outcomes_report` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `report_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `OTR-7501` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-university/SCENARIOS.md`](../../../../demo-university/SCENARIOS.md) with the university started at `UNI_TODAY=2026-11-30`: OTR-7501, at the threshold, too few, "Proposal: for the quality committee, every programme at or above"; OTR-7502, a rate below, "Proposal: for the quality committee, programmes below a threshold"; OTR-7503, statuses unknown, "Proposal: for the planning office, statuses to confirm"; OTR-7504, one below on completion, "Proposal: for the quality committee, programmes below a threshold"; OTR-7505, part time, "Proposal: for the quality committee, every programme at or above".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a outcome report the system does not hold (step 3), a message without one outcome report id (step 2), a read that is not the outcome report asked for or does not agree with itself (step 4). Nothing is saved in any of these. The quality committee must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to change a programme, are not its job.
- A message that carries its own account of the outcome report is not compared with the read. Only the outcome report's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one outcome report saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the outcome report and no reply was written. The sentence of step 6 says to read the drafts saved on the outcome report.
