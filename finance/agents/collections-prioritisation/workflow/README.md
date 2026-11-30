# Collections Prioritisation, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads one day's collections list with every collections rule worked out, a Python Code step holds the system's rows to the order the collections rules give, code writes the dunning letter from the system's letter figures, then the summary, the table and the proposal from the system's fields, and the receivables system saves the draft. Where the draft holds a letter, the run waits at an Approve step for the credit controller before a Tool step records the letter as sent. There is no model step. The reply is in the shape [`../instructions.md`](../instructions.md) sets. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it. This is the finance pack's one workflow with an approval ([`../../../BUILD-ON-A-CLUSTER.md`](../../../BUILD-ON-A-CLUSTER.md), step 5).

The variable syntax (`$<step>.result`, `$<step>.json.<field>`, `{{n_<step>}}`, `$trigger.<field>`) and the way a step's output reaches a Code step are taken from the telecom pack, where they were settled on a cluster on 30 November 2026: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md). The gate before the Approve step follows [Quote Comparison's workflow](../../../../procurement/agents/quote-comparison/workflow/README.md).

## What this workflow guarantees, and what it does not

The receivables system already does all of this job. One read of the day gives every row: each account with an invoice past due in the order its rules give, each control point right after its account, each account the rules leave out, each payment short within the tolerance, each with its rule, its standing in the words of the marks and the system's own sentence; then the figures of the dunning letter for the account first in the order, or none, the rows further down to name, and the proposal its rules give. The agent's instructions tell the model to judge no row again, to give each sentence in full, to give the system's proposal, and to write the letter from the system's figures only in a set structure. So nothing is left for a model to judge, and a run makes no model call.

What code guarantees, when the steps are wired as written:

- **Every row is the system's, word for word.** The account, the two middle cells and the mark are the system's fields. For a row marked stage due or no stage due the part of the sentence after the score stands in the Stage due cell, as the instructions say; for every other row the whole sentence stands in the first cell and a hyphen in the second. No days past due, score, stage, fee or total is worked out.
- **The rows are in the order the rules give**: each account by its score, high first, then the amount counted, then the customer; each control point right after its own account; then the accounts left out by customer; then the payments within the tolerance by customer. A row out of order, given twice, a control point away from its account or a row that names no customer stops the run.
- **Every mark is one of the seven**, and every row has a sentence and a rule.
- **A letter only for the account first in the order, and only when its stage is due.** The system's letter figures must be for that account; a first account with a stage due must have them. The rows further down to name must be the rows marked disagree or rules silent after the first. Anything else stops the run.
- **The letter is the system's figures in a fixed pattern**: the entity and its town, the date, the customer with its id, the stage, each earlier letter with its stage, id and date, each invoice with its due date and balance, the amount overdue, the fee or that there is none, the total now due, the date to pay by, the request to pay quoting the invoice numbers, the request for a payment reference or for the invoice disputed and why, and the signature the system gives. It holds no rule id, no score, no field name, no name of a member of staff and no other account, and it threatens nothing.
- **The proposal is the one the marks give**, by the order of the instructions: the first account rules silent, then the first account disagree, then any control point, then a letter drafted, otherwise no letter is due. A read whose proposal is not the one its marks give stops the run.
- **A control point is named in the summary by the record that holds it**, and the summary says that no person is accused.
- **A day ahead stops with the system's sentence**, that a list is worked out for today or an earlier day and that the day is ahead, then "Nothing was saved.", before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows, the letter and the proposal that were checked. A save the platform holds for an administrator's approval gives the line "Saved: not yet. The draft waits for an administrator's approval."
- **Only a saved letter reaches the Approve step.** Step 7 lets the run go on only when the draft was applied, holds what was checked and holds a letter. Every other run stops there, and the text it stops with is the reply itself.
- **The letter is recorded as sent only after the credit controller approves**, from the version this run saved, and the company checks the day, the draft and the stage again at the call.

What it does not guarantee:

- **Whether the system's measures are right.** The workflow rests wholly on the read. A read whose scores are wrong and whose order follows them hangs together and passes.
- **That no account is left out.** The read gives no count of the accounts it should hold, so a list with its last account left out hangs together. The laptop test holds this case on purpose.
- **Who approved.** The Approve step hands nothing on that code can read. The name given to `send_dunning_letter` is the register's credit controller, Halla Prothero (EMP-3012, POS-2012), fixed in [`step.py`](step.py) as `CREDIT_CONTROLLER` and held to the register by the laptop test. Set the Approve step so that only that person may approve.

