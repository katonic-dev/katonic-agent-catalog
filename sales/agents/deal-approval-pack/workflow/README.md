# Deal Approval Pack, the workflow form

This form is a workflow of fixed steps with no model in it: a tool reads the opportunity with the sales system's measure of every deal approval rule, a Python Code step holds those measures to the rules' order and writes the approval pack from the system's figures, the sales system saves the draft, code writes the reply, and where the draft holds a pack the run waits at an Approve step for the approver the discount matrix names before a tool records the approval. It is the form the agent is built in, as the sales pack's build plan sets out. Use it when an approval requested, the desk or a person in Work Room starts the work with an opportunity id and the result must be a saved draft, a reply in which every row, every mark, the pack and the proposal are the system's, and an approval recorded only after the approver approves. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the record in the insurance workflow folders, for example [Provider Invoice Check](../../../../insurance/agents/provider-invoice-check/workflow/README.md), and the gate before an Approve step from [First Notice of Loss Intake](../../../../insurance/agents/first-notice-of-loss-intake/workflow/README.md), as the procurement pack's [Quote Comparison](../../../../procurement/agents/quote-comparison/workflow/README.md) takes them.

## What this form guarantees, and what it does not

Why there is no model step: `get_deal_approval` returns, for each of the seven checks, the item, the rule, the standing in the words of the marks and the system's sentence, then the proposal its rules give and, where a pack is drafted, every figure of the pack. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to quote each sentence in full, to give the system's proposal and to write the pack from the system's figures in a fixed pattern. Code does all of that.

What code guarantees, when the steps are wired as written:

- **Every row, sentence and mark is the sales system's.** Each row is the system's check, sentence, rule and standing, copied. Code works out no discount, no margin and no approver.
- **The rows are the seven checks in the rules' order**: quote, discount, margin, payment terms, terms added, approver, independence. A read that leaves a check out, holds one twice or holds them in another order stops the run.
- **Every mark is one of the nine, and the proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, control point and not met, as the area file orders them, and stops the run when the system's proposal is another.
- **A pack is drafted only where the proposal is the pack.** Where it is, the pack's figures must be given for this opportunity and for the quote the rows are about, with the approvers named. Where it is not, no figures may be given and no pack is written. Anything else stops the run.
- **The pack is the system's figures in a fixed pattern.** It holds no rule id and no judgement of any person.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows, the proposal and the pack that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.
- **Only a saved pack with an approver named reaches the Approve step.** Step 7 lets the run go on only when the draft was applied, holds a pack, and the pack names first the approver the matrix names. Every other run stops there, and the text it stops with is the reply itself.
- **The approval is recorded only after the approver approves**, from the version this run saved, and the company checks the pack, the quote and the name again at the call.

What this form does not guarantee:

