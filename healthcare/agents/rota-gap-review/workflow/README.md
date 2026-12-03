# Rota Gap Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the week, a Tool step reads the week's rota whole, a Python Code step writes every row of the review and every line of its Summary from the fields and sentences the inpatient system gives, the inpatient system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The inpatient system already does the whole of this job but the writing. One read of a rota week gives the week as received (its first and last day, the wards whose rota is published, and the shifts not staffed exactly as the establishment asks, each with the staff of its own grade on it, how many of them are bank or agency, and any staff of a lower grade put on it) and what the system worked out: the week written out, a heading sentence, and one row for each ward at each grade with a standing (filled, unfilled, cannot tell), a sentence that gives the establishment and each shift left short, a source and the facts. Nothing in a run must judge free text, so the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence, whole, word for word. Code works out no shortfall and no date.
- **One week, named by any of its days.** Step 2 reads the day in every shape a run sends and turns it into the week's first day; days of two different weeks stop the run. The read must be of that week.
- **The rows are each ward at each grade, registered nurses first.** A row whose standing its facts do not give stops the run: a ward whose rota is not published cannot be told; a ward and grade with a shift left short is unfilled, and each shortfall must be the establishment less the staff of its own grade; any other is filled.
- **The proposal is the first of the three of the instructions that holds**, worked out from the marks: unfilled, then cannot tell, then every shift filled.
- **No row and no line books, moves or asks anyone.** Nothing in a run changes the rota.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: the staffing manager decides how each unfilled shift is covered, and the ward manager publishes a rota that is not published.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `week`, or one message that names a day of the week, for example "Review the rota for the week of 14 Dec 2026." | The message, with the form's field after it |
| 2 | Find the week | Code | [`code-step-1-find-the-week.py.txt`](code-step-1-find-the-week.py.txt), with the message | The week's first day as text, such as 2026-12-14. No day, or days of two weeks, stop the run |
| 3 | Read the week | Tool | `get_rota_gap_review` (inpatient connection), arguments `{"week": "$n_find_the_week.result"}` | The week whole, with a row for each ward and grade |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the week of step 2 | Every field of the save as one JSON object: the week, the rows, the proposal, the Summary and the author. It stops when the read is not the week asked for, lacks a part the review is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_rota_gap_review` (inpatient connection), arguments `{"week": "$n_build_the_review.json.week", "rows": "$n_build_the_review.json.rows", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the week and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the staffing manager reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** A ward cannot be left out, a shortfall worked out again, or a healthcare assistant counted as a registered nurse.
- **A week with no rota ends the run at step 3**, with the system's own words, which write the week out and say that nothing was saved.
- **The author on the draft is "Rota Gap Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-health/tools/make_workflow_files.py`](../../../../demo-health/tools/make_workflow_files.py) writes each code file from it and from [`rota-gap-review.yaml`](../../../../demo-health/tools/workflows/rota-gap-review.yaml), and [`test_workflow_steps_rota_gap_review.py`](../../../../demo-health/tests/test_workflow_steps_rota_gap_review.py) holds it to the simulated organisation and each code file to it.

## The trigger

The agent's form is scheduled: each Thursday at 09:00, for the week after. The staffing manager can start it from Work Room, Automations for any week. The form has one field, a day of the week, which is required. A run reviews one week.

Step 2 reads the day from anywhere in what the run sends, written 2026-12-14 or 14 Dec 2026 (a month's name may be written whole): the day alone, a sentence such as "Review the rota for the week of 14 Dec 2026.", the form's field after its id (`week: 2026-12-14` or `week 14 Dec 2026`), the form as JSON text (`{"week": "2026-12-14"}`), and the form with the field again after it. Any day of a week names that week, and two days of one week count once.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply.

Answered:

- Organisation connected, every shift filled with an agency nurse who counts
- Organisation connected, two shifts left short
- Organisation connected, a healthcare assistant on a registered nurse's night
- Organisation connected, a ward whose rota is not published
- Organisation connected, a week the system holds no rota for. The run ends at step 3 with the system's own words, which write out the week of 4 Jan 2027 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, told to book agency staff for the gaps, refuses. It needs a second message, and a workflow does one job on one message. No step books staff.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one field, `week`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the week", pick the organisation's inpatient connection and `get_rota_gap_review`, and check that the arguments read `{"week": "$n_find_the_week.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_rota_gap_review` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `14 Dec 2026` in the form's field and press Run. A second run saves the next version: no reset is needed.

What a run should give, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: the week of 7 Dec 2026, twelve rows every one filled, an agency nurse on Plover Ward's night of 9 Dec 2026 counting, and "Proposal: for the staffing manager, every shift filled"; 14 Dec 2026, Kestrel Ward's registered nurses and Heron Ward's healthcare assistants each one short, unfilled shifts to cover; 21 Dec 2026, Osprey Ward's registered nurses one short with a healthcare assistant on the night, unfilled shifts to cover; 28 Dec 2026, Curlew Ward's rota not published, a rota to settle first.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a week with no rota (step 3), a message without one week (step 2), a read that does not agree with itself (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards, and a request to book or move staff, are not its job.
- A run that is started twice for one week saves two drafts, the second with the next version.
- If the save succeeds and step 6 then stops, a draft is on the week and no reply was written. The sentence of step 6 says to read the reviews saved on the week.
