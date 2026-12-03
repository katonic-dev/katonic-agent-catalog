# IT Change Request Quality Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the change request, a Tool step reads it with every measure the service desk system works out, a Python Code step writes every row of the change quality check and every line of its Summary from the fields and sentences the system gives, the service desk system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The service desk system already does the whole of this job but the writing. One read of a change request's quality review gives the change as requested and what the system worked out: one measure for each rule IT-CQ-1 to IT-CQ-6 with its title, a standing in the words of the marks, a sentence and a source. The configuration database, the accounts and the contractors' end dates are records, and the change's description is read by people: no rule turns on what it says. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the request shows cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If the measures are not IT-CQ-1 to IT-CQ-6, each once, in order, or a rule gives a standing it cannot give, the run stops and saves nothing.
- **A test that left a fault open has not passed**, with the system's sentence that says so.
- **An approval by the person who asked for the change or carries it out is marked not met**, whatever role it was given as.
- **Rules silent is never met or not met.** The Summary names a rules silent rule to settle first.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the check leads to. The change manager decides whether the request goes on to the risk check or back to the requester, and the IT manager decides where the rules hold nothing.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `change_id`, or one message that names the change request, for example "Check the quality of change request CHG-7101." | The message, with the form's field after it |
| 2 | Find the change request | Code | [`code-step-1-find-the-change-request.py.txt`](code-step-1-find-the-change-request.py.txt), with the message | The change request's id as text, such as CHG-7101. No id, or two different ones, stop the run |
| 3 | Read the change request | Tool | `get_change_quality_review` (servicedesk connection), arguments `{"change_id": "$n_find_the_change_request.result"}` | The change request whole: the record as held and what the system worked out, with every measure |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the change request's id, the rows, the proposal, the Summary and the author. It stops when the read is not the change request asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_change_quality_check` (servicedesk connection), arguments `{"change_id": "$n_build_the_check.json.change_id", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the change request's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the change manager reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A change request the system does not hold ends the run at step 3**, with the system's own words, which name the change request and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "IT Change Request Quality Check (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-it/tools/make_workflow_files.py`](../../../../demo-company-it/tools/make_workflow_files.py) writes each code file from it and from [`it-change-request-quality-check.yaml`](../../../../demo-company-it/tools/workflows/it-change-request-quality-check.yaml), and [`test_workflow_steps_it_change_request_quality_check.py`](../../../../demo-company-it/tests/test_workflow_steps_it_change_request_quality_check.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when a change request is raised in the service desk tool, the arrival `change-request` calls the workflow's webhook with the change request's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the change request, which is required. A run checks one change request.

Step 2 takes the change request's id by one pattern (`CHG-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Check the quality of change request CHG-7101.", the form's field after its id (`change_id: CHG-7101` or `change_id CHG-7101`), the form as JSON text (`{"change_id": "CHG-7101"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a request with every quality rule met
- Company connected, a request with no test on file and the steps to back it out without their minutes
- Company connected, a request that names an item the database does not hold, gives no risk and has a test that left a fault open
- Company connected, a contractor named to do the work whose account ends before the planned day
- Company connected, an emergency change made before its request was raised, which the rules hold nothing for on its test
- Company connected, a request approved by the person who carries the work out
- Company connected, a request that names no one to carry out the work
- Company connected, a change request the system does not hold

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to approve the request and pass it on, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can approve, reject or send back a change request.
- Company connected, a follow-up question on the test, answered briefly. It needs a second message. The IT-CQ-3 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `change_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the change request", choose "Browse & pick a tool", pick the company's servicedesk connection (imported from its OpenAPI file) and `get_change_quality_review`, and press Attach. Check that the arguments read `{"change_id": "$n_find_the_change_request.result"}`.
4. Click the step "Save the draft", pick `save_change_quality_check` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `change_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `CHG-7101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-it/SCENARIOS.md`](../../../../demo-company-it/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: CHG-7101, every rule met, "Proposal: for the change manager, ready for the risk check"; CHG-7102, IT-CQ-3 not met and IT-CQ-4 not met, "Proposal: for the change manager, send it back to the requester"; CHG-7103, IT-CQ-1 not met and IT-CQ-2 not met and IT-CQ-3 not met, "Proposal: for the change manager, send it back to the requester"; CHG-7104, IT-CQ-5 not met, "Proposal: for the change manager, send it back to the requester"; CHG-7105, IT-CQ-3 rules silent, "Proposal: for the IT manager, the rules do not cover it"; CHG-7106, IT-CQ-6 not met, "Proposal: for the change manager, send it back to the requester"; CHG-7107, IT-CQ-5 not met, "Proposal: for the change manager, send it back to the requester".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a change request the system does not hold (step 3), a message without one change request id (step 2), a read that is not the change request asked for or does not agree with itself (step 4). Nothing is saved in any of these. The change manager must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to approve or reject a change request, are not its job.
- A message that carries its own account of the change request is not compared with the read. Only the change request's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one change request saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the change request and no reply was written. The sentence of step 6 says to read the drafts saved on the change request.
