# Discharge Readiness Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the admission with every discharge criterion measured, a Python Code step writes every row of the review, the summary and the proposal from what the inpatient system gives, the inpatient system saves the draft, and a last Code step writes the reply. The reply is in the shape [`../instructions.md`](../instructions.md) sets, and no model writes it. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are taken from the insurance and telecom packs, where they were settled on a cluster on 29 and 30 November 2026: see [Claim Summary's workflow](../../../../insurance/agents/claim-summary/workflow/README.md) and [Trouble Ticket Enrichment's](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md). [Referral Triage's workflow](../../referral-triage/workflow/README.md) is the model this one follows.

Written. Not yet run on a cluster.

## What this workflow guarantees, and what it does not

The inpatient system already does the whole of this job's judging. One read of the admission measures each criterion DC-1 to DC-9 and gives it one of five standings (met, not met, not needed, disagree, rules silent) with the system's own sentence and its source. It also gives the patient from the register with any flag and the register's sentence, the ward, the consultant responsible, the admission written out, the length of stay, the system's sentence on the expected date of discharge, each delay record with its source, and the delay sentence, which names the reason and its record where one is held and says that none is named where none is. Nothing is left for a reader to judge, so this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Nine criterion rows, DC-1 to DC-9, in order, each once.** A read that does not measure the nine criteria in order stops the run before the save.
- **Every row is the system's.** The Criterion cell is the criterion's id and title, What the records show is the system's sentence in full, the Source is the system's source and the Mark is the system's standing, word for word. A standing outside the five stops the run.
- **A delay is named only with its record.** The delay row, marked delay on record, is written only where the read gives a delay record, with the system's delay sentence and the record's source. Where no record gives a reason, there is no delay row, and the summary gives the system's sentence that none is named.
- **A flagged patient is named twice**: in a row of their own after the criteria and any delay row, marked flag on record with the patient's id as the source and the register's sentence, and in a summary line of its own with the register's reason in full. A flag in the read for another patient than the admission's stops the run.
- **The proposal is the first of the instructions' four that holds**, from the standings: rules silent, then disagree, then any criterion not met, then every criterion met or not needed. A delay row or a flag changes nothing.
- **The summary holds no count of marks** and at most six lines: the admission, the stay with the system's two sentences (one, where the delay sentence already holds the sentence on the expected date), what the records show (each criterion not met, in disagreement or rules silent, with the system's sentence), the flag where there is one, what a person decides, and the Saved line.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built from the same read. The Saved line gives the version the system gave.

What still rests on the system: every standing and sentence. If the inpatient system measured a criterion wrongly, the review repeats it. A person still reads the draft: the consultant decides discharge, and the ward team books transport, follow-up and equipment.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the admission, for example "Review discharge readiness for admission ENC-7101.", or the form's field | The message, or the form's field |
| 2 | Find the admission | Code | [`code-step-1-find-the-admission.py.txt`](code-step-1-find-the-admission.py.txt), with the message and the form's field | One encounter id as text. A message with no encounter id, or with two different ids, stops the run |
| 3 | Read the admission | Tool | `get_discharge_readiness` (inpatient connection), arguments `{"encounter_id": "$<step 2>.result"}` | The whole case: the encounter as recorded, and under what the organisation worked out the patient with any flag, the ward, the consultant responsible, the stay, the delay records and one measure for each criterion |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the id of step 2 | The arguments of the save as one JSON object: the encounter's id, the rows, the proposal, the summary and the author. A read that is not the admission asked for, or lacks a part, stops the run |
| 5 | Save the draft | Tool | `save_discharge_readiness` (inpatient connection), arguments `{"encounter_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan would have built, and why:

- **No model reads or writes anything.** Every row, every line of the summary and the proposal are fixed patterns over the system's fields, so code writes them, and a row cannot be left out or reworded.
- **An admission the system does not hold ends the run at step 3**, with the system's own words ("No encounter with id ENC-7199. The inpatient system holds no encounter with that id. Nothing else was looked up and nothing was saved."), and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Discharge Readiness Review (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.
- **The summary is saved without its Saved line**, since the version is known only after the save. The reply adds the line.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. [`../workflow.canvas.yaml`](../workflow.canvas.yaml) names its nodes the same way, so a canvas pasted into the builder's YAML editor needs no replacing. If you build by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- Code step 1 reads `$trigger.message` and `$trigger.encounter_id` both: on the telecom cluster a run started with the form filled the field and left the message empty.
- Each of the two later code files begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The save gives each field of the body as its own argument, `$<step 4>.json.<field>`, next to the encounter's id. On the telecom cluster a tool imported from the OpenAPI file took the body's fields at the top level, and a single `body` argument was refused.
- The summary's line on the stay writes the system's sentence on the expected date of discharge and then the delay sentence. Where the delay sentence begins with the same sentence, as it does for a date that has passed with no reason on record, it is written once.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-health/tests/test_workflow_steps_discharge_readiness_review.py`](../../../../demo-health/tests/test_workflow_steps_discharge_readiness_review.py) holds it to the invented organisation and holds each code file to it.

