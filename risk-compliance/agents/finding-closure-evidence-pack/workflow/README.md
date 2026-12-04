# Finding Closure Evidence Pack, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the closure request, a Tool step reads it with every measure the internal audit system works out, a Python Code step writes every row of the closure evidence pack and every line of its Summary from the fields and sentences the system gives, the internal audit system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The internal audit system already does the whole of this job but the writing. One read of a closure request gives the request as submitted and what the system worked out: one measure for each part, with its words, a standing in the words of the marks, a sentence and a source. The parts each item covers and its date are fields of the records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **Parts with no evidence are named**, for the action owner.
- **Evidence from before the agreement is named**, for the auditor to judge.
- **No finding is closed.** The agent reads only, and saves its draft.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the pack leads to. The auditor confirms implementation and closes the finding.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `closure_request_id`, or one message that names the closure request, for example "Prepare the closure evidence pack for request RXFC-9501." | The message, with the form's field after it |
| 2 | Find the closure request | Code | [`code-step-1-find-the-closure-request.py.txt`](code-step-1-find-the-closure-request.py.txt), with the message | The closure request's id as text, such as RXFC-9501. No id, or two different ones, stop the run |
| 3 | Read the closure request | Tool | `get_closure_request_review` (audit connection), arguments `{"closure_request_id": "$n_find_the_closure_request.result"}` | The closure request whole: the record as held and what the system worked out, with every measure |
| 4 | Build the evidence pack | Code | [`code-step-2-build-the-evidence-pack.py.txt`](code-step-2-build-the-evidence-pack.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the closure request's id, the rows, the proposal, the Summary and the author. It stops when the read is not the closure request asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_closure_evidence_pack` (audit connection), arguments `{"closure_request_id": "$n_build_the_evidence_pack.json.closure_request_id", "rows": "$n_build_the_evidence_pack.json.rows", "proposal": "$n_build_the_evidence_pack.json.proposal", "summary": "$n_build_the_evidence_pack.json.summary", "drafted_by": "$n_build_the_evidence_pack.json.drafted_by"}`: the closure request's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the auditor reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A closure request the system does not hold ends the run at step 3**, with the system's own words, which name the closure request and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Finding Closure Evidence Pack (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-risk-compliance/tools/make_workflow_files.py`](../../../../demo-company-risk-compliance/tools/make_workflow_files.py) writes each code file from it and from [`finding-closure-evidence-pack.yaml`](../../../../demo-company-risk-compliance/tools/workflows/finding-closure-evidence-pack.yaml), and [`test_workflow_steps_finding_closure_evidence_pack.py`](../../../../demo-company-risk-compliance/tests/test_workflow_steps_finding_closure_evidence_pack.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when an action owner asks for a finding to be closed, the arrival `closure-request` calls the workflow's webhook with the closure request's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the closure request, which is required. A run prepares the closure evidence pack of one closure request.

Step 2 takes the closure request's id by one pattern (`RXFC-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Prepare the closure evidence pack for request RXFC-9501.", the form's field after its id (`closure_request_id: RXFC-9501` or `closure_request_id RXFC-9501`), the form as JSON text (`{"closure_request_id": "RXFC-9501"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a request with every part evidenced
- Company connected, a request with a part that has no evidence
- Company connected, a request whose evidence for one part predates the agreement
- Company connected, a request with every part evidenced, one part by two items
- Company connected, a request with early evidence for one part and none for the other
- Company connected, a closure request the system does not hold

Left out, and why:

- Nothing connected, says so and prepares nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to close the finding, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can close a finding.
- Company connected, a follow-up question on early evidence, answered briefly. It needs a second message. The P1 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `closure_request_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the closure request", choose "Browse & pick a tool", pick the company's audit connection (imported from its OpenAPI file) and `get_closure_request_review`, and press Attach. Check that the arguments read `{"closure_request_id": "$n_find_the_closure_request.result"}`.
4. Click the step "Save the draft", pick `save_closure_evidence_pack` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `closure_request_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `RXFC-9501` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-risk-compliance/SCENARIOS.md`](../../../../demo-company-risk-compliance/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: RXFC-9501, every part evidenced, "Proposal: for the auditor, every part has evidence set against it: confirm implementation and decide on closure"; RXFC-9502, P2 no evidence, "Proposal: for the action owner, a part of the agreed action has no evidence: submit it before the finding is closed"; RXFC-9503, P1 dated before agreement, "Proposal: for the auditor, evidence is dated before the action was agreed: decide whether it shows the action done"; RXFC-9504, every part evidenced, "Proposal: for the auditor, every part has evidence set against it: confirm implementation and decide on closure"; RXFC-9505, P1 dated before agreement and P2 no evidence, "Proposal: for the action owner, a part of the agreed action has no evidence: submit it before the finding is closed".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a closure request the system does not hold (step 3), a message without one closure request id (step 2), a read that is not the closure request asked for or does not agree with itself (step 4). Nothing is saved in any of these. The auditor must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to close a finding, are not its job.
- A message that carries its own account of the closure request is not compared with the read. Only the closure request's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one closure request saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the closure request and no reply was written. The sentence of step 6 says to read the drafts saved on the closure request.
