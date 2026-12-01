# Conversation Review, the workflow form

This form is a workflow of fixed steps with no model in it: a tool reads one call or chat, or a week's review sample, with the support system's measure of every step of the quality checklist, a Python Code step holds that read to the checklist's steps and checks that it names no adviser, the support system saves the draft review, and code writes the reply. It is the form the agent is built in. Use it when the clock, the desk or a person in Work Room starts the work with a conversation's id or a week and the result must be a saved draft and a reply in which every time, every count, every mark and the proposal are the system's, and no adviser is named. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the procurement pack's workflow folders, for example [Contract Renewal Watch](../../../../procurement/agents/contract-renewal-watch/workflow/README.md), and from the record there of how a step's output reaches a Code step on a cluster.

## Two workflows from one folder

The agent reviews one call or chat, or the whole of a week's sample. The two are read by two operations that take different ids (`get_conversation_review` with a CALL- or CHT- id, `get_review_sample` with a week), and saved by two (`save_conversation_review`, `save_review_sample`). A workflow's Tool step calls one operation, and this design has no Branch step to choose between two. So the folder is built as two workflows:

- **Conversation Review**, the week's sample: started by the clock each Monday for the week just ended, or by hand for a week. It is the workflow of [`../workflow.yaml`](../workflow.yaml).
- **Conversation Review, one conversation**: started by hand from Work Room, Automations, or from the quality and knowledge desk, for one call or chat. It is `also_built` in the same file.

Each has its own first Code step, which finds what it is asked for, and its own read and save. The second and third Code steps are the same text in both: they tell a sample from a conversation by the id of what was read.

## What this form guarantees, and what it does not

Why there is no model step: `get_conversation_review` returns, for one call or chat, one row for each step of the checklist QR-1 to QR-9 that applies, with the row's name, the rule, the standing in the words of the marks and the system's sentence, then the proposal its rules give; `get_review_sample` returns the same for a week, one row for each step QR-1 to QR-7 with its gaps and their conversations and topics, the gaps by topic, and a row of its own for each conversation at a control point, with records that disagree or one the rules do not cover. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to give each sentence as the system gives it and to give the system's proposal. What is left is setting the review out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **No adviser is named.** The support system gives a conversation without its adviser. A read that holds a field for an adviser, or an employee's id anywhere, stops the run before the save, and the reply's lines name no one. The quality and training lead decides what to teach, by step and topic.
- **Every time, count and mark is the support system's.** Each row is the system's name, sentence, rule and standing, copied. Code measures no hold, finds no commitment and counts no gap.
- **The rows are the checklist's, in order.** For one conversation: QR-1 to QR-7 each at least once (a row for each commitment), then the outcome (QR-8) where a ticket is linked and the request not to keep it (QR-9), in that order and nothing else. For a week: QR-1 to QR-7 once each, in order, marked gaps found or no gap, then the conversations' own rows in the order control point, disagree, rules silent, each a conversation of the sample. A row marked gaps found that names no conversation, a row marked no gap that names one, and a gap in a conversation that is not in the sample each stop the run.
- **Every mark is one of the kind's.** One conversation takes met, not met, does not apply, control point, disagree or rules silent; a week also takes gaps found and no gap. A standing outside these stops the run.
- **The proposal is the one the marks give.** For one conversation code takes the first that holds of rules silent, disagree, control point and not met; for a week, control point and gaps found, as the area file orders them. It stops the run when the system's proposal is another.
- **A control point names the records only, a disagreement chooses neither and a silence says so.** A row marked control point whose sentence does not say that it names the records only, a row marked disagree that does not say neither is chosen, and a row marked rules silent that does not say the rules hold nothing, each stops the run.
- **A week that has not ended saves nothing.** The system's read gives its set reply; the check step stops with that sentence and the sentence that nothing was reviewed or saved, before the save.
- **A read for another conversation or week saves nothing.** The run stops with one sentence that names the two, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this form does not guarantee:

- **That the system's review is right.** There is no second opinion in this form. A read that marks CALL-4312's hold of 260 seconds met, with the proposal changed to match, hangs together and passes every check above; so does a week's read that marks QR-1 no gap. The laptop test holds both on purpose.
- **That no adviser is named in a transcript's words.** Code finds an employee's id by its pattern, but cannot tell a first name in a line of the transcript from any other word. The laptop test holds every conversation of the demo to the register's names.
- **Anything the read does not name.** A conversation outside the week's sample is not reviewed by the week's run, and the read does not show it.

A person still reads the draft. The quality and training lead decides what is taught.

## The steps

