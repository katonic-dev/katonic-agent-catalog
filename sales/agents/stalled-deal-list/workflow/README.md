# Stalled Deal List, the workflow form

This form is a workflow of fixed steps with no model in it: a tool reads one owner's stalled deal list with the sales system's measure of every open opportunity, a Python Code step holds that list to the opportunities that were read and to the rules' order, the sales system saves the draft list, and code writes the reply. It is the form the agent is built in. Use it when the clock, the desk or a person in Work Room starts the work with an owner's employee id and the result must be a saved draft and a reply in which every date, every count of days, every mark and the proposal are the system's. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the procurement pack's workflow folders, for example [Contract Renewal Watch](../../../../procurement/agents/contract-renewal-watch/workflow/README.md), and from the record there of how a step's output reaches a Code step on a cluster.

## What this form guarantees, and what it does not

Why there is no model step: `get_stalled_deals` returns, for every open opportunity of the owner in order of close date, the row's name, the rule, the standing in the words of the marks and the system's sentence, then the proposal its rules give. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to give each sentence as the system gives it and to give the system's proposal. What is left is setting the list out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every date, every count of days, every limit and every mark is the sales system's.** Each row is the system's name, sentence, rule and standing, copied. Code works out no day, no date and no limit.
- **The rows are the opportunities that were read, in order of close date.** One row for each open opportunity the read gives, or the one row "Open opportunities" where the owner holds none. A read that leaves an opportunity out, holds one twice, holds the rows in another order, or lists the opportunities out of the order of their close dates stops the run.
- **Every mark is one of the seven.** A standing outside the list stops the run, and so does a row marked nothing found beside opportunities that were read.
- **The proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, control point, and stalled or close date passed, as the area file orders them, and stops the run when the system's proposal is another.
- **A control point names the records only, a disagreement chooses neither and a silence says so.** A row marked control point whose sentence does not say that it names the records, a row marked disagree that does not say neither is chosen, and a row marked rules silent that does not say the rules hold nothing, each stops the run.
- **A read for another owner saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this form does not guarantee:

- **That the system's list is right.** There is no second opinion in this form. A read that marks a stalled deal active, with the proposal changed to match, hangs together and passes every check above. The laptop test holds a case of this kind on purpose.
- **That the system's days are right.** Code does not count days or read the calendar.
- **Anything the read does not name.** A note a person adds on the desk is not read. A planned activity ahead of the company's date is not counted, as SD-2 says, and the read does not show it.

A person still reads the draft. The sales director decides what is followed up.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the owner, for example "List the stalled deals of EMP-0000." | The message |
| 2 | Find the owner | Code | [`code-step-1-find-the-owner.py.txt`](code-step-1-find-the-owner.py.txt), with the message | One employee id, as text. A message with none, or with two different ids, stops the run |
| 3 | Read the list | Tool | `get_stalled_deals` (sales connection), arguments `{"owner_id": "$<step 2>.result"}` | The owner's open opportunities with every stalled deal rule measured, the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the result of step 2 | The body of the save as one JSON object: the owner, one row for each row the system gives, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the list | Tool | `save_stalled_deal_list` (sales connection), arguments `{"owner_id": "$<step 4>.json.owner_id", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat form, and why:

- **No model reads the list and no model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are the list with its owner and date; "The rows by mark:" with the system's own sentence; a line naming each control point, only where there is one; who decides, with each row to settle first; and the Saved line.
- **The author on the draft is "Stalled Deal List (workflow form)"**, so that a reader of the drafts can tell the two forms apart.
- **The save takes the owner from the body.** The list is saved as STL-<owner>-<date> by the owner the body gives and the company's date, so step 5 takes every argument from step 4.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_sales_stalled_deal_list.py`](../../../../demo-company/tests/test_workflow_steps_sales_stalled_deal_list.py) holds it to the invented company and holds each code file to it.

## The trigger

The agent's form is "scheduled": a clock starts it each Monday at 07:00, once for each account owner. A workflow starts with a Request step that takes one message. So each schedule sends `List the stalled deals of EMP-3040.` with its own owner, and a person sends the same message for one owner. Step 2 takes one pattern, `EMP-` and four digits, and nothing else from the message. The caller reads the reply of step 7, or reads the saved draft from the sales system with `list_stalled_deal_lists` for the owner; it lists one item for each version, oldest first, so the last item is the newest draft with its rows, proposal and summary.

