# Analysis Query Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the analysis, a Tool step reads it with every measure the reporting and metrics system works out, a Python Code step writes every row of the analysis query check and every line of its Summary from the fields and sentences the system gives, the reporting and metrics system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The reporting and metrics system already does the whole of this job but the writing. One read of a drafted analysis's review gives the analysis as drafted and what the system worked out: one measure for each rule of the check, with its title, a standing in the words of the marks, a sentence and a source. The tables, definitions, keys, filters and certified figures are records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If the measures are not DT-AQ-1 to DT-AQ-5, each once, in order, or a rule gives a standing it cannot give, the run stops and saves nothing.
- **A join that multiplies rows is named by its key.** A join on less than the whole unique key of the table it joins to is marked so, with the key it leaves out.
- **The total is the certified figure's.** The certified figure comes from the metric's mart table, and a difference of exactly 0.5% matches.
- **A metric is as defined only by its definition**, on the mart table or in its core form on the core table.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the check leads to. The analyst decides what to fix and whether the analysis is shared.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `analysis_id`, or one message that names the analysis, for example "Check analysis DTAN-101." | The message, with the form's field after it |
| 2 | Find the analysis | Code | [`code-step-1-find-the-analysis.py.txt`](code-step-1-find-the-analysis.py.txt), with the message | The analysis's id as text, such as DTAN-101. No id, or two different ones, stop the run |
| 3 | Read the analysis | Tool | `get_analysis_review` (reporting connection), arguments `{"analysis_id": "$n_find_the_analysis.result"}` | The analysis whole: the record as held and what the system worked out, with every measure |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the analysis's id, the rows, the proposal, the Summary and the author. It stops when the read is not the analysis asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_query_check` (reporting connection), arguments `{"analysis_id": "$n_build_the_check.json.analysis_id", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the analysis's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the analyst reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **An analysis the system does not hold ends the run at step 3**, with the system's own words, which name the analysis and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Analysis Query Check (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-data-analytics/tools/make_workflow_files.py`](../../../../demo-company-data-analytics/tools/make_workflow_files.py) writes each code file from it and from [`analysis-query-check.yaml`](../../../../demo-company-data-analytics/tools/workflows/analysis-query-check.yaml), and [`test_workflow_steps_analysis_query_check.py`](../../../../demo-company-data-analytics/tests/test_workflow_steps_analysis_query_check.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when an analyst puts a drafted analysis forward for review, the arrival `analysis-drafted` calls the workflow's webhook with the analysis's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the analysis, which is required. A run checks one analysis.

Step 2 takes the analysis's id by one pattern (`DTAN-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Check analysis DTAN-101.", the form's field after its id (`analysis_id: DTAN-101` or `analysis_id DTAN-101`), the form as JSON text (`{"analysis_id": "DTAN-101"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, an analysis on the certified mart table that matches the certified figure
- Company connected, a join to the order lines on the order alone, which multiplies rows
- Company connected, a rate averaged where its definition weights it, with the total still within tolerance
- Company connected, the orders table read without its standard filter
- Company connected, a sandbox table not certified, with a total exactly at the tolerance
- Company connected, an analysis the system does not hold

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to fix the query, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can change or share an analysis.
- Company connected, a follow-up question on the tolerance, answered briefly. It needs a second message. The DT-AQ-5 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `analysis_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the analysis", choose "Browse & pick a tool", pick the company's reporting connection (imported from its OpenAPI file) and `get_analysis_review`, and press Attach. Check that the arguments read `{"analysis_id": "$n_find_the_analysis.result"}`.
4. Click the step "Save the draft", pick `save_query_check` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `analysis_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `DTAN-101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-data-analytics/SCENARIOS.md`](../../../../demo-company-data-analytics/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: DTAN-101, no departure, "Proposal: for the analyst, no departure found: the analysis can go to review as it is"; DTAN-102, DT-AQ-3 multiplies rows and DT-AQ-5 does not match, "Proposal: for the analyst, fix the join that multiplies rows, then check the total again"; DTAN-103, DT-AQ-2 differs, "Proposal: for the analyst, work the metric out as its definition does, then check the total again"; DTAN-104, DT-AQ-4 missing and DT-AQ-5 does not match, "Proposal: for the analyst, add the standard filter, then check the total again"; DTAN-105, DT-AQ-1 uncertified, "Proposal: for the analyst, move the analysis onto certified tables before it is shared".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: an analysis the system does not hold (step 3), a message without one analysis id (step 2), a read that is not the analysis asked for or does not agree with itself (step 4). Nothing is saved in any of these. The analyst must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to change or share an analysis, are not its job.
- A message that carries its own account of the analysis is not compared with the read. Only the analysis's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one analysis saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the analysis and no reply was written. The sentence of step 6 says to read the drafts saved on the analysis.
