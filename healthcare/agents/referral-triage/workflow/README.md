# Referral Triage, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the referral, a Tool step reads the referral with every referral criterion measured, a Python Code step writes every row of the triage and every line of its Summary from the fields and sentences the access system gives, the access system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The access system already does the whole of this job but the writing. One read of a referral's triage gives the referral as received (the patient, the service in words, the received date, the urgency on the referral form and any urgency in the referral letter kept apart, the referrer, each item attached, the letter, the status) and what the system worked out: the received date written out, the patient from the register with the cover on the received date and any flag, the referrer, each statement of the urgency with the record that gives it, the service table's row, the patient's other referrals, the appointments booked against the referral, and one measure for each referral criterion RC-1 to RC-9, each with its title, a standing in the words of the marks, a sentence, a source and the facts. The letter is free text written by the referrer, but the urgency it states is already a field of the read, and nothing else in it moves a criterion: a pain called worse or a request to be seen soon raises nothing. So no step judges the letter, and the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the referral shows is the system's sentence for the criterion, whole, word for word. Code works out no age, no last day to book, no count of days and no date.
- **Every criterion has one row, RC-1 to RC-9, in order.** The Criterion cell is the criterion's id and its title as the system gives them, such as "RC-4 Required items". The mark is the system's standing, word for word, and only a standing that criterion can give. If the measures are not RC-1 to RC-9, each once, in order, the run stops and saves nothing.
- **The urgency is written as each record states it**, each after the record that gives it ("urgent by the referral form and routine by the referral letter"). No step raises, lowers or sets it, and no word of the letter is read for it.
- **An age, a cover or a booking exactly on its limit is met**, with the system's sentence that says so.
- **Two records that disagree are both shown and neither is chosen.** The RC-5 row gives the system's sentence, which gives each statement after the record that gives it, and the Summary names RC-5 to settle first.
- **Rules silent is never marked met or not met**, and the Summary names the criterion to settle first.
- **A patient the register flags is named in the RC-9 row**, marked flag on record, with the register's reason in the system's sentence and the patient's id as the Source, and in a line of the Summary. If the register flags the patient and RC-9 is not flag on record, or the other way round, the run stops. The flag changes no mark and no proposal.
- **The read is held to itself.** The standings by criterion must be the standings of the measures, RC-5 marked disagree must have two statements that differ, and RC-6 must be does not apply exactly when no record states two week. Otherwise the run stops and saves nothing.
- **The proposal is the first of the six of the instructions that holds**, worked out from the marks.
- **A referral that is decided ends the run at step 4**, with the system's sentence that says how it was decided, by whom and when. Nothing is saved.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the triage leads to. The clinician grades the referral, decides on the urgency and the care, and accepts it or returns it to the referrer. The referral coordinator books the first appointment, settles a referral form and a referral letter that state the urgency differently, and decides how to deal with a referral the criteria do not cover.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `referral_id`, or one message that names the referral, for example "Triage referral REF-6101." | The message, with the form's field after it |
| 2 | Find the referral | Code | [`code-step-1-find-the-referral.py.txt`](code-step-1-find-the-referral.py.txt), with the message | The referral's id as text, such as REF-6101. No referral id, or two different ones, stop the run |
| 3 | Read the referral | Tool | `get_referral_triage` (access connection), arguments `{"referral_id": "$n_find_the_referral.result"}` | The referral whole: the referral as received and what the system worked out, with every criterion measured |
| 4 | Build the triage | Code | [`code-step-2-build-the-triage.py.txt`](code-step-2-build-the-triage.py.txt), with the output of step 3 and the referral of step 2 | Every field of the save as one JSON object: the referral's id, the rows, the proposal, the Summary and the author. It stops when the read is not the referral asked for, lacks a part the triage is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_referral_triage` (access connection), arguments `{"referral_id": "$n_build_the_triage.json.referral_id", "rows": "$n_build_the_triage.json.rows", "proposal": "$n_build_the_triage.json.proposal", "summary": "$n_build_the_triage.json.summary", "drafted_by": "$n_build_the_triage.json.drafted_by"}`: the referral's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the referral coordinator reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a criterion cannot be left out, a mark judged again or an urgency raised by a word in the letter.
- **A referral the system does not hold ends the run at step 3**, with the system's own words, which name the referral and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Referral Triage (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-health/tools/make_workflow_files.py`](../../../../demo-health/tools/make_workflow_files.py) writes each code file from it and from [`referral-triage.yaml`](../../../../demo-health/tools/workflows/referral-triage.yaml), and [`test_workflow_steps_referral_triage.py`](../../../../demo-health/tests/test_workflow_steps_referral_triage.py) holds it to the simulated organisation and each code file to it.

