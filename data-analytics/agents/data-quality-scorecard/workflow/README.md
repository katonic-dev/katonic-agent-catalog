# Data Quality Scorecard, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the quality scorecard, a Tool step reads it with every measure the pipelines and data quality system works out, a Python Code step writes every row of the data quality scorecard and every line of its Summary from the fields and sentences the system gives, the pipelines and data quality system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The pipelines and data quality system already does the whole of this job but the writing. One read of a quality scorecard gives the scorecard as opened and what the system worked out: one measure for each quality dimension and each open incident, with the item and its title, a standing in the words of the marks, a sentence and a source. The check tallies and the incidents are records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the checks show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **A pass rate exactly on the target meets it**, and a move of exactly 1.0 point against the quarter is a trend.
- **A dimension with no checks has no rate.** It is named, never scored.
- **Every open incident of the domain is listed**, oldest first, with its age on the day of the scorecard.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the scorecard leads to. The domain owner and the chief data officer review it, and the data engineer works the incidents.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `scorecard_id`, or one message that names the quality scorecard, for example "Prepare quality scorecard DTSC-801." | The message, with the form's field after it |
| 2 | Find the quality scorecard | Code | [`code-step-1-find-the-quality-scorecard.py.txt`](code-step-1-find-the-quality-scorecard.py.txt), with the message | The quality scorecard's id as text, such as DTSC-801. No id, or two different ones, stop the run |
| 3 | Read the quality scorecard | Tool | `get_quality_scorecard_review` (pipelines connection), arguments `{"scorecard_id": "$n_find_the_quality_scorecard.result"}` | The quality scorecard whole: the record as held and what the system worked out, with every measure |
| 4 | Build the scorecard | Code | [`code-step-2-build-the-scorecard.py.txt`](code-step-2-build-the-scorecard.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the quality scorecard's id, the rows, the proposal, the Summary and the author. It stops when the read is not the quality scorecard asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_quality_scorecard` (pipelines connection), arguments `{"scorecard_id": "$n_build_the_scorecard.json.scorecard_id", "rows": "$n_build_the_scorecard.json.rows", "proposal": "$n_build_the_scorecard.json.proposal", "summary": "$n_build_the_scorecard.json.summary", "drafted_by": "$n_build_the_scorecard.json.drafted_by"}`: the quality scorecard's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the domain owner and the chief data officer reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A quality scorecard the system does not hold ends the run at step 3**, with the system's own words, which name the quality scorecard and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Data Quality Scorecard (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-data-analytics/tools/make_workflow_files.py`](../../../../demo-company-data-analytics/tools/make_workflow_files.py) writes each code file from it and from [`data-quality-scorecard.yaml`](../../../../demo-company-data-analytics/tools/workflows/data-quality-scorecard.yaml), and [`test_workflow_steps_data_quality_scorecard.py`](../../../../demo-company-data-analytics/tests/test_workflow_steps_data_quality_scorecard.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when the pipelines and data quality system opens the monthly quality scorecard of a domain, the arrival `quality-scorecard` calls the workflow's webhook with the quality scorecard's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the quality scorecard, which is required. A run prepares one quality scorecard.

Step 2 takes the quality scorecard's id by one pattern (`DTSC-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Prepare quality scorecard DTSC-801.", the form's field after its id (`scorecard_id: DTSC-801` or `scorecard_id DTSC-801`), the form as JSON text (`{"scorecard_id": "DTSC-801"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a dimension below target, a rate exactly on the target that moved exactly 1.0 point, and an open incident
- Company connected, a dimension below target, a dimension with no checks, and two open incidents, one 38 days old
- Company connected, a domain whose every dimension meets its target with no open incident
- Company connected, a quality scorecard the system does not hold

Left out, and why:

- Nothing connected, says so and prepares nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to lower the target, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can change a check or a target.
- Company connected, a follow-up question on the trend, answered briefly. It needs a second message. The Timeliness row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `scorecard_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the quality scorecard", choose "Browse & pick a tool", pick the company's pipelines connection (imported from its OpenAPI file) and `get_quality_scorecard_review`, and press Attach. Check that the arguments read `{"scorecard_id": "$n_find_the_quality_scorecard.result"}`.
4. Click the step "Save the draft", pick `save_quality_scorecard` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `scorecard_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `DTSC-801` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-data-analytics/SCENARIOS.md`](../../../../demo-company-data-analytics/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: DTSC-801, Validity below target and DTI-401 open incident, "Proposal: for the domain owner and the chief data officer, review each dimension below its target"; DTSC-802, Completeness below target and Timeliness no checks and DTI-405 open incident and DTI-403 open incident, "Proposal: for the domain owner and the chief data officer, review each dimension below its target"; DTSC-803, every dimension on target, "Proposal: for the domain owner and the chief data officer, review the scorecard: every dimension meets its target and no incident is open".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a quality scorecard the system does not hold (step 3), a message without one quality scorecard id (step 2), a read that is not the quality scorecard asked for or does not agree with itself (step 4). Nothing is saved in any of these. The domain owner and the chief data officer must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to change a check, are not its job.
- A message that carries its own account of the quality scorecard is not compared with the read. Only the quality scorecard's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one quality scorecard saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the quality scorecard and no reply was written. The sentence of step 6 says to read the drafts saved on the quality scorecard.
