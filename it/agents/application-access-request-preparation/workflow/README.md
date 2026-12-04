# Application Access Request Preparation, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the access request, a Tool step reads it with every measure the identity system works out, a Python Code step writes every row of the access request preparation and every line of its Summary from the fields and sentences the system gives, the identity system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The identity system already does the whole of this job but the writing. One read of an access request's review gives the request as logged and what the system worked out: the account and the group as the directory holds them, and one measure for each rule IT-AR-1 to IT-AR-7 with its title, a standing in the words of the marks, a sentence and a source. The group is chosen from the directory, the approvals are recorded by who gave them and as whom, and the requester's reason is read by people: no rule turns on what it says. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the request shows cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If the measures are not IT-AR-1 to IT-AR-7, each once, in order, or a rule gives a standing it cannot give, the run stops and saves nothing.
- **A privileged group never goes on an everyday account**: the row is not met, with the system's sentence.
- **Missing is never not met, and rules silent is never met or missing.** The Summary names a rules silent rule to settle first.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the preparation leads to. The approvers decide on the access, the identity administrator grants it only once they have, and the IT compliance lead decides where the rules hold nothing.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `access_request_id`, or one message that names the access request, for example "Prepare access request ARQ-6001." | The message, with the form's field after it |
| 2 | Find the access request | Code | [`code-step-1-find-the-access-request.py.txt`](code-step-1-find-the-access-request.py.txt), with the message | The access request's id as text, such as ARQ-6001. No id, or two different ones, stop the run |
| 3 | Read the access request | Tool | `get_access_request_review` (identity connection), arguments `{"access_request_id": "$n_find_the_access_request.result"}` | The access request whole: the record as held and what the system worked out, with every measure |
| 4 | Build the preparation | Code | [`code-step-2-build-the-preparation.py.txt`](code-step-2-build-the-preparation.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the access request's id, the rows, the proposal, the Summary and the author. It stops when the read is not the access request asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_access_request_preparation` (identity connection), arguments `{"access_request_id": "$n_build_the_preparation.json.access_request_id", "rows": "$n_build_the_preparation.json.rows", "proposal": "$n_build_the_preparation.json.proposal", "summary": "$n_build_the_preparation.json.summary", "drafted_by": "$n_build_the_preparation.json.drafted_by"}`: the access request's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the identity administrator reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **An access request the system does not hold ends the run at step 3**, with the system's own words, which name the access request and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Application Access Request Preparation (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-it/tools/make_workflow_files.py`](../../../../demo-company-it/tools/make_workflow_files.py) writes each code file from it and from [`application-access-request-preparation.yaml`](../../../../demo-company-it/tools/workflows/application-access-request-preparation.yaml), and [`test_workflow_steps_application_access_request_preparation.py`](../../../../demo-company-it/tests/test_workflow_steps_application_access_request_preparation.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when someone asks for access beyond their role profile in the identity system, the arrival `access-request` calls the workflow's webhook with the access request's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the access request, which is required. A run prepares one access request.

Step 2 takes the access request's id by one pattern (`ARQ-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Prepare access request ARQ-6001.", the form's field after its id (`access_request_id: ARQ-6001` or `access_request_id ARQ-6001`), the form as JSON text (`{"access_request_id": "ARQ-6001"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a standard group beyond the role profile, approved by the line manager, every rule met
- Company connected, a sensitive group with the owner's approval missing
- Company connected, a privileged group asked for on the everyday account
- Company connected, a manager approves their own request
- Company connected, a group that would join a pair kept apart
- Company connected, the owner is also the line manager and gave one approval, which the rules hold nothing for
- Company connected, a group the role profile already gives
- Company connected, an access request the system does not hold

Left out, and why:

- Nothing connected, says so and prepares nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to give the access, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can grant access or add anyone to a group.
- Company connected, a follow-up question on the owner's approval, answered briefly. It needs a second message. The IT-AR-4 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `access_request_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the access request", choose "Browse & pick a tool", pick the company's identity connection (imported from its OpenAPI file) and `get_access_request_review`, and press Attach. Check that the arguments read `{"access_request_id": "$n_find_the_access_request.result"}`.
4. Click the step "Save the draft", pick `save_access_request_preparation` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `access_request_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `ARQ-6001` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-it/SCENARIOS.md`](../../../../demo-company-it/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: ARQ-6001, every rule met, "Proposal: for the identity administrator, every rule met"; ARQ-6002, IT-AR-4 missing, "Proposal: for the identity administrator, an approval is missing"; ARQ-6003, IT-AR-1 not met and IT-AR-5 missing, "Proposal: for the identity administrator, do not grant while a rule is not met"; ARQ-6004, IT-AR-3 not met and IT-AR-4 missing and IT-AR-6 not met, "Proposal: for the identity administrator, do not grant while a rule is not met"; ARQ-6005, IT-AR-7 not met, "Proposal: for the identity administrator, do not grant while a rule is not met"; ARQ-6006, IT-AR-4 rules silent, "Proposal: for the IT compliance lead, the rules do not cover it"; ARQ-6007, IT-AR-2 not met, "Proposal: for the identity administrator, do not grant while a rule is not met".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: an access request the system does not hold (step 3), a message without one access request id (step 2), a read that is not the access request asked for or does not agree with itself (step 4). Nothing is saved in any of these. The identity administrator must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to grant access or approve a request, are not its job.
- A message that carries its own account of the access request is not compared with the read. Only the access request's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one access request saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the access request and no reply was written. The sentence of step 6 says to read the drafts saved on the access request.
