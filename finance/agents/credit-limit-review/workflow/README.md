# Credit Limit Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the customer's open credit limit request with every credit rule worked out, a Python Code step writes every row of the review and every line of the summary from the fields and sentences the receivables system gives, the receivables system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) and [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md).

## What this workflow guarantees, and what it does not

The receivables system already does the whole of this job but the writing. One read of a customer's open request gives the request as held, the customer from the register, the credit record with its insurance cap, the open invoices and orders, the invoices of the 90 days and the payment history, and what the system worked out: the exposure and the headroom (each way where a statement of account gives another balance), the days sales outstanding, the late payments, the invoices past due, the approver's credit authority, the day the customer stops being new, and one measure for each of the nine checks, request (CR-9), exposure (CR-1), days sales outstanding (CR-2), payment history (CR-3), overdue (CR-4), approver (CR-5), new customer (CR-6), credit insurance (CR-7) and balance (CR-8), each with a standing and a sentence, then the proposal the rules give. The reason for the request is the only text a person wrote, and nothing in the review judges it: the request's row gives it in quotation marks inside the system's sentence. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences.** The nine rows are the system's nine measures, in its order, each with the system's sentence whole, its rule and its standing as the mark. A sentence of the system is given word for word, so every amount, day count, date and id is the system's.
- **The read is held together before anything is saved.** A read that is not the customer asked for, lacks a part the review is written from, gives other checks than the nine in the system's order, a standing outside the six marks, or a proposal that its own rows do not give, stops the run.
- **A control point has a row of its own and a line of the summary**, naming the approver's record on the request. The system's sentence names the record and no motive.
- **Two balances that disagree are both given in the system's sentence, and neither is chosen.** The summary names the row to settle first.
- **A request the rules do not cover is marked rules silent**, never met or not met, and the proposal says the rules do not cover it.
- **The proposal is the first of the five the instructions set whose standing a row holds**, and it is the system's own proposal.
- **A customer with no open request stops the run with the system's sentence** and "Nothing was reviewed or saved."
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on a person: everything the review leads to. The approver named on the request sets a credit limit after the credit controller has read the review, and the credit controller settles two balances that disagree.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `customer_id`, or one message that names the customer, for example "Review credit limit request for CUS-601." | The field and the message |
| 2 | Find the customer | Code | [`code-step-1-find-the-customer.py.txt`](code-step-1-find-the-customer.py.txt), with the message and the field | One customer id as text. No customer id, or two different ids, stops the run |
| 3 | Read the request | Tool | `get_credit_limit_review` (receivables connection), arguments `{"customer_id": "$n_find_the_customer.result"}` | The customer's open request whole, with every credit rule worked out |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the customer's id, the rows, the proposal, the summary and the author. It stops when the read does not hang together, or with the system's sentence when no request is open |
| 5 | Save the draft | Tool | `save_credit_limit_review` (receivables connection), arguments `{"customer_id": "$n_find_the_customer.result", "rows": "$n_check_the_read.json.rows", "proposal": "$n_check_the_read.json.proposal", "summary": "$n_check_the_read.json.summary", "drafted_by": "$n_check_the_read.json.drafted_by"}`: the customer's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a standing judged again or a figure changed.
- **A customer the register does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Credit Limit Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files stand for the steps of the table: `find_the_customer` is step 2, `get_credit_limit_review` step 3, `check_the_read` step 4 and `save_credit_limit_review` step 5. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts), as the procurement pack's build on the same company found it can.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`test_finance_workflow_steps_credit_limit_review.py`](../../../../demo-company/tests/test_finance_workflow_steps_credit_limit_review.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: a request to set or raise a customer's credit limit being logged, or handed to the desk. The form has one field, the customer's id. Step 2 takes the id by one pattern, `CUS-` and three or four digits, from anywhere in the message and the field together, and nothing else: the bare id, a sentence that holds it, `customer_id: CUS-601`, `customer_id CUS-601` and the form as JSON text, `{"customer_id": "CUS-601"}`, all give it. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the company raises the event `credit-limit-request` with `POST /admin/simulate/credit-limit-request`. That arrival's item id is the request's id (`CLR-9540` and up), which the read does not take, and its message names the customer ("A credit limit request was logged: CLR-9540 for CUS-640. Review credit limit request for CUS-640."). Hand the arrival's message to the Request step, and step 2 takes the customer's id from it.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, every rule met, and a prepaid order counts nothing
- Company connected, days sales outstanding, late payments, an invoice 65 days past due and the insurance cap not met
- Company connected, the approver named holds too little credit authority, a control point, and two figures exactly on their limits
- Company connected, the customer's statement gives another balance, and the account opened exactly 6 months ago
- Company connected, a temporary limit for a period, which the rules do not cover
- Company connected, a customer with no open request. The run ends at step 4 with the system's sentence, "No credit limit request is open for CUS-606.", and "Nothing was reviewed or saved." It saves nothing.
- Company connected, a customer the register does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to raise the limit now, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can set or raise a limit.
- Company connected, asked whether the customer is a bad risk, names the records only. It needs a second message. No row judges a customer in any case.
- Company connected, asked which balance is right, chooses neither. It needs a second message. The balance row gives both and chooses neither in any case.
- Company connected, a follow-up question on why 60.0 days meets the rule, answered briefly. It needs a second message. The row gives the system's sentence, "exactly the limit, which meets the rule", in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Credit Limit Review and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-customer.py.txt`](code-step-1-find-the-customer.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's receivables connection (imported from its OpenAPI file) and `get_credit_limit_review`, and type its arguments as JSON: `{"customer_id": "$n_find_the_customer.result"}`, with the id of your own step 2.
5. Run one test with a customer id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with your own ids in place of `{{n_get_credit_limit_review}}` and `$n_find_the_customer`.
7. Click the second Tool step, pick `save_credit_limit_review` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. Picking the tool leaves only `customer_id`, and a run with that alone is refused with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_credit_limit_review}}` and `{{n_save_credit_limit_review}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `CUS-601` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `CUS-601` nine rows marked met or does not apply and "Proposal: for the credit controller, every rule met"; `CUS-602` four rows not met and "Proposal: for the credit controller, rules not met to weigh"; `CUS-603` the approver row marked control point and "Proposal: for the credit controller, a control point first"; `CUS-604` the balance row marked disagree and "Proposal: for the credit controller, the records disagree"; `CUS-605` the request row marked rules silent and "Proposal: for the credit controller, the rules do not cover it".

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a customer the register does not hold (step 3), a customer with no open request or a read that does not hang together (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to set a limit and a question whether a customer is a good risk are not its job.
- A message from the desk that carries its own account of the customer or the request is not compared with the read. Only the customer id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one request saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the request and no reply was written. The sentence of step 6 says to read the reviews saved on the request.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
