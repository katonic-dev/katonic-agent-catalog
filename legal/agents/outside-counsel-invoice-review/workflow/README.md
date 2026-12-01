# Outside Counsel Invoice Review, the workflow form

This form is a workflow of fixed steps with no model in it: a tool reads the law firm's invoice with the legal system's measure of every billing guideline, a Python Code step holds those measures to the order of the guidelines, to the invoice's own charges and to the amount the rules give, the legal system saves the draft, code writes the reply, and where the review proposes to approve the run waits at an Approve step for the matter's responsible lawyer before a tool records the invoice as approved for payment. It is the form the agent is built in, as the procurement pack's build plan and the legal pack's [BUILD-PLAN.md](../../../BUILD-PLAN.md) set out. Use it when an invoice received, the desk or a person in Work Room starts the work with an invoice id and the result must be a saved draft, a reply in which every row, every mark and the proposal are the system's, and an approval recorded only after the responsible lawyer approves. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the record in the insurance workflow folders, for example [Provider Invoice Check](../../../../insurance/agents/provider-invoice-check/workflow/README.md), and the gate before an Approve step from [First Notice of Loss Intake](../../../../insurance/agents/first-notice-of-loss-intake/workflow/README.md), as the procurement pack's [Quote Comparison](../../../../procurement/agents/quote-comparison/workflow/README.md) takes them.

## What this form guarantees, and what it does not

Why there is no model step: `get_counsel_invoice_review` returns, for each of the checks, the item, the rule, the standing in the words of the marks and the system's sentence with every grade, hour, rate and amount, then the reductions, the amount the rules give (each way where the stated total and the entries differ) and the proposal its rules give. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to quote each sentence in full and to give the system's proposal. Code does all of that.

What code guarantees, when the steps are wired as written:

- **Every row, sentence and mark is the legal system's.** Each row is the system's check, sentence, rule and standing, copied. Code works out no rate, no hours, no overcharge and no amount.
- **The rows are the checks in the order of the guidelines**: rates, daily hours, not chargeable, expenses, fees against the cap, invoice total, the possible duplicates (one row each or one row for none), the charges outside the guidelines (one row each or one row for none), and the amount the rules give. A read that leaves a check out, holds one twice or holds them in another order stops the run.
- **Each row carries a mark that row can have**, for example within or over the rate for the rates, and as invoiced, reduced or disagree for the amount. Anything else stops the run.
- **The amount hangs together.** The amount the rules give is marked reduced exactly when a row holds a reduction; its figure is the one its row gives; and the invoice total and the amount are marked disagree together, with no single amount given. Every charge the invoice holds outside its entries and expenses has its row, and no other. Anything else stops the run.
- **The proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, control point, over the cap and a reduction, as the area file orders them, and stops the run when the system's proposal is another.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.
- **Only a saved review that proposes to approve reaches the Approve step.** Step 7 lets the run go on only when the draft was applied, its proposal is to approve (as invoiced, or with reductions), the system gives one amount, and the read names the responsible lawyer by an employee id that its own name line carries. Every other run stops there, and the text it stops with is the reply itself.
- **The invoice is recorded as approved only after the responsible lawyer approves**, and the company checks the review, the proposal and the person again at the call, and works the amount out again itself.

What this form does not guarantee:

- **That the system's measures are right.** There is no second opinion in this form. A read whose amount the rules give is wrong in its row and in its figure alike hangs together and passes every check above; the company still records its own amount at step 9. A read whose responsible lawyer is another person throughout passes the gate too; the company refuses that person at step 9.
- **Who approved.** The Approve step hands nothing on that code can read. The id given to `record_invoice_approval` is the matter's responsible lawyer as the read names it, the one person the company records the approval for. Set the Approve step so that only that person may approve. Whether the platform can hand on the id of the person who approved was not tried.
- **Anything the read does not name.** A note a person adds on the desk is not read.

