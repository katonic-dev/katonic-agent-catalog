# Device Compliance Exception List, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the compliance scan, a Tool step reads it with every measure the assets system works out, a Python Code step writes every row of the compliance exception list and every line of its Summary from the fields and sentences the system gives, the assets system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The assets system already does the whole of this job but the writing. One read of a compliance scan's review gives the scan as run and what the system worked out: the place, the devices the scan found, and one measure for each device, with its place, a standing in the words of the marks, a sentence and a source. Whether a device is encrypted and managed, when it last checked in, who keeps it, and who approved an exception until when are records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **The limits are the system's.** A check-in exactly 30 days before the scan is within, an end date exactly 90 days after the approval is allowed, and an exception that ends on the day of the scan still holds, each with the system's sentence.
- **An exception approved by the wrong person never counts**: it is marked exception not valid, and one that follows another is named to settle first.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the list leads to. The IT compliance lead decides each exception, the end-user computing engineer brings a device into compliance, and the IT manager decides where the rules hold nothing.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `compliance_scan_id`, or one message that names the compliance scan, for example "List the devices of compliance scan DCS-8301." | The message, with the form's field after it |
| 2 | Find the compliance scan | Code | [`code-step-1-find-the-compliance-scan.py.txt`](code-step-1-find-the-compliance-scan.py.txt), with the message | The compliance scan's id as text, such as DCS-8301. No id, or two different ones, stop the run |
| 3 | Read the compliance scan | Tool | `get_compliance_scan_review` (assets connection), arguments `{"compliance_scan_id": "$n_find_the_compliance_scan.result"}` | The compliance scan whole: the record as held and what the system worked out, with every measure |
| 4 | Build the list | Code | [`code-step-2-build-the-list.py.txt`](code-step-2-build-the-list.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the compliance scan's id, the rows, the proposal, the Summary and the author. It stops when the read is not the compliance scan asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_compliance_exception_list` (assets connection), arguments `{"compliance_scan_id": "$n_build_the_list.json.compliance_scan_id", "rows": "$n_build_the_list.json.rows", "proposal": "$n_build_the_list.json.proposal", "summary": "$n_build_the_list.json.summary", "drafted_by": "$n_build_the_list.json.drafted_by"}`: the compliance scan's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the IT compliance lead reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A compliance scan the system does not hold ends the run at step 3**, with the system's own words, which name the compliance scan and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Device Compliance Exception List (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-it/tools/make_workflow_files.py`](../../../../demo-company-it/tools/make_workflow_files.py) writes each code file from it and from [`device-compliance-exception-list.yaml`](../../../../demo-company-it/tools/workflows/device-compliance-exception-list.yaml), and [`test_workflow_steps_device_compliance_exception_list.py`](../../../../demo-company-it/tests/test_workflow_steps_device_compliance_exception_list.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when the assets system finishes the compliance scan of a place's shared devices, the arrival `compliance-scan` calls the workflow's webhook with the compliance scan's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the compliance scan, which is required. A run lists the devices of one compliance scan.

Step 2 takes the compliance scan's id by one pattern (`DCS-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "List the devices of compliance scan DCS-8301.", the form's field after its id (`compliance_scan_id: DCS-8301` or `compliance_scan_id DCS-8301`), the form as JSON text (`{"compliance_scan_id": "DCS-8301"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a place whose devices are in order, one by an exception of exactly 90 days and one in compliance again
- Company connected, devices out of compliance with no exception on file
- Company connected, an exception that has ended, and one that ends on the day of the scan
- Company connected, an exception approved by the wrong person, and one that runs 91 days
- Company connected, an exception that follows another for the same device, which the rules hold nothing for
- Company connected, a compliance scan the system does not hold

Left out, and why:

- Nothing connected, says so and lists nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to renew an exception, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can approve, renew or end an exception.
- Company connected, a follow-up question on an exception the wrong person approved, answered briefly. It needs a second message. The DVC-9207 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `compliance_scan_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the compliance scan", choose "Browse & pick a tool", pick the company's assets connection (imported from its OpenAPI file) and `get_compliance_scan_review`, and press Attach. Check that the arguments read `{"compliance_scan_id": "$n_find_the_compliance_scan.result"}`.
4. Click the step "Save the draft", pick `save_compliance_exception_list` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `compliance_scan_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `DCS-8301` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-it/SCENARIOS.md`](../../../../demo-company-it/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: DCS-8301, every device in order, "Proposal: for the IT compliance lead, every device is in order"; DCS-8302, DVC-9203 bring into compliance and DVC-9204 bring into compliance, "Proposal: for the end-user computing engineer, bring the devices marked into compliance, or ask for an exception"; DCS-8303, DVC-9205 exception ended, "Proposal: for the IT compliance lead, an exception has ended"; DCS-8304, DVC-9207 exception not valid and DVC-9208 exception not valid, "Proposal: for the IT compliance lead, an exception is not valid as it stands"; DCS-8305, DVC-9209 rules silent, "Proposal: for the IT manager, the rules do not cover an exception".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a compliance scan the system does not hold (step 3), a message without one compliance scan id (step 2), a read that is not the compliance scan asked for or does not agree with itself (step 4). Nothing is saved in any of these. The IT compliance lead must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to approve, renew or end an exception, are not its job.
- A message that carries its own account of the compliance scan is not compared with the read. Only the compliance scan's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one compliance scan saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the compliance scan and no reply was written. The sentence of step 6 says to read the drafts saved on the compliance scan.
