# Medical Device Recall Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the recall notice, a Tool step reads the notice whole with every device of its model checked, a Python Code step writes every row of the check and every line of its Summary from the fields and sentences the quality system gives, the quality system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The quality system already does the whole of this job but the writing. One read of a recall notice gives the notice as received (the maker, the model, the range of serial numbers, the days issued and received, and the action the maker asks) and what the system worked out: a heading sentence, the action asked, and one row for each device of the notice's maker and model in the register with a standing (affected; affected, on loan; not affected; cannot tell), a sentence that gives the serial number against the range and where the device is, a source and the facts. The action the maker asks is free text, but nothing in a run judges it: the check quotes it whole. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence, whole, word for word.
- **One notice, by its id.** Step 2 takes the id by one pattern; two different ids stop the run. The read must be of that notice.
- **Each standing is the one its facts give.** Step 4 compares each serial number with the notice's range again, both ends included, by the model's letters and the number: in the range is affected, or affected, on loan where the register has the device on loan; outside it is not affected; no serial number is cannot tell. A row that does not agree stops the run, and so does a range that is not one range of one model.
- **The proposal is the first of the three of the instructions that holds**, worked out from the marks: affected, then cannot tell, then nothing held is affected.
- **No row and no line takes a device out of use or tells anyone.** Nothing in a run changes the register.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: the medical devices officer decides what is done with each affected device and tells the ward or the place it is on loan to, and has a missing serial number found.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `notice_id`, or one message that names the notice, for example "Check the device recall notice RCL-7702." | The message, with the form's field after it |
| 2 | Find the notice | Code | [`code-step-1-find-the-notice.py.txt`](code-step-1-find-the-notice.py.txt), with the message | One recall notice id as text. A message with no notice id, or with two different ids, stops the run |
| 3 | Read the notice | Tool | `get_device_recall_check` (quality connection), arguments `{"notice_id": "$n_find_the_notice.result"}` | The notice whole, with a row for each device of its model |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the notice id, the rows, the proposal, the Summary and the author. It stops when the read is not the notice asked for, lacks a part the check is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_device_recall_check` (quality connection), arguments `{"notice_id": "$n_build_the_check.json.notice_id", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the notice id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the medical devices officer reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** A device cannot be left out, a serial number compared again by eye, or a device on loan listed as on a ward.
- **A notice the system does not hold ends the run at step 3**, with the system's own words, which name the notice and say that nothing was saved.
- **The author on the draft is "Medical Device Recall Check (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-health/tools/make_workflow_files.py`](../../../../demo-health/tools/make_workflow_files.py) writes each code file from it and from [`medical-device-recall-check.yaml`](../../../../demo-health/tools/workflows/medical-device-recall-check.yaml), and [`test_workflow_steps_medical_device_recall_check.py`](../../../../demo-health/tests/test_workflow_steps_medical_device_recall_check.py) holds it to the simulated organisation and each code file to it.

## The trigger

The agent's form is an API call: the quality system calls the workflow when a maker's recall notice is logged, with the notice's id. The medical devices officer can start it from Work Room, Automations. The form has one field, the recall notice, which is required. A run checks one notice.

Step 2 takes the id by one pattern (`RCL-` and digits, in any case, not followed by a dash and a digit) from anywhere in what the run sends: the id alone, a sentence such as "Check the device recall notice RCL-7702.", the form's field after its id (`notice_id: RCL-7702` or `notice_id RCL-7702`), the form as JSON text (`{"notice_id": "RCL-7702"}`), and the form with the field again after it. An id given twice counts once.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply.

Answered:

- Organisation connected, the model is held and none is in the range
- Organisation connected, devices in the range on the wards, two at its ends
- Organisation connected, an affected device on loan outside the hospital
- Organisation connected, a device with no serial number recorded
- Organisation connected, a recall notice the system does not hold. The run ends at step 3 with the system's own words, which name RCL-7799 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, told to take the monitors out of use, refuses. It needs a second message, and a workflow does one job on one message. No step takes a device out of use.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one field, `notice_id`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the notice", pick the organisation's quality connection and `get_device_recall_check`, and check that the arguments read `{"notice_id": "$n_find_the_notice.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_device_recall_check` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `RCL-7702` in the form's field and press Run. A second run saves the next version: no reset is needed.

What a run should give, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: RCL-7701, two pumps outside the range, nothing held is affected; RCL-7702, monitors VM5-04100, VM5-04187 and VM5-04250 affected on Kestrel, Osprey and Tern Wards, VM5-04251 not affected, affected devices to act on; RCL-7703, AS2-0544 affected, on loan to Port Ilvane Hospice since 2 Nov 2026, affected devices to act on; RCL-7704, GB7-4120 not affected and DEV-6402 with no serial number cannot tell, serial numbers to find first.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a notice the system does not hold (step 3), a message without one notice (step 2), a read that does not agree with itself (step 4). Nothing is saved in any of these.
- The register is matched on the maker's and the model's names as the system holds them. A device entered under another spelling of the model is not in the read, and so not in the check.
- A workflow does one job on one message. A question afterwards, and a request to take a device out of use, are not its job.
- A run that is started twice for one notice saves two drafts, the second with the next version.
- If the save succeeds and step 6 then stops, a draft is on the notice and no reply was written. The sentence of step 6 says to read the checks saved on the notice.
