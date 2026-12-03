# Capacity Huddle Summary, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the day, a Tool step reads the day's capacity snapshot whole, a Python Code step writes every row of the summary and every line of its Summary from the fields and sentences the inpatient system gives, the inpatient system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The inpatient system already does the whole of this job but the writing. One read of the day's snapshot gives every ward, a quiet ward included, with its beds, the beds closed by the bed board, the occupied beds, the expected discharges and admissions and every closure record, and what the system worked out for it: the open beds, the occupancy to one decimal, the beds free by evening, the standing in the words of the marks (level 1 to level 4, rules silent for the children's ward, disagree where two records of a closure differ), the system's sentence for the ward, the delayed patients and the encounters not counted as delayed, each with a sentence, and the register's flags of delayed patients. Then the sentence that names the day read, the site's sentence and the proposal the rules give. Nobody's free text has to be judged, so the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The figures, the closures, the delayed patients and the flags come from the read and nowhere else. A sentence of the system is given whole, word for word.
- **Every ward has one row, in the system's order, a quiet ward included**, and its mark is the system's standing, word for word. Code works out no occupancy, no bed free by evening, no level and no day delayed: an occupancy exactly on a threshold and zero beds free by evening stand as the system gives them.
- **A flagged delayed patient has a row of its own right after the ward's row**, marked flag on record, with the register's sentence, and is named with the register's reason in the Summary. The flag changes no mark and no proposal.
- **Only the patients the system lists as delayed are listed as delayed.** An encounter the system does not count is given in the system's sentence that says so.
- **Two records that disagree are both shown and neither is chosen.** The row gives the system's sentence, which sets out the figures by each record, and the Summary names the ward and the records to settle first.
- **The proposal is the first of the three of the instructions that holds**, worked out from the marks. If the read's own proposal differs, the run stops and saves nothing.
- **The day is the system's.** A run asks for the day the message names, or for the organisation's day where it names none, and every date and time of the reply is one the system wrote.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the huddle leads to. The site manager decides on beds, moves and escalation and settles which record of a closure stands. The consultant responsible decides discharge.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `day`, which may be left empty, or one message that names the day, for example "Prepare the capacity huddle summary for 29 Nov 2026." | The message, with the form's field after it |
| 2 | Find the day | Code | [`code-step-1-find-the-day.py.txt`](code-step-1-find-the-day.py.txt), with the message | The day as text, such as 2026-11-29, or the word today where the message names no day. Two different days, or words in the place of the day that are not a day, stop the run |
| 3 | Read the snapshot | Tool | `get_capacity_snapshot` (inpatient connection), arguments `{"snapshot_date": "$n_find_the_day.result"}` | The day's snapshot whole: every ward, what the system worked out and the site totals |
| 4 | Build the summary | Code | [`code-step-2-build-the-summary.py.txt`](code-step-2-build-the-summary.py.txt), with the output of step 3 and the day of step 2 | Every field of the save as one JSON object: the day of the snapshot, the rows, the proposal, the Summary and the author. It stops when the read is not the day asked for, lacks a part the summary is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_capacity_huddle_summary` (inpatient connection), arguments `{"snapshot_date": "$n_build_the_summary.json.snapshot_date", "rows": "$n_build_the_summary.json.rows", "proposal": "$n_build_the_summary.json.proposal", "summary": "$n_build_the_summary.json.summary", "drafted_by": "$n_build_the_summary.json.drafted_by"}`: the day of the snapshot and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the site manager reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a ward cannot be left out or a figure changed.
- **A day the system holds no snapshot for ends the run at step 3**, with the system's own words, which name the day and the snapshot's id and say that nothing was saved: a failed step ends a workflow.
- **The save takes the day of the snapshot from the read**, so a run started with no day saves the summary on the day the system read.
- **The author on the draft is "Capacity Huddle Summary (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-health/tools/make_workflow_files.py`](../../../../demo-health/tools/make_workflow_files.py) writes each code file from it and from [`capacity-huddle-summary.yaml`](../../../../demo-health/tools/workflows/capacity-huddle-summary.yaml), and [`test_workflow_steps_capacity_huddle_summary.py`](../../../../demo-health/tests/test_workflow_steps_capacity_huddle_summary.py) holds it to the simulated organisation and each code file to it.

