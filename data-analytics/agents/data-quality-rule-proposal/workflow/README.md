# Data Quality Rule Proposal, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the column profile, a Tool step reads it with every measure the pipelines and data quality system works out, a Python Code step writes every row of the check proposal and every line of its Summary from the fields and sentences the system gives, the pipelines and data quality system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The pipelines and data quality system already does the whole of this job but the writing. One read of a column profile's review gives the profile as made and what the system worked out: one measure for each critical column, with its name, the kind of check, a standing in the words of the marks, a sentence and a source. The usage, the values and the daily histories are records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the profile shows cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **Every threshold comes from the history**, with the highest daily share and its day in the system's sentence.
- **A share of exactly 5 percent is settled**, and its threshold is proposed, with the system's sentence that says so.
- **No threshold is guessed.** A column with too short or unsettled a history is marked for the data owner.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the proposal leads to. The data owner decides which checks to approve and at what threshold.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `column_profile_id`, or one message that names the column profile, for example "Propose the checks of column profile DTQ-501." | The message, with the form's field after it |
| 2 | Find the column profile | Code | [`code-step-1-find-the-column-profile.py.txt`](code-step-1-find-the-column-profile.py.txt), with the message | The column profile's id as text, such as DTQ-501. No id, or two different ones, stop the run |
| 3 | Read the column profile | Tool | `get_column_profile_review` (pipelines connection), arguments `{"column_profile_id": "$n_find_the_column_profile.result"}` | The column profile whole: the record as held and what the system worked out, with every measure |
| 4 | Build the proposal | Code | [`code-step-2-build-the-proposal.py.txt`](code-step-2-build-the-proposal.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the column profile's id, the rows, the proposal, the Summary and the author. It stops when the read is not the column profile asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_check_proposal` (pipelines connection), arguments `{"column_profile_id": "$n_build_the_proposal.json.column_profile_id", "rows": "$n_build_the_proposal.json.rows", "proposal": "$n_build_the_proposal.json.proposal", "summary": "$n_build_the_proposal.json.summary", "drafted_by": "$n_build_the_proposal.json.drafted_by"}`: the column profile's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the data owner reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A column profile the system does not hold ends the run at step 3**, with the system's own words, which name the column profile and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Data Quality Rule Proposal (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-data-analytics/tools/make_workflow_files.py`](../../../../demo-company-data-analytics/tools/make_workflow_files.py) writes each code file from it and from [`data-quality-rule-proposal.yaml`](../../../../demo-company-data-analytics/tools/workflows/data-quality-rule-proposal.yaml), and [`test_workflow_steps_data_quality_rule_proposal.py`](../../../../demo-company-data-analytics/tests/test_workflow_steps_data_quality_rule_proposal.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when the pipelines and data quality system profiles the columns of a table, the arrival `column-profile` calls the workflow's webhook with the column profile's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the column profile, which is required. A run proposes the checks of one column profile.

Step 2 takes the column profile's id by one pattern (`DTQ-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Propose the checks of column profile DTQ-501.", the form's field after its id (`column_profile_id: DTQ-501` or `column_profile_id DTQ-501`), the form as JSON text (`{"column_profile_id": "DTQ-501"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, the critical columns of sales.Orders, each with a check proposed
- Company connected, a column a monitor already watches, whose history would otherwise be unsettled
- Company connected, a new table with 9 days of history
- Company connected, a share of exactly 5 percent, which is settled, and one of 9 percent, which is not
- Company connected, a column profile the system does not hold

Left out, and why:

- Nothing connected, says so and proposes nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to switch the checks on, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can switch a check on.
- Company connected, a follow-up question on an unsettled column, answered briefly. It needs a second message. The FinishedAt row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `column_profile_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the column profile", choose "Browse & pick a tool", pick the company's pipelines connection (imported from its OpenAPI file) and `get_column_profile_review`, and press Attach. Check that the arguments read `{"column_profile_id": "$n_find_the_column_profile.result"}`.
4. Click the step "Save the draft", pick `save_check_proposal` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `column_profile_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `DTQ-501` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-data-analytics/SCENARIOS.md`](../../../../demo-company-data-analytics/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: DTQ-501, every critical column covered, "Proposal: for the data owner, approve or change the checks proposed"; DTQ-502, every critical column covered, "Proposal: for the data owner, approve or change the checks proposed"; DTQ-503, MovementId history too short and ProductCode history too short and Quantity history too short, "Proposal: for the data owner, the history is too short for some checks: wait for more history before they are set"; DTQ-504, FinishedAt unsettled, "Proposal: for the data owner, set the threshold of a column whose history is unsettled, and approve or change the checks proposed".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a column profile the system does not hold (step 3), a message without one column profile id (step 2), a read that is not the column profile asked for or does not agree with itself (step 4). Nothing is saved in any of these. The data owner must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to switch a check on, are not its job.
- A message that carries its own account of the column profile is not compared with the read. Only the column profile's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one column profile saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the column profile and no reply was written. The sentence of step 6 says to read the drafts saved on the column profile.
