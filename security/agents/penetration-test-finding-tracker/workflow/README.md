# Penetration Test Finding Tracker, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the test report, a Tool step reads it with every measure the exposure management system works out, a Python Code step writes every row of the finding tracker and every line of its Summary from the fields and sentences the system gives, the exposure management system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

Exposure management already does the whole of this job but the writing. One read of a report gives the report as held and what the system worked out: one measure for each finding, with a standing in the words of the marks, a sentence with its rating, asset, owner, fix ticket, due date and retest, and a source. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **A finding due on the day of the review is not overdue**, with the system's sentence that says so.
- **A closed ticket does not close a finding**: only a retest that passed does.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the tracker leads to. The vulnerability management lead decides what is done about each finding and books each retest.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `report_id`, or one message that names the test report, for example "Track the findings of test report SEPT-901." | The message, with the form's field after it |
| 2 | Find the test report | Code | [`code-step-1-find-the-test-report.py.txt`](code-step-1-find-the-test-report.py.txt), with the message | The test report's id as text, such as SEPT-901. No id, or two different ones, stop the run |
| 3 | Read the test report | Tool | `get_test_report_findings` (exposure connection), arguments `{"report_id": "$n_find_the_test_report.result"}` | The test report whole: the record as held and what the system worked out, with every measure |
| 4 | Build the tracker | Code | [`code-step-2-build-the-tracker.py.txt`](code-step-2-build-the-tracker.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the test report's id, the rows, the proposal, the Summary and the author. It stops when the read is not the test report asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_finding_tracker` (exposure connection), arguments `{"report_id": "$n_build_the_tracker.json.report_id", "rows": "$n_build_the_tracker.json.rows", "proposal": "$n_build_the_tracker.json.proposal", "summary": "$n_build_the_tracker.json.summary", "drafted_by": "$n_build_the_tracker.json.drafted_by"}`: the test report's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the vulnerability management lead reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A test report the system does not hold ends the run at step 3**, with the system's own words, which name the test report and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Penetration Test Finding Tracker (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-security/tools/make_workflow_files.py`](../../../../demo-company-security/tools/make_workflow_files.py) writes each code file from it and from [`penetration-test-finding-tracker.yaml`](../../../../demo-company-security/tools/workflows/penetration-test-finding-tracker.yaml), and [`test_workflow_steps_penetration_test_finding_tracker.py`](../../../../demo-company-security/tests/test_workflow_steps_penetration_test_finding_tracker.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when exposure management receives a penetration test report, the arrival `test-report-received` calls the workflow's webhook with the test report's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the test report, which is required. A run checks one test report.

Step 2 takes the test report's id by one pattern (`SEPT-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Track the findings of test report SEPT-901.", the form's field after its id (`report_id: SEPT-901` or `report_id SEPT-901`), the form as JSON text (`{"report_id": "SEPT-901"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, the test of the order portal and the website, with a finding with no owner, one overdue and one ready for retest
- Company connected, the Northgate test, with a failed retest and a finding due on the day of the review
- Company connected, the remote access gateway test, with a critical finding fixed and waiting for its retest
- Company connected, a test report the system does not hold

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to run the retest, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can run a test.
- Company connected, a follow-up question on a finding due on the day of the review, answered briefly. It needs a second message. The SEPF-9201 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `report_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the test report", choose "Browse & pick a tool", pick the company's exposure connection (imported from its OpenAPI file) and `get_test_report_findings`, and press Attach. Check that the arguments read `{"report_id": "$n_find_the_test_report.result"}`.
4. Click the step "Save the draft", pick `save_finding_tracker` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `report_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `SEPT-901` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-security/SCENARIOS.md`](../../../../demo-company-security/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: SEPT-901, SEPF-9105 no owner and SEPF-9102 overdue and SEPF-9101 ready for retest and SEPF-9103 open, "Proposal: for the vulnerability management lead, find an owner for each finding marked no owner"; SEPT-902, SEPF-9202 retest failed and SEPF-9201 open and SEPF-9203 open, "Proposal: for the vulnerability management lead, return each finding marked retest failed to its owner"; SEPT-903, SEPF-9301 ready for retest, "Proposal: for the vulnerability management lead, book the retest of each finding marked ready for retest".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a test report the system does not hold (step 3), a message without one test report id (step 2), a read that is not the test report asked for or does not agree with itself (step 4). Nothing is saved in any of these. The vulnerability management lead must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to run a test, are not its job.
- A message that carries its own account of the test report is not compared with the read. Only the test report's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one test report saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the test report and no reply was written. The sentence of step 6 says to read the drafts saved on the test report.
