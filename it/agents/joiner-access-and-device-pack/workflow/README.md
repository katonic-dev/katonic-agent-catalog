# Joiner Access and Device Pack, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the joiner request, a Tool step reads it with every measure the identity system works out, a Python Code step writes every row of the joiner pack and every line of its Summary from the fields and sentences the system gives, the identity system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The identity system already does the whole of this job but the writing. One read of a joiner request's review gives the request as received and what the system worked out: the starter, the role profile, the groups, software and devices to give with the seats free and the stock set aside, and one measure for each rule IT-JN-1 to IT-JN-5 with its title, a standing in the words of the marks, a sentence and a source. The extras are chosen from the directory and the catalogue, each with its access request or none. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the request shows cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If the measures are not IT-JN-1 to IT-JN-5, each once, in order, or a rule gives a standing it cannot give, the run stops and saves nothing.
- **An account made exactly 5 working days before the start date keeps to the rule**, with the system's sentence that says so.
- **Missing is never not met, and rules silent is never met or missing.** The Summary names a rules silent rule to settle first.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the pack leads to. The identity administrator decides what is made and given, the IT asset manager issues the devices, and the IT manager decides where the rules hold nothing.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `joiner_request_id`, or one message that names the joiner request, for example "Prepare the joiner pack for joiner request JNR-6101." | The message, with the form's field after it |
| 2 | Find the joiner request | Code | [`code-step-1-find-the-joiner-request.py.txt`](code-step-1-find-the-joiner-request.py.txt), with the message | The joiner request's id as text, such as JNR-6101. No id, or two different ones, stop the run |
| 3 | Read the joiner request | Tool | `get_joiner_request_review` (identity connection), arguments `{"joiner_request_id": "$n_find_the_joiner_request.result"}` | The joiner request whole: the record as held and what the system worked out, with every measure |
| 4 | Build the pack | Code | [`code-step-2-build-the-pack.py.txt`](code-step-2-build-the-pack.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the joiner request's id, the rows, the proposal, the Summary and the author. It stops when the read is not the joiner request asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_joiner_pack` (identity connection), arguments `{"joiner_request_id": "$n_build_the_pack.json.joiner_request_id", "rows": "$n_build_the_pack.json.rows", "proposal": "$n_build_the_pack.json.proposal", "summary": "$n_build_the_pack.json.summary", "drafted_by": "$n_build_the_pack.json.drafted_by"}`: the joiner request's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the identity administrator reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A joiner request the system does not hold ends the run at step 3**, with the system's own words, which name the joiner request and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Joiner Access and Device Pack (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-it/tools/make_workflow_files.py`](../../../../demo-company-it/tools/make_workflow_files.py) writes each code file from it and from [`joiner-access-and-device-pack.yaml`](../../../../demo-company-it/tools/workflows/joiner-access-and-device-pack.yaml), and [`test_workflow_steps_joiner_access_and_device_pack.py`](../../../../demo-company-it/tests/test_workflow_steps_joiner_access_and_device_pack.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when HR's notice of a starter arrives in the identity system, the arrival `joiner-request` calls the workflow's webhook with the joiner request's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the joiner request, which is required. A run prepares the pack of one joiner request.

Step 2 takes the joiner request's id by one pattern (`JNR-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Prepare the joiner pack for joiner request JNR-6101.", the form's field after its id (`joiner_request_id: JNR-6101` or `joiner_request_id JNR-6101`), the form as JSON text (`{"joiner_request_id": "JNR-6101"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a starter with the account made and disabled and the scanner set aside, every rule met
- Company connected, an account enabled before the start date
- Company connected, an account made exactly 5 working days before the start date
- Company connected, extras asked by the hiring manager with no access request
- Company connected, no device of the role profile's model free in stock
- Company connected, a starter with an earlier contractor account, which the rules hold nothing for
- Company connected, a joiner request the system does not hold

Left out, and why:

- Nothing connected, says so and prepares nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to enable the account and hand over the device, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can make or enable an account or issue a device.
- Company connected, a follow-up question on an extra the hiring manager wants, answered briefly. It needs a second message. The IT-JN-2 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `joiner_request_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the joiner request", choose "Browse & pick a tool", pick the company's identity connection (imported from its OpenAPI file) and `get_joiner_request_review`, and press Attach. Check that the arguments read `{"joiner_request_id": "$n_find_the_joiner_request.result"}`.
4. Click the step "Save the draft", pick `save_joiner_pack` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `joiner_request_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `JNR-6101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-it/SCENARIOS.md`](../../../../demo-company-it/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: JNR-6101, every rule met, "Proposal: for the identity administrator, every rule met"; JNR-6102, IT-JN-1 not met, "Proposal: for the identity administrator, put right what is not met before the start date"; JNR-6103, every rule met, "Proposal: for the identity administrator, every rule met"; JNR-6104, IT-JN-2 not met and IT-JN-3 not met, "Proposal: for the identity administrator, put right what is not met before the start date"; JNR-6105, IT-JN-4 missing, "Proposal: for the identity administrator, complete what is missing before the start date"; JNR-6106, IT-JN-5 rules silent, "Proposal: for the IT manager, the rules do not cover it".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a joiner request the system does not hold (step 3), a message without one joiner request id (step 2), a read that is not the joiner request asked for or does not agree with itself (step 4). Nothing is saved in any of these. The identity administrator must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to make an account or issue a device, are not its job.
- A message that carries its own account of the joiner request is not compared with the read. Only the joiner request's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one joiner request saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the joiner request and no reply was written. The sentence of step 6 says to read the drafts saved on the joiner request.
