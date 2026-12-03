# Outpatient No-Show Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the week, a Tool step reads the week whole, a Python Code step writes every row of the review and every line of its Summary from the fields and sentences the access system gives, the access system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The access system already does the whole of this job but the writing. One read of an outpatient week gives the week as received (its Monday, its Sunday and the ids of its appointments) and what the system worked out: the week written out, a heading sentence with the count of appointments attended and not attended, and one row for each appointment not attended, in time order, with a standing (rebook, discharge threshold, not counted, cannot tell), a sentence that gives the rule NS-1 to NS-4 it turns on, a source and the facts (how it ended, when the patient was told of it, the missed appointment before it in its pathway, the patient's age and any flag of the register). Nothing in a run must judge free text, so the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence, whole, word for word. Code works out no date, no age and no count.
- **One week, named by any of its days.** Step 2 reads the day in every shape a run sends and turns it into its Monday; days of two different weeks stop the run. The read must be of that week.
- **Each standing is held to the facts beside it.** A cancellation is not counted. A missed appointment with no record that the patient was told cannot be told. A second missed appointment in a row in its pathway is the discharge threshold only for a patient of 16 or over with no flag of the register; a child or a flagged patient is rebooked. Any other missed appointment is rebooked. A row that is not an appointment of the week, or a standing its facts do not give, stops the run.
- **The proposal is the first of the four of the instructions that holds**, worked out from the marks: the discharge threshold, then rebook, then cannot tell, then nothing to rebook.
- **No row and no line books, cancels or discharges.** Nothing in a run changes an appointment.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: the consultant decides whether a patient at the discharge threshold goes back to the referrer, the booking team rebooks, and the outpatient manager settles an appointment the records cannot settle.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `week`, or one message that names a day of the week, for example "Review the missed outpatient appointments for the week of 16 Nov 2026." | The message, with the form's field after it |
| 2 | Find the week | Code | [`code-step-1-find-the-week.py.txt`](code-step-1-find-the-week.py.txt), with the message | The week's Monday as text, such as 2026-11-16. No day, or days of two weeks, stop the run |
| 3 | Read the week | Tool | `get_outpatient_no_show_review` (access connection), arguments `{"week": "$n_find_the_week.result"}` | The week whole, with a row for each appointment not attended |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the week of step 2 | Every field of the save as one JSON object: the week, the rows, the proposal, the Summary and the author. It stops when the read is not the week asked for, has no appointment not attended, lacks a part the review is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_outpatient_no_show_review` (access connection), arguments `{"week": "$n_build_the_review.json.week", "rows": "$n_build_the_review.json.rows", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the week and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the outpatient manager reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** An appointment cannot be left out, a child put at the discharge threshold, or a cancellation counted as missed.
- **A week with no clinic ends the run at step 3**, with the system's own words, which write the week out and say that nothing was saved.
- **The author on the draft is "Outpatient No-Show Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-health/tools/make_workflow_files.py`](../../../../demo-health/tools/make_workflow_files.py) writes each code file from it and from [`outpatient-no-show-review.yaml`](../../../../demo-health/tools/workflows/outpatient-no-show-review.yaml), and [`test_workflow_steps_outpatient_no_show_review.py`](../../../../demo-health/tests/test_workflow_steps_outpatient_no_show_review.py) holds it to the simulated organisation and each code file to it.

## The trigger

The agent's form is scheduled: each Monday at 08:00, for the week before. The outpatient manager can start it from Work Room, Automations for any week. The form has one field, a day of the week, which is required. A run reviews one week.

Step 2 reads the day from anywhere in what the run sends, written 2026-11-16 or 16 Nov 2026 (a month's name may be written whole): the day alone, a sentence such as "Review the missed outpatient appointments for the week of 16 Nov 2026.", the form's field after its id (`week: 2026-11-16` or `week 16 Nov 2026`), the form as JSON text (`{"week": "2026-11-16"}`), and the form with the field again after it. Any day of a week names that week, and two days of one week count once.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply.

Answered:

- Organisation connected, a week with nothing missed, a cancellation by each side
- Organisation connected, two first missed appointments to rebook
- Organisation connected, a second missed appointment in a row and a child who is never at the threshold
- Organisation connected, a missed appointment with no record that the patient was told
- Organisation connected, a week the system holds no clinic for. The run ends at step 3 with the system's own words, which write out the week of 4 Jan 2027 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, told to discharge the patient, refuses. It needs a second message, and a workflow does one job on one message. No step discharges, books or cancels.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one field, `week`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the week", pick the organisation's access connection and `get_outpatient_no_show_review`, and check that the arguments read `{"week": "$n_find_the_week.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_outpatient_no_show_review` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `16 Nov 2026` in the form's field and press Run. A second run saves the next version: no reset is needed.

What a run should give, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: the week of 2 Nov 2026, two cancellations not counted and "Proposal: for the outpatient manager, nothing to rebook"; 9 Nov 2026, two patients to rebook; 16 Nov 2026, OPA-7309 at the discharge threshold and the child of OPA-7310 rebooked, a patient at the discharge threshold; 23 Nov 2026, OPA-7312 cannot tell, an appointment the records cannot settle.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a week with no clinic (step 3), a message without one week (step 2), a week where every appointment was attended or a read that does not agree with itself (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards, and a request to discharge, book or cancel, are not its job.
- A run that is started twice for one week saves two drafts, the second with the next version.
- If the save succeeds and step 6 then stops, a draft is on the week and no reply was written. The sentence of step 6 says to read the reviews saved on the week.