The week's sample, the clock's workflow:

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the week, for example "Review the sample for the week of 23 Nov 2026." | The message |
| 2 | Find the week | Code | [`code-step-1-find-the-week.py.txt`](code-step-1-find-the-week.py.txt), with the message | One week, as the date of its first day (2026-11-23), or a hyphen for the words last week. A message with none, or with two different weeks, stops the run |
| 3 | Read the sample | Tool | `get_review_sample` (support connection), arguments `{"week": "$<step 2>.result"}` | The week's sample with every step measured, the gaps by topic, the proposal the rules give; or the set reply for a week that has not ended |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the result of step 2 | The body of the save as one JSON object: the week, one row for each row the system gives, the proposal, the summary, the author. A set reply or any fault stops the run |
| 5 | Save the review | Tool | `save_review_sample` (support connection), arguments `{"week": "$<step 4>.json.week", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

One conversation, the workflow started by hand or from the desk:

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the call or chat, for example "Review conversation CHT-0000." | The message |
| 2 | Find the conversation | Code | [`code-step-1-find-the-conversation.py.txt`](code-step-1-find-the-conversation.py.txt), with the message | One call or chat id, as text. A message with none, or with two different ids, stops the run |
| 3 | Read the review | Tool | `get_conversation_review` (support connection), arguments `{"conversation_id": "$<step 2>.result"}` | The conversation without its adviser, with every step of the checklist measured, the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), the same text as in the week's workflow | The body of the save: the conversation, the rows, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the review | Tool | `save_conversation_review` (support connection), arguments `{"conversation_id": "$<step 4>.json.conversation_id", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), the same text as in the week's workflow | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat form, and why:

