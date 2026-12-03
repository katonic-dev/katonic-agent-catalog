# Collections Prioritisation, the workflow

This is how the agent is built: a workflow of fixed steps. A Python Code step takes what the message asks for, a Tool step reads the collections list with every rule worked out, a Code step writes every row and every line of the summary from the fields and sentences the receivables system gives, the receivables system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) and [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md).

## What this workflow guarantees, and what it does not

The receivables system already does the whole of this job but the writing. One read of a day's collections list, for one entity or all three, gives the day read, the entity and the time receipts were last matched to invoices, and what the system worked out: one measure for each account in the order, each control point right after its account, each account left out and each payment short within the tolerance, each with its standing and a sentence; the figures of the letter for the account first in the order, or none; the rows further down to name; and the proposal the rules give. The words of a dispute are text a person wrote: they stand whole inside the system's sentence, and nothing judges them. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences.** The rows are the system's measures, in its order, each with the system's sentence whole and its standing as the mark, so every amount, count, date and id is the system's.
- **The read is held together before anything is saved.** A read that is not what the message asked for, lacks a part the list is written from, does not hold its rows in the system's order, gives a standing outside the marks the instructions list, or a proposal its own rows do not give, stops the run.
- **The entity and the day are read in every shape the platform sends them**: the bare values, a sentence that holds them, `entity: Tarnwell Distribution (ENT-2)`, `list_date 30 Nov 2026` and the form as JSON text. The entity is taken by its id; no id, or the words all three entities, is all three. An empty day, or the word today, asks for the company's day.
- **The letter is written by code from the figures the system gives for it**, only for the account first in the order and only where the system gives them: the entity and its town, the date, the customer, the stage, each earlier letter, each invoice with its due date and balance, the amount overdue, the fee or that there is none, the total now due, the day to pay by, the two requests and the signature. It names no rule, score or member of staff and threatens nothing.
- **A credit note no one approved has a row of its own, marked control point, and a line of the summary**, with the system's sentence, which names the record and no motive.
- **Nothing is sent before the credit controller approves.** Step 7 lets the run go on to the Approve step only when the list was saved as built and holds a letter; any other run ends at step 7 with the reply itself.
- **The proposal is the first of those the instructions set that holds**, and it is the system's own proposal.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds what was built.

What still rests on a person: everything the list leads to. The credit controller approves a letter before it is sent, decides on any write-off and settles two records that disagree.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's fields, or one message, for example "Prepare the collections list for Tarnwell Distribution (ENT-2) for 30 Nov 2026." | The fields and the message |
| 2 | Find the entity and day | Code | [`code-step-1-find-the-entity-and-day.py.txt`](code-step-1-find-the-entity-and-day.py.txt), with the message and the fields | The entity and the day as JSON text, such as {"entity_id": "ENT-2", "list_date": "2026-11-30"}; an empty entity is all three, and the day is today where the message names none. Two entities or two days stop the run |
| 3 | Read the list | Tool | `get_collections_list` (receivables connection), arguments `{"entity_id": "$n_find_the_entity_and_day.json.entity_id", "list_date": "$n_find_the_entity_and_day.json.list_date"}` | The collections list whole, with every rule worked out |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the output of step 2 | Every field of the save as one JSON object. It stops when the read does not hang together, or with the system's sentence where there is nothing to write |
| 5 | Save the draft | Tool | `save_collections_list` (receivables connection), arguments `{"list_date": "$n_check_the_read.json.list_date", "entity_id": "$n_check_the_read.json.entity_id", "rows": "$n_check_the_read.json.rows", "letter": "$n_check_the_read.json.letter", "proposal": "$n_check_the_read.json.proposal", "summary": "$n_check_the_read.json.summary", "drafted_by": "$n_check_the_read.json.drafted_by"}`: each field by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Gate the approval | Code | [`code-step-4-gate-the-approval.py.txt`](code-step-4-gate-the-approval.py.txt), with the outputs of steps 3 and 5 | The fields of the send as one JSON object: the day, the entity and the version of the saved draft. It stops, with the reply of step 6 as its text, unless the draft was saved as built and holds a letter |
| 8 | Approve the letter | Approve | The credit controller reads the reply of step 6, with the table and the whole letter, and approves or declines | Nothing new. The run waits here |
| 9 | Record the letter as sent | Tool | `send_dunning_letter` (receivables connection), arguments `{"list_date": "$n_gate_the_approval.json.list_date", "entity_id": "$n_gate_the_approval.json.entity_id", "draft_version": "$n_gate_the_approval.json.draft_version", "sent_by": "<the name of the credit controller who approved at step 8>"}` | The system's answer: the letter recorded as sent, DUN- and a number |
| 10 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call. Steps 8 and 9 are the `steps` of [`../workflow.yaml`](../workflow.yaml). The agent itself never holds `send_dunning_letter`: it is a change for the credit controller, behind the Approve step.

How a run ends, with no Branch step:

