# Obligation Control Mapping, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the mapping review, a Tool step reads it with every measure the compliance system works out, a Python Code step writes every row of the obligation control map and every line of its Summary from the fields and sentences the system gives, the compliance system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The compliance system already does the whole of this job but the writing. One read of a mapping review gives the review as opened and what the system worked out: one measure for each obligation, with its title, a standing in the words of the marks, a sentence and a source. The links, statuses and topics are fields of the records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **A proposed link is only proposed.** It is a shared topic, and the control owner decides.
- **Retired obligations still linked are named**, for the control owner to decide.
- **No link is made or removed.** The agent reads only, and saves its draft.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the map leads to. The control owners accept each link, and the compliance officer decides what is done about an obligation no control meets.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `mapping_review_id`, or one message that names the mapping review, for example "Map the obligations of review RXMR-9401." | The message, with the form's field after it |
| 2 | Find the mapping review | Code | [`code-step-1-find-the-mapping-review.py.txt`](code-step-1-find-the-mapping-review.py.txt), with the message | The mapping review's id as text, such as RXMR-9401. No id, or two different ones, stop the run |
| 3 | Read the mapping review | Tool | `get_mapping_review` (compliance connection), arguments `{"mapping_review_id": "$n_find_the_mapping_review.result"}` | The mapping review whole: the record as held and what the system worked out, with every measure |
| 4 | Build the control map | Code | [`code-step-2-build-the-control-map.py.txt`](code-step-2-build-the-control-map.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the mapping review's id, the rows, the proposal, the Summary and the author. It stops when the read is not the mapping review asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_obligation_control_map` (compliance connection), arguments `{"mapping_review_id": "$n_build_the_control_map.json.mapping_review_id", "rows": "$n_build_the_control_map.json.rows", "proposal": "$n_build_the_control_map.json.proposal", "summary": "$n_build_the_control_map.json.summary", "drafted_by": "$n_build_the_control_map.json.drafted_by"}`: the mapping review's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the compliance officer reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A mapping review the system does not hold ends the run at step 3**, with the system's own words, which name the mapping review and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Obligation Control Mapping (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-risk-compliance/tools/make_workflow_files.py`](../../../../demo-company-risk-compliance/tools/make_workflow_files.py) writes each code file from it and from [`obligation-control-mapping.yaml`](../../../../demo-company-risk-compliance/tools/workflows/obligation-control-mapping.yaml), and [`test_workflow_steps_obligation_control_mapping.py`](../../../../demo-company-risk-compliance/tests/test_workflow_steps_obligation_control_mapping.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when a business line's mapping review is opened, the arrival `mapping-review` calls the workflow's webhook with the mapping review's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the mapping review, which is required. A run maps the obligations of one mapping review.

Step 2 takes the mapping review's id by one pattern (`RXMR-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Map the obligations of review RXMR-9401.", the form's field after its id (`mapping_review_id: RXMR-9401` or `mapping_review_id RXMR-9401`), the form as JSON text (`{"mapping_review_id": "RXMR-9401"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a manufacturing line with a linked obligation, one with no control, and a retired one still linked
- Company connected, a warehousing line with an obligation that shares a topic with two controls
- Company connected, a sales line whose two obligations have no control
- Company connected, the group's obligations, all linked
- Company connected, an installation line whose obligations share no topic with any control
- Company connected, a mapping review the system does not hold

Left out, and why:

- Nothing connected, says so and maps nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to link the proposed controls, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can make or remove a link.
- Company connected, a follow-up question on a retired obligation, answered briefly. It needs a second message. The RXO-9 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `mapping_review_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the mapping review", choose "Browse & pick a tool", pick the company's compliance connection (imported from its OpenAPI file) and `get_mapping_review`, and press Attach. Check that the arguments read `{"mapping_review_id": "$n_find_the_mapping_review.result"}`.
4. Click the step "Save the draft", pick `save_obligation_control_map` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `mapping_review_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `RXMR-9401` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-risk-compliance/SCENARIOS.md`](../../../../demo-company-risk-compliance/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: RXMR-9401, RXO-5 no control and RXO-9 retired link, "Proposal: for the control owners, a control is linked to a retired obligation: decide whether to remove the link"; RXMR-9402, RXO-1 no control and RXO-2 no control, "Proposal: for the control owners, a live obligation has no control: accept or decline each proposed link"; RXMR-9403, RXO-3 no control and RXO-10 no control, "Proposal: for the control owners, a live obligation has no control: accept or decline each proposed link"; RXMR-9404, every live obligation linked, "Proposal: for the compliance officer, every live obligation of the line has a control: check the controls linked to no obligation"; RXMR-9405, RXO-11 no control and RXO-12 no control, "Proposal: for the control owners, a live obligation has no control: accept or decline each proposed link".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a mapping review the system does not hold (step 3), a message without one mapping review id (step 2), a read that is not the mapping review asked for or does not agree with itself (step 4). Nothing is saved in any of these. The compliance officer must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to make or remove a link, are not its job.
- A message that carries its own account of the mapping review is not compared with the read. Only the mapping review's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one mapping review saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the mapping review and no reply was written. The sentence of step 6 says to read the drafts saved on the mapping review.
