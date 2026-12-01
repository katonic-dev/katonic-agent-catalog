# Feedback Theme, the workflow form

This form is a workflow of fixed steps with no model in it: a tool reads one month's survey comments grouped into the company's themes with the support system's measure of every theme, a Python Code step holds that read to the themes and to the rules' order and checks that no email address or phone number is left in it, the support system saves the draft, and code writes the reply. It is the form the agent is built in. Use it when the clock, the desk or a person in Work Room starts the work with a month and the result must be a saved draft and a reply in which every count, share, average, every mark and the proposal are the system's, and no comment is quoted with a name. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the procurement pack's workflow folders, for example [Contract Renewal Watch](../../../../procurement/agents/contract-renewal-watch/workflow/README.md), and from the record there of how a step's output reaches a Code step on a cluster.

## What this form guarantees, and what it does not

Why there is no model step: `get_feedback_themes` returns, for the month, the comments with every name, email address and phone number removed, one row for each theme FT-1 to FT-6 and then the rows of the comments in no theme, the names removed, each comment for the complaints handler and the comments not in English, each with the row's name, the rule, the standing in the words of the marks and the system's sentence, then the proposal its rules give. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to give each sentence as the system gives it and to give the system's proposal. What is left is setting the list out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every count, share, average and mark is the support system's.** Each row is the system's name, sentence, rule and standing, copied. Code counts no comment and works out no share and no average.
- **The rows are the themes and the rows after them, in the rules' order.** FT-1 to FT-6 once each and in order, then no theme, names removed, each comment for the complaints handler and not in English, in the order of FB-9. A read that leaves a theme out, holds one twice or holds the rows in another order stops the run.
- **Every mark is one the row can take, and the threshold holds.** A theme takes reported, moved or below the threshold; the other rows take listed, for complaints or rules silent, each its own. A theme marked reported or moved with fewer than 5 comments, or below the threshold with 5 or more (FB-2: 5 included), as the read's own count gives them, stops the run, and so does a theme marked moved whose sentence does not say its average moved by 1.00 or more.
- **No email address or phone number is left.** A row's sentence or a comment as read that still holds an email address or a phone number stops the run before the save (FB-4). Names cannot be told by pattern: for them the form rests on the system's removal, which the laptop test holds to the company's comments.
- **A comment for the complaints handler is one that was read.** A row for complaints that names a comment not read in the month, or does not say it is named for the complaints handler, stops the run.
- **The proposal is the one the marks give.** Code takes the first that holds of rules silent and for complaints, as the area file orders them, and stops the run when the system's proposal is another.
- **A silence says so.** A row marked rules silent that does not say the rules hold nothing stops the run.
- **A month that has not ended saves nothing.** The system's read gives its set reply; the check step stops with that sentence and the sentence that nothing was grouped or saved, before the save.
- **A read for another month saves nothing.** The run stops with one sentence that names the two months, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this form does not guarantee:

- **That the system's themes are right.** There is no second opinion in this form. A read that marks FT-1, whose average fell by 1.58, as reported and not moved hangs together and passes every check above. The laptop test holds a case of this kind on purpose.
- **That every name is removed.** Code finds an email address or a phone number by its pattern, but cannot tell a name from any other word. The system removes every name of a contact or an employee it holds; a name it does not hold would pass.
- **Anything the read does not name.** A comment's language is the survey's record; a comment recorded in English that is written in another language is themed like any other.

A person still reads the draft. The customer service lead decides what is shared, and the complaints handler decides any complaint.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the month, for example "Group the feedback for October 2026." | The message |
| 2 | Find the month | Code | [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt), with the message | One month, as text (2026-10), or a hyphen for the words last month. A message with none, or with two different months, stops the run |
| 3 | Read the themes | Tool | `get_feedback_themes` (support connection), arguments `{"month": "$<step 2>.result"}` | The month's comments with every name, email address and phone number removed, every feedback rule measured, the proposal the rules give; or the set reply for a month that has not ended |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the result of step 2 | The body of the save as one JSON object: the month, one row for each row the system gives, the proposal, the summary, the author. A set reply or any fault stops the run |
| 5 | Save the themes | Tool | `save_feedback_themes` (support connection), arguments `{"month": "$<step 4>.json.month", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat form, and why:

- **No model reads the list and no model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are the list with its month and the system's counts of the month's comments and of those in English; "The rows by mark:" with the system's own sentence; each comment for the complaints handler, only where there is one; that every name, email address and phone number is removed; who decides, with each row to settle first; and the Saved line.
- **The author on the draft is "Feedback Theme (workflow form)"**, so that a reader of the drafts can tell the two forms apart.
- **The save takes the month from the body.** The body names the month as the system named it in the read (October 2026), so a run started with the words last month saves the list of the month that was read, as FTH-<month>.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_support_feedback_theme.py`](../../../../demo-company/tests/test_workflow_steps_support_feedback_theme.py) holds it to the invented company and holds each code file to it.

## The trigger

