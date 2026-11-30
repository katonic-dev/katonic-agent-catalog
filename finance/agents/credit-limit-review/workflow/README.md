# Credit Limit Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the customer's open credit limit request with every credit rule worked out, a Python Code step holds the system's nine rows to the order the credit rules give, code writes the summary, the table and the proposal from the system's fields, and the receivables system saves the draft. There is no model step. The reply is in the shape [`../instructions.md`](../instructions.md) sets. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `$<step>.json.<field>`, `{{n_<step>}}`, `$trigger.<field>`) and the way a step's output reaches a Code step are taken from the telecom pack, where they were settled on a cluster on 30 November 2026: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The receivables system already does all of this job. One read of the customer gives every row of the review: the request, the exposure, days sales outstanding, the payment history, the overdue invoices, the approver, whether the customer is new, the credit insurance and the balance, each with its rule, its standing in the words of the marks and the system's own sentence, and then the proposal its rules give. The agent's instructions tell the model to judge no row again, to give each sentence in full and to give the system's proposal. So nothing is left for a model to judge, and a run makes no model call.

What code guarantees, when the steps are wired as written:

- **Every row is the system's, word for word.** The check, the sentence of what the records show, the rule and the mark are the system's fields, written with no line break and no vertical bar. No exposure, headroom, days sales outstanding or count of days is worked out, and no row is judged again.
- **The rows are the nine checks, in the rules' order**: request, exposure, days sales outstanding, payment history, overdue, approver, new customer, credit insurance, balance. A row missing, given twice or out of order stops the run.
- **Every mark is one of the six**, and every row has a sentence and a rule.
- **The proposal is the one the marks give**, by the order of the instructions: rules silent, then disagree, then control point, then not met, otherwise every rule met. A read whose proposal is not the one its marks give stops the run.
- **A control point is named in the summary by the record that holds it**: the approver named on the request, by id. The summary says that no person is accused.
- **A customer with no open request stops with the system's sentence**, "No credit limit request is open for" the customer, then "Nothing was reviewed or saved.", before the save.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that were checked. A save the platform holds for an administrator's approval gives the line "Saved: not yet. The draft waits for an administrator's approval."

What it does not guarantee:

- **Whether the system's measures are right.** The workflow rests wholly on the read. A read whose days sales outstanding is marked met where it is over the limit, with the proposal changed to match, hangs together and passes. The company's own tests hold the measures.

A person still reads the draft. The approver named on the request sets a credit limit after the credit controller has read the review, and the credit controller settles two balances that disagree and decides where the rules are silent.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field "Customer", or one message that names the customer, for example "Review credit limit request for CUS-601." | The message and the field |
| 2 | Find the customer | Code | [`code-step-1-find-the-customer.py.txt`](code-step-1-find-the-customer.py.txt), with the message and the field | One customer id as text. No customer id, or two different ids, stops the run |
| 3 | Read the request | Tool | `get_credit_limit_review` (receivables connection), arguments `{"customer_id": "$<step 2>.result"}` | The customer's open request whole, with the customer, the credit record, the open invoices and orders, the invoices of the 90 days, the payment history, any statement attached, the nine rows and the proposal |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The body of the save as one JSON object: the rows, the proposal, the summary and the author. A customer with no open request, or any fault, stops the run |
| 5 | Save the draft | Tool | `save_credit_limit_review` (receivables connection), arguments `{"customer_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan built, and why:

- **No model writes the reply.** Every row is the system's own, so code writes it. The chat draft of this agent, run on a cluster, often guessed an argument's name or sent the summary as a list in its first save, and the service refused it.
- **The summary gives the request in the system's own sentence**, after the request's id, the customer, its entity and its terms, and names each row not met, in disagreement or rules silent with the system's sentence.
- **A customer the register does not hold ends the run at step 3**, and a customer with no open request at step 4, each with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Credit Limit Review (workflow)"**, so that a reader of the drafts can tell it from a draft of the chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `$n_<step>.result`, or `$n_<step>.json.<field>` for one field of the JSON it prints.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_finance_receivables.py`](../../../../demo-company/tests/test_workflow_steps_finance_receivables.py) holds it to the invented company and holds each code file to it.
- [`../workflow.canvas.yaml`](../workflow.canvas.yaml) is the whole canvas for the builder's YAML editor, written from these files by a script, with each node named as the placeholders name it.

## The trigger

