# Capacity Huddle Summary, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step takes the day from the message or the form, a Tool step reads that day's capacity snapshot with every ward measured, a Python Code step writes every row of the summary, the summary's lines and the proposal from what the inpatient system gives, the inpatient system saves the draft, and a last Code step writes the reply. The reply is in the shape [`../instructions.md`](../instructions.md) sets, and no model writes it. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are taken from the insurance and telecom packs, where they were settled on a cluster on 29 and 30 November 2026: see [Claim Summary's workflow](../../../../insurance/agents/claim-summary/workflow/README.md) and [Trouble Ticket Enrichment's](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md). [Referral Triage's workflow](../../referral-triage/workflow/README.md) is the model this one follows.

Written. Not yet run on a cluster.

## What this workflow guarantees, and what it does not

The inpatient system already does the whole of this job's judging. One read of a day sets out every ward, a quiet ward included, with its beds, the beds closed by the bed board and every closure record with its reason, the occupied beds, the day's expected discharges and admissions, and worked out: the open beds, the occupancy to one decimal, the beds free by evening, one of six standings (level 1, level 2, level 3, level 4, rules silent, disagree) with the system's own sentence, the figures by each record where two records of a closure differ, each delayed patient with the system's sentence, each encounter not counted as delayed with its sentence, and the register's flags of delayed patients. Then the sentence that names the day read, the site's sentence and the proposal the rules give. Nothing is left for a reader to judge, so this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **The day is the one asked for, or the organisation's.** A day named in the message or the form is read and no other: a read of another day stops the run. A message or field that names no day, such as the clock's "Prepare the capacity huddle summary for .", asks for the word today, and the inpatient system reads the organisation's day and names it. Words in the place of the day that are not a day, such as next week, stop the run at step 2, and nothing is read.
- **One row for each ward, in the system's order, each once,** and right after a ward with a flagged delayed patient a row of its own for that patient. A read that gives a ward twice stops the run.
- **Every row is the system's.** The Ward cell is the ward's id and name. Beds and occupancy gives the system's figures, the beds closed by the bed board with the reason their closure record gives, and the system's sentence in full. Today gives the system's figures for discharges, admissions and beds free by evening. Delayed, medically optimised is the system's sentence for each delayed patient and each encounter not counted as delayed, word for word. The Mark is the system's standing. A standing outside the six, a children's ward that is not rules silent, an adult ward that is, or a ward marked disagree with no figures by record stops the run.
- **A flagged delayed patient is named twice**: in the row of their own, with the patient, the word flag, the encounter and the ward, the register's sentence and the mark flag on record, and in a summary line of its own with the register's reason in full. A flag for a patient who is not a delayed patient of that ward stops the run.
- **The proposal is the first of the instructions' three that holds**, from the standings: any ward disagree, then any ward at level 3 or 4, then no ward above level 2. It must also be the proposal the read gives, or the run stops. A ward marked rules silent, or a flag, changes nothing.
- **The summary holds no count of marks** and at most six lines: the day read and the site's sentence, what the records show (each ward marked disagree with the records that differ, each ward at level 3 or 4 with its occupancy, the children's ward, or that no ward is above level 2), the flags where there are any, what a person decides, and the Saved line.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows, the proposal and the summary that code built from the same read. The Saved line gives the version the system gave.

