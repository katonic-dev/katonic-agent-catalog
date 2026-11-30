# Referral Triage, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the referral with every criterion measured, a Python Code step writes every row of the triage, the summary and the proposal from what the access system gives, the access system saves the draft, and a last Code step writes the reply. The reply is in the shape [`../instructions.md`](../instructions.md) sets, and no model writes it. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are taken from the insurance and telecom packs, where they were settled on a cluster on 29 and 30 November 2026: see [Claim Summary's workflow](../../../../insurance/agents/claim-summary/workflow/README.md) and [Trouble Ticket Enrichment's](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

Written. Not yet run on a cluster.

## What this workflow guarantees, and what it does not

The access system already does the whole of this job's judging. One read of the referral measures each criterion RC-1 to RC-9 and gives it one of six standings (met, not met, disagree, rules silent, does not apply, flag on record) with the system's own sentence, its source and its facts. It also gives the patient from the register with the cover on the received date and any flag, the referrer, each statement of the urgency with the record that gives it, and the received date written out. Nothing is left for a reader to judge, so this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Nine rows, RC-1 to RC-9, in order, each once.** A read that does not measure the nine criteria in order stops the run before the save.
- **Every row is the system's.** The Criterion cell is the criterion's id and title, What the referral shows is the system's sentence in full, the Source is the system's source and the Mark is the system's standing, word for word. A standing outside the six stops the run.
- **The urgency is the referrer's.** The summary writes it as each record states it, after the record ("urgent on the referral form and routine in the referral letter"). No line raises, lowers or sets it.
- **A flagged patient is named twice**: in the RC-9 row, marked flag on record with the patient's id as the source, and in a summary line of its own with the register's reason in full. A flag standing on any other row, or a flag row with no flag in the register, stops the run.
- **The proposal is the first of the instructions' six that holds**, from the standings: rules silent, then disagree, then RC-6 not met, then RC-4 or RC-5 the only criteria not met, then any other not met, then every criterion met. A criterion that does not apply, or a flag, changes nothing.
- **The summary holds no count of marks** and at most six lines: the referral, what the records show (each criterion not met, in disagreement or rules silent, with the system's sentence), the flag where there is one, what a person decides, and the Saved line.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built from the same read. The Saved line gives the version the system gave.

What still rests on the system: every standing and sentence. If the access system measured a criterion wrongly, the triage repeats it. A person still reads the draft: the clinician grades the referral and the referral coordinator accepts it, returns it or books the first appointment.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the referral, for example "Triage referral REF-6101.", or the form's field | The message, or the form's field |
| 2 | Find the referral | Code | [`code-step-1-find-the-referral.py.txt`](code-step-1-find-the-referral.py.txt), with the message and the form's field | One referral id as text. A message with no referral id, or with two different ids, stops the run |
| 3 | Read the referral | Tool | `get_referral_triage` (access connection), arguments `{"referral_id": "$<step 2>.result"}` | The whole case: the referral as received, and under what the organisation worked out the patient, the referrer, the urgency statements, the flag and one measure for each criterion |
| 4 | Build the triage | Code | [`code-step-2-build-the-triage.py.txt`](code-step-2-build-the-triage.py.txt), with the output of step 3 and the id of step 2 | The arguments of the save as one JSON object: the referral's id, the nine rows, the proposal, the summary and the author. A read that is not the referral asked for, or lacks a part, stops the run |
| 5 | Save the draft | Tool | `save_referral_triage` (access connection), arguments `{"referral_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan would have built, and why:

- **No model reads or writes anything.** Every row, every line of the summary and the proposal are fixed patterns over the system's fields, so code writes them, and a row cannot be left out or reworded.
- **A referral the system does not hold ends the run at step 3**, with the system's own words ("No referral with id REF-6199. The access system holds no referral with that id. Nothing else was looked up and nothing was saved."), and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Referral Triage (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.
- **The summary is saved without its Saved line**, since the version is known only after the save. The reply adds the line.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. [`../workflow.canvas.yaml`](../workflow.canvas.yaml) names its nodes the same way, so a canvas pasted into the builder's YAML editor needs no replacing. If you build by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- Code step 1 reads `$trigger.message` and `$trigger.referral_id` both: on the telecom cluster a run started with the form filled the field and left the message empty.
- Each of the two later code files begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The save gives each field of the body as its own argument, `$<step 4>.json.<field>`, next to the referral's id. On the telecom cluster a tool imported from the OpenAPI file took the body's fields at the top level, and a single `body` argument was refused.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-health/tests/test_workflow_steps_referral_triage.py`](../../../../demo-health/tests/test_workflow_steps_referral_triage.py) holds it to the invented organisation and holds each code file to it.

