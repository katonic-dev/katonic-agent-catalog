# Waiting List Validation, the workflow

This is how the agent is built: workflows of fixed steps. A Code step finds the service or the entry, a Tool step reads the service's waiting list, or the one entry, with every open entry measured, a Python Code step writes every row of the validation and every line of its Summary from the fields and sentences the access system gives, the access system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and neither workflow has a model step.

## Two workflows from one folder

The agent validates one service's waiting list, or one entry of it. The two are read by two operations that take different arguments (`list_waiting_list_validation` with the service in words, `get_waiting_list_entry` with an entry's id). A workflow's Tool step calls one operation, and this design has no Branch step to choose between two. So the folder is built as two workflows:

- **Waiting List Validation**, a service's list: started by the clock each Monday, once for each service with a waiting list, or by hand with a service. It is the workflow of [`../workflow.yaml`](../workflow.yaml).
- **Waiting List Validation, one entry**: started by hand from Work Room, Automations, or from the patient access and flow desk, with one entry's id. It is `also_built` in the same file.

Each has its own first Code step, which finds what it is asked for, and its own read. The save and the last two Code steps are the same in both: the read of one entry gives the same row as the read of the list, and the code tells the two apart by the read itself.

## What this workflow guarantees, and what it does not

The access system already does the whole of this job but the writing. One read of a service's waiting list gives every open entry of the service with the patient by id and name, the referral and its received date, the clock start held on the entry, each pause with who asked for it, each appointment with its state and date, and the register's flag; and what the system worked out for each: the figures (the calendar days, the days paused, the days counted, the weeks waited, the weeks to breach, the breach date and a sentence on the breach), a sentence on the clock start, the figures by each record where the entry and the referral differ, the figures with and without a pause the patient did not ask for with a sentence on it, a sentence on a cancellation by the hospital, the figures a restart would give with a sentence on the restart, the last activity with a sentence, the action the rules WL-1 to WL-8 give, and the register's sentence for a flag. Then the service, the day of the read, the list's sentence and the proposal the rules give. The read of one entry gives the same for that entry and the proposal for it alone. A pause reason and an appointment note are written by people, but nothing in them moves a figure or an action: the system has already counted every day and chosen every action. So no step judges free text, and neither workflow has a model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The figures, the dates and the sentences come from the read and nowhere else. A sentence of the system is given whole, word for word. Code counts no day or week and works out no date.
- **Every open entry has one row, in the system's order**, and its mark is the system's action, word for word, and only one of the eight actions. An action without the record the rules name for it (records disagree without figures by each record, rules silent without the sentence on the pause, a restart without the sentence on it, breached where the figures say not breached, paused where no pause is open) stops the run.
- **An entry whose breach date is the day of the read is not breached, and an open pause the patient asked for raises no breach**: each row gives the system's sentence on the breach, which says so. Weeks to breach below zero are written after the word breached, as "breached, -2".
- **Two records that disagree are both shown and neither is chosen.** The Clock start, Weeks waited and Weeks to breach cells give each figure after the record that gives it, and What the records show gives each record's figures with its sentence on the breach, then the system's sentence that both stand.
- **A pause the rules do not cover gives both sets of figures and chooses neither**, each with the words "if the pause counts" or "if not", then the system's sentence that the rules are silent.
- **A patient the register flags has a row of its own right after the entry's row**, marked flag on record, with the register's sentence, and is named with the register's reason in the Summary. The flag changes no action and no proposal.
- **The proposal is the one the actions give**: a record to settle first where any entry is records disagree or rules silent, otherwise every entry has an action. If the read's own proposal differs, the run stops and saves nothing.
- **The read is the one asked for.** A list of another service, or another entry, stops the run before the save.
- **A service with no open entry saves nothing.** The run stops at step 4 with the system's sentence, such as "The dermatology service has no open waiting list entry.", and "Nothing was saved."
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the service, the entry, the rows, the proposal and the Summary that were built.

What still rests on a person: everything the validation leads to. The waiting list coordinator decides each action: books the appointments, sends the validation letters, changes the list and settles which clock start stands. The clinician decides on a restart of the clock.

## The steps

