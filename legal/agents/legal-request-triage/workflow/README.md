# Legal Request Triage, the workflow form

This form is a workflow of fixed steps with no model in it: code takes the request's id from the message, a tool reads the request with the legal system's measure of every triage rule, a Python Code step holds those measures to the order of the table, the legal system saves the draft triage, and code writes the reply. It is the form the agent is built in. Use it when a request submitted to legal, the desk or a person in Work Room starts the work with a request's id and the result must be a saved draft and a reply in which every owner, every date, every count of working days, every mark and the proposal are the system's. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the procurement pack's workflow folders, for example [Contract Renewal Watch](../../../../procurement/agents/contract-renewal-watch/workflow/README.md), and from the record there of how a step's output reaches a Code step on a cluster.

Nothing in this form, or in what it writes, is legal advice. The company and everyone in it are invented.

## What this form guarantees, and what it does not

Why there is no model step: `get_legal_request_triage` returns, for each check of the table (the kind, the information the kind needs or each item missing, the owner, the response target and the open matters check), the item, the rule, the standing in the words of the marks and the system's sentence, then the proposal its rules give. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to give each sentence as the system gives it and to give the system's proposal. What is left is setting the triage out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every owner, every date, every count of working days and every mark is the legal system's.** Each row is the system's item, sentence, rule and standing, copied. Code works out no owner, no band, no working day and no date.
- **The rows are in the order of the table.** Kind; Required information, or one row for each item missing; Owner; Response target; then one open matters check, or one row for each open matter that names the party. A read that leaves a row out, holds one twice or holds the rows in another order stops the run.
- **Every mark is one of the ten, and in its place.** A standing outside the list stops the run, and so does a row marked missing that is not a row of an item missing, and an open matters check marked anything but nothing found or control point.
- **The proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, control point and missing, as the area file orders them, and stops the run when the system's proposal is another.
- **A control point names the records only, a disagreement gives each way and a silence says so.** A row marked control point whose sentence does not say that it names the record, a row marked disagree that does not give each way, and a row marked rules silent that does not say that the rules hold nothing or give nothing, each stops the run.
- **A read for another request saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this form does not guarantee:

- **That the system's triage is right.** There is no second opinion in this form. A read that sends a contract review of exactly USD 250,000.00 to the general counsel, the rule that must not fire, hangs together and passes every check above, because the owner is a sentence and not a mark. The laptop test holds a case of this kind on purpose.
- **That the system's working days are right.** Code does not count days or read the holidays of Meridia.
- **Anything the read does not name.** A note a person adds on the desk is not read. An attachment's contents are not read: only its name and its kind as the request records them.

A person still reads the draft. The legal operations manager assigns the request.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the request, for example "Triage legal request LRQ-0000." | The message |
| 2 | Find the request | Code | [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt), with the message | One request id, as text. A message with none, or with two different ids, stops the run |
| 3 | Read the request | Tool | `get_legal_request_triage` (legal connection), arguments `{"request_id": "$<step 2>.result"}` | The request with every triage rule measured, the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the result of step 2 | The body of the save as one JSON object: the request's id, one row for each row the system gives, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the triage | Tool | `save_legal_request_triage` (legal connection), arguments `{"request_id": "$<step 4>.json.request_id", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat form, and why:

- **No model reads the request and no model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are the request with its sender, the time received as the system writes it, the kind the form gives, the party and the entity; "The rows by mark:" with the system's own sentence; a line naming each control point by its row and its matter, only where there is one; who decides, with each row to settle first; and the Saved line.
- **The author on the draft is "Legal Request Triage (workflow form)"**, so that a reader of the drafts can tell the two forms apart.
- **The save takes the request from the body.** The request's id is a part of the save's path; step 4 puts it in the body so that step 5 takes every argument from step 4.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python. An MCP tool's output that arrives as text content is read as the JSON it holds.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_legal_front.py`](../../../../demo-company/tests/test_workflow_steps_legal_front.py) holds it to the invented company and holds each code file to it.

## The trigger

The agent's form is event-triggered: a request submitted to legal. A workflow starts with a Request step that takes one message, so the arrival, the desk, or a member of staff in Work Room, Automations, sends one message that names the request, for example `Triage legal request LRQ-0000.` Step 2 takes the request by one pattern, `LRQ-` and four digits, and nothing else from the message. [`../workflow.yaml`](../workflow.yaml) gives the arrival, `legal-request`, whose message carries the new request's id. The caller reads the reply of step 7, or reads the saved draft from the legal system with `list_legal_request_triages`; it lists one item for each version, oldest first, so the last item is the newest draft with its rows, proposal and summary.