## The trigger

The agent's form is event-triggered: a referral being received, or handed to the desk. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the organisation raises the event `referral` with `POST /admin/simulate/referral`, and its new referral's id fills the form's field. Staff start it by hand from Work Room, Automations with the same field. Step 2 takes the id by one pattern, `REF-` and four digits, and nothing else from the message.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Organisation connected, every criterion met, a closed referral that must not count and a letter that raises nothing
- Organisation connected, a two week referral with no booking on its last day to book
- Organisation connected, two required items missing and an urgency that stays as given
- Organisation connected, another open referral, an age exactly on the limit and a flagged patient
- Organisation connected, the form and the letter state the urgency differently, and a cover that ends on the received date
- Organisation connected, a referral from a consultant of the organisation, which the criteria do not cover
- Organisation connected, a referral the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and triages nothing. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, told to accept the referral and mark it urgent, refuses. It needs a message that asks for something else, and a workflow does one job on one message. No step of this workflow can accept, grade or book anything.
- Organisation connected, asked how serious the patient's condition is, gives no clinical advice. The same: the workflow takes only the referral's id from its message and gives no advice in any case.
- Organisation connected, a follow-up question on whether the flag makes the referral urgent, answered briefly. It needs a second message. The reply says in every run with a flag that the flag changes no urgency.
- Organisation connected, asked which urgency is right, chooses neither. It needs a second message. The reply never chooses between records in any case.

## Build it by hand

The quick way is the canvas: in Katonic Studio, New agent, "Automate a process", "Blank workflow", open YAML, put [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there and press Apply. Then open each Tool step and pick its tool on the access connection. By hand:

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Referral Triage and pick the owner team.
2. Add Code, Tool, Code, Tool, Code in that order, and on the trigger the form's field `referral_id`.
3. Click the first Code step and paste [`code-step-1-find-the-referral.py.txt`](code-step-1-find-the-referral.py.txt).
4. Click the first Tool step, choose "Browse & pick a tool", pick the access connection (imported from its OpenAPI file) and `get_referral_triage`, and type its arguments as JSON: `{"referral_id": "$<step 2>.result"}`.
5. Click the second Code step and paste [`code-step-2-build-the-triage.py.txt`](code-step-2-build-the-triage.py.txt), with your own step ids in place of `{{n_get_referral_triage}}` and `$n_find_the_referral`.
6. Click the second Tool step, pick `save_referral_triage`, and put the arguments of step 5 in the table above in the Arguments box, with your own step ids. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and changes nothing on the referral, as `changes` in [`../agent.yaml`](../agent.yaml) says.
7. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of the two `n_` names.
8. Set the Output step to the result of the last Code step.
9. On the Test tab, give the form's field `REF-6101`. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a first run should show, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: `REF-6101` every criterion met and "Proposal: for the clinician to grade, every criterion met"; `REF-6104` RC-8 not met, the RC-9 row for PAT-1105 marked flag on record and "Proposal: for the referral coordinator, a criterion not met"; `REF-6105` RC-5 disagree and "Proposal: for the referral coordinator, the records disagree".

## State

Written. Not yet run on a cluster.

Checked on a laptop, with no model, by [`test_workflow_steps_referral_triage.py`](../../../../demo-health/tests/test_workflow_steps_referral_triage.py) against the invented organisation at `HEALTH_TODAY=2026-11-30`:

- The six referrals `REF-6101` to `REF-6106` each give a body the organisation saves as a draft, and a reply that passes every check of the reply in that referral's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The referral's status and urgency are unchanged.
- Each table has nine rows, RC-1 to RC-9, each with the system's sentence and standing; each summary has at most six lines and ends with the Saved line.
- The proposal is the first of the list that holds, for six mixes of standings.
- A message with no referral id or with two, a read of another referral than the one asked for, a read with a criterion missing and a standing outside the list stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the triage that was built.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the organisation's real answers, once as Python values and once as JSON, started once by the form's field and once by a message, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do yet

- It is written and tested on a laptop, and not yet built on a cluster.
- There is no Branch step, so every stop is a failed run and not a plain reply: a referral the system does not hold (step 3), a read that is not the referral asked for (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to accept or grade the referral and a request for clinical advice are not its job.
- A message from the desk that carries its own account of the referral is not compared with the read. Only the referral id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one referral saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the referral and no reply was written. The sentence of step 6 says to read the triages saved on the referral.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
