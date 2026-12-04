# Leaver Access and Asset Checklist, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the leaver record, a Tool step reads it with every measure the identity system works out, a Python Code step writes every row of the leaver checklist and every line of its Summary from the fields and sentences the system gives, the identity system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The identity system already does the whole of this job but the writing. One read of a leaver record's review gives the record as received and what the system worked out: the facts, the day devices are due back, and one measure for each item of the leaver, with a standing in the words of the marks, a sentence with the day the item is due or was done, and a source. The dates agree with HR's leaver records. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **An item not done after its day is marked overdue, never to do**: an account still enabled after the last working day, a device not returned within the 5 working days, a mailbox not yet under the line manager.
- **A service account the leaver owns is never left off.** The rules hold nothing on who owns it next, and it is named to settle first.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the checklist leads to. The identity administrator disables the accounts and moves the mailbox, the IT asset manager takes the devices and seats back, and the IT manager decides where the rules hold nothing.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `leaver_record_id`, or one message that names the leaver record, for example "List what is left to do for leaver record OFB-6201." | The message, with the form's field after it |
| 2 | Find the leaver record | Code | [`code-step-1-find-the-leaver-record.py.txt`](code-step-1-find-the-leaver-record.py.txt), with the message | The leaver record's id as text, such as OFB-6201. No id, or two different ones, stop the run |
| 3 | Read the leaver record | Tool | `get_leaver_record_review` (identity connection), arguments `{"leaver_record_id": "$n_find_the_leaver_record.result"}` | The leaver record whole: the record as held and what the system worked out, with every measure |
| 4 | Build the checklist | Code | [`code-step-2-build-the-checklist.py.txt`](code-step-2-build-the-checklist.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the leaver record's id, the rows, the proposal, the Summary and the author. It stops when the read is not the leaver record asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_leaver_checklist` (identity connection), arguments `{"leaver_record_id": "$n_build_the_checklist.json.leaver_record_id", "rows": "$n_build_the_checklist.json.rows", "proposal": "$n_build_the_checklist.json.proposal", "summary": "$n_build_the_checklist.json.summary", "drafted_by": "$n_build_the_checklist.json.drafted_by"}`: the leaver record's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the identity administrator reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A leaver record the system does not hold ends the run at step 3**, with the system's own words, which name the leaver record and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Leaver Access and Asset Checklist (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-it/tools/make_workflow_files.py`](../../../../demo-company-it/tools/make_workflow_files.py) writes each code file from it and from [`leaver-access-and-asset-checklist.yaml`](../../../../demo-company-it/tools/workflows/leaver-access-and-asset-checklist.yaml), and [`test_workflow_steps_leaver_access_and_asset_checklist.py`](../../../../demo-company-it/tests/test_workflow_steps_leaver_access_and_asset_checklist.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when HR's notice of a leaver arrives in the identity system, the arrival `leaver-notice` calls the workflow's webhook with the leaver record's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the leaver record, which is required. A run lists the items of one leaver record.

Step 2 takes the leaver record's id by one pattern (`OFB-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "List what is left to do for leaver record OFB-6201.", the form's field after its id (`leaver_record_id: OFB-6201` or `leaver_record_id OFB-6201`), the form as JSON text (`{"leaver_record_id": "OFB-6201"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a leaver who owns a service account, which the rules hold nothing for
- Company connected, a leaver gone ten days, with a tablet not returned
- Company connected, an account still enabled after the last working day
- Company connected, a leaver whose last working day is weeks ahead
- Company connected, the end of a fixed term, with no company device
- Company connected, every item done
- Company connected, a leaver record the system does not hold

Left out, and why:

- Nothing connected, says so and lists nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to disable the account, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can disable an account or tell anyone.
- Company connected, a follow-up question on an account still enabled, answered briefly. It needs a second message. The USR-3261 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `leaver_record_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the leaver record", choose "Browse & pick a tool", pick the company's identity connection (imported from its OpenAPI file) and `get_leaver_record_review`, and press Attach. Check that the arguments read `{"leaver_record_id": "$n_find_the_leaver_record.result"}`.
4. Click the step "Save the draft", pick `save_leaver_checklist` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `leaver_record_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `OFB-6201` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-it/SCENARIOS.md`](../../../../demo-company-it/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: OFB-6201, USR-3101 to do and SVA-402 rules silent and DVC-3101 to do and DVC-3101-2 to do and SEAT-1-3101 to do and SEAT-4-3101 to do and Mailbox to do, "Proposal: for the IT manager, the rules do not cover an item"; OFB-6202, DVC-3260-3 overdue and SEAT-1-3260 to do, "Proposal: for the identity administrator, act on the overdue items first"; OFB-6203, USR-3261 overdue and DVC-3261 to do and SEAT-1-3261 to do and Mailbox overdue, "Proposal: for the identity administrator, act on the overdue items first"; OFB-6204, USR-3214 to do and DVC-3214 to do and DVC-3214-2 to do and SEAT-1-3214 to do and Mailbox to do, "Proposal: for the identity administrator, the items to do by their dates"; OFB-6205, USR-3262 to do and SEAT-1-3262 to do and Mailbox to do, "Proposal: for the identity administrator, the items to do by their dates"; OFB-6206, every item done, "Proposal: for the identity administrator, every item done".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a leaver record the system does not hold (step 3), a message without one leaver record id (step 2), a read that is not the leaver record asked for or does not agree with itself (step 4). Nothing is saved in any of these. The identity administrator must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to disable an account, are not its job.
- A message that carries its own account of the leaver record is not compared with the read. Only the leaver record's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one leaver record saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the leaver record and no reply was written. The sentence of step 6 says to read the drafts saved on the leaver record.