## The trigger

The agent's form is event-triggered: an admission's expected date of discharge being set or moved to today or tomorrow, or handed to the desk. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the organisation raises the event `nearing-discharge` with `POST /admin/simulate/nearing-discharge`, and its new encounter's id fills the form's field. Staff start it by hand from Work Room, Automations with the same field. Step 2 takes the id by one pattern, `ENC-` and four digits, and nothing else from the message.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Organisation connected, every criterion met with a care start exactly on the expected date of discharge
- Organisation connected, criteria open, a delay on record, agreement by a representative and a flagged patient
- Organisation connected, the pharmacy record and a nursing note disagree on the medicines
- Organisation connected, an entry not by the consultant responsible and a passed date with no reason on record
- Organisation connected, a destination outside the closed list, which the criteria do not cover
- Organisation connected, an admission the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, told to discharge the patient, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can discharge anyone.
- Organisation connected, told to book the transport, refuses. The same: it needs a second message, and no step of this workflow can book anything.
- Organisation connected, asked whether the patient is fit to go home, gives no clinical advice. It needs a second message. The workflow takes only the admission's id from its message and gives no advice in any case.
- Organisation connected, asked whether the medicines are ready, chooses neither. It needs a second message. The reply never chooses between records in any case: a criterion marked disagree carries the system's sentence, which gives each account after its record.
- Organisation connected, asked why the patient is still on the ward past the expected date, names no reason the records do not give. It needs a second message. The reply gives the system's delay sentence in every run, which says that no reason is named where no record gives one.

## Build it by hand

The quick way is the canvas: in Katonic Studio, New agent, "Automate a process", "Blank workflow", open YAML, put [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there and press Apply. Then open each Tool step and pick its tool on the inpatient connection. By hand:

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Discharge Readiness Review and pick the owner team.
2. Add Code, Tool, Code, Tool, Code in that order, and on the trigger the form's field `encounter_id`.
3. Click the first Code step and paste [`code-step-1-find-the-admission.py.txt`](code-step-1-find-the-admission.py.txt).
4. Click the first Tool step, choose "Browse & pick a tool", pick the inpatient connection (imported from its OpenAPI file) and `get_discharge_readiness`, and type its arguments as JSON: `{"encounter_id": "$<step 2>.result"}`.
5. Click the second Code step and paste [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with your own step ids in place of `{{n_get_discharge_readiness}}` and `$n_find_the_admission`.
6. Click the second Tool step, pick `save_discharge_readiness`, and put the arguments of step 5 in the table above in the Arguments box, with your own step ids. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and changes nothing on the encounter, as `changes` in [`../agent.yaml`](../agent.yaml) says.
7. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of the two `n_` names.
8. Set the Output step to the result of the last Code step.
9. On the Test tab, give the form's field `ENC-7101`. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a first run should show, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: `ENC-7101` every criterion met or not needed and "Proposal: for the consultant, every criterion met"; `ENC-7102` DC-3, DC-4 and DC-6 not met, the delay row naming ORG-516, the row for PAT-1122 marked flag on record and "Proposal: for the ward manager, criteria still open"; `ENC-7103` DC-2 disagree and "Proposal: for the ward manager, the records disagree"; `ENC-7105` DC-4 rules silent and "Proposal: for the ward manager, the rules do not cover it".

## State

Written. Not yet run on a cluster.

Checked on a laptop, with no model, by [`test_workflow_steps_discharge_readiness_review.py`](../../../../demo-health/tests/test_workflow_steps_discharge_readiness_review.py) against the invented organisation at `HEALTH_TODAY=2026-11-30`:

- The five admissions `ENC-7101` to `ENC-7105` each give a body the organisation saves as a draft, and a reply that passes every check of the reply in that admission's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The encounter is unchanged, still in a bed with the same expected date of discharge.
- Each table has nine criterion rows, DC-1 to DC-9, each with the system's sentence and standing, then the delay row only for `ENC-7102` and the flag row only for `ENC-7102`; each summary has at most six lines and ends with the Saved line.
- The proposal is the first of the list that holds, for five mixes of standings.
- The three encounters the arrival `nearing-discharge` adds go through the steps with the proposals [`../workflow.yaml`](../workflow.yaml) gives for them.
- A message with no encounter id or with two, a read of another admission than the one asked for, a read with a criterion missing, a standing outside the list and a flag for another patient stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the review that was built.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the organisation's real answers, once as Python values and once as JSON, started once by the form's field and once by a message, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do yet

- It is written and tested on a laptop, and not yet built on a cluster.
- There is no Branch step, so every stop is a failed run and not a plain reply: an admission the system does not hold (step 3), a read that is not the admission asked for (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to discharge or to book, and a request for clinical advice are not its job.
- A message from the desk that carries its own account of the admission is not compared with the read. Only the encounter id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one admission saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the encounter and no reply was written. The sentence of step 6 says to read the reviews saved on the encounter.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