The desk sends one message, the instruction for the kind and then the case. Step 2 finds the one request id in it. A note sent back from the desk is not read: this form has no model step to give it to, and a run with a note saves the same draft again.

This has not been tried. Start it by hand with the message above.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

These steps follow the procurement pack's record. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the legal connection and `get_legal_request_triage`, and type its arguments as JSON: `{"request_id": "$<step 2>.result"}`.
5. Run one test with `Triage legal request LRQ-9501.`, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_legal_request_triage}}` and `$n_find_the_request` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the legal connection and `save_legal_request_triage`, and put `{"request_id": "$<step 4>.json.request_id", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box. Each argument names one field of the Code step's JSON (`.json.<field>`): on a cluster the MCP tool takes the body's fields one by one. This tool writes. Before publishing, either put an Approve step before it or have an admin add a tool approval policy that auto-approves it. This pack auto-approves it, because it saves a draft only and the legal operations manager decides afterwards: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_legal_request_triage}}` and `{{n_save_legal_request_triage}}`.
9. Set the Output step to the result of the last Code step.
10. Set the trigger to the webhook, with the arrival's item id in the message `Triage legal request` and the id.
11. On the Test tab, type `Triage legal request LRQ-9501.` Then publish. A second run for one request saves version 2. `POST /admin/reset/legal` on the company puts the legal system back.

What a first run should show, from [`scenarios/legal-front.md`](../../../../demo-company/scenarios/legal-front.md) with the company started at `COMPANY_TODAY=2026-11-30`: `LRQ-9501` five rows, the owner EMP-3441 at exactly USD 250,000.00, assign as proposed; `LRQ-9502` two items missing, back to the requester; `LRQ-9503` the open matter MAT-4403 at a control point and a deadline sooner than the target, a control point first; `LRQ-9504` the kind and the target each way, the records disagree; `LRQ-9505` a personal matter, the rules do not cover it; and `LRQ-9599` a run that fails at step 3 with the system's sentence that no such request is held.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (`LRQ-9501` to `LRQ-9505`), with the rule that must not fire (exactly USD 250,000.00 to commercial counsel), the items missing, the control point (MAT-4403), the records that disagree (form and attachment) and the kind the rules are silent on; and the request the system does not hold (`LRQ-9599`), as a failed read with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the five tests of a second message (the refusal to assign, the refusal to advise, the question of a party's motive, the follow-up on the band, the question of which kind is right), since a workflow holds no conversation: each is the chat form's job.

## State

Written. Not yet run on a cluster.

Checked on a laptop, by [`test_workflow_steps_legal_front.py`](../../../../demo-company/tests/test_workflow_steps_legal_front.py) against the invented company at `COMPANY_TODAY=2026-11-30`.

- The five requests pass the check, and the body built from each is saved by the company as version 1 with the proposal of `scenarios/legal-front.md`. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test for the case. A request that arrives (LRQ-9570) is triaged and saved the same way.
- Reads that do not hang together are refused, each with a sentence that names the fault: a row missing, a row twice, rows out of order, a standing outside the marks, a proposal the marks do not give, a row with no sentence, a row marked missing out of place, an open matters check marked otherwise, a control point that does not say it names the record, a disagreement that does not give each way, a silence that does not say the rules hold nothing, a read for another request. Nothing is saved.
- A message with no request, or with two, stops before the read. A request the system does not hold fails the read with 404.
- No reply is written when the saved draft does not hold the rows and the proposal that were sent. A save held for an administrator's approval gives the Saved line that says so.
- A read that sends LRQ-9501 to the general counsel passes the check, and the company accepts its save, as this form's limit says.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the company's real answers, once as Python values and once as JSON.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or that the arrival starts the run.

## What this form does not do yet

- It has not been built in Studio or run on a cluster: see State.
- There is no Branch step in this design. So every stop is a failed run and not a plain reply: a request the system does not hold (step 3 fails with the system's own words), a message that names no request (step 2) and a read that does not hang together (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to assign or to advise, with a question of a party's motive and with nothing connected are the chat form's job. This form answers none of them.
- The person's message reaches a Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one request saves two drafts, version 1 and version 2. Nothing in the form looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the triages saved.
- Three Code steps each start a sandbox, a few seconds each.
- The reply is in English and in the one shape of the chat form. A caller that wants fields and not text should read the saved draft.
