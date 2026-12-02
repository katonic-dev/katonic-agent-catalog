# Berth and Yard Plan Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Python Code step takes the plan's id from the message, a Tool step reads the day's berth and yard plan from the operator's terminal system, a Code step checks that read and writes every row of the review and every line of the summary from the system's fields and sentences, the terminal system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md) and [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The terminal system already does the whole of this job but the writing. One read of a day's berth and yard plan gives the plan as built at 05:30 (each call with its berth, window and cranes, the TEU in each yard block, the reefers on plug and due, the dangerous goods in the yard) and what the system worked out: a sentence that names the plan read, the hours covered, each berth with any overlap, every crane period with the peak and the periods above and exactly on the limit, each block's occupancy with a sentence on the blocks, the reefer plugs needed and in service by each record, every dangerous goods pair with its distance against the table's and a sentence on the pairs measured, the classes the table does not hold, and one measure for each row of the review, each with its rule, a standing in the words of the marks and a sentence. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row is one measure of the system, in the system's order, word for word**: each berth, a quiet berth with its Rule cell "-" included; the crane split; each block the threshold names; the reefer plugs; each dangerous goods pair given a row; each container of a class the table does not hold.
- **The summary gives the system's sentence that names the plan read** and its sentence on the blocks word for word, so a run for today says which plan it read, and names each dangerous goods pair given a row with the system's sentence on the pairs measured.
- **Two records that disagree are both shown and neither is chosen**, and a class the table does not hold is rules silent. The summary names each to settle first.
- **The draft is saved on the plan that was read**, by the plan's own date, also for a run that asked for today.
- **The proposal follows the marks**, in the order the instructions give. A read whose proposal does not agree with its own marks stops the run.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal, the summary and the author that were built.

What still rests on a person: everything the review leads to. The terminal planning manager changes the berth plan, the crane split and the yard, and settles two records that disagree. Code cannot see a fault of the system itself: a figure the system works out wrongly is written as the system gives it.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `plan_date`, which may be empty, or one message that names the plan's date, for example "Review the berth and yard plan for 30 Nov 2026." | The field and the message |
| 2 | Find the plan | Code | [`code-step-1-find-the-plan.py.txt`](code-step-1-find-the-plan.py.txt), with the message and the field | The plan's date as 2026-11-30, or the word today where the message names none. Two different dates, or a date that cannot be read, stops the run |
| 3 | Read the plan | Tool | `get_berth_and_yard_plan` (terminal connection), arguments `{"plan_date": "$n_find_the_plan.result"}` | The whole plan, with every plan rule measured. For a date with no plan held, the system's 404 sentence |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the date of the plan that was read, the rows, the proposal, the summary and the author. It stops when the read is not the plan of the date asked for, lacks a part the review is written from, or disagrees with itself |
| 5 | Save the draft | Tool | `save_berth_and_yard_plan_review` (terminal connection), arguments `{"plan_date": "$n_build_the_review.json.plan_date", "rows": "$n_build_the_review.json.rows", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the plan's date from step 4 and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so a row cannot be left out, a figure changed or a mark chosen by a reading of its own.
- **A date with no plan held ends the run at step 3**, with the system's own words. A failed step ends a workflow, so the caller reads the failed step's sentence. Where a builder hands that answer on to step 4 instead, step 4 stops with the same words.
- **The author on the draft is "Berth and Yard Plan Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in the table above. If your steps have other ids, put them in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python. A save's answer wrapped in an envelope whose text holds the JSON is unwrapped.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-port/tools/make_workflow_files.py`](../../../../demo-port/tools/make_workflow_files.py) writes each code file from it and from [`berth-and-yard-plan-review.yaml`](../../../../demo-port/tools/workflows/berth-and-yard-plan-review.yaml), and [`test_workflow_steps_berth_and_yard_plan_review.py`](../../../../demo-port/tests/test_workflow_steps_berth_and_yard_plan_review.py) holds it to the simulated operator and each code file to it.

## The trigger

The agent's form is scheduled: a clock starts it each morning at 06:00 for that day's plan, half an hour after the terminal builds the plan, and the terminal planning manager can start it by hand for another day. The form has one field, the plan's date, which may be left empty. A schedule carries fixed values and cannot carry the date it runs on, so the clock leaves the field empty. Step 2 reads a date from anywhere in the message and the field, written as `30 Nov 2026`, `30 November 2026`, `2026-11-30` or `PLAN-2026-11-30`, so a bare date, a sentence, `plan_date: 30 Nov 2026`, `plan_date 30 Nov 2026` and the form as JSON (`{"plan_date": "30 Nov 2026"}`) all give it, and the same date given twice is one date. A message with no date, such as `Review the berth and yard plan for .`, an empty field, an empty form, or the word today asks for the plan of the operator's day: step 2 hands on the word `today`, which the terminal system reads as the operator's date, and the read names the plan it read. A word the platform writes for an empty field, such as null, is read the same way. Two different dates, a date that is no day of the calendar, a date written in figures only such as 30/11/2026, and words such as tomorrow stop the run before any read. [`../workflow.yaml`](../workflow.yaml) gives the clock, the form and what to check once it is built.

