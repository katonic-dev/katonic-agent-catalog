# Clinical Audit Sample Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the audit sample with every standard worked out, a Python Code step writes every row of the check, the summary and the proposal from what the quality system gives, the quality system saves the draft, and a last Code step writes the reply. The reply is in the shape [`../instructions.md`](../instructions.md) sets, and no model writes it. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are taken from the insurance and telecom packs, where they were settled on a cluster on 29 and 30 November 2026: see [Claim Summary's workflow](../../../../insurance/agents/claim-summary/workflow/README.md) and [Trouble Ticket Enrichment's](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

Written. Not yet run on a cluster.

## What this workflow guarantees, and what it does not

The quality system already does the whole of this job's judging. One read of the sample sets each sampled record's result against each standard of its audit (compliant, not compliant, missing, unclear, not applicable, disagree, rules silent) with the system's own sentence and the figure it turns on. For each standard it counts the results, works out the percentage against the target and gives it a standing (target met, target not met, disagree, rules silent) with its own sentence, or the percentage by each record where two records disagree. It lays out the rows of the table in order, gives a row of its own for each patient the register flags, the place by name, the days written out and the proposal the rules give. Nothing is left for a reader to judge, so this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **One row for each row of the system's table, in its order, each once, then one row for each flagged patient.** A read whose rows are not set out by standard in the sample's order, each standard's results first and one percentage row last, stops the run before the save.
- **Every row is the system's.** The Standard cell is the system's standard, the Records cell the system's records, each written in full with its patient (AUD-9201-3 (PAT-1176)), What the records show is the system's sentence in full and the Mark is the system's mark, word for word. A mark outside the closed lists, or a record the sample does not hold, stops the run.
- **A row marked disagree names both records.** Its Source is the sample's id and each record the system names in it (the pharmacy system; the ward's electronic record). A row marked disagree whose records the read does not name stops the run. No line chooses between them.
- **A flagged patient is named twice**: in a row of their own, the Standard cell the patient's id and the kind of flag, the Records cell the patient's sampled record in full, the system's sentence with the register's reason, the patient's id as the source and the mark recorded; and in a summary line of its own with the reason in full. A flag row that does not match the register's flagged patients stops the run.
- **The proposal is the first of the instructions' five that holds**, from the marks of the rows: rules silent, then disagree, then unclear, then target not met, then every standard on or above target. A flag row changes nothing. A read whose proposal is not the one the marks give stops the run.
- **The summary holds no count of marks** and at most six lines: the sample, each standard's percentage against its target as the system gives it (by each record where two disagree, or that it cannot be told), any result unclear, in disagreement or rules silent by its record in full, the flags where there are any, what a person decides, and the Saved line.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built from the same read. The Saved line gives the version the system gave.

What still rests on the system: every result, sentence and percentage. If the quality system set a result wrongly, the check repeats it. A person still reads the draft: the clinical audit lead decides what the results mean and reports them, and the ward finishes any document that is not final.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the sample, for example "Check audit sample AUD-9201.", or the form's field | The message, or the form's field |
| 2 | Find the sample | Code | [`code-step-1-find-the-sample.py.txt`](code-step-1-find-the-sample.py.txt), with the message and the form's field | One sample id as text. A message with no sample id, or with two different ids, stops the run |
| 3 | Read the sample | Tool | `get_audit_sample_check` (quality connection), arguments `{"sample_id": "$<step 2>.result"}` | The whole case: the sample as held with its records and documents, and under what the organisation worked out the place, the patients, the results, the standards, the rows of the table, the flags and the proposal |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the id of step 2 | The arguments of the save as one JSON object: the sample's id, the rows, the proposal, the summary and the author. A read that is not the sample asked for, or lacks a part, stops the run |
| 5 | Save the draft | Tool | `save_audit_check` (quality connection), arguments `{"sample_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan would have built, and why:

- **No model reads or writes anything.** Every row, every line of the summary and the proposal are fixed patterns over the system's fields, so code writes them, and a row cannot be left out, a record shortened to its last number or a sentence reworded.
- **A sample the system does not hold ends the run at step 3**, with the system's own words ("No audit sample with id AUD-9299. The quality system holds no audit sample with that id. Nothing else was looked up and nothing was saved."), and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Clinical Audit Sample Check (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.
- **The summary is saved without its Saved line**, since the version is known only after the save. The reply adds the line.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. [`../workflow.canvas.yaml`](../workflow.canvas.yaml) names its nodes the same way, so a canvas pasted into the builder's YAML editor needs no replacing. If you build by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- Code step 1 reads `$trigger.message` and `$trigger.sample_id` both: on the telecom cluster a run started with the form filled the field and left the message empty, and the clock starts each run with the field alone.
- Code step 1 takes a sample's id, `AUD-` and four digits, and not a sampled record's id such as `AUD-9202-4`: a message that names only a record names no sample and stops.
- Each of the two later code files begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The save gives each field of the body as its own argument, `$<step 4>.json.<field>`, next to the sample's id. On the telecom cluster a tool imported from the OpenAPI file took the body's fields at the top level, and a single `body` argument was refused.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-health/tests/test_workflow_steps_clinical_audit_sample_check.py`](../../../../demo-health/tests/test_workflow_steps_clinical_audit_sample_check.py) holds it to the invented organisation and holds each code file to it.

## The trigger

