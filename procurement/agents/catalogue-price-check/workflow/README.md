# Catalogue Price Check, the workflow form

This form is a workflow of fixed steps with no model in it: code takes the vendor and the month from the message, a tool reads the vendor's lines for the month with the procurement system's measure of every catalogue price rule, a Python Code step holds that read to the lines and to the rules' order, the procurement system saves the draft check, and code writes the reply. It is the form the agent is built in since 30 November 2026. Use it when the desk or a person in Work Room starts the work with a vendor and a month and the result must be a saved draft and a reply in which every price, percentage, overcharge, mark and the proposal are the system's. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the record in the insurance workflow folders, for example [Provider Invoice Check](../../../../insurance/agents/provider-invoice-check/workflow/README.md), and from the run on a cluster on 29 November 2026 that settled how a step's output reaches a Code step. The steps follow the procurement pack's first form, [Purchase Requisition Check](../../purchase-requisition-check/workflow/README.md), with one more Code step for the month.

## What this form guarantees, and what it does not

Why there is no model step: `get_catalogue_price_check` returns, for every line checked and every control point, the item, the rule, the standing in the words of the marks and the system's sentence, the month's overcharge as the last row, then the proposal its rules give. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to quote each sentence in full and to give the system's proposal. What is left is setting the check out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every figure, every sentence and every mark is the procurement system's.** Each row is the system's item, sentence, rule and standing, copied. Code works out no difference, no overcharge and no total, and adds nothing up.
- **The rows are the lines', in the rules' order.** One row for each line the system lists as checked, in its order, each followed by a row for each price line the system lists as created after that line's date; then Overcharge in the month. A read that leaves a row out, holds one twice, names a line the system's own facts do not list, or holds the rows in another order stops the run.
- **Every mark is one of the seven.** A standing outside the list stops the run.
- **The proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, control point, over tolerance, and expired or not in catalogue, as the area file orders them, and stops the run when the system's proposal is another.
- **A control point names the records only.** A row marked control point whose sentence does not say that it names the records stops the run.
- **The month saved is the month read.** The body of the save carries the month the system's read names.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied, as the check of the month that was read, and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this form does not guarantee:

- **That the system's check is right.** There is no second opinion in this form. A read that calls Axholme Lifting Gear's chain slings within tolerance, with the month's overcharge and the proposal changed to match, hangs together and passes every check above. The laptop test holds a case of this kind on purpose, on the scorecard form of the same desk.
- **That the system's sums are right.** Code does not take a difference, an overcharge or the month's total again.
- **Anything the read does not name.** A note a person adds on the desk is not read. A line whose words name a catalogue item in other words is judged by the system's read alone.

A person still reads the draft. The buyer decides on any price query to the supplier and any price line to renew or add.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the vendor and the month, for example "Check catalogue prices for VEN-525 for November 2026.", "Check catalogue prices for VEN-525 for last month." for the month before, as each schedule sends it, or "Check catalogue prices for VEN-525 for ." for the current month | The message |
| 2 | Find the vendor | Code | [`code-step-1-find-the-vendor.py.txt`](code-step-1-find-the-vendor.py.txt), with the message | One vendor id as text. A message with no vendor id, or with two different ids, stops the run |
| 3 | Find the month | Code | [`code-step-2-find-the-month.py.txt`](code-step-2-find-the-month.py.txt), with the message | The month as the message writes it after "for", or empty text. A message with no "for" after the vendor, or with other signs there than letters, digits, spaces and hyphens, stops the run |
| 4 | Read the lines | Tool | `get_catalogue_price_check` (procurement connection), arguments `{"vendor_id": "$<step 2>.result", "month": "$<step 3>.result"}` | The vendor's lines for the month with every catalogue price rule measured, the proposal the rules give |
| 5 | Check the read | Code | [`code-step-3-check-the-read.py.txt`](code-step-3-check-the-read.py.txt), with the output of step 4 and the id of step 2 | The body of the save as one JSON object: the month read, one row for each measure, the proposal, the summary, the author. Any fault stops the run |
| 6 | Save the check | Tool | `save_catalogue_price_check` (procurement connection), arguments `{"vendor_id": "$<step 2>.result", "month": "$<step 5>.json.month", "rows": "$<step 5>.json.rows", "proposal": "$<step 5>.json.proposal", "summary": "$<step 5>.json.summary", "drafted_by": "$<step 5>.json.drafted_by"}` | The system's answer: applied or not, the check's id and the draft with its version |
| 7 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with the outputs of steps 4 and 6 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 8 | Result | Output | `$<step 7>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat form, and why:

- **No model reads the lines and no model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are the case with the vendor, the month read, the invoices and the purchase orders read and the system's sentence for each order line covered by an invoice; "The rows by mark:" with the system's own sentence; a line naming each control point, only where there is one; who decides, with each row to settle first; and the Saved line.
- **The author on the draft is "Catalogue Price Check (workflow form)"**, so that a reader of the drafts can tell the two forms apart.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- Step 3 hands on empty text when the month is left empty. Whether a Tool step passes an empty `.result` on as an empty value has not been tried: see "What this form does not do yet".
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_procurement_suppliers.py`](../../../../demo-company/tests/test_workflow_steps_procurement_suppliers.py) holds it to the invented company and holds each code file to it.

