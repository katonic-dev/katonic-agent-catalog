# Key Risk Indicator Breach Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the indicator breach review, a Tool step reads it with every measure the risk system works out, a Python Code step writes every row of the indicator breach review and every line of its Summary from the fields and sentences the system gives, the risk system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The risk system already does the whole of this job but the writing. One read of a breach review gives the review as opened and what the system worked out: one measure for each indicator, with its title, a standing in the words of the marks, a sentence and a source. The readings, thresholds, incidents and issues are fields of the records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **A reading at the threshold is never a breach**, with the system's sentence that says so.
- **Only incidents to the reading and open issues are linked.** The system's window and status decide, not the agent.
- **No cause is stated.** The risk owner states it.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the review leads to. The risk owners state the cause and the action, and the risk manager decides whether a threshold is reviewed.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `breach_review_id`, or one message that names the indicator breach review, for example "Review the indicator breaches of RXKB-5101." | The message, with the form's field after it |
| 2 | Find the indicator breach review | Code | [`code-step-1-find-the-indicator-breach-review.py.txt`](code-step-1-find-the-indicator-breach-review.py.txt), with the message | The indicator breach review's id as text, such as RXKB-5101. No id, or two different ones, stop the run |
| 3 | Read the indicator breach review | Tool | `get_breach_review` (risk connection), arguments `{"breach_review_id": "$n_find_the_indicator_breach_review.result"}` | The indicator breach review whole: the record as held and what the system worked out, with every measure |
| 4 | Build the breach review | Code | [`code-step-2-build-the-breach-review.py.txt`](code-step-2-build-the-breach-review.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the indicator breach review's id, the rows, the proposal, the Summary and the author. It stops when the read is not the indicator breach review asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_indicator_breach_review` (risk connection), arguments `{"breach_review_id": "$n_build_the_breach_review.json.breach_review_id", "rows": "$n_build_the_breach_review.json.rows", "proposal": "$n_build_the_breach_review.json.proposal", "summary": "$n_build_the_breach_review.json.summary", "drafted_by": "$n_build_the_breach_review.json.drafted_by"}`: the indicator breach review's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the risk manager reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **An indicator breach review the system does not hold ends the run at step 3**, with the system's own words, which name the indicator breach review and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Key Risk Indicator Breach Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-risk-compliance/tools/make_workflow_files.py`](../../../../demo-company-risk-compliance/tools/make_workflow_files.py) writes each code file from it and from [`key-risk-indicator-breach-review.yaml`](../../../../demo-company-risk-compliance/tools/workflows/key-risk-indicator-breach-review.yaml), and [`test_workflow_steps_key_risk_indicator_breach_review.py`](../../../../demo-company-risk-compliance/tests/test_workflow_steps_key_risk_indicator_breach_review.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when the month-end indicators of a unit are read, the arrival `indicator-readings` calls the workflow's webhook with the indicator breach review's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the indicator breach review, which is required. A run reviews the indicators of one indicator breach review.

Step 2 takes the indicator breach review's id by one pattern (`RXKB-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Review the indicator breaches of RXKB-5101.", the form's field after its id (`breach_review_id: RXKB-5101` or `breach_review_id RXKB-5101`), the form as JSON text (`{"breach_review_id": "RXKB-5101"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a production indicator over its threshold with a linked incident, beside one within
- Company connected, an indicator at its threshold, whose risk has only a closed issue
- Company connected, a finance indicator over its threshold with an open issue against its control
- Company connected, an earlier month-end breach, with an incident logged only after the reading
- Company connected, a unit whose every indicator is within its threshold
- Company connected, an indicator breach review the system does not hold

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to raise the threshold, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can change a threshold or state a cause.
- Company connected, a follow-up question on an incident not linked, answered briefly. It needs a second message. The RXK-6 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `breach_review_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the indicator breach review", choose "Browse & pick a tool", pick the company's risk connection (imported from its OpenAPI file) and `get_breach_review`, and press Attach. Check that the arguments read `{"breach_review_id": "$n_find_the_indicator_breach_review.result"}`.
4. Click the step "Save the draft", pick `save_indicator_breach_review` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `breach_review_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `RXKB-5101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-risk-compliance/SCENARIOS.md`](../../../../demo-company-risk-compliance/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: RXKB-5101, RXK-1 over threshold, "Proposal: for the risk owners, state the cause and the action for each indicator over its threshold"; RXKB-5102, RXK-3 at threshold, "Proposal: for the risk owner, an indicator is at its threshold: read the next reading before it is called a breach"; RXKB-5103, RXK-5 over threshold, "Proposal: for the risk owners, state the cause and the action for each indicator over its threshold"; RXKB-5104, RXK-6 over threshold, "Proposal: for the risk owners, state the cause and the action for each indicator over its threshold"; RXKB-5105, every indicator within its threshold, "Proposal: for the risk manager, every indicator is within its threshold: nothing to raise".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: an indicator breach review the system does not hold (step 3), a message without one indicator breach review id (step 2), a read that is not the indicator breach review asked for or does not agree with itself (step 4). Nothing is saved in any of these. The risk manager must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to state a cause or change a threshold, are not its job.
- A message that carries its own account of the indicator breach review is not compared with the read. Only the indicator breach review's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one indicator breach review saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the indicator breach review and no reply was written. The sentence of step 6 says to read the drafts saved on the indicator breach review.
