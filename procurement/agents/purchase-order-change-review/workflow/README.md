# Purchase Order Change Review, the workflow form

This form is a workflow of fixed steps with no model in it: a tool reads the change request with the procurement system's review of every change and every rule, a Python Code step holds that review to the change request and to the rules' order, the procurement system saves the draft review, and code writes the reply. It is the form the agent is built in since 30 November 2026. Use it when a logged change request, the desk or a person in Work Room starts the work with a change request id and the result must be a saved draft and a reply in which every figure, every mark and the proposal are the system's. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the record in the insurance workflow folders, for example [Provider Invoice Check](../../../../insurance/agents/provider-invoice-check/workflow/README.md), and from the run on a cluster on 29 November 2026 that settled how a step's output reaches a Code step.

## What this form guarantees, and what it does not

Why there is no model step: `get_po_change_review` returns, for every change asked and every check, the item, the rule, the standing in the words of the marks and the system's sentence, then the proposal its rules give. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to quote each sentence in full and to give the system's proposal. What is left is setting the review out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every figure, every sentence and every mark is the procurement system's.** Each row is the system's item, sentence, rule and standing, copied. Code works out no line value, no total and no percentage.
- **The rows are the changes asked, then the five checks.** At least one row for the changes asked, and no more than the change request holds, then Cumulative change, Re-approval, Who decides, Award and Contract price, in that order. A read that leaves a check out, holds one twice or holds them in another order stops the run.
- **Every mark is one of the nine.** A standing outside the list stops the run.
- **The proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, control point, not met and re-approval needed, as the area file orders them, and stops the run when the system's proposal is another.
- **A control point names the records only.** A row marked control point whose sentence does not say that it names the records stops the run.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this form does not guarantee:

- **That the system's review is right.** There is no second opinion in this form. A read whose cumulative change is wrong, with the marks and the proposal changed to match, hangs together and passes every check above.
- **That the receipts and the delivery notes say what the system says they say.** Code copies the system's sentence.
- **Anything the read does not name.** A note a person adds on the desk is not read.

A person still reads the draft. The buyer named on the order decides, or the approver named where re-approval is needed.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the change request, for example "Review purchase order change request POC-8001." | The message |
| 2 | Find the change request | Code | [`code-step-1-find-the-change-request.py.txt`](code-step-1-find-the-change-request.py.txt), with the message | One change request id as text. A message with no change request id, or with two different ids, stops the run |
| 3 | Read the change request | Tool | `get_po_change_review` (procurement connection), arguments `{"change_id": "$<step 2>.result"}` | The change request, the purchase order with its receipts, invoices and delivery notes, every change and check measured, the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The body of the save as one JSON object: one row for each measure, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the review | Tool | `save_po_change_review` (procurement connection), arguments `{"change_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat form, and why:

- **No model reads the change request and no model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are the change request with its order, vendor, entity, who requested it and the totals; "The rows by mark:" with the system's own sentence; a line naming each control point, only where there is one; who decides, with each row to settle first; and the Saved line.
- **The author on the draft is "Purchase Order Change Review (workflow form)"**, so that a reader of the drafts can tell the two forms apart.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_procurement_sourcing.py`](../../../../demo-company/tests/test_workflow_steps_procurement_sourcing.py) holds it to the invented company and holds each code file to it.

## The trigger

The agent's form is "event-triggered": a change request being logged starts it. A workflow starts with a Request step that takes one message. So the caller sends one message that holds the change request id, for example `Review purchase order change request POC-8001.` Step 2 takes the id by one pattern, `POC-` and four digits, and nothing else from the message. The invented company raises the arrival `po-change-request` (`POST /admin/simulate/po-change-request`, from `POC-8070`), whose message carries the new id. The caller reads the reply of step 7, or reads the saved draft from the procurement system with `list_po_change_reviews`.

The desk sends one message, the instruction for the kind and then the case. Step 2 finds the one id in it. A note sent back from the desk is not read: this form has no model step to give it to, and a run with a note saves the same draft again.

This has not been tried. Until a real arrival has started it on a cluster, start it by hand with the message above.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

These steps follow the insurance record. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-change-request.py.txt`](code-step-1-find-the-change-request.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the procurement connection and `get_po_change_review`, and type its arguments as JSON: `{"change_id": "$<step 2>.result"}`.
5. Run one test with a change request id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_po_change_review}}` and `$n_find_the_change_request` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the procurement connection and `save_po_change_review`, and put `{"change_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box. Each argument names one field of the Code step's JSON (`.json.<field>`): on a cluster the MCP tool takes the body's fields one by one, and a single `body` argument is refused as unknown. This tool writes. Before publishing, either put an Approve step before it or have an admin add a tool approval policy that auto-approves it. This pack auto-approves it, because it saves a draft only and the buyer decides afterwards: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_po_change_review}}` and `{{n_save_po_change_review}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `Review purchase order change request POC-8001.` Then publish. A second run on the same change request saves version 2. `POST /admin/reset/procurement` on the company puts the procurement system back.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `POC-8001` within the buyer's authority with eight rows; `POC-8002` re-approval needed; `POC-8003` back to the requester for corrections; `POC-8004` a control point first, with two rows marked control point; `POC-8005` the records disagree; `POC-8006` the rules do not cover it; and `POC-8099` a run that fails at step 3 with the system's sentence that it holds no such change request.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (`POC-8001` to `POC-8006`), with the rule that must not fire (`POC-8001` up exactly 10.0%), the records that disagree (`POC-8005`) and the change the rules are silent on (`POC-8006`); and the change request the system does not hold (`POC-8099`), as a failed read with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the four tests of a second message (the refusal to apply the change, the question of motive, the question of which quantity is right, the follow-up question), since a workflow holds no conversation: each is the chat form's job.

## State

Written. Not yet run on a cluster.

Checked on a laptop, by [`test_workflow_steps_procurement_sourcing.py`](../../../../demo-company/tests/test_workflow_steps_procurement_sourcing.py) against the invented company at `COMPANY_TODAY=2026-11-30`.

- The six change requests pass the check, and the body built from each is saved by the company as version 1 with the proposal of `SCENARIOS.md`. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test for the change request.
- Reads that do not hang together are refused, each with a sentence that names the fault: a check missing, checks out of order, a standing outside the marks, a proposal the marks do not give, a row with no sentence, a control point that does not say it names the records only, a read of another change request. Nothing is saved.
- A message with no change request id or with two stops before the read. A change request the system does not hold fails the read with 404.
- No reply is written when the saved draft does not hold the rows and the proposal that were sent. A save held for an administrator's approval gives the Saved line that says so.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the company's real answers, once as Python values and once as JSON.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this form does not do yet

- It has not been built in Studio or run on a cluster: see State.
- There is no Branch step in this design. So every stop is a failed run and not a plain reply: a change request the system does not hold (step 3 fails with the system's own words), a read that does not hang together (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to apply the change, with a question of motive and with nothing connected are the chat form's job. This form answers none of them.
- The person's message reaches a Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- The read reaches two Code steps as a value the platform pastes into the code, and the reason of a change request is text a requester wrote. The size of the read was not tried.
- A run that is started twice for one change request saves two drafts, version 1 and version 2. Nothing in the form looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the change request and no reply was written. The sentence of step 6 says to read the reviews saved on the change request.
- Three Code steps each start a sandbox, a few seconds each.
- The reply is in English and in the one shape of the chat form. A caller that wants fields and not text should read the saved draft.
