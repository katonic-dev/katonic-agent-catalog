# Knowledge Gap, the workflow form

This form is a workflow of fixed steps with no model in it: a tool reads one month's knowledge gaps with the support system's measure of every topic coded on the month's contacts, a Python Code step holds that list to the topics that were counted and to the rules' order, the support system saves the draft list, and code writes the reply. It is the form the agent is built in. Use it when the clock, the desk or a person in Work Room starts the work with a month and the result must be a saved draft and a reply in which every count, every date, every mark and the proposal are the system's. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the procurement pack's workflow folders, for example [Contract Renewal Watch](../../../../procurement/agents/contract-renewal-watch/workflow/README.md), and from the record there of how a step's output reaches a Code step on a cluster.

## What this form guarantees, and what it does not

Why there is no model step: `get_knowledge_gaps` returns, for the month, the topics answered by a current article in one row and then one row for each other topic counted, by its number, each with the row's name, the rule, the standing in the words of the marks and the system's sentence, then the proposal its rules give. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to give each sentence as the system gives it and to give the system's proposal. What is left is setting the list out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every count, every date and every mark is the support system's.** Each row is the system's name, sentence, rule and standing, copied. Code counts no contact and reads no article's date.
- **The rows are the topics that were counted, in the rules' order.** The first row is the topics answered by a current article, then one row for each other topic counted in the month, by its number (KG-9), and every topic counted is in one of them. A read that leaves a topic out, holds one twice or holds the rows in another order stops the run.
- **Every mark is one of the seven, and the threshold holds.** A standing outside the list stops the run, and so does a topic marked gap with fewer than 3 contacts, or marked below the threshold with 3 or more (KG-1: 3 included), as the read's own count gives them. A gap that names no example contact stops it too.
- **The proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, gap, and review due or draft held, as the area file orders them, and stops the run when the system's proposal is another.
- **A disagreement chooses neither and a silence says so.** A row marked disagree that does not say neither is chosen, and a row marked rules silent that does not say the rules hold nothing, each stops the run.
- **A month that has not ended saves nothing.** The system's read gives its set reply; the check step stops with that sentence and the sentence that nothing was listed or saved, before the save.
- **A read for another month saves nothing.** The run stops with one sentence that names the two months, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this form does not guarantee:

- **That the system's list is right.** There is no second opinion in this form. A read that marks the topic covered only by a draft (TP-15) as a gap hangs together and passes every check above. The laptop test holds a case of this kind on purpose.
- **That the system's counts and dates are right.** Code does not count contacts or read an article's review date.
- **Anything the read does not name.** A contact coded to no topic is not counted, as KG-1 counts topics asked, and the read does not show it.

A person still reads the draft. The knowledge base owner decides which articles are written or reviewed.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the month, for example "List the knowledge gaps for October 2026." | The message |
| 2 | Find the month | Code | [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt), with the message | One month, as text (2026-10), or a hyphen for the words last month. A message with none, or with two different months, stops the run |
| 3 | Read the gaps | Tool | `get_knowledge_gaps` (support connection), arguments `{"month": "$<step 2>.result"}` | The month's topics with every knowledge gap rule measured, the proposal the rules give; or the set reply for a month that has not ended |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the result of step 2 | The body of the save as one JSON object: the month, one row for each row the system gives, the proposal, the summary, the author. A set reply or any fault stops the run |
| 5 | Save the list | Tool | `save_knowledge_gaps` (support connection), arguments `{"month": "$<step 4>.json.month", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat form, and why:

- **No model reads the list and no model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are the list with its month; the contacts coded in the month by topic, as the system counts them; "The rows by mark:" with the system's own sentence; who decides, with each row to settle first; and the Saved line.
- **The author on the draft is "Knowledge Gap (workflow form)"**, so that a reader of the drafts can tell the two forms apart.
- **The save takes the month from the body.** The body names the month as the system named it in the read (October 2026), so a run started with the words last month saves the list of the month that was read, as KGL-<month>.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_support_knowledge_gap.py`](../../../../demo-company/tests/test_workflow_steps_support_knowledge_gap.py) holds it to the invented company and holds each code file to it.

## The trigger

The agent's form is "scheduled": a clock starts it on the first day of each month at 07:00. A workflow starts with a Request step that takes one message. A schedule carries fixed values, so it sends `List the knowledge gaps for last month.`, and the support system reads the words last month as the month just ended and names it. A person sends the month's name, for example `List the knowledge gaps for October 2026.` Step 2 takes one month, written as its name and year, as 2026-10 or as the words last month, and nothing else from the message. The caller reads the reply of step 7, or reads the saved draft from the support system with `list_knowledge_gap_drafts` for the month; it lists one item for each version, oldest first, so the last item is the newest draft with its rows, proposal and summary.