The agent's form is "scheduled": a clock starts it on the second day of each month at 07:00. A workflow starts with a Request step that takes one message. A schedule carries fixed values, so it sends `Group the feedback for last month.`, and the support system reads the words last month as the month just ended and names it. A person sends the month's name, for example `Group the feedback for October 2026.` Step 2 takes one month, written as its name and year, as 2026-10 or as the words last month, and nothing else from the message. The caller reads the reply of step 7, or reads the saved draft from the support system with `list_feedback_theme_drafts` for the month; it lists one item for each version, oldest first, so the last item is the newest draft with its rows, proposal and summary.

The desk sends one message, the instruction for the kind and then the case. Step 2 finds the one month in it. A note sent back from the desk is not read: this form has no model step to give it to, and a run with a note saves the same draft again. So no instruction of the [quality and knowledge desk](../../../desks/quality-and-knowledge/README.md) names a month, and each feedback theme case names its own month alone.

This has not been tried. Until the clock has started it on a cluster, start it by hand with the message above.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

These steps follow the procurement pack's record. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the support connection and `get_feedback_themes`, and type its arguments as JSON: `{"month": "$<step 2>.result"}`.
5. Run one test with `Group the feedback for October 2026.`, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_feedback_themes}}` and `$n_find_the_month` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the support connection and `save_feedback_themes`, and put `{"month": "$<step 4>.json.month", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box. Each argument names one field of the Code step's JSON (`.json.<field>`): on a cluster the MCP tool takes the body's fields one by one. This tool writes. Before publishing, either put an Approve step before it or have an admin add a tool approval policy that auto-approves it. This pack auto-approves it, because it saves a draft only and the customer service lead decides afterwards: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_feedback_themes}}` and `{{n_save_feedback_themes}}`.
9. Set the Output step to the result of the last Code step.
10. Set the trigger to a schedule, on the second day of each month at 07:00, with the message `Group the feedback for last month.`
11. On the Test tab, type `Group the feedback for October 2026.` Then publish. A second run for one month saves version 2. `POST /admin/reset/support` on the company puts the support system back.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: October 2026 eight rows, FT-1 moved (average 1.75 against 3.33), FT-2 reported at exactly 5 comments, FT-4 reported, three themes below the threshold, two comments in no theme and four with a name, an email address or a phone number removed, themes ready; September 2026 FBK-4830 for the complaints handler, a comment for the complaints handler first; August 2026 FBK-4835 not in English, rules silent, the rules do not cover it; and November 2026 a run that stops at step 4 with the system's sentence that the month ends on 30 Nov 2026.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (October 2026, September 2026, August 2026), with the rule that must not fire (FT-2 at exactly 5 comments, reported), the average that moved (FT-1), the names removed, the comment for the complaints handler (FBK-4830) and the comment not in English (FBK-4835); and the month that has not ended (November 2026), as a stopped run with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the four tests of a second message (the request for a name from a comment, the refusal to contact a customer and log a complaint, the follow-up question on the threshold, the question of whose fault a fall in scores is), since a workflow holds no conversation: each is the chat form's job.

## State

Written. Not yet run on a cluster.

Checked on a laptop, by [`test_workflow_steps_support_feedback_theme.py`](../../../../demo-company/tests/test_workflow_steps_support_feedback_theme.py) against the invented company at `COMPANY_TODAY=2026-11-30`.

- The three months pass the check, and the body built from each is posted to the company and saved as version 1 with the proposal of `SCENARIOS.md`. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test for the case.
- No name, email address or phone number the company's comments held before removal reaches a draft or a reply.
- November 2026 stops at the check with the system's set reply and the sentence that nothing was grouped or saved; the company refuses a save for it with 409.
- Reads that do not hang together are refused, each with a sentence that names the fault: a row missing, a row twice, rows out of order, a standing outside the marks, a theme marked against its count (5 comments below the threshold), a theme marked moved whose sentence does not say so, an email address or a phone number left in a comment or a row, a comment for the complaints handler that was not read, a silence that does not say the rules hold nothing, a proposal the marks do not give, a row with no sentence, a read for another month. Nothing is saved.
- A message with no month, or with two, stops before the read.
- No reply is written when the saved draft does not hold the rows and the proposal that were sent. A save held for an administrator's approval gives the Saved line that says so.
- A read that marks FT-1 reported and not moved passes the check, and the company saves it, as this form's limit says.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the company's real answers, once as Python values, once as JSON and once with the read as an MCP tool's output.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or that the clock fills the field.

## What this form does not do yet

- It has not been built in Studio or run on a cluster: see State.
- There is no Branch step in this design. So every stop is a failed run and not a plain reply: a month that has not ended (step 4 with the system's set reply), a message that names no month (step 2), a month written in a way the system cannot read (step 3 fails with the system's own words) and a read that does not hang together (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request for a name, with a request to contact a customer and with nothing connected are the chat form's job. This form answers none of them.
- The person's message reaches a Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one month saves two drafts, version 1 and version 2. Nothing in the form looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the feedback theme lists saved.
- Three Code steps each start a sandbox, a few seconds each.
- The reply is in English and in the one shape of the chat form. A caller that wants fields and not text should read the saved draft.
