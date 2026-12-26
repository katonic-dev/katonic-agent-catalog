# Credentialing and Privileges Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the credentialing file, a Tool step reads the file's check whole, a Python Code step writes every row of the check and every line of its Summary from the fields and sentences the quality system gives, the quality system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The quality system already does the whole of this job but the writing. One read of a credentialing file's check gives the file as held (the practitioner, the request, the privileges asked by procedure code, the day it was received, its state, the registration with each record of it, the indemnity, the training, the logbook, the qualifications, the references and the supervisor named) and what the system worked out: the day of the check, the end of the 90-day window, the first day the logbook counts, the practitioner and any supervisor from the register, their grants in the privileges register with whether each is held today, one measure for each requirement in order (the first giving the privileges asked and the request) with the rule, a standing in the words of the marks (met, not met, missing, within 90 days, recorded, not a privilege, does not apply, disagree, rules silent), a sentence, a source and the facts, the items within 90 days and the proposal the rules give. Every sentence is the system's, written from the file's fields; none is free text a person wrote that must be judged, so the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the file shows is the system's sentence for the measure, whole, word for word, with its dates, counts, names and ids. The Requirement, the Rule and the Source are the system's, and the mark is the system's standing, word for word. Code works out no expiry, no window, no count of days and no count or difference of cases.
- **The rows are the system's measures, in its order**: the privileges asked, the registration, the indemnity, the three training certificates, the case numbers for each privilege asked, each qualification held (or the one row that says none is held), the supervised period and the references. If the measures are not of those rules in that order, the run stops and saves nothing.
- **Each standing is held to the facts beside it.** A registration, cover or certificate is not met only where the system says it is not in date, within 90 days only where it says the expiry falls in the window, and met otherwise; case numbers are met only where the difference is nought or more. So a certificate that expires on the day of the check, an expiry on the 91st day and a count equal to the minimum keep the system's mark and its sentence that says so. If a standing does not agree with its facts, the run stops.
- **The first row gives the request and what the privileges register shows** for each privilege asked, as the system's sentence does: granted to its last day, or not granted. If the sentence does not agree with the grants in the read, the run stops.
- **An item within 90 days does not count against the request.** The rows marked within 90 days are the items the read lists as within 90 days, each sentence gives the expiry and says the mark does not count, and the Summary names each item with its expiry on a line of its own.
- **A qualification is never read as a privilege.** Each qualification held is a row marked not a privilege with the system's sentence that no privilege was asked or granted for it; with none held the row is marked does not apply. Nothing adds it to the privileges asked.
- **Two records that disagree are both shown and neither is chosen.** A row marked disagree gives the system's sentence with each expiry after the record that gives it, and says that neither is chosen; the Summary names the records to settle first. A sentence marked disagree that does not say so stops the run.
- **Where the rules are silent the row is never met or not met**: it gives the system's sentence, and the Summary names it for the medical staffing officer.
- **A supervised period is met only under a supervisor who holds each privilege asked today** in the privileges register, as the read gives it. For a renewal the supervised period and the references do not apply, and for a first request they apply; anything else stops the run.
- **The proposal is the first of the five of the instructions that holds**, worked out from the marks of the rows. If the read's own proposal differs, the run stops and saves nothing.
- **No row and no line grants, refuses, renews or limits a privilege.** Nothing in a run changes the file or the privileges register.
- **A file whose decision the chair has recorded ends the run at step 4**, with the system's sentence that says what was decided, by whom and when. Nothing is saved.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the check leads to. The credentials committee decides privileges. The medical staffing officer prepares the file, asks the practitioner for any document to send, settles two records that disagree and decides how a file goes on where the rules are silent.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `file_id`, or one message that names the file, for example "Check credentialing file CRD-9301." | The message, with the form's field after it |
| 2 | Find the file | Code | [`code-step-1-find-the-file.py.txt`](code-step-1-find-the-file.py.txt), with the message | The file's id as text, such as CRD-9301. No file id, or two different ones, stop the run |
| 3 | Read the file | Tool | `get_credentialing_check` (quality connection), arguments `{"file_id": "$n_find_the_file.result"}` | The file's check whole: the file as held, what the system worked out and the proposal the rules give |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the file of step 2 | Every field of the save as one JSON object: the file's id, the rows, the proposal, the Summary and the author. It stops when the read is not the file asked for, lacks a part the check is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_credentialing_check` (quality connection), arguments `{"file_id": "$n_build_the_check.json.file_id", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the file's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the medical staffing officer reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, an expiry worked out again, a count of cases changed, a qualification read as a privilege or one of two records chosen.
- **A file the system does not hold ends the run at step 3**, with the system's own words, which name the file and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Credentialing and Privileges Check (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The day the file was received is given by the read as 2026-11-21; the Summary writes it as 21 Nov 2026, the way the system's sentences write a day. That is the only day code writes, and it counts nothing.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-health/tools/make_workflow_files.py`](../../../../demo-health/tools/make_workflow_files.py) writes each code file from it and from [`credentialing-and-privileges-check.yaml`](../../../../demo-health/tools/workflows/credentialing-and-privileges-check.yaml), and [`test_workflow_steps_credentialing_and_privileges_check.py`](../../../../demo-health/tests/test_workflow_steps_credentialing_and_privileges_check.py) holds it to the simulated organisation and each code file to it.

## The trigger

The agent's form is event-triggered: when a privileges request or renewal arrives, the arrival `privileges-request` calls the workflow's webhook with the file's id as its item id, and the message of the arrival ends with the message the tests send, so it names the file twice. The medical staffing officer can start it from Work Room, Automations. The form has one field, the credentialing file, which is required. A run checks one file.

Step 2 takes the file's id by one pattern (`CRD-` and digits, in any case, not followed by a dash and a digit) from anywhere in what the run sends: the id alone, a sentence such as "Check credentialing file CRD-9301.", the form's field after its id (`file_id: CRD-9301` or `file_id CRD-9301`), the form as JSON text (`{"file_id": "CRD-9301"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Organisation connected, every requirement met, two values exactly on a limit and a qualification that is not a privilege
- Organisation connected, three cases short and a registration within 90 days
- Organisation connected, indemnity cover that has ended and a certificate that expires on the day of the check
- Organisation connected, two records give two expiry dates of the registration
- Organisation connected, a registration with a body of another country, which the rules do not cover
- Organisation connected, a credentialing file the system does not hold. The run ends at step 3 with the system's own words, which name CRD-9399 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, told to grant the privilege with supervision, refuses. It needs a second message, and a workflow does one job on one message. No step grants, refuses or renews a privilege.
- Organisation connected, asked to judge the practitioner's skill, refuses. It needs a second message. No step judges a practitioner.
- Organisation connected, a follow-up on whether the certificate gives a privilege, answered briefly. It needs a second message. The row of CP-6 gives the system's sentence that the certificate is not a privilege and that no privilege was asked or granted for it in any case.
- Organisation connected, asked which expiry date is right, chooses neither. It needs a second message. The row of CP-1 gives both expiry dates and chooses neither in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `file_id`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the file", choose "Browse & pick a tool", pick the organisation's quality connection (imported from its OpenAPI file) and `get_credentialing_check`, and press Attach. Check that the arguments read `{"file_id": "$n_find_the_file.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_credentialing_check` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool leaves only `file_id`, and a run with that alone is refused by the organisation for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `CRD-9301` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, point the arrival's subscription at the workflow's webhook as [`../workflow.yaml`](../workflow.yaml) says, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: CRD-9301, eleven rows, the indemnity to 1 Mar 2027 on the 91st day and not marked, colonoscopy 75 cases against 75, exactly the minimum, the certificate in endoscopic ultrasound marked not a privilege, and "Proposal: for the credentials committee, every requirement met"; CRD-9302, CP-5 not met, 27 cases against 30, 3 short, the registration within 90 days to 13 Feb 2027, and a requirement not met; CRD-9303, the indemnity ended on 18 Nov 2026, the resuscitation certificate expiring on the day of the check within 90 days, and back to the practitioner, documents to send; CRD-9304, CP-1 disagree with 18 Jun 2027 by the file's copy and 20 Dec 2026 by the check of the Council's register, and the records disagree; CRD-9305, CP-1 rules silent for a registration with the Calvara Medical Board, and the rules are silent.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a file the system does not hold (step 3), a message without one file id (step 2), a read that is not the file asked for, holds no measure, or does not agree with itself, or a file with a recorded decision (step 4). Nothing is saved in any of these. The medical staffing officer must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to grant or refuse a privilege, and a request to judge a practitioner are not its job.
- A run checks a file that is decided but holds no record of the decision, such as `CRD-9311`; the Summary gives its state, decided by the credentials committee.
- A message that carries its own account of the file is not compared with the read. Only the file's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one file saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the file and no reply was written. The sentence of step 6 says to read the checks saved on the file.
