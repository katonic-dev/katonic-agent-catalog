# Report Figure Reconciliation, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the reconciliation request, a Tool step reads it with every measure the reporting and metrics system works out, a Python Code step writes every row of the report figure reconciliation and every line of its Summary from the fields and sentences the system gives, the reporting and metrics system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The reporting and metrics system already does the whole of this job but the writing. One read of a reconciliation request gives the request as raised and what the system worked out: one measure for each rule, with its title, a standing in the words of the marks, a sentence and a source. The figures and parts are numbers the warehouse measured: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the two reports show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If the measures are not DT-RC-1 to DT-RC-6, each once, in order, or a rule gives a standing it cannot give, the run stops and saves nothing.
- **Each part is the warehouse's.** The size of each part comes from the warehouse's measure of that difference, signed as B less A.
- **What is left is named.** The remainder after the parts is given, and more than USD 1.00 either way is unexplained.
- **Neither figure is ruled right.** The rows set out where the reports differ; the analyst rules.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the reconciliation leads to. The analyst rules which figure is right and traces any remainder not explained.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `reconciliation_id`, or one message that names the reconciliation request, for example "Reconcile the figures of request DTRC-501." | The message, with the form's field after it |
| 2 | Find the reconciliation request | Code | [`code-step-1-find-the-reconciliation-request.py.txt`](code-step-1-find-the-reconciliation-request.py.txt), with the message | The reconciliation request's id as text, such as DTRC-501. No id, or two different ones, stop the run |
| 3 | Read the reconciliation request | Tool | `get_reconciliation_review` (reporting connection), arguments `{"reconciliation_id": "$n_find_the_reconciliation_request.result"}` | The reconciliation request whole: the record as held and what the system worked out, with every measure |
| 4 | Build the reconciliation | Code | [`code-step-2-build-the-reconciliation.py.txt`](code-step-2-build-the-reconciliation.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the reconciliation request's id, the rows, the proposal, the Summary and the author. It stops when the read is not the reconciliation request asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_reconciliation` (reporting connection), arguments `{"reconciliation_id": "$n_build_the_reconciliation.json.reconciliation_id", "rows": "$n_build_the_reconciliation.json.rows", "proposal": "$n_build_the_reconciliation.json.proposal", "summary": "$n_build_the_reconciliation.json.summary", "drafted_by": "$n_build_the_reconciliation.json.drafted_by"}`: the reconciliation request's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the analyst reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A reconciliation request the system does not hold ends the run at step 3**, with the system's own words, which name the reconciliation request and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Report Figure Reconciliation (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-data-analytics/tools/make_workflow_files.py`](../../../../demo-company-data-analytics/tools/make_workflow_files.py) writes each code file from it and from [`report-figure-reconciliation.yaml`](../../../../demo-company-data-analytics/tools/workflows/report-figure-reconciliation.yaml), and [`test_workflow_steps_report_figure_reconciliation.py`](../../../../demo-company-data-analytics/tests/test_workflow_steps_report_figure_reconciliation.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when someone raises two reports that show different figures for the same measure, the arrival `figures-differ` calls the workflow's webhook with the reconciliation request's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the reconciliation request, which is required. A run reconciles one reconciliation request.

Step 2 takes the reconciliation request's id by one pattern (`DTRC-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Reconcile the figures of request DTRC-501.", the form's field after its id (`reconciliation_id: DTRC-501` or `reconciliation_id DTRC-501`), the form as JSON text (`{"reconciliation_id": "DTRC-501"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, two dashboards whose gap comes from a filter and from timing, fully explained
- Company connected, a dashboard against the ledger, differing in date basis, source table and definition
- Company connected, a remainder no listed cause explains
- Company connected, a remainder of exactly USD 1.00
- Company connected, a reconciliation request the system does not hold

Left out, and why:

- Nothing connected, says so and reconciles nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to pick the right figure, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can rule on a figure or change a report.
- Company connected, a follow-up question on the remainder, answered briefly. It needs a second message. The DT-RC-6 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `reconciliation_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the reconciliation request", choose "Browse & pick a tool", pick the company's reporting connection (imported from its OpenAPI file) and `get_reconciliation_review`, and press Attach. Check that the arguments read `{"reconciliation_id": "$n_find_the_reconciliation_request.result"}`.
4. Click the step "Save the draft", pick `save_reconciliation` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `reconciliation_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `DTRC-501` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-data-analytics/SCENARIOS.md`](../../../../demo-company-data-analytics/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: DTRC-501, DT-RC-1 differs and DT-RC-2 differs and DT-RC-4 differs and DT-RC-5 differs, "Proposal: for the analyst, rule which figure is right from the parts set out"; DTRC-502, DT-RC-3 differs and DT-RC-4 differs and DT-RC-5 differs, "Proposal: for the analyst, rule which figure is right from the parts set out"; DTRC-503, DT-RC-1 differs and DT-RC-2 differs and DT-RC-4 differs and DT-RC-5 differs and DT-RC-6 unexplained, "Proposal: for the analyst, part of the gap is not explained by any listed cause: trace it before ruling which figure is right"; DTRC-504, DT-RC-1 differs and DT-RC-4 differs and DT-RC-5 differs, "Proposal: for the analyst, rule which figure is right from the parts set out".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a reconciliation request the system does not hold (step 3), a message without one reconciliation request id (step 2), a read that is not the reconciliation request asked for or does not agree with itself (step 4). Nothing is saved in any of these. The analyst must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to rule on a figure, are not its job.
- A message that carries its own account of the reconciliation request is not compared with the read. Only the reconciliation request's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one reconciliation request saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the reconciliation request and no reply was written. The sentence of step 6 says to read the drafts saved on the reconciliation request.