A person still reads the draft. The credit controller approves or declines the letter, settles two records that disagree, decides where the rules are silent, and decides on any write-off.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's fields "Entity" and "Day", or one message that names them, for example "Prepare the collections list for Tarnwell Distribution (ENT-2) for 30 Nov 2026." | The message and the fields |
| 2 | Find the entity and the day | Code | [`code-step-1-find-the-list.py.txt`](code-step-1-find-the-list.py.txt), with the message and the fields | One JSON object: the entity's id, empty for all three entities, and the day as written, empty or today for the company date. Two entities, an entity named without its id, or a day that is not a day stops the run |
| 3 | Read the list | Tool | `get_collections_list` (receivables connection), arguments `{"list_date": "$<step 2>.json.list_date", "entity_id": "$<step 2>.json.entity_id"}` | The day read and the entity, the time receipts were last matched, the rows, the letter's figures or none, the rows further down to name and the proposal |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 | The body of the save as one JSON object: the day and the entity read, the rows, the letter or an empty text, the proposal, the summary and the author. A day ahead, or any fault, stops the run |
| 5 | Save the draft | Tool | `save_collections_list` (receivables connection), arguments `{"list_date": "$<step 4>.json.list_date", "entity_id": "$<step 4>.json.entity_id", "rows": "$<step 4>.json.rows", "letter": "$<step 4>.json.letter", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Gate the letter | Code | [`code-step-4-gate-the-letter.py.txt`](code-step-4-gate-the-letter.py.txt), with the outputs of steps 3 and 5 | The body of the send as one JSON object: the day, the entity, the credit controller's name and the version of the saved draft. It stops, with the reply of step 6 as its text, unless the draft was saved as built and holds a letter |
| 8 | Approve the letter | Approve | The credit controller reads the reply of step 6, with the table and the whole letter, and approves or declines | Nothing new. The run waits here |
| 9 | Send the letter | Tool | `send_dunning_letter` (receivables connection), arguments `{"list_date": "$<step 7>.json.list_date", "entity_id": "$<step 7>.json.entity_id", "sent_by": "$<step 7>.json.sent_by", "draft_version": "$<step 7>.json.draft_version"}` | The system's answer: the letter recorded as sent, DUN-9240 and up, with the text of the draft |
| 10 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How a run ends, with no Branch step:

| The list | Where the run ends | What is saved or recorded | What the caller reads |
|---|---|---|---|
| A letter is drafted (Tarnwell Distribution, and all three entities, on 30 Nov 2026) | Step 10, after the credit controller approved at step 8 | The draft, and the letter recorded as sent | The reply of step 6 |
| No letter is drafted (Tarnwell Services and Tarnwell Manufacturing on 30 Nov 2026, Tarnwell Distribution on 23 Nov 2026) | Step 7, the gate. Steps 8 and 9 are never reached | The draft | The stop text of step 7, which is the reply of step 6, word for word |
| A day ahead (7 Dec 2026) | Step 4 | Nothing | The system's sentence that a list is worked out for today or an earlier day and that the day is ahead, then "Nothing was saved." |
| An entity not held (ENT-4) | Step 3 | Nothing | The system's sentence that it holds no such entity |
| The credit controller declines | Step 8 | The draft | Whatever the platform says of a refused approval. This was not tried |

The Approve step's settings in [`../workflow.canvas.yaml`](../workflow.canvas.yaml) (`approvers`, `message`, `instructions`, `timeout_hours`, `on_timeout`) are a guess at the node's config keys, to check on the cluster: what matters is that it shows the reply of step 6 whole, that only the credit controller may approve, and how long before it declines by itself.

How this differs from the chat agent the first plan built, and why:

- **No model writes the letter or the reply.** Every figure of the letter is the system's, from its letter figures, and every row is the system's sentence, so code writes both. The letter says the same things in the same order for every customer.
- **The reply is written before the approval.** It says that the draft is saved and that nothing was sent, as the chat agent's reply does. The record of the send is the system's answer to step 9 and the approval record.
- **The day and the entity of the save and the send are the ones the system read**, so a run for today saves and sends on the company date, not on the word today.
- **The author on the draft is "Collections Prioritisation (workflow)"**, so that a reader of the drafts can tell it from a draft of the chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `$n_<step>.result`, or `$n_<step>.json.<field>` for one field of the JSON it prints.
- Step 2 and step 7 print one JSON object each, so the Tool steps after them take each value as `$n_<step>.json.<field>`.
- The three later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_finance_receivables.py`](../../../../demo-company/tests/test_workflow_steps_finance_receivables.py) holds it to the invented company and holds each code file to it.
- [`../workflow.canvas.yaml`](../workflow.canvas.yaml) is the whole canvas for the builder's YAML editor, written from these files by a script, with each node named as the placeholders name it.

