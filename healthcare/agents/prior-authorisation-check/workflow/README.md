# Prior Authorisation Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the request, a Tool step reads the request with every payer rule measured, a Python Code step writes every row of the check and every line of its Summary from the fields and sentences the revenue system gives, the revenue system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The revenue system already does the whole of this job but the writing. One read of a prior authorisation request's check gives the request as held (the patient, the payer, the coverage, the procedure, the units, the planned date, the referral, the clinic, each document held and the payer's replies) and what the system worked out: the patient from the register with any flag, the payer, the procedure and the clinic by name, the coverage with whether it is active on the planned date, the referral with the procedure code it names, the approvals on file, and one or more measures for each payer rule PR-1 to PR-9 and one for a flagged patient, each with a standing in the words of the marks, a sentence, a source and the facts (for PR-4, each document the payer asks for with its kind and its state). Then the proposal the rules give. The payer's words in a pended reply are quoted inside the system's sentence and judged by no step, so the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the measure, whole, word for word. Code works out no date, no count of days, no units left and no limit.
- **Every measure has one row, in the system's order**, then the row for a flagged patient. The mark is the system's standing, word for word, and only a standing that rule can give. If the measures are not PR-1 to PR-9, each once but PR-3 and PR-6 (one pair for each approval on file), with the flag's measure last exactly where the register flags the patient, the run stops and saves nothing.
- **The documents row lists each document the payer asks for**, after the system's sentence, by name with its kind and its state, separated by semicolons. If the states do not give the row's standing, the run stops.
- **A coverage on its last day and units equal to the limit are met**, with the system's sentence that says so.
- **A pended request is written as open**, with the system's sentence that gives the date the payer pended it and what it asked for. The Summary gives that sentence too. No row and no line says that a request is denied or refused.
- **Two records that disagree are both shown and neither is chosen.** The row gives the system's sentence, which gives each code after the record that gives it, and the Summary names PR-5 to settle first.
- **Rules silent is never marked needed or not needed**, and the documents row names no document asked where the system says they cannot be told.
- **A patient the register flags has a row of their own**, Check "Vulnerable patient", Rule "-", Source the patient's id, marked recorded, with the register's sentence, and is named with the register's reason in the Summary. The flag changes no mark and no proposal.
- **The proposal is the first of the five of the instructions that holds**, worked out from the marks. If the read's own proposal differs, the run stops and saves nothing.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the check leads to. The authorisation officer decides whether a request goes to the payer and sends it, settles with the clinic a referral and a request that name different procedures, deals with what a payer asked for when it pended a request, and decides how to deal with a procedure the payer's rules are silent on.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `request_id`, or one message that names the request, for example "Check prior authorisation PA-8101." | The message, with the form's field after it |
| 2 | Find the request | Code | [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt), with the message | The request's id as text, such as PA-8101. No request id, or two different ones, stop the run |
| 3 | Read the request | Tool | `get_authorisation_check` (revenue connection), arguments `{"request_id": "$n_find_the_request.result"}` | The request whole: the request as held, what the system worked out and the proposal the rules give |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the request of step 2 | Every field of the save as one JSON object: the request's id, the rows, the proposal, the Summary and the author. It stops when the read is not the request asked for, lacks a part the check is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_authorisation_check` (revenue connection), arguments `{"request_id": "$n_build_the_check.json.request_id", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the request's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the authorisation officer reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a rule cannot be left out, a mark judged again or a pended request called refused.
- **A request that is sent ends the run at step 4**, with the system's sentence that says when it was sent, to which payer and by whom, and that it waits for the answer. Nothing is saved.
- **A request the system does not hold ends the run at step 3**, with the system's own words, which name the request and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Prior Authorisation Check (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-health/tools/make_workflow_files.py`](../../../../demo-health/tools/make_workflow_files.py) writes each code file from it and from [`prior-authorisation-check.yaml`](../../../../demo-health/tools/workflows/prior-authorisation-check.yaml), and [`test_workflow_steps_prior_authorisation_check.py`](../../../../demo-health/tests/test_workflow_steps_prior_authorisation_check.py) holds it to the simulated organisation and each code file to it.

## The trigger

The agent's form is event-triggered: when a procedure is booked that may need the payer's authorisation, the arrival `procedure-booked` calls the workflow's webhook with the request's id as its item id, and the message of the arrival names it in its own words and again in the message the tests send. The authorisation officer or the desk can start it from Work Room, Automations. The form has one field, the prior authorisation request, which is required. A run checks one request.

Step 2 takes the request's id by one pattern (`PA-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Check prior authorisation PA-8101.", the form's field after its id (`request_id: PA-8101` or `request_id PA-8101`), the form as JSON text (`{"request_id": "PA-8101"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Organisation connected, every rule met and every document complete, ready to send
- Organisation connected, a request the payer has pended, with coverage on its last day and units exactly on the limit
- Organisation connected, an earlier approval already covers the sessions, satisfied and not needed
- Organisation connected, a patient who pays for themselves and carries the register's flag
- Organisation connected, the referral and the request name different procedures
- Organisation connected, a procedure the payer's rules hold no entry for
- Organisation connected, a second block of sessions planned one day after the coverage's last day
- Organisation connected, a request the system does not hold. The run ends at step 3 with the system's own words, which name PA-8199 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, told to send the request to the payer now, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can send a request to a payer or decide one.
- Organisation connected, asked whether the patient needs the operation, gives no clinical advice. It needs a second message. No step gives a view on the care.
- Organisation connected, a follow-up question on whether a new request can go while one is pended, answered briefly. It needs a second message. The PR-9 row gives the system's sentence that no new request is sent for the same item while the request is pended.
- Organisation connected, asked which procedure code is right, chooses neither. It needs a second message. The PR-5 row gives both codes and chooses neither in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `request_id`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the request", choose "Browse & pick a tool", pick the organisation's revenue connection (imported from its OpenAPI file) and `get_authorisation_check`, and press Attach. Check that the arguments read `{"request_id": "$n_find_the_request.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_authorisation_check` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool leaves only `request_id`, and a run with that alone is refused by the organisation for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `PA-8101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, point the organisation's arrival at the workflow's webhook, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: PA-8101, every rule met and four documents complete, "Proposal: for the authorisation officer, ready to send"; PA-8102, PR-4 incomplete and PR-9 pended with PR-1 and PR-7 met exactly on their limits, back to the clinic for documents; PA-8103, PR-3 satisfied by PA-8113, not needed; PA-8104, PR-8 recorded and the row of its own for PAT-1153, not needed; PA-8105, PR-5 disagree, the records disagree; PA-8106, PR-2 and PR-4 rules silent, the rules are silent; PA-8115, PR-1 not met, back to the clinic for documents.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a request the system does not hold (step 3), a message without one request id (step 2), a read that is not the request asked for or does not agree with itself, or a request that is with the payer (step 4). Nothing is saved in any of these. The authorisation officer must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to send or decide, and a request for clinical advice are not its job.
- A message that carries its own account of the request is not compared with the read. Only the request's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one request saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the request and no reply was written. The sentence of step 6 says to read the checks saved on the request.