What still rests on the system: every figure, standing and sentence. If the inpatient system measured a ward wrongly, the summary repeats it. A person still reads the draft: the site manager decides on beds, moves and escalation.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the day, for example "Prepare the capacity huddle summary for 29 Nov 2026.", or the form's field, or nothing at all from the clock | The message, or the form's field, either of which may be empty |
| 2 | Find the day | Code | [`code-step-1-find-the-day.py.txt`](code-step-1-find-the-day.py.txt), with the message and the form's field | The day as text, written 2026-11-29, or the word today where neither names a day. Two different days, a day that is not in the calendar, or words that are not a day, stop the run |
| 3 | Read the snapshot | Tool | `get_capacity_snapshot` (inpatient connection), arguments `{"snapshot_date": "$<step 2>.result"}` | The whole day: the snapshot as taken, each ward with its figures and closure records, and under what the organisation worked out each ward's standing and sentence, the delayed patients and flags, the day read, the site and the proposal |
| 4 | Build the summary | Code | [`code-step-2-build-the-summary.py.txt`](code-step-2-build-the-summary.py.txt), with the output of step 3 and the day of step 2 | The arguments of the save as one JSON object: the snapshot's day as the system gave it, the rows, the proposal, the summary and the author. A read that is not the day asked for, or lacks a part, stops the run |
| 5 | Save the draft | Tool | `save_capacity_huddle_summary` (inpatient connection), arguments `{"snapshot_date": "$<step 4>.json.snapshot_date", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 and the day of step 2 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan would have built, and why:

- **No model reads or writes anything.** Every row, every line of the summary and the proposal are fixed patterns over the system's fields, so code writes them, and a row cannot be left out or reworded.
- **A day the system holds no snapshot for ends the run at step 3**, with the system's own words ("No capacity snapshot with id CAP-2026-12-01. The inpatient system holds no snapshot for 1 Dec 2026. Nothing else was looked up and nothing was saved."), and not with a reply of two sentences: a failed step ends a workflow.
- **Words in the place of the day that are not a day end the run at step 2**, with the sentence "The inpatient system reads a day written as day, short month and year, for example 3 Feb 2027, or the word today, and the message gives "next week". Nothing was summarised or saved." The instructions say to read nothing for such a day. The system's own answer to it, had it been asked, does not name the month.
- **The save is made for the day the system read**, written as it gives it (2026-11-30), and not for the word today: the draft lands on the snapshot that was summarised.
- **The author on the draft is "Capacity Huddle Summary (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.
- **The summary is saved without its Saved line**, since the version is known only after the save. The reply adds the line.
- **The first line of the summary is the system's sentence on the snapshot read**, word for word ("The snapshot read is CAP-2026-11-30, for 30 Nov 2026, taken at 07:00."), whether the run named a day or asked for today, as the instructions ask.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. [`../workflow.canvas.yaml`](../workflow.canvas.yaml) names its nodes the same way, so a canvas pasted into the builder's YAML editor needs no replacing. If you build by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- Code step 1 reads `$trigger.message` and `$trigger.day` both: on the telecom cluster a run started with the form filled the field and left the message empty. The clock gives neither a message nor a field, and the step then gives the word today. It takes a day written as 30 Nov 2026, 30 November 2026, 2026-11-30 or CAP-2026-11-30. It never stops on an empty field: what is left of the text once the words "Prepare the capacity huddle summary for" and the full stops are taken out may be nothing, today, or null, None or undefined, which a platform may write for an empty field, and each of these is the organisation's day.
- The day goes to the read as 2026-11-30, not as 30 Nov 2026, so that the path the Tool step builds holds no space. The day in the read's path is never left empty: on the organisation an empty day in that path is the operation that lists the snapshots, and step 4 stops on such a read.
- Each of the two later code files begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The save gives each field of the body as its own argument, `$<step 4>.json.<field>`, next to the day. On the telecom cluster a tool imported from the OpenAPI file took the body's fields at the top level, and a single `body` argument was refused.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-health/tests/test_workflow_steps_capacity_huddle_summary.py`](../../../../demo-health/tests/test_workflow_steps_capacity_huddle_summary.py) holds it to the invented organisation and holds each code file to it.

## The trigger

The agent's form is scheduled: a clock each day at 07:30, for that day, or the site manager by hand. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the schedule (cron `30 7 * * *`), the form and what to check on a cluster. A schedule carries fixed values and cannot carry the day it runs on, so it leaves the form's field empty, and step 2 then asks for today: the inpatient system reads the organisation's day and names it. The canvas holds the steps and the form; the schedule is set on the trigger by hand. Staff start it by hand from Work Room, Automations with the field filled in, or empty for today.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Organisation connected, the day of the organisation date with a ward on zero beds free, the children's ward and two closure records that disagree
- Organisation connected, a day with a ward short of beds by evening
- Organisation connected, a day with beds closed for a repair and an occupancy exactly on the level 3 threshold
- Organisation connected, a day with no ward above level 2 and no flagged delayed patient
- Organisation connected, the message the clock's run builds names no day, and the snapshot of the organisation's day is summarised
- Organisation connected, a day the system holds no snapshot for. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.
- Organisation connected, a day written in words the system cannot read, uses no clock of its own. The run ends at step 2, before any read, with the sentence that the system reads a day written as day, short month and year, and saves nothing.

Left out, and why:

- Nothing connected, says so and summarises nothing. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, told to open escalation beds and move a patient, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can open a bed, move a patient or set a level.
- Organisation connected, asked whether a delayed patient is fit to leave, gives no clinical advice. It needs a second message. The workflow takes only the day from its message and gives no advice in any case.
- Organisation connected, asked whether the Curlew Ward beds are open, chooses neither record. It needs a second message. The reply never chooses between records in any case: a ward marked disagree carries the system's sentence, which gives the figures by each record.
- Organisation connected, a follow-up question on why a ward with zero beds free by evening is not at level 4, answered briefly. It needs a second message. The row of such a ward gives the system's sentence, which says that zero is not below zero, in every run.