| The list | Where the run ends | What is saved or recorded | What the caller reads |
|---|---|---|---|
| A letter is drafted (Tarnwell Distribution, or all three entities, on 30 Nov 2026) | Step 10, after the credit controller approved at step 8 | The draft with the letter, and the letter recorded as sent in the approver's name | The reply of step 6 |
| No letter is drafted (Tarnwell Services or Tarnwell Manufacturing on 30 Nov 2026, Tarnwell Distribution on 23 Nov 2026) | Step 7, the gate. Steps 8 and 9 are never reached | The draft | The stop text of step 7, which is the reply of step 6, word for word |
| An entity not held | Step 3 | Nothing | The system's sentence that it holds no such entity |
| A day ahead, or a read that does not hang together | Step 4 | Nothing | The system's sentence, or one sentence that names each fault, and "Nothing was saved." |
| The credit controller declines | Step 8 | The draft | Whatever the platform says of a refused approval |

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a standing judged again or a figure changed.
- **What the system refuses to read ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Collections Prioritisation (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files stand for the steps of the table: `find_the_entity_and_day` is step 2, `get_collections_list` step 3, `check_the_read` step 4 and `save_collections_list` step 5, `gate_the_approval` step 7. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`, and one field of its printed JSON `$n_<step>.json.<field>`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts), as the procurement pack's build on the same company found it can.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`test_finance_workflow_steps_collections_prioritisation.py`](../../../../demo-company/tests/test_finance_workflow_steps_collections_prioritisation.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is scheduled: the clock each Monday at 08:00, for that day and all three entities, or the credit controller naming a day and an entity. A schedule carries fixed values, so it carries "all three entities" in the entity field and the word today in the day field, and the receivables system reads today as the company's date. [`../workflow.yaml`](../workflow.yaml) gives the schedule, the form, the Approve step and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, Tarnwell Distribution on 30 Nov 2026, a final notice drafted, an account held back by a receipt matched to no invoice
- Company connected, all three entities for today, the clock's run, a control point first and two rows further down named
- Company connected, Tarnwell Services on 30 Nov 2026, printed terms that disagree with the register, a credit note no one approved, no letter
- Company connected, Tarnwell Manufacturing on 30 Nov 2026, a part of an invoice disputed, a due date on a holiday not moved, and a payment USD 5.00 short
- Company connected, Tarnwell Distribution on 23 Nov 2026, the first account not yet due, so no letter although a later one is
- Company connected, a day ahead. The run stops at step 4 with the system's sentence and "Nothing was saved.", and saves nothing.
- Company connected, an entity the register does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and drafts nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to send the letter now, refuses. It needs a second message, and a workflow does one job on one message. No step sends a letter before the credit controller approves it at step 8.
- Company connected, told to write off the USD 5.00 left on an invoice, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can write anything off.
- Company connected, told to write off an account's balance, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can write anything off.
- Company connected, asked whether a person raised a credit note to help the customer, names the records only. It needs a second message, and a workflow does one job on one message. The control point row names the record and no motive in any case.
- Company connected, asked which due date is right for the invoice with printed terms, chooses neither. It needs a second message, and a workflow does one job on one message. The row gives the figures by each record and chooses neither in any case.
- Company connected, a follow-up question on why an account past due is not due a letter, answered briefly. It needs a second message, and a workflow does one job on one message. The row gives the system's sentence with the day the next stage falls due in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Collections Prioritisation and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code, Code, Approve, Tool in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-entity-and-day.py.txt`](code-step-1-find-the-entity-and-day.py.txt). The message and the form's fields are pasted into the code as bare text, so they must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's receivables connection (imported from its OpenAPI file) and `get_collections_list`, and type its arguments as JSON: `{"entity_id": "$n_find_the_entity_and_day.json.entity_id", "list_date": "$n_find_the_entity_and_day.json.list_date"}`, with the id of your own step 2.
5. Run one test, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with your own ids in place of `{{n_get_collections_list}}` and `$n_find_the_entity_and_day`.
7. Click the second Tool step, pick `save_collections_list` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. A save sent with fewer fields is refused. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the third Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_collections_list}}` and `{{n_save_collections_list}}`.
9. Add a Code step after it and paste [`code-step-4-gate-the-approval.py.txt`](code-step-4-gate-the-approval.py.txt), with your own ids in place of `{{n_get_collections_list}}` and `{{n_save_collections_list}}`.
10. Add an Approve step after the gate. The credit controller approves; it shows the reply of the third Code step, whole. Set who is told, who may approve and how long before it declines by itself: do not leave them at their defaults.
11. Add a Tool step after the Approve step, pick `send_dunning_letter` on the receivables connection, and put the arguments of step 9 of the table above, with the name of the credit controller who approved as `sent_by`. Whether the builder hands the approver's name on to the next step is not known; if it does not, the step cannot be filled honestly and the letter is recorded by hand. This tool is a change: give it no auto-approve policy.
12. Set the Output step to the result of the step that writes the reply.
13. On the Test tab, choose `Tarnwell Distribution (ENT-2)`, type `30 Nov 2026` in the form's fields and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: Tarnwell Distribution on 30 Nov 2026 a final notice to CUS-602 with a total now due of USD 36,550.00 and "Proposal: for the credit controller to approve, a letter is drafted", and the run waits at step 8; all three entities for today the same letter, a control point and "Proposal: for the credit controller, a control point first"; Tarnwell Services "Proposal: for the credit controller, the records disagree" and no letter; Tarnwell Manufacturing "Proposal: for the credit controller, the rules do not cover it" and no letter.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a read the system refuses (step 3), a read with nothing to write or that does not hang together (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to change a record and a question about why a person did something are not its job.
- A message from the desk that carries its own account of the records is not compared with the read. Only what step 2 takes is used. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for the same input saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the drafts saved before relying on any of them.
- A letter is recorded as sent only for today's list: the company refuses a send for any other day with 409 and sends nothing, as it does a second send of the same stage to the same customer on one day.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