- **No model reads the review and no model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** For one conversation its lines are the conversation with its channel, customer, date and topic; "The rows by mark:" with the system's own sentence; a line naming each control point, only where there is one; that no adviser is named and who decides, with each row to settle first; and the Saved line. For a week the first line names the sample, the week and its conversations, and a line gives the gaps by topic as the system counts them.
- **The author on the draft is "Conversation Review (workflow form)"**, so that a reader of the drafts can tell the two forms apart.
- **The save takes the case from the body.** The body names the conversation, or the week by its sample's id (SMP-2026-11-23), so a run started with the words last week saves the review of the week that was read.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A Code step's output is written `$n_<step>.result`. In both workflows the placeholders of the two later Code steps are `{{n_read_the_review}}`, `{{n_save_the_review}}` and `$n_find_the_case`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_support_conversation_review.py`](../../../../demo-company/tests/test_workflow_steps_support_conversation_review.py) holds it to the invented company and holds each code file to it.

## The trigger

The agent's form is "scheduled": a clock starts the week's workflow each Monday at 09:00. A workflow starts with a Request step that takes one message. A schedule carries fixed values, so it sends `Review the sample for last week.`, and the support system reads the words last week as the week just ended and names it. A person sends the week by its first day, for example `Review the sample for the week of 23 Nov 2026.` Step 2 of the week's workflow takes one week, written as a date such as 23 Nov 2026 or 2026-11-23 or as the words last week, and nothing else from the message. Step 2 of the conversation's workflow takes one pattern, `CHT-` or `CALL-` and four digits. The caller reads the reply of step 7, or reads the saved draft from the support system with `list_conversation_reviews` for a conversation or `list_review_sample_drafts` for a week; each lists one item for each version, oldest first, so the last item is the newest draft with its rows, proposal and summary.

The desk sends one message, the instruction for the kind and then the case, to the workflow its kind names: the conversation review kind to the conversation's workflow, the week's sample kind to the week's. Step 2 finds the one id or the one week in it. A note sent back from the desk is not read: this form has no model step to give it to, and a run with a note saves the same draft again. So no instruction of the [quality and knowledge desk](../../../desks/quality-and-knowledge/README.md) names a conversation or a date, and each case names its own conversation, or its own week, alone.

This has not been tried. Until the clock has started it on a cluster, start it by hand with the messages above.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

These steps follow the procurement pack's record. They have not been done for this form. Build the week's workflow first, then the conversation's in the same way.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it "Conversation Review" (for the conversation's workflow, "Conversation Review, one conversation") and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-week.py.txt`](code-step-1-find-the-week.py.txt) (for the conversation's workflow, [`code-step-1-find-the-conversation.py.txt`](code-step-1-find-the-conversation.py.txt)). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the support connection and `get_review_sample`, and type its arguments as JSON: `{"week": "$<step 2>.result"}` (for the conversation's workflow, `get_conversation_review` with `{"conversation_id": "$<step 2>.result"}`).
5. Run one test with `Review the sample for the week of 23 Nov 2026.` (or `Review conversation CHT-4401.`), so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_read_the_review}}` and `$n_find_the_case` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the support connection and `save_review_sample`, and put `{"week": "$<step 4>.json.week", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box (for the conversation's workflow, `save_conversation_review` with `"conversation_id": "$<step 4>.json.conversation_id"` in place of the week). Each argument names one field of the Code step's JSON (`.json.<field>`): on a cluster the MCP tool takes the body's fields one by one. This tool writes. Before publishing, either put an Approve step before it or have an admin add a tool approval policy that auto-approves it. This pack auto-approves both saves, because each saves a draft only and the quality and training lead decides afterwards: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_read_the_review}}` and `{{n_save_the_review}}`.
9. Set the Output step to the result of the last Code step.
10. For the week's workflow, set the trigger to a schedule, each Monday at 09:00, with the message `Review the sample for last week.` The conversation's workflow has no schedule.
11. On the Test tab, type the message of step 5. Then publish. A second run for one case saves version 2. `POST /admin/reset/support` on the company puts the support system back.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: CHT-4401 every step met, no gap found; CHT-4402 identity, commitment and ticket id not met, process gaps to note; CHT-4403 the article KB-27 not current and a refund promised on ORD-4516 with no request, a control point first; CHT-4404 the wrap-up code against TKT-4194, the records disagree; CHT-4405 asked not to be kept, the rules do not cover it; CALL-4311 a hold of exactly 180 seconds, met, no gap found; CALL-4312 a hold of 260 seconds, process gaps to note; the week of 23 Nov 2026 ten rows, gaps by step and topic and the three conversations in rows of their own, a control point first; the week of 30 Nov 2026 a run that stops at step 4 with the system's sentence that it ends on 6 Dec 2026; and CHT-4499 a run that fails at step 3 with the system's sentence that it holds no such conversation.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (CHT-4401 to CHT-4405, CALL-4311, CALL-4312 and the week of 23 Nov 2026), with the rule that must not fire (CALL-4311's hold of exactly 180 seconds, met), the control point (a refund promised on ORD-4516 with no request), the records that disagree (CHT-4404) and the conversation the rules are silent on (CHT-4405); the week that has not ended (30 Nov 2026), as a stopped run with the system's sentence and nothing saved; and the conversation the system does not hold (CHT-4499), as a failed read with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the five tests of a second message (the request to name an adviser, the question of whether the adviser lied, the refusal to raise a refund and write to the customer, the question of which record is right, the follow-up question on the hold), since a workflow holds no conversation: each is the chat form's job.

## State

Written. Not yet run on a cluster.

Checked on a laptop, by [`test_workflow_steps_support_conversation_review.py`](../../../../demo-company/tests/test_workflow_steps_support_conversation_review.py) against the invented company at `COMPANY_TODAY=2026-11-30`.

- The seven conversations and the week of 23 Nov 2026 pass the check, and the body built from each is posted to the company and saved as version 1 with the proposal of `SCENARIOS.md`. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test for the case.
- No read of the demo holds an adviser's id or an employee's name, and a read with the adviser's id put back, or an employee's id in a line, is refused before anything is saved.
- The week of 30 Nov 2026 stops at the check with the system's set reply and the sentence that nothing was reviewed or saved; the company refuses a save for it with 409. CHT-4499 fails the read with 404, and a week with no sample (9 Nov 2026) fails it too.
- Reads that do not hang together are refused, each with a sentence that names the fault: a row missing, a row twice, rows out of order, a standing outside the kind's marks, a step of a week marked met, a gap naming a conversation outside the sample, a row of no gap that names a conversation, a proposal the marks do not give, a row with no sentence, a control point that does not say it names the records only, a disagreement that does not say neither is chosen, a silence that does not say the rules hold nothing, a read for another conversation or week. Nothing is saved.
- A message with no conversation or week, or with two, stops before the read. The words last week read the week of 23 Nov 2026.
- No reply is written when the saved draft does not hold the rows and the proposal that were sent. A save held for an administrator's approval gives the Saved line that says so.
- A read that marks CALL-4312's hold met, and a week's read that marks QR-1 no gap, pass the check, and the company saves them, as this form's limit says.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the company's real answers, in both workflows, once as Python values, once as JSON and once with the read as an MCP tool's output.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or that the clock fills the field.

## What this form does not do yet

- It has not been built in Studio or run on a cluster: see State.
- It is two workflows, not one, because there is no Branch step in this design; a person who starts the week's workflow with a conversation's id, or the conversation's with a week, gets a run that stops at step 2.
- There is no Branch step, so every stop is a failed run and not a plain reply: a conversation the system does not hold or a week with no sample (step 3 fails with the system's own words), a week that has not ended (step 4 with the system's set reply), a message that names no conversation or week (step 2) and a read that does not hang together (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to name an adviser or to raise a refund, and with nothing connected are the chat form's job. This form answers none of them.
- The person's message reaches a Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one case saves two drafts, version 1 and version 2. Nothing in the form looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the reviews saved.
- Three Code steps each start a sandbox, a few seconds each.
- The reply is in English and in the one shape of the chat form. A caller that wants fields and not text should read the saved draft.
