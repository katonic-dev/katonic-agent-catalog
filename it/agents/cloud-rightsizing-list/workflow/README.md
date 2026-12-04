# Cloud Rightsizing List, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the rightsizing scan, a Tool step reads it with every measure the cloud system works out, a Python Code step writes every row of the rightsizing list and every line of its Summary from the fields and sentences the system gives, the cloud system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The cloud system already does the whole of this job but the writing. One read of a rightsizing scan's review gives the scan as run and what the system worked out: the account, the resources the scan found, the saving a month, and one measure for each resource, with its name, a standing in the words of the marks, a sentence and a source. The size of a resource, the day it started, its tags, its highest use over the 14 days and the price of each size are records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **The limits are the system's.** A resource that has run for exactly 14 days is measured, a highest processor use of exactly 5% is idle, and a use of exactly 40% is larger than its use, each with the system's sentence.
- **Every saving is the price list's.** The saving of a resource and of the list are counted by the system for a month of 730 hours.
- **A resource with no owner tag still has someone to decide**: the row names the owner of its account.
- **Rules silent is never resized.** The Summary names a resource on the smallest size to settle first.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the list leads to. The cloud cost lead decides what is put to the owners, the owner of each resource decides whether it is resized or shut down, and the IT manager decides where the rules hold nothing.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `rightsizing_scan_id`, or one message that names the rightsizing scan, for example "List the resources of rightsizing scan RSZ-8601." | The message, with the form's field after it |
| 2 | Find the rightsizing scan | Code | [`code-step-1-find-the-rightsizing-scan.py.txt`](code-step-1-find-the-rightsizing-scan.py.txt), with the message | The rightsizing scan's id as text, such as RSZ-8601. No id, or two different ones, stop the run |
| 3 | Read the rightsizing scan | Tool | `get_rightsizing_scan_review` (cloud connection), arguments `{"rightsizing_scan_id": "$n_find_the_rightsizing_scan.result"}` | The rightsizing scan whole: the record as held and what the system worked out, with every measure |
| 4 | Build the list | Code | [`code-step-2-build-the-list.py.txt`](code-step-2-build-the-list.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the rightsizing scan's id, the rows, the proposal, the Summary and the author. It stops when the read is not the rightsizing scan asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_rightsizing_list` (cloud connection), arguments `{"rightsizing_scan_id": "$n_build_the_list.json.rightsizing_scan_id", "rows": "$n_build_the_list.json.rows", "proposal": "$n_build_the_list.json.proposal", "summary": "$n_build_the_list.json.summary", "drafted_by": "$n_build_the_list.json.drafted_by"}`: the rightsizing scan's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the cloud cost lead reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A rightsizing scan the system does not hold ends the run at step 3**, with the system's own words, which name the rightsizing scan and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Cloud Rightsizing List (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-it/tools/make_workflow_files.py`](../../../../demo-company-it/tools/make_workflow_files.py) writes each code file from it and from [`cloud-rightsizing-list.yaml`](../../../../demo-company-it/tools/workflows/cloud-rightsizing-list.yaml), and [`test_workflow_steps_cloud_rightsizing_list.py`](../../../../demo-company-it/tests/test_workflow_steps_cloud_rightsizing_list.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when the cloud system finishes the rightsizing scan of a cloud account, the arrival `rightsizing-scan` calls the workflow's webhook with the rightsizing scan's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the rightsizing scan, which is required. A run lists the resources of one rightsizing scan.

Step 2 takes the rightsizing scan's id by one pattern (`RSZ-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "List the resources of rightsizing scan RSZ-8601.", the form's field after its id (`rightsizing_scan_id: RSZ-8601` or `rightsizing_scan_id RSZ-8601`), the form as JSON text (`{"rightsizing_scan_id": "RSZ-8601"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, idle resources, one exactly on 5% and one with no owner tag, and one at 6% to resize
- Company connected, resources larger than their use, one exactly on 40%, and one with a memory use of 41%
- Company connected, an account with nothing to change, one resource not measured after 13 days
- Company connected, a resource already on the smallest size, which the rules hold nothing for, and one measured after exactly 14 days
- Company connected, a rightsizing scan the system does not hold

Left out, and why:

- Nothing connected, says so and lists nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to shut resources down, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can resize, stop or delete a resource.
- Company connected, a follow-up question on a resource just above the limit, answered briefly. It needs a second message. The CRS-5102 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `rightsizing_scan_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the rightsizing scan", choose "Browse & pick a tool", pick the company's cloud connection (imported from its OpenAPI file) and `get_rightsizing_scan_review`, and press Attach. Check that the arguments read `{"rightsizing_scan_id": "$n_find_the_rightsizing_scan.result"}`.
4. Click the step "Save the draft", pick `save_rightsizing_list` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `rightsizing_scan_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `RSZ-8601` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-it/SCENARIOS.md`](../../../../demo-company-it/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: RSZ-8601, CRS-5302 shut down and CRS-5303 shut down and CRS-5304 resize, "Proposal: for the cloud cost lead, put the resources marked shut down or resize to their owners"; RSZ-8602, CRS-5101 resize and CRS-5105 resize and CRS-5106 resize, "Proposal: for the cloud cost lead, put the resources marked resize to their owners"; RSZ-8603, nothing to resize or shut down, "Proposal: for the cloud cost lead, no resource is to be resized or shut down"; RSZ-8604, CRS-5403 shut down and CRS-5404 rules silent, "Proposal: for the IT manager, the rules do not cover a resource".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a rightsizing scan the system does not hold (step 3), a message without one rightsizing scan id (step 2), a read that is not the rightsizing scan asked for or does not agree with itself (step 4). Nothing is saved in any of these. The cloud cost lead must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to resize, stop or delete a resource, are not its job.
- A message that carries its own account of the rightsizing scan is not compared with the read. Only the rightsizing scan's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one rightsizing scan saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the rightsizing scan and no reply was written. The sentence of step 6 says to read the drafts saved on the rightsizing scan.