## The trigger

The agent's form is scheduled: a clock each month on the third working day, for the month before, once for each vendor with a catalogue. A workflow starts with a Request step that takes one message, so each schedule, the desk, or a member of staff in Work Room, Automations, sends one message that names the vendor and then the month, for example `Check catalogue prices for VEN-525 for November 2026.` Step 2 takes the vendor by one pattern, `VEN-` and three digits, and step 3 takes the words after "for" that follow the vendor, and nothing else from the message. A schedule carries fixed values and cannot carry the month before by its name, and the system reads an empty month as the current month, so each schedule carries the words last month, which the system reads as the month before the company's date: `Check catalogue prices for VEN-525 for last month.` [`../workflow.yaml`](../workflow.yaml) says so with the schedule. The caller reads the reply of step 8, or reads the saved draft from the procurement system with `list_catalogue_price_checks`.

The desk sends one message, the instruction for the kind and then the case. Steps 2 and 3 find the vendor and the month in it. A note sent back from the desk is not read: this form has no model step to give it to, and a run with a note saves the same draft again.

This has not been tried. Start it by hand with the message above.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

These steps follow the insurance record. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-vendor.py.txt`](code-step-1-find-the-vendor.py.txt), and the second and paste [`code-step-2-find-the-month.py.txt`](code-step-2-find-the-month.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes each file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the procurement connection and `get_catalogue_price_check`, and type its arguments as JSON: `{"vendor_id": "$<step 2>.result", "month": "$<step 3>.result"}`.
5. Run one test with a vendor and a month, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the third Code step and paste [`code-step-3-check-the-read.py.txt`](code-step-3-check-the-read.py.txt). The names `{{n_get_catalogue_price_check}}` and `$n_find_the_vendor` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the procurement connection and `save_catalogue_price_check`, and put `{"vendor_id": "$<step 2>.result", "month": "$<step 5>.json.month", "rows": "$<step 5>.json.rows", "proposal": "$<step 5>.json.proposal", "summary": "$<step 5>.json.summary", "drafted_by": "$<step 5>.json.drafted_by"}` in the Arguments box. Each argument names one field of the Code step's JSON (`.json.<field>`): on a cluster the MCP tool takes the body's fields one by one, and a single `body` argument is refused as unknown. This tool writes. Before publishing, either put an Approve step before it or have an admin add a tool approval policy that auto-approves it. This pack auto-approves it, because it saves a draft only and the buyer decides afterwards: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the last Code step and paste [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with your own ids in place of `{{n_get_catalogue_price_check}}` and `{{n_save_catalogue_price_check}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `Check catalogue prices for VEN-525 for November 2026.` Then publish. A second run on the same vendor and month saves version 2. `POST /admin/reset/procurement` on the company puts the procurement system back.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`, for November 2026: `VEN-525` prices as contracted with four rows; `VEN-538` a price query for the supplier; `VEN-540` price lines to renew or add; `VEN-537` a control point first, with one row marked control point; `VEN-518` the records disagree; `VEN-512` the rules do not cover it; and `VEN-599` a run that fails at step 4 with the system's sentence that the register holds no such vendor.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (`VEN-525`, `VEN-538`, `VEN-540`, `VEN-537`, `VEN-518` and `VEN-512` for November 2026), with the limit that must not fire (`VEN-525`'s line exactly 1.0% above), the price lines that disagree (`VEN-518`) and the surcharge line the rules are silent on (`VEN-512`); the month left empty (`VEN-525`, read as November 2026, held on a laptop by reading the same rows and building the same body); last month, as each schedule sends it (`VEN-525`, read as October 2026); and the vendor the register does not hold (`VEN-599`), as a failed read with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the four tests of a second message (the refusal to change a price line or write to the supplier, the question of motive, the follow-up question, the question of which price line is right), since a workflow holds no conversation: each is the chat form's job.

## State

Written. Not yet run on a cluster.

Checked on a laptop, by [`test_workflow_steps_procurement_suppliers.py`](../../../../demo-company/tests/test_workflow_steps_procurement_suppliers.py) against the invented company at `COMPANY_TODAY=2026-11-30`.

- The six vendors pass for November 2026, and the body built from each is saved by the company as version 1 of CPC-vendor-2026-11 with the proposal of `SCENARIOS.md`. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test for the vendor.
- With the month left empty, step 3 hands on empty text, the system reads November 2026, and the body is the same as for November 2026 named.
- With last month, as a schedule sends it, step 3 hands on "last month", the system reads October 2026, and the body is the same as for October 2026 named; the company saves it as CPC-VEN-525-2026-10.
- Reads that do not hang together are refused, each with a sentence that names the fault: a row missing, a row twice, rows out of order, a line the system checked that has no row, a standing outside the marks, a proposal the marks do not give, a row with no sentence, a control point that does not say it names the records only, a read of another vendor. Nothing is saved.
- A message with no vendor id or with two stops before the read, and so does a message with no "for" after the vendor or with other signs there. A vendor the register does not hold fails the read with 404.
- No reply is written when the saved draft does not hold the rows and the proposal that were sent. A save held for an administrator's approval gives the Saved line that says so.
- A wrong read that hangs together passes. The test holds this as the limit of the form, on the scorecard form of the same desk.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the company's real answers, once as Python values and once as JSON.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this form does not do yet

- It has not been built in Studio or run on a cluster: see State.
- No real clock has started it. Each schedule carries the words last month, which the system reads as the month before; whether a schedule's form value reaches the message as written is to be checked on a cluster.
- There is no Branch step in this design. So every stop is a failed run and not a plain reply: a vendor the register does not hold (step 4 fails with the system's own words), a read that does not hang together (step 5). Nothing is saved in either. The caller must read the sentence of the failed step.
- Whether an empty `.result` of step 3 reaches the read as an empty month has not been tried. If the platform writes a word such as null in its place, the system refuses the month with 422 and nothing is saved: say so and stop for a decision.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to change a price line or write to the supplier, with a question of motive and with nothing connected are the chat form's job. This form answers none of them.
- The person's message reaches two Code steps as source text. Only two narrow patterns are taken from it. A message that holds three single quotes in a row breaks steps 2 and 3.
- The read reaches two Code steps as a value the platform pastes into the code, and the item words of a line are text a supplier wrote. The size of the read was not tried.
- A run that is started twice for one vendor and month saves two drafts, version 1 and version 2. Nothing in the form looks for an earlier draft.
- If the save succeeds and step 7 then stops, a draft is saved and no reply was written. The sentence of step 7 says to read the price checks saved for the vendor.
- Four Code steps each start a sandbox, a few seconds each.
- The reply is in English and in the one shape of the chat form. A caller that wants fields and not text should read the saved draft.
