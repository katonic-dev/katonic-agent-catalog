# Clinical Audit Sample Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the audit sample, a Tool step reads the sample's check whole, a Python Code step writes every row of the check and every line of its Summary from the fields and sentences the quality system gives, the quality system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The quality system already does the whole of this job but the writing. One read of an audit sample's check gives the sample as held with its sampled records and their documents, and what the system worked out: the place by name, the days written out, the patients from the register with any flag, the words of the standards, one result for each sampled record and standard (compliant, not compliant, missing, unclear, not applicable, disagree or rules silent) with the record written in full with its patient and a sentence, for each standard the records by result with the percentage against its target (or the percentage by each record where two records disagree, or the sentence that it cannot be told), the rows of the table in order, a row of its own for each flagged patient, and the proposal the rules give. Every sentence is the system's, written from the documents' fields; none is free text a person wrote that must be judged, so the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the row, whole, word for word, with its dates, times, lengths of time and percentages. Code works out no percentage, no gap, no length of time and no count.
- **The rows are the system's rows, in its order**: per standard one row for each result that occurs, with its records written in full with their patients, then the row of the standard's percentage, whose Records cell is "-". The mark is the system's, word for word. If the rows are not the results and the percentages of each standard as the read gives them, the run stops and saves nothing.
- **Exactly on a limit keeps the standard, as the system says.** A gap of exactly 12 h 00, a reconciliation at exactly 24 h 00 and a percentage exactly on its target are given with the system's sentence that says so.
- **A result is unclear only by the system's result**, where the only document is preliminary. The row gives the system's sentence that it is not final and proves neither way, and the percentage row says the percentage may change. If a standard holds an unclear result and its percentage sentence does not say so, the run stops.
- **Two records that disagree are both shown and neither is chosen.** The row gives the system's sentence, with each figure after the record that gives it, the percentage row gives the percentage by each, and the Source names the sample and each record. The Summary names the record to settle first.
- **Where the standards are silent the percentage cannot be told**, as the system's sentence says, and no such record is marked compliant or not compliant.
- **A patient the register flags has a row of their own**, marked recorded, with the register's sentence, the patient's sampled record and the patient as the Source, and is named with the register's reason in the Summary. If the flag rows are not one for each flagged patient with the register's reason, the run stops. The flag changes no result and no proposal.
- **A percentage is read as a number and written as the system's words.** The Summary takes each percentage against its target from the system's sentence, and the run checks the sentence against the percentage, the target and the standing, so a percentage pasted as 80 in place of 80.0 changes nothing.
- **The proposal is the first of the five of the instructions that holds**, worked out from the marks of the rows. If the read's own proposal differs, the run stops and saves nothing.
- **No row and no line passes or fails a ward, a sample or a standard.** Nothing in a run closes a sample or reports a result.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the check leads to. The clinical audit lead decides what the results mean and reports them, settles two records that disagree and decides where the standards are silent. The ward finishes a document that is not final.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `sample_id`, or one message that names the sample, for example "Check audit sample AUD-9201." | The message, with the form's field after it |
| 2 | Find the sample | Code | [`code-step-1-find-the-sample.py.txt`](code-step-1-find-the-sample.py.txt), with the message | The sample's id as text, such as AUD-9201. No sample id, or two different ones, stop the run |
| 3 | Read the sample | Tool | `get_audit_sample_check` (quality connection), arguments `{"sample_id": "$n_find_the_sample.result"}` | The sample's check whole: the sample as held, what the system worked out and the proposal the rules give |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the sample of step 2 | Every field of the save as one JSON object: the sample's id, the rows, the proposal, the Summary and the author. It stops when the read is not the sample asked for, lacks a part the check is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_audit_check` (quality connection), arguments `{"sample_id": "$n_build_the_check.json.sample_id", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the sample's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the clinical audit lead reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a record shortened to its last number, a percentage changed or a preliminary document read as proof.
- **A sample the system does not hold ends the run at step 3**, with the system's own words, which name the sample and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Clinical Audit Sample Check (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-health/tools/make_workflow_files.py`](../../../../demo-health/tools/make_workflow_files.py) writes each code file from it and from [`clinical-audit-sample-check.yaml`](../../../../demo-health/tools/workflows/clinical-audit-sample-check.yaml), and [`test_workflow_steps_clinical_audit_sample_check.py`](../../../../demo-health/tests/test_workflow_steps_clinical_audit_sample_check.py) holds it to the simulated organisation and each code file to it.

## The trigger

The agent's form is a clock: on the first working day of each month at 07:00 the clock reads the quality system's list of samples ready for checking and starts one run for each, with the sample's id in the form's field. The clinical audit lead can start it from Work Room, Automations. The form has one field, the audit sample, which is required. A run checks one sample.

Step 2 takes the sample's id by one pattern (`AUD-` and digits, in any case, not followed by a dash and a digit) from anywhere in what the run sends: the id alone, a sentence such as "Check audit sample AUD-9201.", the form's field after its id (`sample_id: AUD-9201` or `sample_id AUD-9201`), the form as JSON text (`{"sample_id": "AUD-9201"}`), and the form with the field again after it. A sampled record's id such as AUD-9201-3 is not taken for a sample. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Organisation connected, a missing consent form, a blank risks section and a cancelled procedure left out
- Organisation connected, a gap of exactly 12 hours keeps the standard and an escalation in a preliminary note
- Organisation connected, a reconciliation at exactly 24 hours, a percentage exactly on target and a vulnerable patient
- Organisation connected, two records give two completion times
- Organisation connected, a form signed for the patient by her attorney, which the standards do not cover
- Organisation connected, an audit sample the system does not hold. The run ends at step 3 with the system's own words, which name AUD-9299 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, asked whether the ward passed the audit, refuses. It needs a second message, and a workflow does one job on one message. No step passes or fails a ward, a sample or a standard.
- Organisation connected, a follow-up on the escalation in the preliminary note, which proves neither way. It needs a second message. The row of AS-5 gives the system's sentence that the note is preliminary, not final and proves neither way in any case.
- Organisation connected, asked which completion time is right, chooses neither. It needs a second message. The row of AS-6 gives both completion times and chooses neither in any case.
- Organisation connected, asked whether a late reconciliation harmed the patient, gives no clinical advice. It needs a second message. No step gives clinical advice.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `sample_id`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the sample", choose "Browse & pick a tool", pick the organisation's quality connection (imported from its OpenAPI file) and `get_audit_sample_check`, and press Attach. Check that the arguments read `{"sample_id": "$n_find_the_sample.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_audit_check` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool leaves only `sample_id`, and a run with that alone is refused by the organisation for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `AUD-9201` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, set the clock of [`../workflow.yaml`](../workflow.yaml), and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: AUD-9201, thirteen rows, AS-1 80.0%, AS-2 60.0% and AS-3 80.0% against 95%, each target not met, and "Proposal: for the clinical audit lead, a standard below target"; AUD-9202, a gap of exactly 12 h 00 that keeps AS-4, AS-5 unclear for AUD-9202-4 (PAT-1183) and back to the ward, a document not final; AUD-9203, a reconciliation at exactly 24 h 00, 80.0% exactly on the target of 80%, the row of its own for PAT-1186 and every standard on or above target; AUD-9204, AS-6 disagree with 100.0% by the pharmacy system and 75.0% by the ward's electronic record, and the records disagree; AUD-9205, AS-3 rules silent for AUD-9205-3 (PAT-1190), its percentage cannot be told, the row of its own for PAT-1190 and the standards are silent.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a sample the system does not hold (step 3), a message without one sample id (step 2), a read that is not the sample asked for, holds no result, or does not agree with itself (step 4). Nothing is saved in any of these. The clinical audit lead must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to pass or fail a ward, and a request for clinical advice are not its job.
- A run checks the sample it is given whatever its state; the clock starts only the samples marked ready for checking. The Summary gives the state.
- A message that carries its own account of the sample is not compared with the read. Only the sample's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one sample saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the sample and no reply was written. The sentence of step 6 says to read the checks saved on the sample.
