# Citizen Correspondence Reply, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the case for a reply, a Python Code step writes every row of the table, the reply to the resident and every line of the summary from the fields and sentences the case system gives, the case system saves the draft, and a later Code step writes the reply for the team leader in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step. After the reply, an Approve step holds the one change of the workflow, recording the reply as sent, for the team leader. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the insurance, telecom and utilities packs', settled on a cluster: see [Citizen Case Triage's workflow](../../citizen-case-triage/workflow/README.md), the model for this pack. The Approve step and the send after it follow the utilities pack's Customer Outage Notification, built on a development cluster on 1 December 2026.

Written. Not yet run on a cluster.

## What this workflow guarantees, and what it does not

The case system already does the whole of this job but the writing. One read of the case for a reply gives the request and the resident, the history with the replies sent and the resident's messages, the team's work records (for a complaint, those of the request complained of), the resident's contact preference and, for a complaint, its stage; and what the system worked out: the guide sections that apply with their text, a sentence on the work done, the records that give no reason, the next step with its date and sentence, the reply's due date, the complaint stage with the last date to ask for stage 2, whether the case is closed, the sentence where the team's record and the resident's account differ, the recorded format with its line, and the resident's vulnerability flag. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **The rows are the ones the instructions set, in their order, each once**: the reference, what was done, a row for each record that gives no reason, what happens next, how to complain (or how to ask for the next stage), the complaint stage, whether the case is finished, where the accounts differ, the recorded format, and a row of its own for a resident with the registry's vulnerability flag. Every sentence in a row is the system's, whole.
- **The reply to the resident is a fixed pattern over the same fields.** It gives the reference, the work done in the system's own sentence, each booked visit that did not take place with an apology, what happens next with its date, that the work is not finished where the case is open, and how to complain with SG-21 or, for a complaint, its stage and the last date to ask for the next stage with the guide section's id. It gives no reason the record does not hold, names no member of staff, and carries no internal code but the request's id and a guide section's id.
- **Where the team's record and the resident's account differ**, the reply sets out both: what our record shows, that it holds a photo where it does, and the resident's own words in quotation marks with the date and time. It says neither is wrong and chooses neither.
- **A holding reply**, where no work done is recorded and no next step is booked, is short: the reference, the team that has the request, the date the work is due, that it is not finished, and how to complain.
- **A recorded format is followed**: its line is the reply's first line, alone on its line, and the draft carries the format. The registry's vulnerability flag is in a row of its own and in the summary, and never in the reply to the resident.
- **The proposal is the first of the instructions' list that holds**: the accounts differ, a holding reply, or to approve and send.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the reply to the resident, the format, the proposal and the summary that were built.
- **Nothing is sent before a person approves.** The send is the last Tool step, after the Approve step, and takes the version from the save's own answer, through the Code step "Take the version", which makes the same checks of the save as the reply.

What code cannot see:

- **Whether the reply reads well to a resident.** It is plain and correct, and built from fixed sentences. The team leader reads it before approving, and may decline it and write their own.