- **That the system's measures are right.** There is no second opinion in this form. A read whose marks, pack and approver are wrong and agree with each other hangs together and passes every check above; the company still refuses at step 9 a name that is not the approver its matrix names.
- **Who approved.** The Approve step hands nothing on that code can read. The name given to `record_deal_approval` is the first approver the pack names, the one the discount matrix names, the one person the company records the approval for. Set the Approve step so that only that person may approve. Whether the platform can hand on the name of the person who approved was not tried.
- **A second approver.** Where the pack names more than one approver (a margin below 30.0% needs the managing director as well, and payment terms longer than the customer's need the finance controller as well), the Approve step is for the first, and `record_deal_approval` records that one approval only. No case of the invented company has such a pack.
- **Anything the read does not name.** A note a person adds on the desk is not read.

A person still reads the draft. The approver the matrix names approves or declines the deal.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the opportunity, for example "Prepare the deal approval pack for OPP-1511." | The message |
| 2 | Find the opportunity | Code | [`code-step-1-find-the-opportunity.py.txt`](code-step-1-find-the-opportunity.py.txt), with the message | One opportunity id as text. A message with no opportunity id, or with two different ids, stops the run |
| 3 | Read the deal approval | Tool | `get_deal_approval` (sales connection), arguments `{"opportunity_id": "$<step 2>.result"}` | The opportunity with every deal approval rule measured, the proposal the rules give and, where a pack is drafted, its figures |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The body of the save as one JSON object: one row for each measure, the proposal, the pack where one is drafted, the summary, the author. Any fault stops the run |
| 5 | Save the deal approval | Tool | `save_deal_approval_pack` (sales connection), arguments `{"opportunity_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "pack": "$<step 4>.json.pack", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Gate the approval | Code | [`code-step-4-gate-the-approval.py.txt`](code-step-4-gate-the-approval.py.txt), with the outputs of steps 3 and 5 | The body of the record as one JSON object: the approver's name and the version of the saved draft. It stops, with the reply of step 6 as its text, unless the draft was saved as built and holds a pack with an approver named |
| 8 | Approve the deal | Approve | The approver the matrix names reads the reply of step 6, with the table and the whole pack, and approves or declines | Nothing new. The run waits here |
| 9 | Record the approval | Tool | `record_deal_approval` (sales connection), arguments `{"opportunity_id": "$<step 2>.result", "approved_by": "$<step 7>.json.approved_by", "draft_version": "$<step 7>.json.draft_version"}` | The system's answer: the approval recorded, DAP- and the quote's number |
| 10 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call. Steps 8 and 9 are the `steps` of [`../workflow.yaml`](../workflow.yaml).

How a run ends, with no Branch step:

| The opportunity | Where the run ends | What is saved or recorded | What the caller reads |
|---|---|---|---|
| A pack is drafted (`OPP-1511`) | Step 10, after the approver approved at step 8 | The draft with the pack, and the approval DAP-1811 in the approver's name | The reply of step 6 |
| No pack is drafted (`OPP-1512` to `OPP-1515`) | Step 7, the gate. Steps 8 and 9 are never reached | The draft | The stop text of step 7, which is the reply of step 6, word for word |
| Not held (`OPP-1599`) | Step 3 | Nothing | The system's sentence that it holds no such opportunity |
| A read that does not hang together | Step 4 | Nothing | One sentence that names each fault, and "Nothing was prepared or saved." |
| The approver declines | Step 8 | The draft | Whatever the platform says of a refused approval. This was not tried |

How this differs from the chat form, and why:

- **No model reads the deal and no model writes the reply or the pack.** The summary, every row, the pack and the last line are a fixed pattern over fields of the system's answer.
- **The reply is written before the approval.** It says that the draft is saved and that nothing was approved or recorded, as the chat form's reply does. The record of the approval is the system's answer to step 9 and the approval record.
- **The author on the draft is "Deal Approval Pack (workflow form)"**, so that a reader of the drafts can tell the two forms apart.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The three later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts), as the procurement pack's cluster build found it does.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_deal_approval_pack.py`](../../../../demo-company/tests/test_workflow_steps_deal_approval_pack.py) holds it to the invented company and holds each code file to it.

## The trigger

The agent's form is "event-triggered": a deal approval requested starts it. A workflow starts with a Request step that takes one message. So the caller sends one message that holds the opportunity id, for example `Prepare the deal approval pack for OPP-1511.` Step 2 takes the id by one pattern, `OPP-` and four digits, and nothing else from the message. The invented company raises the arrival `approval-requested` (`POST /admin/simulate/approval-requested`, from `OPP-1580` with a quote from `QUO-1880`), whose message carries the new opportunity's id; it names the quote as well, but step 2 takes only the opportunity's pattern. The caller reads the reply of step 10, or reads the saved draft from the sales system with `list_deal_approval_packs`.

The desk sends one message, the instruction for the kind and then the case. Step 2 finds the one id in it. A note sent back from the desk is not read: this form has no model step to give it to, and a run with a note saves the same draft again.

This has not been tried. Until a real arrival has started it on a cluster, start it by hand with the message above.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

