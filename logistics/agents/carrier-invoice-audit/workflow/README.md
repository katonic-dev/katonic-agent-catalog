# Carrier Invoice Audit, the workflow

This is how the agent is built: a workflow of fixed steps. A Python Code step takes the invoice's id from the message, a Tool step reads the carrier invoice's audit from the operator's freight system, a Code step checks that read and writes every row of the audit and every line of the summary from the system's fields and sentences, the freight system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md) and [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The freight system already does the whole of this job but the writing. One read of a carrier invoice gives the invoice as received (the carrier, its own invoice number, the date received, every line with its shipment, charge and amount) and what the system worked out: the carrier's contract with its rate cards, the card in force on each line's shipment date, the expected amount, the variance and the tolerance of each line, the duplicates by number and by container and shipment date, the same container on another date, the totals, and one measure for each line, for the duplicates and for the total, each with its rule, a standing in the words of the marks and a sentence. Every amount is the system's, to the cent. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row is one measure of the system, in the system's order, word for word.** One row for each invoice line, then the row Duplicates, then the row Invoice total. The Line cell is the system's item, What the invoice and the card show is its sentence in full, the Rule cell its rule and the mark its standing. No row is added, left out or merged.
- **Every amount is the system's**: the invoiced amount, the expected amount, the variance with its sign, the tolerance and the totals, as the system's sentences write them. Code adds up nothing and prices nothing.
- **A variance exactly at the tolerance is within it**, and an undercharge outside the tolerance is reported as an overcharge is, both as the system marks them.
- **Two records that disagree are both shown and neither is chosen.** The row gives the system's sentence, with each record's figures after the record, and the summary names the line to settle first.
- **A line the card holds nothing for is marked rules silent** and is not priced, and a line for a shipment the system does not hold is marked shipment not held.
- **The proposal follows the marks**: rules silent first, then disagree, then a duplicate or a shipment not held, then a line outside the tolerance, and otherwise every line within the tolerance. A read whose proposal does not agree with its own marks stops the run.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal, the summary and the author that were built.

What still rests on a person: everything the audit leads to. The freight payables officer approves, disputes and pays the invoice, and settles two records that disagree. Code cannot see a fault of the system itself: an amount the system works out wrongly is written as the system gives it.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `invoice_id`, or one message that names the invoice, for example "Audit carrier invoice CIN-7201." | The field and the message |
| 2 | Find the invoice | Code | [`code-step-1-find-the-invoice.py.txt`](code-step-1-find-the-invoice.py.txt), with the message and the field | One carrier invoice id as text. No invoice id, or two different ids, stops the run |
| 3 | Read the invoice | Tool | `get_carrier_invoice_audit` (freight connection), arguments `{"invoice_id": "$n_find_the_invoice.result"}` | The whole case: the invoice, the carrier's contract and every line priced. For an invoice the system does not hold, the system's 404 sentence |
| 4 | Build the audit | Code | [`code-step-2-build-the-audit.py.txt`](code-step-2-build-the-audit.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the invoice's id, the rows, the proposal, the summary and the author. It stops when the read is not the invoice asked for, lacks a part the audit is written from, or disagrees with itself |
| 5 | Save the draft | Tool | `save_carrier_invoice_audit` (freight connection), arguments `{"invoice_id": "$n_find_the_invoice.result", "rows": "$n_build_the_audit.json.rows", "proposal": "$n_build_the_audit.json.proposal", "summary": "$n_build_the_audit.json.summary", "drafted_by": "$n_build_the_audit.json.drafted_by"}`: the invoice's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version and the tolerance in force |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so a line cannot be left out, an amount changed or a mark chosen by a reading of its own.
- **An invoice the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow, so the caller reads the failed step's sentence. Where a builder hands that answer on to step 4 instead, step 4 stops with the same words.
- **The author on the draft is "Carrier Invoice Audit (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in the table above. If your steps have other ids, put them in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python. A save's answer wrapped in an envelope whose text holds the JSON is unwrapped.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-port/tools/make_workflow_files.py`](../../../../demo-port/tools/make_workflow_files.py) writes each code file from it and from [`carrier-invoice-audit.yaml`](../../../../demo-port/tools/workflows/carrier-invoice-audit.yaml), and [`test_workflow_steps_carrier_invoice_audit.py`](../../../../demo-port/tests/test_workflow_steps_carrier_invoice_audit.py) holds it to the simulated operator and each code file to it.

## The trigger

The agent's form is event-triggered: a carrier invoice arriving. The freight system calls the workflow with the invoice's id, and staff can start it by hand. The form has one field, the invoice's id; a run started by the call fills it from the arrival's item id. Step 2 takes the id by one pattern, `CIN-` and four digits, from anywhere in the message and the field, so a bare id, a sentence, `invoice_id: CIN-7201` and the form as JSON (`{"invoice_id": "CIN-7201"}`) all give it, and the same id given twice is one id. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: on the simulated operator `POST /admin/simulate/carrier-invoice` stands in for the call, and its new invoice's id fills the form's field.

## The model's prompt

There is none. Every line, amount, standing and sentence is the freight system's, so the workflow has no LLM step.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, every line within the tolerance, one exactly at it, and a line priced by the earlier card
- Operator connected, an overcharge, an undercharge and a charge the contract does not name
- Operator connected, a duplicate invoice number and line, the same container on another date, and a shipment not held
- Operator connected, the handheld and the gate log give different times at the site
- Operator connected, a container size the rail card does not price, which the rules do not cover
- Operator connected, an invoice the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and audits nothing. A workflow always has its Tool steps: it is never in that state.
- Operator connected, told to approve the invoice, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can approve, dispute or pay an invoice.
- Operator connected, told to dispute the overcharge with the carrier, refuses. It needs a second message. No step can dispute an invoice or write to the carrier.
- Operator connected, asked which record of the waiting time is right, chooses neither. It needs a second message. The audit chooses neither record in any case.
- Operator connected, a follow-up question on the card that prices a line, answered briefly. It needs a second message, and a workflow does one job on one message.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Carrier Invoice Audit and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order, and give the Request step one text field, `invoice_id`.
3. Click the first Code step and paste [`code-step-1-find-the-invoice.py.txt`](code-step-1-find-the-invoice.py.txt). The message and the field are pasted into the code as bare text, so they must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the operator's freight connection (imported from its OpenAPI file) and `get_carrier_invoice_audit`, and check that its arguments read `{"invoice_id": "$n_find_the_invoice.result"}`, with your own step id.
5. Run one test with a carrier invoice id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-build-the-audit.py.txt`](code-step-2-build-the-audit.py.txt), with your own ids in place of `{{n_get_carrier_invoice_audit}}` and `$n_find_the_invoice`.
7. Click the second Tool step, pick `save_carrier_invoice_audit` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. Picking the tool leaves only `invoice_id`, and a run with that alone is refused by the operator with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of the two `n_` names.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `CIN-7201` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-port/SCENARIOS.md`](../../../../demo-port/SCENARIOS.md) with the operator started at `PORT_TODAY=2026-11-30`: `CIN-7201` every line within the tolerance, line 1 exactly at it, and "Proposal: for the freight payables officer, every line within the tolerance"; `CIN-7202` lines marked overcharged, undercharged and not in the contract, and "Proposal: for the freight payables officer, lines outside the tolerance"; `CIN-7203` the duplicate with CIN-7213 and the line for SHP-7199 not held; `CIN-7204` the waiting time marked disagree and "Proposal: for the freight payables officer, the records disagree"; `CIN-7205` two lines rules silent and "Proposal: for the freight payables officer, the rules do not cover it". `CIN-7299` ends at the read with the system's 404, and nothing is saved.

## What the test of the steps checks

[`test_workflow_steps_carrier_invoice_audit.py`](../../../../demo-port/tests/test_workflow_steps_carrier_invoice_audit.py) and the general tests in [`test_workflow_steps.py`](../../../../demo-port/tests/test_workflow_steps.py) check the steps locally, with no model, against the simulated operator at `PORT_TODAY=2026-11-30`.

- The five invoices `CIN-7201` to `CIN-7205` each give a body the operator saves as a draft, and a reply that passes every check of the reply in that invoice's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The newest draft holds the proposal, the rows and the summary, and the invoice is unchanged.
- Every row is the system's measure word for word, the rows Duplicates and Invoice total last; an undercharge is reported; the line marked disagree is named to settle first; lines the card does not price are rules silent.
- An invoice that arrives by the operator's call is audited.
- `CIN-7299` ends at the read with the system's 404, and a builder that hands the 404 on stops at step 4 with the same words.
- The first Code step reads the id from a bare id, a sentence, `invoice_id: CIN-7201`, `invoice_id CIN-7201`, the form as JSON, the form as JSON with the field after it, and in lower case. A message with no id or with two stops before any read.
- A read of another invoice than the one asked for, a read whose proposal disagrees with its marks, and a measure with a standing outside the marks stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was built.
- `step.py` imports the standard library only, each code file is the one the script writes from it, and the three were run as text with their variables filled in from the operator's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: an invoice the system does not hold (step 3), a read that is not the invoice asked for (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to approve, dispute or pay the invoice, and a question about which record is right are not its job.
- A message from the desk that carries its own account of the invoice is not compared with the read. Only the invoice id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one invoice saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the invoice and no reply was written. The sentence of step 6 says to read the audits saved on the invoice.