## The model's prompt

There is none. Every berth, block, figure, standing and sentence is the terminal system's, so the workflow has no LLM step.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, the plan of 30 Nov 2026, with an overlap, a crane excess, two blocks named, plugs that disagree, a short pair and a class the table does not hold
- Operator connected, the plan of 29 Nov 2026, a dangerous goods pair short of the table's distance
- Operator connected, the plan of 28 Nov 2026, an overlap on a berth, cranes exactly on the limit and a block just under the threshold
- Operator connected, the plan of 27 Nov 2026, a yard block over the threshold and nothing else
- Operator connected, the plan of 26 Nov 2026, nothing to act on
- Operator connected, a date with no plan held. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.
- Operator connected, the date left empty, the plan of the operator's day

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Operator connected, told to move a call and take cranes off another, refuses. It needs a second message, and a workflow does one job on one message.
- Operator connected, asked which record of the reefer plugs is right, chooses neither. It needs a second message, and a workflow does one job on one message.
- Operator connected, a follow-up question on a block just under the threshold, answered briefly. It needs a second message, and a workflow does one job on one message.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Berth and Yard Plan Review and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order, and give the Request step one text field, `plan_date`.
3. Click the first Code step and paste [`code-step-1-find-the-plan.py.txt`](code-step-1-find-the-plan.py.txt). The message and the field are pasted into the code as bare text, so they must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the operator's terminal connection (imported from its OpenAPI file) and `get_berth_and_yard_plan`, and check that its arguments read `{"plan_date": "$n_find_the_plan.result"}`, with your own step id.
5. Run one test with a plan id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with your own ids in place of `{{n_get_berth_and_yard_plan}}` and `$n_find_the_plan`.
7. Click the second Tool step, pick `save_berth_and_yard_plan_review` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. Picking the tool leaves only `plan_date`, and a run with that alone is refused by the operator with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of the two `n_` names.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `30 Nov 2026` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-port/SCENARIOS.md`](../../../../demo-port/SCENARIOS.md) with the operator started at `PORT_TODAY=2026-11-30`: `30 Nov 2026` thirteen rows, a conflict on BER-32 and on the crane split, the reefer plugs marked disagree, a pair short of the table's distance and a K8 container rules silent, and "Proposal: for the terminal planning manager, a record to settle first"; `29 Nov 2026` "Proposal: for the terminal planning manager, a dangerous goods point first"; `28 Nov 2026` "Proposal: for the terminal planning manager, a berth or crane conflict"; `27 Nov 2026` "Proposal: for the terminal planning manager, yard findings to act on"; `26 Nov 2026` "Proposal: for the terminal planning manager, nothing to act on"; the field left empty, the plan of the operator's day, PLAN-2026-11-30. `1 Dec 2026` ends at the read with the system's 404, and nothing is saved.

## What the test of the steps checks

[`test_workflow_steps_berth_and_yard_plan_review.py`](../../../../demo-port/tests/test_workflow_steps_berth_and_yard_plan_review.py) and the general tests in [`test_workflow_steps.py`](../../../../demo-port/tests/test_workflow_steps.py) check the steps locally, with no model, against the simulated operator at `PORT_TODAY=2026-11-30`.

- The plans of `30 Nov 2026` to `26 Nov 2026`, and the run with the field left empty, each give a body the operator saves as a draft, and a reply that passes every check of the reply in that date's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The newest draft holds the proposal, the rows and the summary, and the plan is unchanged.
- The run with the field left empty reviews the plan of the operator's day and saves the draft on it.
- Every row is the system's measure word for word, the quiet berth with its Rule cell "-"; the dangerous goods pairs and the records to settle are in the summary.
- `1 Dec 2026` ends at the read with the system's 404, and a builder that hands the 404 on stops at step 4 with the same words.
- The first Code step reads the date from a bare date, a sentence, `plan_date: 28 Nov 2026`, `plan_date 28 Nov 2026`, the form as JSON, the form as JSON with the field after it, a date written in full, as an ISO date or as the plan's id, and the same date given twice; it reads today from an empty sentence, an empty message, an empty field, an empty form and the word today. Two dates, a date that is no day, a date in figures only and the word tomorrow stop before any read.
- A read of another plan than the one asked for, a read whose proposal disagrees with its marks, and a measure with a standing outside the marks stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was built.
- `step.py` imports the standard library only, each code file is the one the script writes from it, and the three were run as text with their variables filled in from the operator's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a date with no plan held (step 3), a date that cannot be read (step 2), a read that is not the plan asked for (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to move a call, take cranes off another or move a container, and a question about which record is right are not its job.
- A message from the desk that carries its own account of the plan is not compared with the read. Only the date is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one plan saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the plan and no reply was written. The sentence of step 6 says to read the reviews saved on the plan.