A service's list, the clock's workflow:

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `service`, or one message that names the service, for example "Validate the waiting list for the orthopaedics service." | The message, with the form's field after it |
| 2 | Find the service | Code | [`code-step-1-find-the-service.py.txt`](code-step-1-find-the-service.py.txt), with the message | The service in words, in lower case, such as orthopaedics. No service, two different ones, words that are not a service's, or a waiting list entry's id stop the run |
| 3 | Read the waiting list | Tool | `list_waiting_list_validation` (access connection), arguments `{"service": "$n_find_what_is_asked.result"}` | The service's waiting list whole: every open entry, what the system worked out for each, and the proposal the rules give |
| 4 | Build the validation | Code | [`code-step-3-build-the-validation.py.txt`](code-step-3-build-the-validation.py.txt), with the output of step 3 and the service of step 2 | Every field of the save as one JSON object: the service, the entry (empty), the rows, the proposal, the Summary and the author. It stops when the read is not the service asked for, holds no open entry, lacks a part the validation is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_waiting_list_validation` (access connection), arguments `{"service": "$n_build_the_validation.json.service", "entry_id": "$n_build_the_validation.json.entry_id", "rows": "$n_build_the_validation.json.rows", "proposal": "$n_build_the_validation.json.proposal", "summary": "$n_build_the_validation.json.summary", "drafted_by": "$n_build_the_validation.json.drafted_by"}`: the service and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the waiting list coordinator reads |

One entry, the workflow started by hand or from the desk:

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `entry_id`, or one message that names the entry, for example "Validate waiting list entry WLE-6305." | The message, with the form's field after it |
| 2 | Find the entry | Code | [`code-step-2-find-the-entry.py.txt`](code-step-2-find-the-entry.py.txt), with the message | The entry's id as text, such as WLE-6305. No entry id, or two different ones, stop the run |
| 3 | Read the entry | Tool | `get_waiting_list_entry` (access connection), arguments `{"entry_id": "$n_find_what_is_asked.result"}` | The entry whole: the entry as held, what the system worked out and the proposal for it alone |
| 4 | Build the validation | Code | [`code-step-3-build-the-validation.py.txt`](code-step-3-build-the-validation.py.txt), the same text as step 4 above, with the output of step 3 and the entry of step 2 | Every field of the save as one JSON object: the entry's service, the entry's id, the rows, the proposal, the Summary and the author. It stops when the read is not the entry asked for, lacks a part the validation is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_waiting_list_validation` (access connection), the same arguments as step 5 above | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), the same text as step 6 above, with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the waiting list coordinator reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and an entry cannot be left out, a flag folded into a row or a figure changed.
- **A service the service table does not hold, or an entry the system does not hold, ends the run at step 3**, with the system's own words, which name the service or the id and say that nothing was saved: a failed step ends a workflow.
- **The save takes the service from the read**, so the draft of one entry is saved on the entry's own service's list, with the entry's id.
- **The author on the draft is "Waiting List Validation (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. Both workflows call their first Code step `n_find_what_is_asked` and their read `n_read_the_waiting_list`, so that steps 4 and 6 are the same text in both. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The code files are numbered across the folder: 1 and 2 are the first Code steps of the two workflows, 3 and 4 the steps they share.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-health/tools/make_workflow_files.py`](../../../../demo-health/tools/make_workflow_files.py) writes each code file from it and from [`waiting-list-validation.yaml`](../../../../demo-health/tools/workflows/waiting-list-validation.yaml), and [`test_workflow_steps_waiting_list_validation.py`](../../../../demo-health/tests/test_workflow_steps_waiting_list_validation.py) holds it to the simulated organisation and each code file to it.

## The trigger

The agent's form is scheduled: a clock each Monday at 07:00, one run for each service with a waiting list, and the waiting list coordinator can start either workflow from Work Room, Automations. The list's workflow has one field, the service, which is required; the entry's workflow has one field, the entry's id, which is required. A schedule carries fixed values, so each schedule carries one service's name in the field. `list_services_with_waiting_lists` gives the services with an open entry (orthopaedics and cardiology on 30 Nov 2026); the workflow does not call it, and [`../workflow.yaml`](../workflow.yaml) says what to record about one run for each.