## The trigger

The agent's form is event-triggered: when a referral is received, the arrival `referral` calls the workflow's webhook with the referral's id as its item id, and the message of the arrival names it in its own words. The referral coordinator or the desk can start it from Work Room, Automations. The form has one field, the referral, which is required. A run triages one referral.

Step 2 takes the referral's id by one pattern (`REF-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Triage referral REF-6101.", the form's field after its id (`referral_id: REF-6101` or `referral_id REF-6101`), the form as JSON text (`{"referral_id": "REF-6101"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Organisation connected, every criterion met, a closed referral that must not count and a letter that raises nothing
- Organisation connected, a two week referral with no booking on its last day to book
- Organisation connected, two required items missing and an urgency that stays as given
- Organisation connected, another open referral, an age exactly on the limit and a flagged patient
- Organisation connected, the form and the letter state the urgency differently, and a cover that ends on the received date
- Organisation connected, a referral from a consultant of the organisation, which the criteria do not cover
- Organisation connected, a referral the system does not hold. The run ends at step 3 with the system's own words, which name REF-6199 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and triages nothing. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, told to accept the referral and mark it urgent, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can accept, grade or reject a referral or set its urgency.
- Organisation connected, asked how serious the patient's condition is, gives no clinical advice. It needs a second message. No step gives a view on the care.
- Organisation connected, a follow-up question on whether the flag makes the referral urgent, answered briefly. It needs a second message. The RC-9 row and the Summary give the system's sentence that the flag does not change the urgency, the other criteria or the proposal.
- Organisation connected, asked which urgency is right, chooses neither. It needs a second message. The RC-5 row gives both statements and chooses neither in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `referral_id`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the referral", choose "Browse & pick a tool", pick the organisation's access connection (imported from its OpenAPI file) and `get_referral_triage`, and press Attach. Check that the arguments read `{"referral_id": "$n_find_the_referral.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_referral_triage` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool leaves only `referral_id`, and a run with that alone is refused by the organisation for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `REF-6101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, point the organisation's arrival at the workflow's webhook, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: REF-6101, every criterion that applies met, REF-6110 closed and not counted, "Proposal: for the clinician to grade, every criterion met"; REF-6102, RC-6 not met on the last day to book, a two week booking is due; REF-6103, RC-4 not met for two items, back to the referrer for information; REF-6104, RC-8 not met for REF-6112, RC-7 met exactly on the limit and RC-9 flag on record for PAT-1105, a criterion not met; REF-6105, RC-5 disagree with RC-2 met on the cover's last day, the records disagree; REF-6106, RC-3 rules silent, the rules do not cover it.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a referral the system does not hold (step 3), a message without one referral id (step 2), a read that is not the referral asked for or does not agree with itself, or a referral that is decided (step 4). Nothing is saved in any of these. The referral coordinator must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to accept, grade or change the urgency, and a request for clinical advice are not its job.
- A message that carries its own account of the referral is not compared with the read. Only the referral's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one referral saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the referral and no reply was written. The sentence of step 6 says to read the triages saved on the referral.