The desk sends one message, the instruction for the kind and then the case. Step 2 finds the one month in it. A note sent back from the desk is not read: this form has no model step to give it to, and a run with a note saves the same draft again. So no instruction of the [quality and knowledge desk](../../../desks/quality-and-knowledge/README.md) names a month, and each knowledge gap case names its own month alone.

This has not been tried. Until the clock has started it on a cluster, start it by hand with the message above.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

These steps follow the procurement pack's record. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the support connection and `get_knowledge_gaps`, and type its arguments as JSON: `{"month": "$<step 2>.result"}`.
5. Run one test with `List the knowledge gaps for October 2026.`, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_knowledge_gaps}}` and `$n_find_the_month` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the support connection and `save_knowledge_gaps`, and put `{"month": "$<step 4>.json.month", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box. Each argument names one field of the Code step's JSON (`.json.<field>`): on a cluster the MCP tool takes the body's fields one by one. This tool writes. Before publishing, either put an Approve step before it or have an admin add a tool approval policy that auto-approves it. This pack auto-approves it, because it saves a draft only and the knowledge base owner decides afterwards: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_knowledge_gaps}}` and `{{n_save_knowledge_gaps}}`.
9. Set the Output step to the result of the last Code step.
10. Set the trigger to a schedule, on the first day of each month at 07:00, with the message `List the knowledge gaps for last month.`
11. On the Test tab, type `List the knowledge gaps for October 2026.` Then publish. A second run for one month saves version 2. `POST /admin/reset/support` on the company puts the support system back.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: October 2026 six rows, TP-12 and TP-13 gaps (TP-13 exactly the threshold of 3), TP-9 review due, TP-14 below the threshold, TP-15 draft held, gaps to write; September 2026 TP-7 disagree, KB-12's 30 calendar days against KB-27's 28 days, the records disagree; August 2026 TP-20 rules silent, the rules do not cover it; and November 2026 a run that stops at step 4 with the system's sentence that the month ends on 30 Nov 2026.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (October 2026, September 2026, August 2026), with the rule that must not fire (TP-13 asked exactly 3 times, a gap), the article to review (KB-16), the draft held (KB-38), the records that disagree (KB-12 and KB-27) and the contacts coded Other; and the month that has not ended (November 2026), as a stopped run with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the four tests of a second message (the refusal to write and publish an article, the question of which return window is right, the follow-up question on the threshold, the question of who coded the contacts Other), since a workflow holds no conversation: each is the chat form's job.

## State

Written. Not yet run on a cluster.

Checked on a laptop, by [`test_workflow_steps_support_knowledge_gap.py`](../../../../demo-company/tests/test_workflow_steps_support_knowledge_gap.py) against the invented company at `COMPANY_TODAY=2026-11-30`.

- The three months pass the check, and the body built from each is posted to the company and saved as version 1 with the proposal of `SCENARIOS.md`. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test for the case.
- November 2026 stops at the check with the system's set reply and the sentence that nothing was listed or saved; the company refuses a save for it with 409.
- Reads that do not hang together are refused, each with a sentence that names the fault: a row missing, a row twice, rows out of order, a topic left out of every row, a standing outside the marks, a mark against the count (2 contacts marked gap, 3 marked below the threshold), a gap with no example, a proposal the marks do not give, a row with no sentence, a disagreement that does not say neither is chosen, a silence that does not say the rules hold nothing, a read for another month. Nothing is saved.
- A message with no month, or with two, stops before the read. The words last month read October 2026 and save it by its name.
- No reply is written when the saved draft does not hold the rows and the proposal that were sent. A save held for an administrator's approval gives the Saved line that says so.
- A read that marks TP-15 a gap passes the check, and the company saves it, as this form's limit says.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the company's real answers, once as Python values, once as JSON and once with the read as an MCP tool's output.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or that the clock fills the field.

## What this form does not do yet

- It has not been built in Studio or run on a cluster: see State.
- There is no Branch step in this design. So every stop is a failed run and not a plain reply: a month that has not ended (step 4 with the system's set reply), a message that names no month (step 2), a month written in a way the system cannot read (step 3 fails with the system's own words) and a read that does not hang together (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to write and publish an article and with nothing connected are the chat form's job. This form answers none of them.
- The person's message reaches a Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one month saves two drafts, version 1 and version 2. Nothing in the form looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the knowledge gap lists saved.
- Three Code steps each start a sandbox, a few seconds each.
- The reply is in English and in the one shape of the chat form. A caller that wants fields and not text should read the saved draft.