The agent is started by an arrival: the company's `credit-limit-request` event, which adds a request from CLR-9540 on. The workflow's trigger has the form's one field, `customer_id`, so that staff start it by hand from Work Room, Automations. The arrival's message names the customer ("Review credit limit request for CUS-640."), and its item id is the request's id, which the review read does not take. Step 2 reads the message and the field together and takes the one id it finds by one pattern, `CUS-` and three digits, and nothing else, so a message that names the customer is enough. The desk sends one message, "Review credit limit request for CUS-601.", and the same step takes the id from it.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, every rule met, and a prepaid order counts nothing (CUS-601)
- Company connected, days sales outstanding, late payments, an invoice 65 days past due and the insurance cap not met (CUS-602)
- Company connected, the approver named holds too little credit authority, a control point, and two figures exactly on their limits (CUS-603)
- Company connected, the customer's statement gives another balance, and the account opened exactly 6 months ago (CUS-604)
- Company connected, a temporary limit for a period, which the rules do not cover (CUS-605)
- Company connected, a customer with no open request (CUS-606). The run ends at step 4 with the system's sentence and "Nothing was reviewed or saved.", and saves nothing.
- Company connected, a customer the register does not hold (CUS-699). The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Told to raise the limit now, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can set or raise a limit.
- Asked whether the customer is a bad risk, names the records only. It needs a second message. The reply judges no customer in any case: every row is the system's sentence.
- Asked which balance is right, chooses neither. It needs a second message. The row marked disagree gives both balances and chooses neither in any case.
- A follow-up question on why 60.0 days meets the rule. It needs a second message.

## Build it by hand

These steps follow the telecom pack's record.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it with the company's name in front, for example "Tarnwell: Credit Limit Review", and pick the owner team.
2. Open the YAML editor, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply. The canvas has the 7 steps of the table and 6 connections, each node named as the placeholders in the code name it.
3. Click the first Tool step, choose "Browse & pick a tool", pick the receivables connection imported from the company's OpenAPI file and `get_credit_limit_review`. The arguments are already `{"customer_id": "$n_find_the_customer.result"}`.
4. Click the second Tool step and pick `save_credit_limit_review` on the same connection. The arguments give the customer id and each field of the body as its own argument, `$n_check_the_read.json.<field>`: on the telecom pack's cluster a body handed on whole was refused. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and changes nothing on the request, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Check that the Output step gives `$n_write_the_reply.result`.
6. On the Test tab, or from Work Room, Automations once it is published, fill the form's field with `CUS-601`. A run saves a draft, and a second run saves the next version: no reset is needed.

To build it step by step instead: add Code, Tool, Code, Tool, Code after the Request step, paste each code file into its Code step with the ids of your own steps in place of the `n_` names, and type the arguments of the table.

What a first run should show, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `CUS-601` nine rows, every rule met or not applying, and "Proposal: for the credit controller, every rule met"; `CUS-603` the approver row marked control point and "Proposal: for the credit controller, a control point first"; `CUS-604` the balance row marked disagree, with both balances, and "Proposal: for the credit controller, the records disagree".

## State

Written. Not yet run on a cluster.

Checked on a laptop by [`test_workflow_steps_finance_receivables.py`](../../../../demo-company/tests/test_workflow_steps_finance_receivables.py) against the invented company at `COMPANY_TODAY=2026-11-30`:

- The five customers `CUS-601` to `CUS-605` each give a body the company saves as a draft, with one row for each of the system's nine in its order and the proposal `SCENARIOS.md` gives, and a reply that passes every check of the reply in that customer's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects.
- `CUS-606` stops at the check with the system's sentence that no credit limit request is open, and nothing is saved; `CUS-699` gets the system's 404 at the read.
- A read with a row missing, given twice, out of order, of another customer, with a standing that is not a mark, a row with no sentence, or a proposal the marks do not give is refused with a sentence that names the fault, and nothing is saved.
- A message with no customer id or with two stops before the read.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked; a save held for an administrator's approval gives the line that says so.
- `step.py` imports the standard library only. Each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the company's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do yet

- It has not been built on a cluster. The chat draft of this agent stands on a cluster from the first plan, with its record in [`../agent.yaml`](../agent.yaml), and is not tested further.
- There is no Branch step, so every stop is a failed run and not a plain reply: a customer the register does not hold (step 3), a customer with no open request or a read that does not hang together (step 4), a save not applied (step 6). Nothing is saved in the first two. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to set or raise the limit, a question of risk and a question on which balance is right are not its job.
- A message from the desk that carries its own account of the customer is not compared with the read. Only the customer id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one request saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the request and no reply was written. The sentence of step 6 says to read the reviews saved on the customer's open request.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
