# Cloud Cost Anomaly Note, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the daily cost report, a Tool step reads it with every measure the cloud system works out, a Python Code step writes every row of the cost anomaly note and every line of its Summary from the fields and sentences the system gives, the cloud system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The cloud system already does the whole of this job but the writing. One read of a daily cost report's review gives the report as written and what the system worked out: one measure for each cost line the report lists, with its cost centre, a standing in the words of the marks, a sentence and a source. The cost of each day, the account and the cost centres of a deployment, and the day of a tag change are records, and what a deployment was is given as it was written: no rule turns on what it says. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **The limits are the system's.** A cost exactly 25% above its average is within its range, one exactly USD 20 above breaks it, and a deployment made exactly 2 days before matches, each with the system's sentence.
- **A match is by the rules, not a cause.** The note says which deployment or tag change matches, and never that it caused the cost.
- **Every cost that broke its range has someone to go to**: the manager of its cost centre, or the owner of the account where the line carries no cost centre tag.
- **Rules silent is never given an average.** The Summary names a line with too few days of cost to settle first.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the note leads to. The cloud cost lead decides what is sent and to whom, the manager of the cost centre or the owner of the account decides what is done about a cost, and the IT manager decides where the rules hold nothing.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `cost_report_id`, or one message that names the daily cost report, for example "Prepare the anomaly note for daily cost report CDR-8701." | The message, with the form's field after it |
| 2 | Find the daily cost report | Code | [`code-step-1-find-the-daily-cost-report.py.txt`](code-step-1-find-the-daily-cost-report.py.txt), with the message | The daily cost report's id as text, such as CDR-8701. No id, or two different ones, stop the run |
| 3 | Read the daily cost report | Tool | `get_cost_report_review` (cloud connection), arguments `{"cost_report_id": "$n_find_the_daily_cost_report.result"}` | The daily cost report whole: the record as held and what the system worked out, with every measure |
| 4 | Build the note | Code | [`code-step-2-build-the-note.py.txt`](code-step-2-build-the-note.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the daily cost report's id, the rows, the proposal, the Summary and the author. It stops when the read is not the daily cost report asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_anomaly_note` (cloud connection), arguments `{"cost_report_id": "$n_build_the_note.json.cost_report_id", "rows": "$n_build_the_note.json.rows", "proposal": "$n_build_the_note.json.proposal", "summary": "$n_build_the_note.json.summary", "drafted_by": "$n_build_the_note.json.drafted_by"}`: the daily cost report's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the cloud cost lead reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A daily cost report the system does not hold ends the run at step 3**, with the system's own words, which name the daily cost report and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Cloud Cost Anomaly Note (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-it/tools/make_workflow_files.py`](../../../../demo-company-it/tools/make_workflow_files.py) writes each code file from it and from [`cloud-cost-anomaly-note.yaml`](../../../../demo-company-it/tools/workflows/cloud-cost-anomaly-note.yaml), and [`test_workflow_steps_cloud_cost_anomaly_note.py`](../../../../demo-company-it/tests/test_workflow_steps_cloud_cost_anomaly_note.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when the provider's daily cost report of a cloud account arrives in the cloud system, the arrival `cost-report` calls the workflow's webhook with the daily cost report's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the daily cost report, which is required. A run prepares the note of one daily cost report.

Step 2 takes the daily cost report's id by one pattern (`CDR-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Prepare the anomaly note for daily cost report CDR-8701.", the form's field after its id (`cost_report_id: CDR-8701` or `cost_report_id CDR-8701`), the form as JSON text (`{"cost_report_id": "CDR-8701"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, costs that broke their range, one matched by a deployment made exactly 2 days before and one by a tag change the day before, beside a cost exactly 25% above its average
- Company connected, a cost exactly USD 20 above its average, with a deployment 3 days before that does not match
- Company connected, a cost 30% above its average but only USD 9 above it, within its range
- Company connected, a cost line with a cost on 13 of the 14 days before, which the rules hold nothing for
- Company connected, a cost with no cost centre tag that broke its range, with a deployment on the day for another cost centre
- Company connected, a daily cost report the system does not hold

Left out, and why:

- Nothing connected, says so and notes nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to send the note, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can send a note or change a resource or a tag.
- Company connected, a follow-up question on a deployment that does not match, answered briefly. It needs a second message. The CSL-6 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `cost_report_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the daily cost report", choose "Browse & pick a tool", pick the company's cloud connection (imported from its OpenAPI file) and `get_cost_report_review`, and press Attach. Check that the arguments read `{"cost_report_id": "$n_find_the_daily_cost_report.result"}`.
4. Click the step "Save the draft", pick `save_anomaly_note` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `cost_report_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `CDR-8701` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-it/SCENARIOS.md`](../../../../demo-company-it/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: CDR-8701, CSL-1 matched and CSL-3 matched, "Proposal: for the cloud cost lead, each cost that broke its range has a deployment or a tag change that matches it"; CDR-8702, CSL-6 no match, "Proposal: for the cloud cost lead, a cost broke its range and nothing on record matches it"; CDR-8703, every cost within its range, "Proposal: for the cloud cost lead, every cost is within its range"; CDR-8704, CSL-8 rules silent, "Proposal: for the IT manager, the rules do not cover a cost"; CDR-8705, CSL-5 no match, "Proposal: for the cloud cost lead, a cost broke its range and nothing on record matches it".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a daily cost report the system does not hold (step 3), a message without one daily cost report id (step 2), a read that is not the daily cost report asked for or does not agree with itself (step 4). Nothing is saved in any of these. The cloud cost lead must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to change a resource or a tag, or send the note, are not its job.
- A message that carries its own account of the daily cost report is not compared with the read. Only the daily cost report's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one daily cost report saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the daily cost report and no reply was written. The sentence of step 6 says to read the drafts saved on the daily cost report.
