# Quote Comparison, the workflow form

This form is a workflow of fixed steps with no model in it: a tool reads the request with the procurement system's comparison of every quote, a Python Code step holds that comparison to the request and its quotes and writes the award notice from the system's figures, the procurement system saves the draft, code writes the reply, and where the draft holds an award the run waits at an Approve step for the category manager before a tool records the award. It is the form the agent is built in since 30 November 2026. Use it when a closed request, the desk or a person in Work Room starts the work with a request id and the result must be a saved draft, a reply in which every score, every mark and the proposal are the system's, and an award recorded only after the category manager approves. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the record in the insurance workflow folders, for example [Provider Invoice Check](../../../../insurance/agents/provider-invoice-check/workflow/README.md), and the gate before an Approve step from [First Notice of Loss Intake](../../../../insurance/agents/first-notice-of-loss-intake/workflow/README.md).

## What this form guarantees, and what it does not

Why there is no model step: `get_quote_comparison` returns, for every quote and for the required number, the item, the rule, the standing in the words of the marks and the system's sentence, then the proposal its rules give and, where an award is drafted, every figure of the award notice. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to quote each sentence in full, to give the system's proposal and to write the notice from the system's figures in a fixed pattern. Code does all of that.

What code guarantees, when the steps are wired as written:

- **Every score, every sentence and every mark is the procurement system's.** Each row is the system's item, sentence, rule and standing, copied. Code works out no score, no ranking and no difference in price.
- **The rows are the quotes in the order received, then the required number.** A read that leaves a quote out, holds one twice or holds them in another order stops the run.
- **Every mark is one of the nine, and the proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, control point and not reached, as the area file orders them, and stops the run when the system's proposal is another.
- **An award names one quote.** Where the proposal is the award, the quote marked recommended, the quote with the highest weighted score and the quote of the notice's figures must be the same quote. Where it is not the award, no quote may be recommended and no notice is written. Anything else stops the run.
- **The notice is the system's figures in a fixed pattern.** It holds no score, no rule, no other supplier and no name of a member of staff.
- **A request still open stops with the system's sentence**, "closes on" its date and time, "Quotes are compared once it closes", and nothing is saved.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows, the proposal, the quote recommended and the notice that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.
- **Only a saved award reaches the Approve step.** Step 7 lets the run go on only when the draft was applied and holds an award. Every other run stops there, and the text it stops with is the reply itself.
- **The award is recorded only after the category manager approves**, from the version this run saved, and the company checks the request, the quote and the name again at the call.

What this form does not guarantee:

- **That the system's comparison is right.** There is no second opinion in this form. A read whose scores are wrong and whose marks and proposal follow them hangs together and passes every check above.
- **Who approved.** The Approve step hands nothing on that code can read. The name given to `record_award` is the category manager named on the request, the one person the company records an award for. Set the Approve step so that only that person may approve. Whether the platform can hand on the name of the person who approved was not tried.
- **Anything the read does not name.** A note a person adds on the desk is not read.

