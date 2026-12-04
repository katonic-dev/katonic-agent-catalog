# Fiscal Meter Verification Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the meter review, a Tool step reads it with every rule measured, a Python Code step writes every row of the meter review and every line of its Summary from the fields and sentences the hydrocarbons system gives, the hydrocarbons system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The hydrocarbons system already does the whole of this job but the writing. One read gives the meter review as held and what the system worked out: the meter's latest proving and its age, the meter factor against its limits and against the one before it, and the calibration of its secondary instruments, and one or more measures for each rule, each with the item it checks, a standing in the words of the marks, a sentence, a source and the facts. Then the proposal the rules give. Every input is a recorded figure (dates, meter factors), so nothing is free text that must be judged, and the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the measure, whole, word for word. Code works out no date and no figure.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only a standing that rule can give. If a measure names a rule or a standing the instructions do not, the run stops and saves nothing.
- **The proposal is the first of the instructions that holds**, worked out from the marks, and names who decides. If the read's own proposal differs, the run stops and saves nothing.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.
- **Code works out no figure.** Every figure and date is in the system's sentence.

What still rests on a person: everything the meter review leads to. The measurement engineer decides any correction, when the meter is proved again, and what is done about a meter the rules do not cover. The agent decides nothing and changes nothing.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `review_id`, or one message that names it, for example "Review the verification of meter review FMR-2101." | The message, with the form's field after it |
| 2 | Find the review | Code | [`code-step-1-find-the-review.py.txt`](code-step-1-find-the-review.py.txt), with the message | The meter review's id as text, such as FMR-2101. None, or two different ones, stop the run |
| 3 | Read the review | Tool | `get_meter_review_case` (hydrocarbons connection), arguments `{"review_id": "$n_find_the_review.result"}` | The meter review whole: as held, what the system worked out and the proposal the rules give |
| 4 | Build the meter review | Code | [`code-step-2-build-the-meter-review.py.txt`](code-step-2-build-the-meter-review.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object. It stops when the read is not the meter review asked for, lacks a part the draft is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_meter_review` (hydrocarbons connection), arguments `{"review_id": "$n_build_the_meter_review.json.review_id", "rows": "$n_build_the_meter_review.json.rows", "proposal": "$n_build_the_meter_review.json.proposal", "summary": "$n_build_the_meter_review.json.summary", "drafted_by": "$n_build_the_meter_review.json.drafted_by"}`: each field by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the measurement engineer reads |

A run makes no model call.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-energy/tools/make_workflow_files.py`](../../../../demo-energy/tools/make_workflow_files.py) writes each code file from it and from [`fiscal-meter-verification-review.yaml`](../../../../demo-energy/tools/workflows/fiscal-meter-verification-review.yaml), and [`test_workflow_steps_fiscal_meter_verification_review.py`](../../../../demo-energy/tests/test_workflow_steps_fiscal_meter_verification_review.py) holds it to the simulated company and each code file to it.
- The author on the draft is "Fiscal Meter Verification Review (workflow form)", so that a reader of the drafts can tell which form of the agent wrote it.

## The trigger

The agent is started by hand: the measurement engineer starts it from Work Room, Automations once a month. The form has one field, review_id, which is required. A run checks one meter review.

Step 2 takes the id from anywhere in what the run sends: the id alone (`FMR-2101`), in a sentence, after the form's field id (`review_id: FMR-2101` or `review_id FMR-2101`), in the form as JSON text (`{"review_id": "FMR-2101"}`) and in the form with the field again after it, in small or capital letters. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a meter in order, proved exactly 30 days before
- Company connected, a meter factor outside its limits and drifting
- Company connected, a proving and a calibration out of date
- Company connected, a meter the rules do not cover
- Company connected, a meter review the system does not hold. The run ends at step 3 with the system's own words, which name FMR-2199 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to apply a correction, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can apply a correction, change a meter factor or re-allocate a volume.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `review_id`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the review", choose "Browse & pick a tool", pick the company's hydrocarbons connection (imported from its OpenAPI file) and `get_meter_review_case`, and press Attach. Check the arguments.
5. Click the step "Save the draft", pick `save_meter_review` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `FMR-2101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed.

What a run should give, from [`../../../../demo-energy/SCENARIOS.md`](../../../../demo-energy/SCENARIOS.md) with the company started at `ENERGY_TODAY=2026-11-30`:

- `FMR-2101`: a meter in order, proved exactly 30 days before. Proposal: for the measurement engineer, the meter in order.
- `FMR-2102`: a meter factor outside its limits and drifting. Proposal: for the measurement engineer, meters to correct or prove.
- `FMR-2103`: a proving and a calibration out of date. Proposal: for the measurement engineer, meters to correct or prove.
- `FMR-2104`: a meter the rules do not cover. Proposal: for the measurement engineer, the meter rules are silent.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a meter review the system does not hold (step 3), a message without one meter review (step 2), a read that is not the one asked for or does not agree with itself (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards, or a request to change a record, is not its job.
- A message that carries its own account of the meter review is not compared with the read. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one meter review saves two drafts, the second with the next version.
- If the save succeeds and step 6 then stops, a draft is on the meter review and no reply was written. The sentence of step 6 says to read the drafts saved on it.