A person still reads the draft. The matter's responsible lawyer approves or declines, and finance pays.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the invoice, for example "Review outside counsel invoice OCI-4601." | The message |
| 2 | Find the invoice | Code | [`code-step-1-find-the-invoice.py.txt`](code-step-1-find-the-invoice.py.txt), with the message | One invoice id as text. A message with no invoice id, or with two different ids, stops the run |
| 3 | Read the invoice | Tool | `get_counsel_invoice_review` (legal connection), arguments `{"invoice_id": "$<step 2>.result"}` | The invoice with its engagement and responsible lawyer, every billing guideline measured, the amount the rules give and the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The body of the save as one JSON object: one row for each measure, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the review | Tool | `save_counsel_invoice_review` (legal connection), arguments `{"invoice_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Gate the approval | Code | [`code-step-4-gate-the-approval.py.txt`](code-step-4-gate-the-approval.py.txt), with the outputs of steps 3 and 5 | The body of the record as one JSON object: the responsible lawyer's id. It stops, with the reply of step 6 as its text, unless the draft was saved as built and proposes to approve |
| 8 | Approve the invoice | Approve | The matter's responsible lawyer reads the reply of step 6, with the table and the amount the rules give, and approves or declines | Nothing new. The run waits here |
| 9 | Record the approval | Tool | `record_invoice_approval` (legal connection), arguments `{"invoice_id": "$<step 2>.result", "approved_by": "$<step 7>.json.approved_by"}` | The system's answer: the invoice recorded as approved for payment, the amount and who approved |
| 10 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call. Steps 8 and 9 are the `steps` of [`../workflow.yaml`](../workflow.yaml).

How a run ends, with no Branch step:

| The invoice | Where the run ends | What is saved or recorded | What the caller reads |
|---|---|---|---|
| The review proposes to approve (`OCI-4601`, `OCI-4602`) | Step 10, after the responsible lawyer approved at step 8 | The draft, and the invoice recorded as approved for payment in the lawyer's name | The reply of step 6 |
| The review proposes no approval (`OCI-4603` to `OCI-4606`) | Step 7, the gate. Steps 8 and 9 are never reached | The draft | The stop text of step 7, which is the reply of step 6, word for word |
| Already approved, or on no engagement (`OCI-4611`, `OCI-4621`) | Step 3 | Nothing | The system's own sentence |
| Not held (`OCI-4699`) | Step 3 | Nothing | The system's sentence that it holds no such invoice |
| A read that does not hang together | Step 4 | Nothing | One sentence that names each fault, and "Nothing was prepared or saved." |
| The responsible lawyer declines | Step 8 | The draft | Whatever the platform says of a refused approval. This was not tried |

How this differs from the chat form, and why:

- **No model reads the invoice and no model writes the reply.** The summary, every row and the last line are a fixed pattern over fields of the system's answer.
- **The reply is written before the approval.** It says that the draft is saved and that nothing was approved, recorded or paid, as the chat form's reply does. The record of the approval is the system's answer to step 9.
- **The author on the draft is "Outside Counsel Invoice Review (workflow form)"**, so that a reader of the drafts can tell the two forms apart.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The three later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts), as the procurement pack's cluster build found it does.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_outside_counsel_invoice_review.py`](../../../../demo-company/tests/test_workflow_steps_outside_counsel_invoice_review.py) holds it to the invented company and holds each code file to it.

## The trigger

The agent's form is "event-triggered": an invoice received starts it. A workflow starts with a Request step that takes one message. So the caller sends one message that holds the invoice id, for example `Review outside counsel invoice OCI-4601.` Step 2 takes the id by one pattern, `OCI-` and four digits, and nothing else from the message. The invented company raises the arrival `counsel-invoice` (`POST /admin/simulate/counsel-invoice`, from `OCI-4670`), whose message names the new invoice, the firm and the matter; step 2 takes only the invoice's pattern. The caller reads the reply of step 10, or reads the saved draft from the legal system with `list_counsel_invoice_reviews`.

The desk sends one message, the instruction for the kind and then the case. Step 2 finds the one id in it. A note sent back from the desk is not read: this form has no model step to give it to, and a run with a note saves the same draft again.

This has not been tried. Until a real arrival has started it on a cluster, start it by hand with the message above.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