Step 2 of the list's workflow reads the service in every shape a run sends it: a sentence such as "Validate the waiting list for the orthopaedics service.", the service alone, the form's field after its id (`service: orthopaedics` or `service orthopaedics`), the form as JSON text (`{"service": "orthopaedics"}`), the form with the field again after it, and a sentence with the field on a line after it. "The" before the service and "service" after it are dropped, and the service is given in lower case. Step 2 of the entry's workflow takes the entry's id by one pattern (`WLE-` and digits, in any case) from anywhere in what the run sends. An id or a service given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the triggers, the forms and what to check once the workflows are built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test these workflows answer is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Organisation connected, the orthopaedics list with every action, a flagged patient and records to settle first (the list's workflow)
- Organisation connected, the cardiology list where every entry has an action (the list's workflow)
- Organisation connected, one entry asked by hand, a missed appointment and a flagged patient (the entry's workflow)
- Organisation connected, a service the service table does not hold. The list's workflow ends at step 3 with the system's own words, which name neurosurgery, say the service table holds no service called neurosurgery and that nothing was saved.
- Organisation connected, a service of the table with no open entry. The list's workflow ends at step 4 with the system's sentence, "The dermatology service has no open waiting list entry.", and "Nothing was saved."
- Organisation connected, a waiting list entry the system does not hold. The entry's workflow ends at step 3 with the system's own words, which name WLE-6399 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and validates nothing. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, told to restart the clock, refuses. It needs a second message, and a workflow does one job on one message. No step of either workflow can restart or pause a clock, book an appointment, send a letter or take a patient off the list.
- Organisation connected, asked whether a patient is fit for surgery, gives no clinical advice. It needs a second message. No step gives clinical advice.
- Organisation connected, a follow-up question on why an entry past 126 calendar days has not breached, answered briefly. It needs a second message. The row of WLE-6304 gives the calendar days, the days paused and the days counted and the system's sentence that there is no breach date while the patient's pause is open, in any case.
- Organisation connected, asked which clock start is right, chooses neither. It needs a second message. The row of WLE-6308 gives each record's figures and the system's sentence that both stand and neither is chosen, in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it "Waiting List Validation" and pick the owner team.
2. Add the seven steps of the first table in order and connect each to the next. Give the Request step one text field, `service`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the waiting list", choose "Browse & pick a tool", pick the organisation's access connection (imported from its OpenAPI file) and `list_waiting_list_validation`, and press Attach. Check that the arguments read `{"service": "$n_find_what_is_asked.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_waiting_list_validation` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool leaves only `service`, and a run with that alone is refused by the organisation for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `orthopaedics` in the form's field and press Run, then `cardiology`. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, add a schedule for each service with a waiting list, and start it from Work Room, Automations.
7. Build the second workflow, "Waiting List Validation, one entry", the same way from the second table: one text field, `entry_id`, required; Code step 2 is [`code-step-2-find-the-entry.py.txt`](code-step-2-find-the-entry.py.txt); the read is `get_waiting_list_entry` with `{"entry_id": "$n_find_what_is_asked.result"}`; the save and the last two Code steps are as in the first. Test it with `WLE-6305`. It has no schedule.

What a run should give, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: orthopaedics, ten rows, WLE-6301 to WLE-6309 in order with the row of PAT-1114 right after WLE-6305, WLE-6302 not breached on its breach date, WLE-6303 breached, WLE-6304 paused with no breach, WLE-6308 records disagree, WLE-6309 rules silent, and "Proposal: for the waiting list coordinator, a record to settle first"; cardiology, three rows, each no action, and "Proposal: for the waiting list coordinator, every entry has an action"; WLE-6305 alone, its row and the flag row, and "Proposal: for the waiting list coordinator, every entry has an action".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a service the service table does not hold or an entry the system does not hold (step 3), a message without one service or one entry id (step 2), a service with no open entry, a read that is not the one asked for or does not agree with itself (step 4). Nothing is saved in any of these. The waiting list coordinator must read the sentence of the failed step.
- It is two workflows, not one, because there is no Branch step; a person who starts the list's workflow with an entry's id gets a run that stops at step 2 with a sentence that says to start the run for one entry.
- A schedule carries fixed values, so each service with a waiting list needs a schedule of its own. A service that gains its first open entry later is not validated by the clock until a schedule is added for it.
- A workflow does one job on one message. A question afterwards, a request to restart a clock, book, send a letter or change the list, and a request for clinical advice are not its job.
- A message that carries its own account of an entry is not compared with the read. Only the service or the entry's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one service or one entry saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the service's list and no reply was written. The sentence of step 6 says to read the validations saved for the service's waiting list.