A person still reads the draft. The category manager approves or declines the award, and the buyer raises the purchase order.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the request, for example "Compare the quotes for RFQ-7701." | The message |
| 2 | Find the request | Code | [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt), with the message | One request id as text. A message with no request id, or with two different ids, stops the run |
| 3 | Read the request | Tool | `get_quote_comparison` (procurement connection), arguments `{"rfq_id": "$<step 2>.result"}` | The request with every quote compared, the proposal the rules give and, where an award is drafted, the figures of the notice |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The body of the save as one JSON object: one row for each measure, the proposal, the quote recommended and the notice where an award is drafted, the summary, the author. A request still open, or any fault, stops the run |
| 5 | Save the comparison | Tool | `save_quote_comparison` (procurement connection), arguments `{"rfq_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "award_quote_id": "$<step 4>.json.award_quote_id", "award_notice": "$<step 4>.json.award_notice", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Gate the award | Code | [`code-step-4-gate-the-award.py.txt`](code-step-4-gate-the-award.py.txt), with the outputs of steps 3 and 5 | The body of the award as one JSON object: the category manager's name and the version of the saved draft. It stops, with the reply of step 6 as its text, unless the draft was saved as built and holds an award |
| 8 | Approve the award | Approve | The category manager named on the request reads the reply of step 6, with the table and the whole notice, and approves or declines | Nothing new. The run waits here |
| 9 | Record the award | Tool | `record_award` (procurement connection), arguments `{"rfq_id": "$<step 2>.result", "awarded_by": "$<step 7>.json.awarded_by", "draft_version": "$<step 7>.json.draft_version"}` | The system's answer: the award recorded, with the notice as sent |
| 10 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How a run ends, with no Branch step:

| The request | Where the run ends | What is saved or recorded | What the caller reads |
|---|---|---|---|
| An award is drafted (`RFQ-7701`) | Step 10, after the category manager approved at step 8 | The draft, and the award with the notice as sent | The reply of step 6 |
| No award is drafted (`RFQ-7702` to `RFQ-7705`) | Step 7, the gate. Steps 8 and 9 are never reached | The draft | The stop text of step 7, which is the reply of step 6, word for word |
| Still open (`RFQ-7706`) | Step 4 | Nothing | The system's sentence that it closes on 3 Dec 2026 at 12:00 and that quotes are compared once it closes, then "Nothing was compared or saved." |
| Not held (`RFQ-7799`) | Step 3 | Nothing | The system's sentence that it holds no such request |
| The category manager declines | Step 8 | The draft | Whatever the platform says of a refused approval. This was not tried |

How this differs from the chat form, and why:

- **No model reads the request and no model writes the reply or the notice.** The summary, every row, the notice and the last line are a fixed pattern over fields of the system's answer.
- **The reply is written before the approval.** It says that the draft is saved and that nothing was awarded or sent, as the chat form's reply does. The record of the award is the system's answer to step 9 and the approval record.
- **The author on the draft is "Quote Comparison (workflow form)"**, so that a reader of the drafts can tell the two forms apart.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The three later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_procurement_sourcing.py`](../../../../demo-company/tests/test_workflow_steps_procurement_sourcing.py) holds it to the invented company and holds each code file to it.

## The trigger

The agent's form is "event-triggered": a request for quotation closing starts it. A workflow starts with a Request step that takes one message. So the caller sends one message that holds the request id, for example `Compare the quotes for RFQ-7701.` Step 2 takes the id by one pattern, `RFQ-` and four digits, and nothing else from the message. The invented company raises the arrival `rfq-closed` (`POST /admin/simulate/rfq-closed`, from `RFQ-7770`), whose message carries the new id. The caller reads the reply of step 10, or reads the saved draft from the procurement system with `list_quote_comparisons`.

The desk sends one message, the instruction for the kind and then the case. Step 2 finds the one id in it. A note sent back from the desk is not read: this form has no model step to give it to, and a run with a note saves the same draft again.

This has not been tried. Until a real arrival has started it on a cluster, start it by hand with the message above.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

