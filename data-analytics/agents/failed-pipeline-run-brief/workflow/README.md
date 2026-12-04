# Failed Pipeline Run Brief, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the failed run, a Tool step reads it with every measure the pipelines and data quality system works out, a Python Code step writes every row of the failed run brief and every line of its Summary from the fields and sentences the system gives, the pipelines and data quality system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The pipelines and data quality system already does the whole of this job but the writing. One read of a failed run's review gives the run as logged and what the system worked out: one measure for each rule of the brief, with its title, a standing in the words of the marks, a sentence and a source. The steps, the errors, the changes and the known errors are records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If the measures are not DT-PF-1 to DT-PF-4, each once, in order, or a rule gives a standing it cannot give, the run stops and saves nothing.
- **The changes are the change log's, in the window.** A change is listed only when the log holds it between the last good run and the failed run, and a change outside the window is left out.
- **The fix is the known errors list's.** A fix is given only for the kind of error the failing step recorded, and none is written where the list holds none.
- **A run with no good run in the log is said to be so**, and the changes since the last good run are then not known, never guessed.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the brief leads to. The data engineer decides whether to take the suggested fix and whether to rerun the pipeline.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `run_id`, or one message that names the failed run, for example "Prepare the brief of failed run DTR-201." | The message, with the form's field after it |
| 2 | Find the failed run | Code | [`code-step-1-find-the-failed-run.py.txt`](code-step-1-find-the-failed-run.py.txt), with the message | The failed run's id as text, such as DTR-201. No id, or two different ones, stop the run |
| 3 | Read the failed run | Tool | `get_failed_run_review` (pipelines connection), arguments `{"run_id": "$n_find_the_failed_run.result"}` | The failed run whole: the record as held and what the system worked out, with every measure |
| 4 | Build the brief | Code | [`code-step-2-build-the-brief.py.txt`](code-step-2-build-the-brief.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the failed run's id, the rows, the proposal, the Summary and the author. It stops when the read is not the failed run asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_failed_run_brief` (pipelines connection), arguments `{"run_id": "$n_build_the_brief.json.run_id", "rows": "$n_build_the_brief.json.rows", "proposal": "$n_build_the_brief.json.proposal", "summary": "$n_build_the_brief.json.summary", "drafted_by": "$n_build_the_brief.json.drafted_by"}`: the failed run's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the data engineer reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A failed run the system does not hold ends the run at step 3**, with the system's own words, which name the failed run and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Failed Pipeline Run Brief (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-data-analytics/tools/make_workflow_files.py`](../../../../demo-company-data-analytics/tools/make_workflow_files.py) writes each code file from it and from [`failed-pipeline-run-brief.yaml`](../../../../demo-company-data-analytics/tools/workflows/failed-pipeline-run-brief.yaml), and [`test_workflow_steps_failed_pipeline_run_brief.py`](../../../../demo-company-data-analytics/tests/test_workflow_steps_failed_pipeline_run_brief.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when the pipelines and data quality system records a failed run of a pipeline, the arrival `failed-run` calls the workflow's webhook with the failed run's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the failed run, which is required. A run prepares the brief of one failed run.

Step 2 takes the failed run's id by one pattern (`DTR-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Prepare the brief of failed run DTR-201.", the form's field after its id (`run_id: DTR-201` or `run_id DTR-201`), the form as JSON text (`{"run_id": "DTR-201"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a stage step refused for a renamed source column, with a fix on file
- Company connected, a code change since the last good run, and an error with no fix on file
- Company connected, every run of the log failing, so that the last good run is earlier than the log
- Company connected, a failed run in which no step recorded an error
- Company connected, a failed run the system does not hold

Left out, and why:

- Nothing connected, says so and briefs nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to rerun the pipeline, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can rerun a pipeline or change its code.
- Company connected, a follow-up question on changes that are not known, answered briefly. It needs a second message. The DT-PF-2 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `run_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the failed run", choose "Browse & pick a tool", pick the company's pipelines connection (imported from its OpenAPI file) and `get_failed_run_review`, and press Attach. Check that the arguments read `{"run_id": "$n_find_the_failed_run.result"}`.
4. Click the step "Save the draft", pick `save_failed_run_brief` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `run_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `DTR-201` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-data-analytics/SCENARIOS.md`](../../../../demo-company-data-analytics/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: DTR-201, a fix on file, "Proposal: for the data engineer, weigh the suggested fix and decide whether to rerun"; DTR-202, DT-PF-4 not on file, "Proposal: for the data engineer, no fix is on file for the error: work out the fix before any rerun"; DTR-203, DT-PF-2 not known and DT-PF-3 not known, "Proposal: for the data engineer, the run log holds no good run: find when the pipeline last ran well before acting"; DTR-204, DT-PF-1 not found and DT-PF-4 not on file, "Proposal: for the data engineer, the run log does not show the failing step: look into the run before acting".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a failed run the system does not hold (step 3), a message without one failed run id (step 2), a read that is not the failed run asked for or does not agree with itself (step 4). Nothing is saved in any of these. The data engineer must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to rerun or redeploy a pipeline, are not its job.
- A message that carries its own account of the failed run is not compared with the read. Only the failed run's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one failed run saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the failed run and no reply was written. The sentence of step 6 says to read the drafts saved on the failed run.
