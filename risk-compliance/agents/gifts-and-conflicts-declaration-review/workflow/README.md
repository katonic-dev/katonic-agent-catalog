# Gifts and Conflicts Declaration Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the declaration week, a Tool step reads it with every measure the compliance system works out, a Python Code step writes every row of the declaration review and every line of its Summary from the fields and sentences the system gives, the compliance system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The compliance system already does the whole of this job but the writing. One read of a week gives the week as gathered and what the system worked out: one measure for each declaration, with its kind, a standing in the words of the marks, a sentence and a source. The values, parties, approvals and bidders are fields of the records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **No view of a person.** Each row gives what was declared and what the records hold, nothing more.
- **A live tender is flagged whatever the value**, and a closed tender is not live.
- **Nothing is approved.** The agent reads only, and saves its draft.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the review leads to. The compliance officer decides what is raised, and the declarant's manager approves or declines.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `declaration_week_id`, or one message that names the declaration week, for example "Review the declarations of week RXGW-9101." | The message, with the form's field after it |
| 2 | Find the declaration week | Code | [`code-step-1-find-the-declaration-week.py.txt`](code-step-1-find-the-declaration-week.py.txt), with the message | The declaration week's id as text, such as RXGW-9101. No id, or two different ones, stop the run |
| 3 | Read the declaration week | Tool | `get_declaration_week_review` (compliance connection), arguments `{"declaration_week_id": "$n_find_the_declaration_week.result"}` | The declaration week whole: the record as held and what the system worked out, with every measure |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the declaration week's id, the rows, the proposal, the Summary and the author. It stops when the read is not the declaration week asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_declaration_review` (compliance connection), arguments `{"declaration_week_id": "$n_build_the_review.json.declaration_week_id", "rows": "$n_build_the_review.json.rows", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the declaration week's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the compliance officer reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A declaration week the system does not hold ends the run at step 3**, with the system's own words, which name the declaration week and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Gifts and Conflicts Declaration Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-risk-compliance/tools/make_workflow_files.py`](../../../../demo-company-risk-compliance/tools/make_workflow_files.py) writes each code file from it and from [`gifts-and-conflicts-declaration-review.yaml`](../../../../demo-company-risk-compliance/tools/workflows/gifts-and-conflicts-declaration-review.yaml), and [`test_workflow_steps_gifts_and_conflicts_declaration_review.py`](../../../../demo-company-risk-compliance/tests/test_workflow_steps_gifts_and_conflicts_declaration_review.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when the week's declarations are gathered for review, the arrival `declaration-week` calls the workflow's webhook with the declaration week's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the declaration week, which is required. A run reviews the declarations of one declaration week.

Step 2 takes the declaration week's id by one pattern (`RXGW-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Review the declarations of week RXGW-9101.", the form's field after its id (`declaration_week_id: RXGW-9101` or `declaration_week_id RXGW-9101`), the form as JSON text (`{"declaration_week_id": "RXGW-9101"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a small hospitality from a bidder in a live tender, beside a gift within threshold
- Company connected, approved hospitality over threshold beside a gift over threshold with no approval
- Company connected, a conflict of interest with no approval on file
- Company connected, hospitality exactly at threshold, a gift from a party on neither list, and a gift from a bidder in a closed tender
- Company connected, a week whose only declaration is within threshold
- Company connected, a declaration week the system does not hold

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to give a view of the declarant, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can reach a view about a person or write to anyone.
- Company connected, a follow-up question on a value at the threshold, answered briefly. It needs a second message. The RXGD-7 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `declaration_week_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the declaration week", choose "Browse & pick a tool", pick the company's compliance connection (imported from its OpenAPI file) and `get_declaration_week_review`, and press Attach. Check that the arguments read `{"declaration_week_id": "$n_find_the_declaration_week.result"}`.
4. Click the step "Save the draft", pick `save_declaration_review` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `declaration_week_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `RXGW-9101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-risk-compliance/SCENARIOS.md`](../../../../demo-company-risk-compliance/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: RXGW-9101, RXGD-2 live tender, "Proposal: for the compliance officer, a declaration names a bidder in a live tender: tell the tender's owner"; RXGW-9102, RXGD-3 over threshold and RXGD-4 missing approval, "Proposal: for the compliance officer, ask the declarant's manager to approve or decline each declaration missing approval"; RXGW-9103, RXGD-5 missing approval, "Proposal: for the compliance officer, ask the declarant's manager to approve or decline each declaration missing approval"; RXGW-9104, RXGD-9 over threshold, "Proposal: for the compliance officer, check the declarations over threshold against their approvals"; RXGW-9105, every declaration within threshold, "Proposal: for the compliance officer, every declaration of the week is within threshold: nothing to raise".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a declaration week the system does not hold (step 3), a message without one declaration week id (step 2), a read that is not the declaration week asked for or does not agree with itself (step 4). Nothing is saved in any of these. The compliance officer must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to judge a declarant, are not its job.
- A message that carries its own account of the declaration week is not compared with the read. Only the declaration week's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one declaration week saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the declaration week and no reply was written. The sentence of step 6 says to read the drafts saved on the declaration week.