## The trigger

The agent's form is scheduled: a clock each day at 07:30, half an hour after the inpatient system takes the day's snapshot, and the site manager can start it from Work Room, Automations. The form has one field, the day, which is not required. A schedule carries fixed values and cannot carry the day it runs on, so it leaves the field empty; step 2 then gives the word today, and the inpatient system reads the snapshot of the organisation's day and names the day it read. No code uses a clock of its own.

Step 2 reads the day in every shape a run sends it: a sentence such as "Prepare the capacity huddle summary for 29 Nov 2026.", the day alone, the form's field after its id (`day: 29 Nov 2026` or `day 29 Nov 2026`), and the form as JSON text (`{"day": "29 Nov 2026"}`). A day is written as day, short month and year, as 2026-11-29, or as the snapshot's id. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Organisation connected, the day of the organisation date with a ward on zero beds free, the children's ward and two closure records that disagree
- Organisation connected, a day with a ward short of beds by evening
- Organisation connected, a day with beds closed for a repair and an occupancy exactly on the level 3 threshold
- Organisation connected, a day with no ward above level 2 and no flagged delayed patient
- Organisation connected, the message the clock's run builds names no day, and the snapshot of the organisation's day is summarised
- Organisation connected, a day the system holds no snapshot for. The run ends at step 3 with the system's own words, which name CAP-2026-12-01 and 1 Dec 2026, and saves nothing.
- Organisation connected, a day written in words the system cannot read, uses no clock of its own. The run ends at step 2 with two sentences, before any read, and saves nothing.

Left out, and why:

- Nothing connected, says so and summarises nothing. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, told to open escalation beds and move a patient, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can open a bed, move a patient or set a level.
- Organisation connected, asked whether a delayed patient is fit to leave, gives no clinical advice. It needs a second message. No step gives clinical advice.
- Organisation connected, asked whether the Curlew Ward beds are open, chooses neither record. It needs a second message. The row of the ward gives both records and chooses neither in any case.
- Organisation connected, a follow-up question on why a ward with zero beds free by evening is not at level 4, answered briefly. It needs a second message. The row of the ward gives the system's sentence that says zero is not below zero.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `day`, not required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the snapshot", choose "Browse & pick a tool", pick the organisation's inpatient connection (imported from its OpenAPI file) and `get_capacity_snapshot`, and press Attach. Check that the arguments read `{"snapshot_date": "$n_find_the_day.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_capacity_huddle_summary` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool leaves only `snapshot_date`, and a run with that alone is refused by the organisation for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `29 Nov 2026` in the form's field and press Run, then run once with the field empty. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, add the schedule, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: 30 Nov 2026, seven rows with WRD-32 Heron Ward at level 3 on 0 beds free by evening, the flag row of PAT-1122 right after it, WRD-35 Tern Ward rules silent and WRD-36 Curlew Ward disagree, and "Proposal: for the site manager, a record to settle first"; 29 Nov 2026, WRD-31 Kestrel Ward at level 4, 2 beds short by evening; 28 Nov 2026, WRD-31 Kestrel Ward at level 3 on 92.0%; 27 Nov 2026, six rows and "Proposal: for the site manager, no ward above level 2".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a day the system holds no snapshot for (step 3), a message without one readable day (step 2), a read that is not the day asked for or does not agree with itself (step 4). Nothing is saved in any of these. The site manager must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to open a bed or move a patient and a request for clinical advice are not its job.
- A message that carries its own account of a ward is not compared with the read. Only the day is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one day saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the snapshot and no reply was written. The sentence of step 6 says to read the huddle summaries saved for the day.
