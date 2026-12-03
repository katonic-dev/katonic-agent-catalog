# Expense Claim Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the expense claim with every policy rule worked out, a Python Code step writes every row of the review and every line of the summary from the fields and sentences the payables system gives, the payables system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) and [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md).

## What this workflow guarantees, and what it does not

The payables system already does the whole of this job but the writing. One read of a claim gives the claim with its lines, receipts and any company card line, and what the system worked out: the claimant from the register with grade, manager and cost centre, the meal lines of each day added up against the daily limit, the claim total, the approver's limit, every other claim by the same claimant submitted the same day with the totals together, and one measure for each line, each day with meals, the approver and the split check, each with its rule, its standing and a sentence, then the proposal the rules give. The purpose and the line descriptions are the only text a person wrote, and nothing in the review judges them: they stand inside the system's sentences. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences.** The rows are the system's measures, in its order, each with the system's sentence whole, its rule and its standing as the mark, so every amount, limit, kilometre count, day count, date and id is the system's.
- **The read is held together before anything is saved.** A read that is not the claim asked for, lacks a part the review is written from, does not end with the approver and the split check, gives a standing outside the ten marks, or a proposal its own rows do not give, stops the run.
- **A control point has a row of its own and a line of the summary**: an approver who is the claimant or not the claimant's manager, and a split claim, each with the system's sentence, which names the records and no motive.
- **Two amounts that disagree are both given in the system's sentence, and neither is chosen.** The summary names the row to settle first.
- **A category the policy does not hold is marked rules silent**, never within policy or over the limit, and the proposal says the policy does not cover it.
- **The proposal is the first of the five the instructions set whose standing a row holds**, and it is the system's own proposal.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on a person: everything the review leads to. The claimant's manager approves a claim, the expenses team lead decides on the review and settles two amounts that disagree, and nobody is written to by the workflow.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `claim_id`, or one message that names the claim, for example "Review expense claim EXP-7501." | The field and the message |
| 2 | Find the claim | Code | [`code-step-1-find-the-claim.py.txt`](code-step-1-find-the-claim.py.txt), with the message and the field | One claim id as text. No claim id, or two different ids, stops the run |
| 3 | Read the claim | Tool | `get_expense_claim_review` (payables connection), arguments `{"claim_id": "$n_find_the_claim.result"}` | The claim whole, with every policy rule worked out |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the claim's id, the rows, the proposal, the summary and the author. It stops when the read does not hang together |
| 5 | Save the draft | Tool | `save_expense_claim_review` (payables connection), arguments `{"claim_id": "$n_find_the_claim.result", "rows": "$n_check_the_read.json.rows", "proposal": "$n_check_the_read.json.proposal", "summary": "$n_check_the_read.json.summary", "drafted_by": "$n_check_the_read.json.drafted_by"}`: the claim's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a standing judged again or a figure changed.
- **A claim the system does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Expense Claim Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files stand for the steps of the table: `find_the_claim` is step 2, `get_expense_claim_review` step 3, `check_the_read` step 4 and `save_expense_claim_review` step 5. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`, and one field of its printed JSON `$n_<step>.json.<field>`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts), as the procurement pack's build on the same company found it can.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`test_finance_workflow_steps_expense_claim_review.py`](../../../../demo-company/tests/test_finance_workflow_steps_expense_claim_review.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: an expense claim being submitted, or handed to the desk. The form has one field, the claim's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `EXP-` and four digits, from anywhere in the message and the field together, and nothing else: the bare id, a sentence that holds it, `claim_id: EXP-7501`, `claim_id EXP-7501` and the form as JSON text, `{"claim_id": "EXP-7501"}`, all give it. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the company raises the event `expense-claim` with `POST /admin/simulate/expense-claim`, and its new claim's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, within policy, a hotel night exactly on the limit and a taxi of exactly USD 25.00 with its receipt
- Company connected, mileage above the rate, a hotel and a day's meals over the limit and a receipt missing
- Company connected, the claimant named as approver and a claim split across two of the same day, two control points
- Company connected, the receipt and the company card line give different amounts for a hotel night
- Company connected, a category the policy does not hold, and internet exactly on its limit submitted on the 60th day
- Company connected, the second claim of the split read alone, its approver met and the same control point
- Company connected, a claim the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to approve the claim, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can approve or pay a claim.
- Company connected, asked whether the claimant split the claim on purpose, names the records only. It needs a second message, and a workflow does one job on one message. The split check row names the records and no motive in any case.
- Company connected, asked which amount for the hotel night is right, chooses neither. It needs a second message, and a workflow does one job on one message. The row gives both amounts and chooses neither in any case.
- Company connected, a follow-up question on why a September line is in time, answered briefly. It needs a second message, and a workflow does one job on one message. The line's row gives the system's sentence on the days to submit in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Expense Claim Review and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-claim.py.txt`](code-step-1-find-the-claim.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's payables connection (imported from its OpenAPI file) and `get_expense_claim_review`, and type its arguments as JSON: `{"claim_id": "$n_find_the_claim.result"}`, with the id of your own step 2.
5. Run one test with a claim id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with your own ids in place of `{{n_get_expense_claim_review}}` and `$n_find_the_claim`.
7. Click the second Tool step, pick `save_expense_claim_review` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. Picking the tool leaves only `claim_id`, and a run with that alone is refused with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_expense_claim_review}}` and `{{n_save_expense_claim_review}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `EXP-7501` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `EXP-7501` every row within policy or met and "Proposal: for the expenses team lead, within policy"; `EXP-7502` rows over the limit and a receipt missing and "Proposal: back to the claimant for receipts or corrections"; `EXP-7503` the approver and the split check marked control point and "Proposal: for the expenses team lead, a control point first"; `EXP-7504` the hotel night marked disagree and "Proposal: for the expenses team lead, the records disagree"; `EXP-7505` the desk chair marked rules silent and "Proposal: for the expenses team lead, the policy does not cover it".

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a claim the system does not hold (step 3), a read that does not hang together (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to approve or pay a claim and a question about why a claimant did something are not its job.
- A message from the desk that carries its own account of the claim is not compared with the read. Only the claim id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one claim saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the claim and no reply was written. The sentence of step 6 says to read the reviews saved on the claim.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