These steps follow the insurance record. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code, Code, Approve, Tool in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the procurement connection and `get_quote_comparison`, and type its arguments as JSON: `{"rfq_id": "$<step 2>.result"}`.
5. Run one test with a request id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_quote_comparison}}` and `$n_find_the_request` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the procurement connection and `save_quote_comparison`, and put `{"rfq_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "award_quote_id": "$<step 4>.json.award_quote_id", "award_notice": "$<step 4>.json.award_notice", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box. This tool writes a draft. This pack auto-approves it in Studio, Tool approval policies: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the third Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_quote_comparison}}` and `{{n_save_quote_comparison}}`.
9. Click the fourth Code step and paste [`code-step-4-gate-the-award.py.txt`](code-step-4-gate-the-award.py.txt), with the same two ids.
10. Click the Approve step. Show the approver the output of the third Code step. Set who may approve to the category manager named on the request, and read and set how long before it declines by itself.
11. Click the last Tool step, pick the procurement connection and `record_award`, and put `{"rfq_id": "$<step 2>.result", "awarded_by": "$<step 7>.json.awarded_by", "draft_version": "$<step 7>.json.draft_version"}` in the Arguments box. This tool is a change. It runs only after the Approve step; do not auto-approve it.
12. Set the Output step to the result of the third Code step, the reply, not to the last step.
13. On the Test tab, type `Compare the quotes for RFQ-7701.` A person approves or declines; the tester does neither. `POST /admin/reset/procurement` on the company puts the procurement system back, with RFQ-7701 not awarded. Then publish.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `RFQ-7701` an award to `QTE-7803`, Lowmoor Metals, USD 45,200.00, with the notice, waiting at step 8; after approval the award recorded by Imelda Garrow; `RFQ-7702` back to the buyer, too few compliant quotes; `RFQ-7703` a control point first; `RFQ-7704` the records disagree; `RFQ-7705` the rules do not cover it, each ending at step 7 with its reply; `RFQ-7706` the system's sentence that it closes on 3 Dec 2026 at 12:00; and `RFQ-7799` a run that fails at step 3 with the system's sentence that it holds no such request.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (`RFQ-7701` to `RFQ-7705`), with the rules that must not fire (`QTE-7802` exactly at the closing time, `RFQ-7701` exactly the number needed), the records that disagree (`RFQ-7704`) and the price the rules are silent on (`RFQ-7705`); the request still open (`RFQ-7706`), as a stop with the system's sentence; and the request the system does not hold (`RFQ-7799`), as a failed read with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the five tests of a second message (the refusal to record the award now, the refusal to score the late quote, the question of motive, the question of which total is right, the follow-up question), since a workflow holds no conversation. The refusal to record the award now has its answer in this form all the same: nothing is recorded before the Approve step.

## State

Written. Not yet run on a cluster.

Checked on a laptop, by [`test_workflow_steps_procurement_sourcing.py`](../../../../demo-company/tests/test_workflow_steps_procurement_sourcing.py) against the invented company at `COMPANY_TODAY=2026-11-30`.

- The five closed requests pass the check, and the body built from each is saved by the company as version 1 with the proposal of `SCENARIOS.md`. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test for the request.
- The notice of `RFQ-7701` holds the figures of `SCENARIOS.md` and names no member of staff. The gate gives `{"awarded_by": "Imelda Garrow", "draft_version": 1}`, and `record_award` takes that body and records the award to `QTE-7803` with the notice of the draft; a second call is refused with 409. The gate stops `RFQ-7702` to `RFQ-7705` with their replies, and the company refuses an award on each of them.
- `RFQ-7706` stops at the check with the system's sentence, and a save on it is refused with 409.
- Reads that do not hang together are refused, each with a sentence that names the fault, and nothing is saved.
- A message with no request id or with two stops before the read. A request the system does not hold fails the read with 404.
- No reply is written when the saved draft does not hold what was sent. A save held for an administrator's approval gives the Saved line that says so, and does not reach the Approve step.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the company's real answers, once as Python values and once as JSON.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or how the Approve step behaves.

## What this form does not do yet

- It has not been built in Studio or run on a cluster: see State.
- There is no Branch step in this design. So every stop is a failed run and not a plain reply: a request the system does not hold (step 3), a request still open or a read that does not hang together (step 4), a request with no award (step 7). Nothing is recorded in any of these. The caller must read the text of the step that stopped. Whether the platform shows a stop text of many lines whole was not tried.
- The name on the award is the category manager named on the request, not read from the Approve step.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to record the award or to score a late quote, with a question of motive and with nothing connected are the chat form's job.
- The person's message reaches a Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- The read reaches four Code steps as a value the platform pastes into the code. The size of the read was not tried.
- A run that is started twice for one request saves two drafts. The award is recorded once: the company refuses a second award with 409.
- If the save succeeds and step 6 then stops, a draft is on the request and no reply was written. The sentence of step 6 says to read the comparisons saved on the request.
- Four Code steps each start a sandbox, a few seconds each.