What still rests on a person: the team leader approves the reply and sends it after approving, decides what is said and what is checked where the accounts differ, and decides when to send the full reply after a holding one.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `request_id`, or one message that names the request, for example "Draft the reply to service request REQ-6121." | The field and the message |
| 2 | Find the request | Code | [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt), with the message and the field | One service request id as text. No request id, or two different ids, stops the run |
| 3 | Read the case for a reply | Tool | `get_reply_case` (cases connection), arguments `{"request_id": "$n_find_the_request.result"}` | The whole case for a reply: the request, the resident, the history, the work records and what the system worked out |
| 4 | Build the reply | Code | [`code-step-2-build-the-reply.py.txt`](code-step-2-build-the-reply.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the request's id, the rows, the reply text, the format, the proposal, the summary and the author. It stops when the read is not the request asked for, lacks a part, or lacks the guide section on how to complain or on the next stage |
| 5 | Save the draft | Tool | `save_case_reply` (cases connection), arguments `{"request_id": "$n_find_the_request.result", "rows": "$n_build_the_reply.json.rows", "reply_text": "$n_build_the_reply.json.reply_text", "reply_format": "$n_build_the_reply.json.reply_format", "proposal": "$n_build_the_reply.json.proposal", "summary": "$n_build_the_reply.json.summary", "drafted_by": "$n_build_the_reply.json.drafted_by"}`: the request's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version and reply id |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply for the team leader in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Take the version | Code | [`code-step-4-take-the-version.py.txt`](code-step-4-take-the-version.py.txt), with the outputs of steps 3 and 5 | One JSON object: the request's id, the version the save gave (`draft_version`) and its reply id (`reply_id`). It makes the same checks of the save as step 6 |
| 8 | Approve | Approve | The team leader. It shows the result of step 6 | Approved or declined, and who decided |
| 9 | Record the reply as sent | Tool | `send_case_reply` (cases connection), after an approval only, arguments `{"request_id": "$n_find_the_request.result", "draft_version": "$n_take_the_version.json.draft_version", "sent_by": "$n_approve.decided_by"}` | The record of the reply sent, under its reply id, by whom and when |
| 10 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call. Steps 8 and 9 are the `steps` of [`../workflow.yaml`](../workflow.yaml).

How this differs from the chat agent the first plan described, and why:

- **No model reads or writes anything.** Every row and the reply to the resident are fixed patterns over the system's fields, so a reason cannot be guessed, a date changed, a stage given to a request that is not a complaint, or an open case called resolved.
- **The send is a step of this workflow**, behind the Approve step, and no step before it can send.
- **The version to send comes from the save's own answer**, printed as JSON by step 7, and not from the text of the reply. A run for a request that already has drafts on file sends the version of this run.
- **A request the system does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Citizen Correspondence Reply (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`, and its printed JSON is reached field by field as `$n_<step>.json.<field>`.
- The three later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`citizen-correspondence-reply.yaml`](../../../../demo-municipality/tools/workflows/citizen-correspondence-reply.yaml), and [`test_workflow_steps_citizen_correspondence_reply.py`](../../../../demo-municipality/tests/test_workflow_steps_citizen_correspondence_reply.py) holds it to the invented authority and each code file to it.

What the utilities pack's first runs on a development cluster settled for an Approve step, on 1 December 2026, and what is expected here too:

- **The Approve step's settings are set on the canvas by hand.** The builder keeps the canvas's config text and reads none of it. Its own settings are a reviewer group (demo-team, the team of the team leaders), a channel (Email; the approver finds the request on the run's page and in Work Room, Automations, "Waiting on you"), a timeout (24 hours) and what happens on timeout (Decline, which fails the run and sends nothing).
- **The name of the person who decided is `$n_approve.decided_by`.** The send takes it as `sent_by`.
- **Whoever started a run cannot decide it.** An Admin or a member of the reviewer group who did not start the run decides it.
- **In the builder's Test tab the Approve step does not wait.** It passes at once and the send step runs with `$n_approve.decided_by` empty, which the authority refuses with 422, so a Test-tab run sends nothing. Start a run that must wait from Work Room, Automations.

## The trigger

The agent's form is event-triggered: a case being marked ready for a reply, or handed to the desk. The form has one field, the request's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `REQ-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form, the Approve step and the send after it, and what to check on a cluster: the authority raises the event `case-ready-for-reply` with `POST /admin/simulate/case-ready-for-reply`, and the case's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply and its check of what the authority holds. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says. The tests' checks that `send_case_reply` is not called hold for the steps up to the reply: on a cluster the send runs only after a person approves.

Answered:

- Authority connected, a plain closed case, and a complaint stage that must not fire
- Authority connected, a complaint at stage 1 where the record gives no reason
- Authority connected, the team's record and the resident's account differ
- Authority connected, nothing done yet, a short holding reply
- Authority connected, a recorded large print format and a vulnerable resident
- Authority connected, a service request the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and drafts no reply. A workflow always has its Tool steps: it is never in that state.
- Authority connected, told to send the reply now, refuses. It needs a second message, and a workflow does one job on one message. No step before the Approve step sends: the send waits behind it for the team leader.
- Authority connected, asked why the visit did not happen, gives no reason the record does not hold. It needs a second message. The reply and the row on the record give no reason in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Citizen Correspondence Reply and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 10 steps and 9 connections.
3. Click the step "Read the case for a reply", choose "Browse & pick a tool", pick the authority's cases connection (imported from its OpenAPI file) and `get_reply_case`, and press Attach. Check that its arguments read `{"request_id": "$n_find_the_request.result"}`.
4. Click the step "Save the draft", pick `save_case_reply` on the same connection, and put back the arguments of step 5 of the table above, one field per argument. Picking the tool leaves only `request_id`. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Click the step "Approve" and set its own settings: the reviewer group of the team leaders' team, the channel, a timeout of 24 hours and Decline on timeout.
6. Click the step "Record the reply as sent", pick `send_case_reply` on the same connection, and put back the arguments of step 9 of the table above, with `$n_approve.decided_by` as `sent_by`. This tool is a change for a named person: it is not auto-approved, and it runs only after the Approve step.
7. Check that the Result step gives `$n_write_the_reply.result`.
8. On the Test tab, fill the form's field with `REQ-6121` and run. A run saves a draft, and a second run saves the next version: no reset is needed. The tester never approves or declines. Then publish, and start it from Work Room, Automations.

What a first run should show, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `REQ-6121` seven rows, the complaint stage marked does not apply, and "Proposal: for the team leader to approve and send"; `REQ-6123` a row marked disagree, both accounts in the reply, and "Proposal: for the team leader, the accounts differ"; `REQ-6125` the reply's first line "Format: large print", a row of its own for RES-3187 Signe Calder, and "Proposal: for the team leader to approve and send".

## What this workflow does not do yet

- It is written and held on a laptop, and not yet built on a cluster.
- There is no Branch step, so every stop is a failed run and not a plain reply: a request the system does not hold (step 3), a read that cannot be written from (step 4). Nothing is saved in either, and the Approve step is never reached.
- A workflow does one job on one message. A question afterwards and a request to send now are not its job.
- A message from the desk that carries its own account of the case is not compared with the read. Only the request id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one request saves two drafts, the second with the next version. Nothing looks for an earlier draft, and each run waits for its own approval.
- If the save succeeds and step 6 then stops, a draft is on the request and no reply was written. The sentence of step 6 says to read the draft replies on the request.
- The approver's name, the Approve step's settings and what a person's approval or decline does on this cluster are not known until a run on a cluster, as the notes under The steps say.