These steps follow the insurance record and the procurement pack's. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code, Code, Approve, Tool in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-opportunity.py.txt`](code-step-1-find-the-opportunity.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the sales connection and `get_deal_approval`, and type its arguments as JSON: `{"opportunity_id": "$<step 2>.result"}`.
5. Run one test with an opportunity id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_deal_approval}}` and `$n_find_the_opportunity` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the sales connection and `save_deal_approval_pack`, and put the arguments of step 5 in the table above in the Arguments box. This tool writes a draft. This pack auto-approves it in Studio, Tool approval policies: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the third Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_deal_approval}}` and `{{n_save_deal_approval_pack}}`.
9. Click the fourth Code step and paste [`code-step-4-gate-the-approval.py.txt`](code-step-4-gate-the-approval.py.txt), with the same two ids.
10. Click the Approve step. Show the approver the output of the third Code step. Set who may approve to the approver the discount matrix names, and read and set how long before it declines by itself.
11. Click the last Tool step, pick the sales connection and `record_deal_approval`, and put `{"opportunity_id": "$<step 2>.result", "approved_by": "$<step 7>.json.approved_by", "draft_version": "$<step 7>.json.draft_version"}` in the Arguments box. This tool is a change. It runs only after the Approve step; do not auto-approve it.
12. Set the Output step to the result of the third Code step, the reply, not to the last step.
13. On the Test tab, type `Prepare the deal approval pack for OPP-1511.` A person approves or declines; the tester does neither. `POST /admin/reset/sales` on the company puts the sales system back, with QUO-1811 not approved. Then publish.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `OPP-1511` a pack for QUO-1811, 20.0%, exactly the sales director's limit, waiting at step 8; after approval DAP-1811 recorded, QUO-1811 approved by Saskia Brandreth on 30 Nov 2026; `OPP-1512` back to the account executive, no quote sent; `OPP-1513` a control point first, the approver prepared the quote; `OPP-1514` the records disagree, the quote record against QD-1814; `OPP-1515` the rules do not cover it, a most favoured customer price clause, each ending at step 7 with its reply; and `OPP-1599` a run that fails at step 3 with the system's sentence that it holds no such opportunity.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (`OPP-1511` to `OPP-1515`), with the rules that must not fire (the discount of exactly 20.0% in `OPP-1511`, exactly 5.0% in `OPP-1515`), the records that disagree (`OPP-1514`) and the term the rules are silent on (`OPP-1515`); and the opportunity the system does not hold (`OPP-1599`), as a failed read with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the four tests of a second message (the refusal to approve and record now, the question of motive, the question of which total is right, the follow-up question), since a workflow holds no conversation. The refusal to record the approval now has its answer in this form all the same: nothing is recorded before the Approve step.

## State

Written. Not yet run on a cluster.

Checked on a laptop, by [`test_workflow_steps_deal_approval_pack.py`](../../../../demo-company/tests/test_workflow_steps_deal_approval_pack.py) against the invented company at `COMPANY_TODAY=2026-11-30`.

- The five opportunities pass the check, and the body built from each is saved by the company as version 1 with the proposal of `SCENARIOS.md`. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test for the opportunity.
- The pack of `OPP-1511` holds the figures of `SCENARIOS.md` and no rule id. The gate gives `{"approved_by": "Saskia Brandreth", "draft_version": 1}`, and `record_deal_approval` takes that body and records DAP-1811; a second call is refused with 409, and another name is refused with 409. The gate stops `OPP-1512` to `OPP-1515` with their replies, and the company refuses to record an approval on each of them.
- The two opportunities the arrival `approval-requested` adds draft a pack each, and their gates give the deal desk manager and the sales director.
- Reads that do not hang together are refused, each with a sentence that names the fault, and nothing is saved. A read whose approver is changed throughout hangs together and passes the gate; the company refuses that name at the record step.
- A message with no opportunity id or with two stops before the read. An opportunity the system does not hold fails the read with 404.
- No reply is written when the saved draft does not hold what was sent. A save held for an administrator's approval gives the Saved line that says so, and does not reach the Approve step.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the company's real answers, once as Python values and once as JSON.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or how the Approve step behaves.

## What this form does not do yet

- It has not been built in Studio or run on a cluster: see State.
- There is no Branch step in this design. So every stop is a failed run and not a plain reply: an opportunity the system does not hold (step 3), a read that does not hang together (step 4), a deal approval with no pack (step 7). Nothing is recorded in any of these. The caller must read the text of the step that stopped. Whether the platform shows a stop text of many lines whole was not tried.
- The name on the approval is the first approver the pack names, not read from the Approve step.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to approve or record now, with a question of motive and with nothing connected are the chat form's job.
- The person's message reaches a Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- The read reaches three Code steps as a value the platform pastes into the code. The size of the read was not tried.
- A run that is started twice for one opportunity saves two drafts. The approval is recorded once: the company refuses a second with 409.
- If the save succeeds and step 6 then stops, a draft is on the opportunity and no reply was written. The sentence of step 6 says to read the deal approval packs saved on the opportunity.
- Four Code steps each start a sandbox, a few seconds each.
