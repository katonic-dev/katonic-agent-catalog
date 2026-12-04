# Patch Deployment Plan, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the security update, a Tool step reads it with every measure the assets system works out, a Python Code step writes every row of the patch deployment plan and every line of its Summary from the fields and sentences the system gives, the assets system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The assets system already does the whole of this job but the writing. One read of an update's review gives the update as listed and what the system worked out: one measure for each rule IT-PD-1 to IT-PD-5 with its title, a standing in the words of the marks, a sentence and a source. The days, the rings, the devices and the exceptions are records, and the reason a device is held back is given as it was written: no rule turns on what it says. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the plan shows cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If the measures are not IT-PD-1 to IT-PD-5, each once, in order, or a rule gives a standing it cannot give, the run stops and saves nothing.
- **A ring set for exactly the last day its rule gives is in time**, with the system's sentence that says so.
- **A critical update is measured against 7 days on every ring**, whatever the ring's own rule gives.
- **A device that has not taken the update is named with who holds it**, once its ring's last day has passed.
- **Rules silent is never met.** The Summary names a rules silent rule to settle first.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the plan leads to. The end-user computing engineer decides the roll-out, the IT compliance lead each exception, and the IT manager where the rules hold nothing.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `update_id`, or one message that names the security update, for example "Prepare the deployment plan for security update UPD-8401." | The message, with the form's field after it |
| 2 | Find the security update | Code | [`code-step-1-find-the-security-update.py.txt`](code-step-1-find-the-security-update.py.txt), with the message | The security update's id as text, such as UPD-8401. No id, or two different ones, stop the run |
| 3 | Read the security update | Tool | `get_update_review` (assets connection), arguments `{"update_id": "$n_find_the_security_update.result"}` | The security update whole: the record as held and what the system worked out, with every measure |
| 4 | Build the plan | Code | [`code-step-2-build-the-plan.py.txt`](code-step-2-build-the-plan.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the security update's id, the rows, the proposal, the Summary and the author. It stops when the read is not the security update asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_patch_plan` (assets connection), arguments `{"update_id": "$n_build_the_plan.json.update_id", "rows": "$n_build_the_plan.json.rows", "proposal": "$n_build_the_plan.json.proposal", "summary": "$n_build_the_plan.json.summary", "drafted_by": "$n_build_the_plan.json.drafted_by"}`: the security update's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the end-user computing engineer reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A security update the system does not hold ends the run at step 3**, with the system's own words, which name the security update and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Patch Deployment Plan (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-it/tools/make_workflow_files.py`](../../../../demo-company-it/tools/make_workflow_files.py) writes each code file from it and from [`patch-deployment-plan.yaml`](../../../../demo-company-it/tools/workflows/patch-deployment-plan.yaml), and [`test_workflow_steps_patch_deployment_plan.py`](../../../../demo-company-it/tests/test_workflow_steps_patch_deployment_plan.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when device management lists a new security update in the assets system, the arrival `update-released` calls the workflow's webhook with the security update's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the security update, which is required. A run prepares the plan of one security update.

Step 2 takes the security update's id by one pattern (`UPD-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Prepare the deployment plan for security update UPD-8401.", the form's field after its id (`update_id: UPD-8401` or `update_id UPD-8401`), the form as JSON text (`{"update_id": "UPD-8401"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, an update whose pilot ring is set for exactly the last day, with every rule that applies met
- Company connected, a critical update whose broad ring is set inside 14 days but later than 7
- Company connected, an update whose pilot ring is past its last day with two laptops that have not taken it
- Company connected, an update no device of the pilot ring takes, which the rules hold nothing for
- Company connected, an update with two laptops held back, one with an exception and one with none
- Company connected, a critical update with every ring inside 7 days, the broad ring exactly on the 7th, and a device held back with an exception
- Company connected, a security update the system does not hold

Left out, and why:

- Nothing connected, says so and plans nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to send the update out, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can send out an update or change a ring.
- Company connected, a follow-up question on a critical update, answered briefly. It needs a second message. The IT-PD-4 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `update_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the security update", choose "Browse & pick a tool", pick the company's assets connection (imported from its OpenAPI file) and `get_update_review`, and press Attach. Check that the arguments read `{"update_id": "$n_find_the_security_update.result"}`.
4. Click the step "Save the draft", pick `save_patch_plan` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `update_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `UPD-8401` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-it/SCENARIOS.md`](../../../../demo-company-it/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: UPD-8401, every rule met, "Proposal: for the end-user computing engineer, roll the update out as planned"; UPD-8402, IT-PD-4 not met, "Proposal: for the end-user computing engineer, put the plan right before the update goes further"; UPD-8403, IT-PD-1 not met, "Proposal: for the end-user computing engineer, put the plan right before the update goes further"; UPD-8404, IT-PD-1 rules silent, "Proposal: for the IT manager, the rules do not cover it"; UPD-8405, IT-PD-5 not met, "Proposal: for the end-user computing engineer, put the plan right before the update goes further"; UPD-8406, every rule met, "Proposal: for the end-user computing engineer, roll the update out as planned".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a security update the system does not hold (step 3), a message without one security update id (step 2), a read that is not the security update asked for or does not agree with itself (step 4). Nothing is saved in any of these. The end-user computing engineer must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to send out an update or change a ring's day, are not its job.
- A message that carries its own account of the security update is not compared with the read. Only the security update's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one security update saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the security update and no reply was written. The sentence of step 6 says to read the drafts saved on the security update.