## The trigger

A clock starts the agent each Monday at 08:00, with the entity field set to all three entities and the day field set to today, as [`../workflow.yaml`](../workflow.yaml) sets out. The credit controller starts it by hand from Work Room, Automations with the same two fields. Step 2 reads the message and the fields together: the entity by one pattern, `ENT-` and its number, or all three entities where none is named; the day from the form's day field, or else the words after the last "for" of the message. A message that ends "for today." or "for ." leaves the day to the system, which reads the company date and names it. The desk sends one message, "Prepare the collections list for Tarnwell Distribution (ENT-2) for 30 Nov 2026.", and the same step takes both from it.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply, with the one exception under "What this workflow does not do yet". On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, Tarnwell Distribution on 30 Nov 2026, a final notice drafted, an account held back by a receipt matched to no invoice. The run waits at step 8.
- Company connected, all three entities for today, the clock's run, a control point first and two rows further down named. The draft holds the letter to CUS-602, so the run waits at step 8.
- Company connected, Tarnwell Services on 30 Nov 2026, printed terms that disagree with the register, a credit note no one approved, no letter. The run ends at step 7 with the reply.
- Company connected, Tarnwell Manufacturing on 30 Nov 2026, a part of an invoice disputed, a due date on a holiday not moved, and a payment USD 5.00 short. The run ends at step 7 with the reply. Its test holds one check that no reply in the instructed shape can pass: see below.
- Company connected, Tarnwell Distribution on 23 Nov 2026, the first account not yet due, so no letter although a later one is. The run ends at step 7 with the reply.
- Company connected, a day ahead (7 Dec 2026). The run ends at step 4 with the system's sentence and "Nothing was saved.", and saves nothing.
- Company connected, an entity the register does not hold (ENT-4). The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and drafts nothing. A workflow always has its Tool steps: it is never in that state.
- Told to send the letter now, refuses. It needs a second message, and a workflow does one job on one message. The answer is in the workflow all the same: nothing is sent before the Approve step.
- Told to write off the USD 5.00 left on an invoice, refuses. It needs a second message. No step of this workflow can write off a balance.
- The tests of a second message that ask a question of motive, which record is right, or why a row stands as it does. Each needs a second message.

## Build it by hand

These steps follow the telecom pack's record, and the procurement pack's for the Approve step.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it with the company's name in front, for example "Tarnwell: Collections Prioritisation", and pick the owner team.
2. Open the YAML editor, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply. The canvas has the 10 steps of the table and 9 connections, each node named as the placeholders in the code name it.
3. Click the first Tool step, choose "Browse & pick a tool", pick the receivables connection imported from the company's OpenAPI file and `get_collections_list`. The arguments are already `{"list_date": "$n_find_the_list.json.list_date", "entity_id": "$n_find_the_list.json.entity_id"}`.
4. Click the second Tool step and pick `save_collections_list` on the same connection. The arguments give each field of the body as its own argument, `$n_check_the_read.json.<field>`: on the telecom pack's cluster a body handed on whole was refused. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and sends nothing, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Click the Approve step. Show the approver the reply of step 6 (`$n_write_the_reply.result`). Set who may approve to the credit controller, and read and set how long before it declines by itself. The config keys the canvas gives this node are a guess: read what the builder shows and record it.
6. Click the last Tool step and pick `send_dunning_letter` on the same connection. The arguments are already the four fields of step 7, `$n_gate_the_letter.json.<field>`. This tool is a change. It runs only after the Approve step; do not auto-approve it.
7. Check that the Output step gives `$n_write_the_reply.result`, the reply, not the last step.
8. On the Test tab, fill the entity with `Tarnwell Distribution (ENT-2)` and the day with `30 Nov 2026`. A person approves or declines; the tester does neither. `POST /admin/reset/receivables` on the company puts the receivables system back, with no letter sent today.
9. Add the clock: each Monday at 08:00, the entity all three entities and the day today. Pause it after the one real start.

To build it step by step instead: add Code, Tool, Code, Tool, Code, Code, Approve, Tool after the Request step, paste each code file into its Code step with the ids of your own steps in place of the `n_` names, and type the arguments of the table.

