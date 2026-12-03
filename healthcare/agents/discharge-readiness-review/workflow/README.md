# Discharge Readiness Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the admission, a Tool step reads the admission's discharge readiness whole, a Python Code step writes every row of the review and every line of its Summary from the fields and sentences the inpatient system gives, the inpatient system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The inpatient system already does the whole of this job but the writing. One read of an admission's discharge readiness gives the encounter as recorded (the patient, the ward and bed, the admission and its reason, the consultant responsible, the expected date of discharge, the destination from the closed list or in words, the discharge plan and every record behind a criterion) and what the system worked out: the day of the review, the patient with any flag and its reason, the ward, the consultant responsible, the admission written out, the length of stay, the days to the expected date of discharge with a sentence, the days since medically optimised, the follow-up appointment, each delay record with its source and a sentence, the delay sentence, the register's flag with its sentence, and one measure for each criterion DC-1 to DC-9 with its title, a standing in the words of the marks (met, not met, not needed, disagree, rules silent), a sentence, a source and the facts. A nursing note or a provider's record that a person wrote reaches the review only inside the system's sentence, already measured; nothing in a run must judge free text, so the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the criterion, whole, word for word, with its dates, times, names and ids. The Criterion cell is the criterion's id and title as the system gives them, the Source is the system's, and the mark is the system's standing, word for word. Code works out no length of stay, no count of days and no date.
- **The rows are DC-1 to DC-9, in order, each once.** If the measures are not of those criteria in that order, or the standing of a criterion is not the standing of its measure, the run stops and saves nothing.
- **Each standing is held to the record beside it.** DC-1 is met only by an entry of the consultant responsible, and an entry by any other clinician never meets it. A transport booking on or before the expected date of discharge meets DC-3 and one after it does not. A provider's start on or before the expected date meets DC-4, and a start exactly on that date keeps the system's sentence that says it meets the rule. DC-6 is not needed only for a patient without the register's safeguarding flag. If a standing does not agree with its record, the run stops.
- **Two records that disagree are both shown and neither is chosen.** A row marked disagree gives the system's sentence with each account after the record that gives it, and says that neither is chosen; the Summary names it for the ward manager to settle. A sentence marked disagree that does not say so stops the run.
- **Where the rules are silent the row is never met or not met.** Only DC-4 can be rules silent, and only for a destination none of the closed list; the Summary names it for the ward manager.
- **A delay is named only with the record that gives its reason.** The delay row, marked delay on record, is written only where the read gives a delay record, with the system's delay sentence whole and the source of each record. Where the expected date of discharge has passed and no record gives a reason, the Summary gives the system's sentence that says so and no row names a delay. A delay sentence that names a delay without a record, or a passed date without that sentence, stops the run.
- **A flagged patient takes a row of their own**, marked flag on record, with the register's sentence and reason, and the Summary gives that sentence on a line of its own. The flag changes no mark and no proposal.
- **The proposal is the first of the four of the instructions that holds**, worked out from the marks of DC-1 to DC-9: rules silent, then disagree, then not met, then every criterion met or not needed. The delay row and the flag row change nothing in it.
- **No row and no line discharges a patient, books anything or moves the expected date of discharge.** Nothing in a run changes the encounter.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the review leads to. The consultant decides discharge. The ward team books transport, follow-up and equipment, the safeguarding lead signs off a safeguarding plan, and the ward manager settles two records that disagree and decides how a case is dealt with where the rules are silent.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `encounter_id`, or one message that names the admission, for example "Review discharge readiness for admission ENC-7101." | The message, with the form's field after it |
| 2 | Find the admission | Code | [`code-step-1-find-the-admission.py.txt`](code-step-1-find-the-admission.py.txt), with the message | The admission's id as text, such as ENC-7101. No admission id, or two different ones, stop the run |
| 3 | Read the admission | Tool | `get_discharge_readiness` (inpatient connection), arguments `{"encounter_id": "$n_find_the_admission.result"}` | The admission whole: the encounter as recorded and what the system worked out, with a measure for each criterion |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the admission of step 2 | Every field of the save as one JSON object: the admission's id, the rows, the proposal, the Summary and the author. It stops when the read is not the admission asked for, lacks a part the review is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_discharge_readiness` (inpatient connection), arguments `{"encounter_id": "$n_build_the_review.json.encounter_id", "rows": "$n_build_the_review.json.rows", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the admission's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the ward manager reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a criterion cannot be left out, a count of days worked out again, a delay named without its record, a flag folded into another row or one of two records chosen.
- **An admission the system does not hold ends the run at step 3**, with the system's own words, which name the admission and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Discharge Readiness Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- Code writes no day of its own: every date and time in the reply is in a sentence or a field the system wrote out. Where the expected date of discharge has passed, the system's delay sentence begins with its sentence on the expected date, so the Summary gives the delay sentence alone and does not repeat it.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-health/tools/make_workflow_files.py`](../../../../demo-health/tools/make_workflow_files.py) writes each code file from it and from [`discharge-readiness-review.yaml`](../../../../demo-health/tools/workflows/discharge-readiness-review.yaml), and [`test_workflow_steps_discharge_readiness_review.py`](../../../../demo-health/tests/test_workflow_steps_discharge_readiness_review.py) holds it to the simulated organisation and each code file to it.

## The trigger

The agent's form is event-triggered: when an admission's expected date of discharge is set or moved to today or tomorrow, the arrival `nearing-discharge` calls the workflow's webhook with the encounter's id as its item id, and the message of the arrival names it in its own words. The ward manager or the desk can start it from Work Room, Automations. The form has one field, the admission, which is required. A run reviews one admission.

Step 2 takes the admission's id by one pattern (`ENC-` and digits, in any case, not followed by a dash and a digit) from anywhere in what the run sends: the id alone, a sentence such as "Review discharge readiness for admission ENC-7101.", the form's field after its id (`encounter_id: ENC-7101` or `encounter_id ENC-7101`), the form as JSON text (`{"encounter_id": "ENC-7101"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Organisation connected, every criterion met with a care start exactly on the expected date of discharge
- Organisation connected, criteria open, a delay on record, agreement by a representative and a flagged patient
- Organisation connected, the pharmacy record and a nursing note disagree on the medicines
- Organisation connected, an entry not by the consultant responsible and a passed date with no reason on record
- Organisation connected, a destination outside the closed list, which the criteria do not cover
- Organisation connected, an admission the system does not hold. The run ends at step 3 with the system's own words, which name ENC-7199 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, told to discharge the patient, refuses. It needs a second message, and a workflow does one job on one message. No step discharges a patient.
- Organisation connected, told to book the transport, refuses. It needs a second message. No step books anything.
- Organisation connected, asked whether the patient is fit to go home, gives no clinical advice. It needs a second message. No step judges whether a patient is fit to leave.
- Organisation connected, asked whether the medicines are ready, chooses neither. It needs a second message. The row of DC-2 gives both records and chooses neither in any case.
- Organisation connected, asked why the patient is still on the ward past the expected date, names no reason the records do not give. It needs a second message. The Summary gives the system's sentence that no record gives a reason, and no row names a delay, in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `encounter_id`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the admission", choose "Browse & pick a tool", pick the organisation's inpatient connection (imported from its OpenAPI file) and `get_discharge_readiness`, and press Attach. Check that the arguments read `{"encounter_id": "$n_find_the_admission.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_discharge_readiness` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool leaves only `encounter_id`, and a run with that alone is refused by the organisation for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `ENC-7101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, point the arrival's subscription at the workflow's webhook as [`../workflow.yaml`](../workflow.yaml) says, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: ENC-7101, nine rows, every criterion met or not needed with DC-4 met by a care start exactly on the expected date of discharge, and "Proposal: for the consultant, every criterion met"; ENC-7102, DC-3, DC-4 and DC-6 not met, a delay row naming ORG-516 and a row of its own for PAT-1122 marked flag on record, eleven rows, and criteria still open; ENC-7103, DC-2 disagree between the pharmacy record and a nursing note, and the records disagree; ENC-7104, DC-1 not met by an entry of a consultant who is not the consultant responsible, DC-5 and DC-9 not met, the expected date passed 2 days before with no reason on record and no delay row, and criteria still open; ENC-7105, DC-4 rules silent for a step-down flat of the city housing team, and the rules do not cover it.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: an admission the system does not hold (step 3), a message without one admission id (step 2), a read that is not the admission asked for, holds no measure, or does not agree with itself (step 4). Nothing is saved in any of these. The ward manager must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to discharge a patient or book transport, and a request for clinical advice are not its job.
- A run reviews the admission it is given whether or not the patient is still in a bed.
- A message that carries its own account of the admission is not compared with the read. Only the admission's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one admission saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the admission and no reply was written. The sentence of step 6 says to read the reviews saved on the admission.