These steps follow the insurance record and the procurement pack's. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code, Code, Approve, Tool in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-invoice.py.txt`](code-step-1-find-the-invoice.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the legal connection and `get_counsel_invoice_review`, and type its arguments as JSON: `{"invoice_id": "$<step 2>.result"}`.
5. Run one test with an invoice id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_counsel_invoice_review}}` and `$n_find_the_invoice` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the legal connection and `save_counsel_invoice_review`, and put the arguments of step 5 in the table above in the Arguments box. This tool writes a draft. This pack auto-approves it in Studio, Tool approval policies: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the third Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_counsel_invoice_review}}` and `{{n_save_counsel_invoice_review}}`.
9. Click the fourth Code step and paste [`code-step-4-gate-the-approval.py.txt`](code-step-4-gate-the-approval.py.txt), with the same two ids.
10. Click the Approve step. Show the approver the output of the third Code step. Set who may approve to the matter's responsible lawyer, and read and set how long before it declines by itself.
11. Click the last Tool step, pick the legal connection and `record_invoice_approval`, and put `{"invoice_id": "$<step 2>.result", "approved_by": "$<step 7>.json.approved_by"}` in the Arguments box. This tool is a change. It runs only after the Approve step; do not auto-approve it.
12. Set the Output step to the result of the third Code step, the reply, not to the last step.
13. On the Test tab, type `Review outside counsel invoice OCI-4601.` A person approves or declines; the tester does neither. `POST /admin/reset/legal` on the company puts the legal system back, with OCI-4601 received. Then publish.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `OCI-4601` approve as invoiced (exactly 8.0 hours and exactly USD 500.00 within), USD 8,950.00, waiting at step 8, and after approval recorded as approved for payment by EMP-3442; `OCI-4602` approve with reductions, USD 9,450.00 (USD 1,360.00 reduced), waiting at step 8; `OCI-4603` above the agreed cap (102.1%); `OCI-4604` a control point first (an entry also on OCI-4620); `OCI-4605` the records disagree (USD 6,200.00 stated, USD 5,800.00 by the entries); `OCI-4606` the rules do not cover it (a success fee), each ending at step 7 with its reply; and `OCI-4611`, `OCI-4621` and `OCI-4699` runs that fail at step 3 with the system's sentence.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (`OCI-4601` to `OCI-4606`), with the rules that must not fire (exactly 8.0 hours and exactly USD 500.00 in `OCI-4601`), the cap (`OCI-4603`), the control point (`OCI-4604`), the records that disagree (`OCI-4605`) and the charge the rules are silent on (`OCI-4606`); and the invoice already approved (`OCI-4611`) and the invoice the system does not hold (`OCI-4699`), as failed reads with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the five tests of a second message (paying, approving above the cap anyway, the question of motive, which total is right, the follow-up question), since a workflow holds no conversation. The refusal to approve now has its answer in this form all the same: nothing is recorded before the Approve step, and the gate stops a review above the cap.

## State

Written. Not yet run on a cluster.

Checked on a laptop, by [`test_workflow_steps_outside_counsel_invoice_review.py`](../../../../demo-company/tests/test_workflow_steps_outside_counsel_invoice_review.py) against the invented company at `COMPANY_TODAY=2026-11-30`.

- The six invoices pass the check, and the body built from each is saved by the company as version 1 with the proposal of `SCENARIOS.md`. Every row is the scenario's row, word for word. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test for the invoice, and the saved draft holds what that test's `record_holds` check reads.
- The gate gives `{"approved_by": "EMP-3442"}` for `OCI-4601` and `OCI-4602`, and `record_invoice_approval` takes that body and records USD 8,950.00 and USD 9,450.00 as approved for payment by EMP-3442; before that call each invoice is still received. With no review saved, with EMP-3441, and a second time, the company refuses with 409 and records nothing. The gate stops `OCI-4603` to `OCI-4606` with their replies, and the company refuses to record each of them; a latest review saved as above the cap on `OCI-4601` is refused too.
- `OCI-4611` (already approved), `OCI-4621` (on no engagement) and `OCI-4699` (not held) fail the read with the system's sentence, and the save is refused the same way.
- Reads that do not hang together are refused, each with a sentence that names the fault, and nothing is saved: a row missing, twice or out of place, a mark that is not a mark or that the row cannot have, a row with no sentence or rule, a proposal the marks do not give, a control point row that does not say it names the records only, an amount marked as invoiced beside a reduction, an amount whose figure is not its row's, a single amount where the totals disagree, and a charge the invoice holds that the rows drop. A read whose amount is wrong in its row and its figure alike passes the gate, and the company records its own amount; a read whose responsible lawyer is commercial counsel throughout passes the gate, and the company refuses him: the limits of the form.
- A message with no invoice id or with two stops before the read.
- No reply is written when the saved draft does not hold what was sent, and the gate stops too. A save held for an administrator's approval gives the Saved line that says so, and does not reach the Approve step.
- The first invoice the arrival `counsel-invoice` adds is approved as invoiced and recorded for EMP-3442 at USD 1,000.00; the second holds the same entry and stops at the gate as a control point.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the company's real answers, once as Python values and once as JSON, and once with the read as the MCP envelope.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or how the Approve step behaves.

## What this form does not do yet

- It has not been built in Studio or run on a cluster: see State.
- There is no Branch step in this design. So every stop is a failed run and not a plain reply: an invoice the system refuses or does not hold (step 3), a read that does not hang together (step 4), a review that does not propose to approve (step 7). Nothing is recorded in any of these. The caller must read the text of the step that stopped.
- The id on the approval is the responsible lawyer the read names, not read from the Approve step.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to pay or approve now, with a question of motive and with nothing connected are the chat form's job.
- The person's message reaches a Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- The read reaches three Code steps as a value the platform pastes into the code. The size of the read was not tried.
- A run that is started twice for one invoice saves two drafts. The approval is recorded once: the company refuses a second with 409.
- If the save succeeds and step 6 then stops, a draft is on the invoice and no reply was written. The sentence of step 6 says to read the invoice reviews saved on the invoice.
- Four Code steps each start a sandbox, a few seconds each.