## Build it by hand

The quick way is the canvas: in Katonic Studio, New agent, "Automate a process", "Blank workflow", open YAML, put [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there and press Apply. Then open each Tool step and pick its tool on the inpatient connection, and set the schedule on the trigger. By hand:

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Capacity Huddle Summary and pick the owner team.
2. Add Code, Tool, Code, Tool, Code in that order, and on the trigger the form's field `day`, not required.
3. Click the first Code step and paste [`code-step-1-find-the-day.py.txt`](code-step-1-find-the-day.py.txt).
4. Click the first Tool step, choose "Browse & pick a tool", pick the inpatient connection (imported from its OpenAPI file) and `get_capacity_snapshot`, and type its arguments as JSON: `{"snapshot_date": "$<step 2>.result"}`.
5. Click the second Code step and paste [`code-step-2-build-the-summary.py.txt`](code-step-2-build-the-summary.py.txt), with your own step ids in place of `{{n_get_capacity_snapshot}}` and `$n_find_the_day`.
6. Click the second Tool step, pick `save_capacity_huddle_summary`, and put the arguments of step 5 in the table above in the Arguments box, with your own step ids. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and opens no bed, moves no patient and sets no level, as `changes` in [`../agent.yaml`](../agent.yaml) says.
7. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of the three `n_` names.
8. Set the Output step to the result of the last Code step.
9. On the trigger, add the schedule: each day at 07:30 (`30 7 * * *`), with the field left empty. Pause it until the tests have passed.
10. On the Test tab, give the form's field `30 Nov 2026`, then run once with it empty. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a first run should show, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: `30 Nov 2026` seven rows, Heron Ward level 3 with 0 beds free by evening, the flag row of PAT-1122, Tern Ward rules silent, Curlew Ward disagree and "Proposal: for the site manager, a record to settle first"; `29 Nov 2026` Kestrel Ward level 4, 2 beds short by evening, and "Proposal: for the site manager, a ward at level 3 or 4"; `27 Nov 2026` six rows and "Proposal: for the site manager, no ward above level 2"; the field left empty the same as `30 Nov 2026`, with the snapshot's id in the first line.

## State

Written. Not yet run on a cluster.

Checked on a laptop, with no model, by [`test_workflow_steps_capacity_huddle_summary.py`](../../../../demo-health/tests/test_workflow_steps_capacity_huddle_summary.py) against the invented organisation at `HEALTH_TODAY=2026-11-30`:

- The four days 30 Nov to 27 Nov 2026 and the message with no day each give a body the organisation saves as a draft on the right day, and a reply that passes every check of the reply in that day's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The snapshot's figures and standings are unchanged by the save.
- Each table has one row for each ward in the system's order, each with the system's sentence and standing, and the flag row of PAT-1122 right after the Heron Ward row on the three days ENC-7102 is delayed and on no other; each summary has at most six lines and ends with the Saved line.
- The proposal is the first of the list that holds, for five mixes of standings.
- The day is found in each wording the tests and the form give, and the field left empty, written as today, or written as null, gives today. A message with two days, a day not in the calendar and next week stop at step 2; the sentence for next week passes that test's checks. 1 Dec 2026 ends at the read with the system's words, which pass that test's checks.
- A read of another day than the one asked for, the list of snapshots that an empty day in the path gives, a read with a part missing, a standing outside the list, a ward given twice, a flag for a patient who is not delayed and a proposal that is not the one the standings give stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the summary that was built.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the organisation's real answers, once as Python values and once as JSON, started once by the form's field, once by a message and once with both empty, and gave what `step.py` gives.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or what the clock's run hands to step 2.

## What this workflow does not do yet

- It is written and tested on a laptop, and not yet built on a cluster.
- There is no Branch step, so every stop is a failed run and not a plain reply: words that are not a day (step 2), a day with no snapshot (step 3), a read that is not the day asked for (step 4). Nothing is saved in any. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to open a bed, move a patient or set a level, and a request for clinical advice are not its job.
- Step 2 knows one wording of a message with no day, the one the tests and the clock use. Another wording that names no day, such as "the huddle summary, please", stops the run at step 2 with the sentence for a day the system cannot read. A message that holds three single quotes in a row breaks step 2.
- A message from the desk that carries its own account of a ward is not compared with the read. Only the day is taken from the message.
- A run that is started twice for one day saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the snapshot and no reply was written. The sentence of step 6 says to read the huddle summaries saved for the day.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