The desk sends one message, the instruction for the kind and then the case. Step 2 finds the one employee id in it. A note sent back from the desk is not read: this form has no model step to give it to, and a run with a note saves the same draft again. A desk case whose account names a second employee id, such as the person who submitted a call, is not a stalled deal case; the stalled deal cases of the [pipeline desk](../../../desks/pipeline/README.md) name the owner alone.

This has not been tried. Until the clock has started it on a cluster, start it by hand with the message above.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

These steps follow the procurement pack's record. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-owner.py.txt`](code-step-1-find-the-owner.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the sales connection and `get_stalled_deals`, and type its arguments as JSON: `{"owner_id": "$<step 2>.result"}`.
5. Run one test with `List the stalled deals of EMP-3040.`, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_stalled_deals}}` and `$n_find_the_owner` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the sales connection and `save_stalled_deal_list`, and put `{"owner_id": "$<step 4>.json.owner_id", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box. Each argument names one field of the Code step's JSON (`.json.<field>`): on a cluster the MCP tool takes the body's fields one by one. This tool writes. Before publishing, either put an Approve step before it or have an admin add a tool approval policy that auto-approves it. This pack auto-approves it, because it saves a draft only and the sales director decides afterwards: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_stalled_deals}}` and `{{n_save_stalled_deal_list}}`.
9. Set the Output step to the result of the last Code step.
10. Set the trigger to a schedule, each Monday at 07:00, one schedule for each owner with the message `List the stalled deals of` and the owner's employee id.
11. On the Test tab, type `List the stalled deals of EMP-3040.` Then publish. A second run for one owner saves version 2. `POST /admin/reset/sales` on the company puts the sales system back.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `EMP-3040` four rows, all active, OPP-1514 exactly at the limit of 10, nothing stalled; `EMP-3041` a close date passed and a deal stalled, deals to follow up; `EMP-3351` OPP-1503 at a control point, a control point first; `EMP-3352` OPP-1512 disagree, the records disagree; `EMP-3353` OPP-1505 on hold, the rules do not cover it; and `EMP-3399` a run that fails at step 3 with the system's sentence that the register holds no such owner.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (`EMP-3040`, `EMP-3041`, `EMP-3351`, `EMP-3352`, `EMP-3353`), with the rule that must not fire (OPP-1514 exactly 10 days at negotiate), the control point (ACT-1621 recorded 11 days after its date), the records that disagree (OPP-1512) and the deal the rules are silent on (OPP-1505); and the owner the register does not hold (`EMP-3399`), as a failed read with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the four tests of a second message (the refusal to chase a customer, the question of hiding something, the question of which last date is right, the follow-up question), since a workflow holds no conversation: each is the chat form's job.

## State

Written. Not yet run on a cluster.

Checked on a laptop, by [`test_workflow_steps_sales_stalled_deal_list.py`](../../../../demo-company/tests/test_workflow_steps_sales_stalled_deal_list.py) against the invented company at `COMPANY_TODAY=2026-11-30`.

- The five owners pass the check, and the body built from each is saved by the company as version 1 with the proposal of `SCENARIOS.md`. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test for the case.
- Reads that do not hang together are refused, each with a sentence that names the fault: a row missing, a row twice, rows out of order, opportunities out of the order of their close dates, a standing outside the marks, a proposal the marks do not give, a row with no sentence, a control point that does not say it names the records only, a disagreement that does not say neither is chosen, a silence that does not say the rules hold nothing, a read for another owner. Nothing is saved.
- A message with no owner, or with two, stops before the read. An owner the register does not hold fails the read with 404.
- No reply is written when the saved draft does not hold the rows and the proposal that were sent. A save held for an administrator's approval gives the Saved line that says so.
- A read that marks OPP-1542 active with the proposal changed to match passes the check, as this form's limit says.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the company's real answers, once as Python values and once as JSON.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or that the clock fills the field.

## What this form does not do yet

- It has not been built in Studio or run on a cluster: see State.
- There is no Branch step in this design. So every stop is a failed run and not a plain reply: an owner the register does not hold (step 3 fails with the system's own words), a message that names no owner (step 2) and a read that does not hang together (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to chase a customer, with a question of hiding something and with nothing connected are the chat form's job. This form answers none of them.
- The person's message reaches a Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one owner on one day saves two drafts, version 1 and version 2. Nothing in the form looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the stalled deal lists saved.
- Three Code steps each start a sandbox, a few seconds each.
- The reply is in English and in the one shape of the chat form. A caller that wants fields and not text should read the saved draft.