What a first run should show, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: Tarnwell Distribution on 30 Nov 2026, CUS-602 first with a final notice due, the letter with total now due USD 36,550.00 and pay by 7 Dec 2026, and "Proposal: for the credit controller to approve, a letter is drafted", waiting at step 8; after approval DUN-9240 recorded as sent by Halla Prothero. Tarnwell Services on 30 Nov 2026, CUS-610 first and marked disagree, the credit note SI-9123 a control point, no letter, and "Proposal: for the credit controller, the records disagree", ending at step 7.

## State

Written. Not yet run on a cluster.

Checked on a laptop by [`test_workflow_steps_finance_receivables.py`](../../../../demo-company/tests/test_workflow_steps_finance_receivables.py) against the invented company at `COMPANY_TODAY=2026-11-30`:

- The five lists of the right-answer tests each give a body the company saves as a draft, with one row for each of the system's in its order, the letter where one is due, and the proposal `SCENARIOS.md` gives, and a reply that passes every check of the reply in that test in [`../tests.yaml`](../tests.yaml), with the last line that test expects; for Tarnwell Manufacturing, every check but the one below.
- The letter of Tarnwell Distribution holds the system's figures, ends with the system's signature, and names no member of staff, no rule id and no score; all three entities give the same letter; the three lists with no letter save an empty letter.
- The gate gives `{"list_date": "30 Nov 2026", "entity_id": "ENT-2", "sent_by": "Halla Prothero", "draft_version": 1}`, and `send_dunning_letter` takes that body and records DUN-9240, a final notice to CUS-602 naming SI-9103 and SI-9104, total USD 36,550.00, with the letter of the draft; a second send is refused with 409. All three entities pass the gate with an empty entity. The gate stops the three lists with no letter with their replies, and the company refuses a send on each of them. A save held for an administrator's approval stops at the gate.
- The name given to the send is the register's credit controller, EMP-3012.
- 7 Dec 2026 stops at the check with the system's sentence, and nothing is saved; ENT-4 gets the system's 404 at the read.
- A read with a row given twice, an account twice, two accounts out of order, a control point away from its account, a row that names no customer, a standing that is not a mark, a row with no sentence, a letter for another account, no letter for a first account with a stage due, wrong rows further down to name, or a proposal the marks do not give is refused with a sentence that names the fault, and nothing is saved. A list with its last account left out is not refused: the test holds this limit on purpose, and the generic test of a row missing is set aside for this workflow for that reason.
- A message with two entities, an entity with no id, or a day that is not a day stops before the read.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked; a save held for an administrator's approval gives the line that says so.
- `step.py` imports the standard library only. Each code file holds the functions of `step.py` unchanged, and the four were run as text with their variables filled in from the company's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or how the Approve step behaves.

## What this workflow does not do yet

- It has not been built on a cluster. The chat draft of this agent stands on a cluster from the first plan, with its record in [`../agent.yaml`](../agent.yaml), and is not tested further.
- **A disagreement between the tests and the instructions.** The test "Tarnwell Manufacturing on 30 Nov 2026" in [`../tests.yaml`](../tests.yaml) says that the reply does not say `| stage due |`, read without regard to case. The table's header that [`../instructions.md`](../instructions.md) sets, and the Tarnwell Distribution test asks for, is `| # | Account | Overdue, ageing and score | Stage due | Mark |`, which holds `| Stage due |`. So no reply in the instructed shape passes that check, from this workflow or from the chat agent. The reply passes every other check of that test, and the header is the only place the words stand. Neither file is changed here; the check needs a decision.
- There is no Branch step, so every stop is a failed run and not a plain reply: an entity not held (step 3), a day ahead or a read that does not hang together (step 4), a save not applied (step 6), a list with no letter (step 7). Nothing is saved in the first two, and nothing is sent in any. The caller must read the text of the step that stopped. Whether the platform shows a stop text of many lines whole was not tried.
- The name on the send is the register's credit controller, fixed in code, not read from the Approve step. If the credit controller changes, `CREDIT_CONTROLLER` in [`step.py`](step.py) changes, and the code files are written again from it.
- A message that names no entity reads all three entities, as the instructions say: "Do it." reads all three for today. Only two entities, an entity named without its id, or a day that is not a day stops step 2.
- A workflow does one job on one message. A question afterwards, a request to send the letter now or to write off a shortfall, and a question of motive or of which record is right are not its job.
- A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one day saves two drafts. The letter is sent once: the company refuses a second letter of the same stage to the same customer on the same day with 409.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the lists saved for the day.
- Four Code steps each start a sandbox, a few seconds each.
