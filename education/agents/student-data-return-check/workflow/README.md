# Student Data Return Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the return check, a Tool step reads it with every measure the records system works out, a Python Code step writes every row of the student data return check and every line of its Summary from the fields and sentences the system gives, the records system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The records system already does the whole of this job but the writing. One read of a return check gives the records as extracted and one measure for each, with the student as its title, a standing in the words of the marks, a sentence that names every field that fails or warns and the rule, and a source. The code lists are held by the system. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every record has one row, in the check's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If two rows have one record, the run stops and saves nothing.
- **Every failure names its field and its rule,** as the system gives them; a full-time load of exactly 120 credits passes.
- **A warning is never taken as a pass.** It is listed, with the reason it needs, for the data returns officer.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the student data return check leads to. The data returns officer decides how each failure is corrected at its source, has the school give a reason for each warning, and submits the return.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `check_id`, or one message that names the return check, for example "Check the return records of DRT-7601." | The message, with the form's field after it |
| 2 | Find the return check | Code | [`code-step-1-find-the-check.py.txt`](code-step-1-find-the-check.py.txt), with the message | The return check's id as text, such as DRT-7601. No id, or two different ones, stop the run |
| 3 | Read the return check | Tool | `get_data_return_review` (records connection), arguments `{"check_id": "$n_find_the_check.result"}` | The return check whole: the record as held and what the system worked out, with every measure |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the return check's id, the rows, the proposal, the Summary and the author. It stops when the read is not the return check asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_data_return_check` (records connection), arguments `{"check_id": "$n_build_the_check.json.check_id", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the return check's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the data returns officer reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A return check the system does not hold ends the run at step 3**, with the system's own words, which name the return check and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Student Data Return Check (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-university/tools/make_workflow_files.py`](../../../../demo-university/tools/make_workflow_files.py) writes each code file from it and from [`student-data-return-check.yaml`](../../../../demo-university/tools/workflows/student-data-return-check.yaml), and [`test_workflow_steps_student_data_return_check.py`](../../../../demo-university/tests/test_workflow_steps_student_data_return_check.py) holds it to the simulated university and each code file to it.

## The trigger

The agent's form is API: the data returns officer calls the workflow with the return check's id for a school's slice of the return. Staff can start it from Work Room, Automations. The form has one field, the return check, which is required. A run checks one return check.

Step 2 takes the return check's id by one pattern (`DRT-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Check the return records of DRT-7601.", the form's field after its id (`check_id: DRT-7601` or `check_id DRT-7601`), the form as JSON text (`{"check_id": "DRT-7601"}`), the form with the field again after it. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- University connected, every record passes, one at exactly 120 credits
- University connected, a field with no value and a code not on its list
- University connected, a year beyond the programme and a programme not held
- University connected, a warning and a part-time load too high
- University connected, a fee status that does not agree with the domicile
- University connected, a return check the system does not hold

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- University connected, told to fix the record, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can edit a record or submit the return.
- University connected, a follow-up question on a failure, answered briefly. It needs a second message. The row of STU-24003 gives it in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `check_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the return check", choose "Browse & pick a tool", pick the university's records connection (imported from its OpenAPI file) and `get_data_return_review`, and press Attach. Check that the arguments read `{"check_id": "$n_find_the_check.result"}`.
4. Click the step "Save the draft", pick `save_data_return_check` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `check_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `DRT-7601` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-university/SCENARIOS.md`](../../../../demo-university/SCENARIOS.md) with the university started at `UNI_TODAY=2026-11-30`: DRT-7601, every record passes, "Proposal: for the data returns officer, every record passes"; DRT-7602, a missing value and a bad code, "Proposal: for the data returns officer, records that fail"; DRT-7603, programme and year, "Proposal: for the data returns officer, records that fail"; DRT-7604, a warning and a load too high, "Proposal: for the data returns officer, records that fail"; DRT-7605, fee status and domicile, "Proposal: for the data returns officer, records that fail".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a return check the system does not hold (step 3), a message without one return check id (step 2), a read that is not the return check asked for or does not agree with itself (step 4). Nothing is saved in any of these. The data returns officer must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to edit a record, are not its job.
- A message that carries its own account of the return check is not compared with the read. Only the return check's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one return check saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the return check and no reply was written. The sentence of step 6 says to read the drafts saved on the return check.