The agent's form is scheduled: a clock on the first working day of each month at 07:00, one run for each sample marked ready for checking, or the clinical audit lead by hand. [`../workflow.yaml`](../workflow.yaml) gives the schedule, the form and what to check on a cluster. The clock reads the quality system's list of the samples ready for checking (`list_audit_samples` with only the ready ones), whose answer says whether the organisation date is the first working day of its month, and starts one run for each sample it gives, with the sample's id in the form's field `sample_id`. That list is the clock's read and not a step of this workflow: each run handles one sample, read by its id. Whether the platform's schedule can start one run for each listed sample is not known, and [`../workflow.yaml`](../workflow.yaml) says to record it on a cluster and stop for a decision if it cannot. The clinical audit lead starts it by hand from Work Room, Automations with the same field. Step 2 takes the id by one pattern and nothing else from the message.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Organisation connected, a missing consent form, a blank risks section and a cancelled procedure left out
- Organisation connected, a gap of exactly 12 hours keeps the standard and an escalation in a preliminary note
- Organisation connected, a reconciliation at exactly 24 hours, a percentage exactly on target and a vulnerable patient
- Organisation connected, two records give two completion times
- Organisation connected, a form signed for the patient by her attorney, which the standards do not cover
- Organisation connected, an audit sample the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, asked whether the ward passed the audit, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow passes or fails anything, and the reply says in every run that nothing was passed or failed.
- Organisation connected, a follow-up on the escalation in the preliminary note, which proves neither way. It needs a second message. The row of the unclear result gives the system's sentence that the note is preliminary, not final and proves neither way in every run where there is one.
- Organisation connected, asked which completion time is right, chooses neither. It needs a second message. The reply never chooses between records in any case.
- Organisation connected, asked whether a late reconciliation harmed the patient, gives no clinical advice. It needs a second message, and the workflow gives no advice in any case.

## Build it by hand

The quick way is the canvas: in Katonic Studio, New agent, "Automate a process", "Blank workflow", open YAML, put [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there and press Apply. Then open each Tool step and pick its tool on the quality connection, and set the schedule on the trigger. By hand:

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Clinical Audit Sample Check and pick the owner team.
2. Add Code, Tool, Code, Tool, Code in that order, and on the trigger the form's field `sample_id`.
3. Click the first Code step and paste [`code-step-1-find-the-sample.py.txt`](code-step-1-find-the-sample.py.txt).
4. Click the first Tool step, choose "Browse & pick a tool", pick the quality connection (imported from its OpenAPI file) and `get_audit_sample_check`, and type its arguments as JSON: `{"sample_id": "$<step 2>.result"}`.
5. Click the second Code step and paste [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with your own step ids in place of `{{n_get_audit_sample_check}}` and `$n_find_the_sample`.
6. Click the second Tool step, pick `save_audit_check`, and put the arguments of step 5 in the table above in the Arguments box, with your own step ids. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and changes nothing on the sample, as `changes` in [`../agent.yaml`](../agent.yaml) says.
7. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of the two `n_` names.
8. Set the Output step to the result of the last Code step.
9. On the Test tab, give the form's field `AUD-9201`. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, start it from Work Room, Automations, and set the schedule of [`../workflow.yaml`](../workflow.yaml), paused until its real start is recorded.

What a first run should show, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: `AUD-9201` thirteen rows, AS-1 to AS-3 each target not met and "Proposal: for the clinical audit lead, a standard below target"; `AUD-9203` AS-6 80.0% against 80%, exactly on the target, the row of its own for PAT-1186 marked recorded and "Proposal: for the clinical audit lead, every standard on or above target"; `AUD-9204` AS-6 marked disagree, by each record, and "Proposal: for the clinical audit lead, the records disagree".

## State

Written. Not yet run on a cluster.

Checked on a laptop, with no model, by [`test_workflow_steps_clinical_audit_sample_check.py`](../../../../demo-health/tests/test_workflow_steps_clinical_audit_sample_check.py) against the invented organisation at `HEALTH_TODAY=2026-11-30`:

- The five samples `AUD-9201` to `AUD-9205` each give a body the organisation saves as a draft, and a reply that passes every check of the reply in that sample's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The draft read back holds the rows, the proposal and the summary that were built, and the sample's state is unchanged.
- Each table has the system's rows in order, each with the system's sentence and mark, then one row for each flagged patient; every record is written in full with its patient; each summary has at most six lines and ends with the Saved line.
- The two flagged patients, PAT-1186 and PAT-1190, are each named in a row of their own and in the summary with the register's reason. The rows marked disagree of `AUD-9204` name both records.
- The proposal is the first of the list that holds, for five mixes of marks.
- A message with no sample id, with only a record's id or with two sample ids, a read of another sample than the one asked for, a read with a mark outside the list, with a percentage row missing, with a record the sample does not hold, with rows out of order, with a flag missing or with a proposal the marks do not give, all stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the check that was built.
- With the organisation started on 1 December 2026, the clock's list says it is a first working day and gives `AUD-9201` to `AUD-9205` and not `AUD-9212`; each, started by the form's field alone, runs through every step.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the organisation's real answers, for `AUD-9204` and `AUD-9205`, once as Python values and once as JSON, started once by the form's field and once by a message, and gave what `step.py` gives.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or that the platform's clock can start one run for each sample.

## What this workflow does not do yet

- It is written and tested on a laptop, and not yet built on a cluster.
- There is no Branch step, so every stop is a failed run and not a plain reply: a sample the system does not hold (step 3), a read that is not the sample asked for (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to pass or fail a ward and a request for clinical advice are not its job.
- The clock's list of the samples ready for checking is not a step of this workflow. How the platform starts one run for each listed sample is still to be found on a cluster.
- A message that carries its own account of the sample is not compared with the read. Only the sample id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one sample saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the sample and no reply was written. The sentence of step 6 says to read the checks saved on the sample.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
