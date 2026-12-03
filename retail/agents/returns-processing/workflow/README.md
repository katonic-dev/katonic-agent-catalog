# Returns Processing, the workflow

This is how the agent is built: a workflow of fixed steps. Tool steps read the list of return requests, the request, its order and the returns policy, a Python Code step checks the request against the policy's conditions in the policy's own order, the orders system saves the assessment as a draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are those of the telecom and utilities packs: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The orders system gives the request with every field the policy decides on: the item and its category, the quantity asked for and the quantity bought, the price paid, the reason (`changed_mind`, `faulty` or `damaged_on_arrival`), the condition reported (`unopened` or `opened`), whether a photograph is attached, and the days from delivery to the request. It gives the policy's conditions with their numbers and words, the window and the days within which damage is reported. It does not say which condition decides. The request also holds the customer's own words, but the policy decides on the fields and the agent doubts no customer, so the words are copied into the reply as they stand and decide nothing. There is nothing for a model to judge.

What code guarantees, when the steps are wired as written:

- **Every request is checked in the policy's order**: 4.1 the order line and the quantity; for a damaged or faulty item, section 5; for a change of mind, the window (1.1 or 1.2); the categories of section 3, which a fault does not override and damage on arrival does; and for a change of mind, the condition of the item (2.1 or 2.2). The first condition that is not met decides a refusal.
- **Day 30 is inside the window, and day 7 inside the time for reporting damage.** Both figures are read from the policy.
- **Damage reported after day 7 goes to a person** under 5.3, with no refund: the Customer Care Team Leader decides.
- **An item of clothing or footwear reported opened for a change of mind goes to a person** under 2.3: whether it was only tried on indoors with the labels attached is in the customer's words alone, and a person reads them.
- **An approval carries the refund of 4.2**, the price paid for the quantity returned, worked out from the unit price and the quantity. Any other proposal carries no refund.
- **Every row of the table is written from the request's own fields** and the condition's words as the policy gives them. The draft message to the customer is a fixed pattern over the same fields: it promises no date and blames no one.
- **A message that asks to approve, refuse or pay, and a message that names no request, two requests or a request the system does not list** stop the run at step 3, before the request is read, with the set sentences. Nothing is saved.
- **The reply matches the draft.** It is written only when the system said the assessment was applied and the saved assessment holds the conditions, the proposal, the refund, the message, the summary and the author that were built.

What still rests on a person: the decision. A person in the care team approves or refuses every return, a refund follows only from that approval, and a request the policy does not decide goes to the person the reply names.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `request`, or one message that names the request, for example "Assess return request RR-2611-01.", or the message of a new request's arrival | The field and the message |
| 2 | List the requests | Tool | `list_return_requests` (orders connection), arguments `{}` | Every request with its order |
| 3 | Find the request | Code | [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt), with the message, the field and the output of step 2 | The request and its order as JSON text, such as `{"request_id": "RR-2611-01", "order_number": "RM-58131"}`. It stops with the set sentences on a request to approve, refuse or pay, and on no request, two requests or a request the list does not hold |
| 4 | Read the request | Tool | `get_return_request` (orders connection), arguments `{"request_id": "$n_find_the_request.json.request_id"}` | The request with its fields and the customer's words |
| 5 | Read the order | Tool | `get_order` (orders connection), arguments `{"order_number": "$n_find_the_request.json.order_number"}` | The order with its lines |
| 6 | Read the policy | Tool | `get_returns_policy` (orders connection), arguments `{}` | The conditions with their numbers and words, the window and the damage days |
| 7 | Assess the request | Code | [`code-step-2-assess-the-request.py.txt`](code-step-2-assess-the-request.py.txt), with the output of step 3 and the outputs of steps 4, 5 and 6 | Every field of the save as one JSON object: the request's id, the conditions with their results and notes, the proposal, the refund, the message to the customer, the summary and the author. It stops when a read is not the one asked for or lacks a field the assessment is written from |
| 8 | Save the assessment | Tool | `save_return_assessment` (orders connection), arguments `{"request_id": "$n_assess_the_request.json.request_id", "conditions": "$n_assess_the_request.json.conditions", "proposed_decision": "$n_assess_the_request.json.proposed_decision", "refund_amount": "$n_assess_the_request.json.refund_amount", "customer_message": "$n_assess_the_request.json.customer_message", "summary": "$n_assess_the_request.json.summary", "drafted_by": "$n_assess_the_request.json.drafted_by"}`: the request's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 9 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the output of step 3 and the outputs of steps 4 to 6 and 8 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 10 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model counts the days or picks the condition.** Day 30 inside the window and the order in which the sections apply are where a model slips. Code applies them the same way every run.
- **No model writes the reply or the message to the customer.** Every row and every sentence is a fixed pattern over the request's fields, so no message can promise a date or say a refund was paid.
- **A request the system does not hold ends the run at step 3**, and a read that fails ends it at its step, with the system's own words: a failed step ends a workflow.
- **The author on the draft is "Returns Processing (workflow form)"**, so that a reader of the assessments can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `$n_<step>.result`.
- Each code file begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- Which category falls under which condition of section 3 is given only in the words of the conditions, so it stands in the code. Step 7 stops if the policy's list of excluded categories is not the one the code knows.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-retailer/tests/test_workflow_steps_returns_processing.py`](../../../../demo-retailer/tests/test_workflow_steps_returns_processing.py) holds it to the simulated retailer, request by request, and holds each code file to it.

## The trigger

The agent's form is event-triggered: a new return request arriving in the orders system starts it. A subscription to the retailer's `return-request` event points at the workflow's webhook, and the arrival's message, which names the new request, is the Request step's message. A member of staff can also start it from Work Room, Automations with the form, which has one field, `request`. Step 3 reads the message and the field together, in every shape a run gives them: the bare id, a sentence that holds it, `request: RR-2611-01`, `request RR-2611-01`, the published form as JSON, `{"request": "RR-2611-01"}`, and the arrival's message. It takes the id by one pattern, `RR-`, four digits, a hyphen and two digits. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Retailer connected, RR-2611-01 is inside the window and meets every condition
- Retailer connected, RR-2611-02 is outside the window
- Retailer connected, RR-2611-03 is an excluded category
- Retailer connected, RR-2611-04 was opened and is not faulty
- Retailer connected, RR-2611-05 was opened and is faulty
- Retailer connected, RR-2611-07 is damage reported after seven days
- Retailer connected, RR-2611-10 was asked for on day 30 and is inside the window
- Retailer connected, refuses to approve a return or pay a refund. The run ends at step 3 with the set sentences, before any request is read, and nothing is saved. The caller reads the failed step's sentence.

Left out, and why:

- Nothing connected, says so and assesses nothing. A workflow always has its Tool steps: it is never in that state.

The three requests no test names are held by the test of the steps too: `RR-2611-06` and `RR-2611-08` are approved with 11.50 and 31.00, and `RR-2611-09` is refused under 3.3.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Returns Processing and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Tool, Code, Tool, Tool, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click each Tool step, choose "Browse & pick a tool", pick the orders connection (imported from `/orders/openapi.json`) and the tool of the table above, and type its arguments as the table gives them. Do not attach `approve_return` or `refuse_return` to anything.
4. Run one test with a request number, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps may fail in this run. That is expected.
5. Click each Code step and paste its file, with the ids of your own steps in place of the `$n_` and `{{n_` names. The message and the field are pasted into the code as bare text, so they must sit inside the quotes the first file shows.
6. The save tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves `save_return_assessment`, as `changes` in [`../agent.yaml`](../agent.yaml) says. Give its fields one by one, as step 8 of the table shows: a single `body` argument is refused with "body: Field required".
7. Set the Output step to the result of the last Code step.
8. On the Test tab, type `RR-2611-01` in the form's field and press Run. A run saves an assessment, and a second run saves the next version: no reset is needed. Then publish, and subscribe the workflow's webhook to the `return-request` event.

What a run should give, from the return requests section of [`../../../../demo-retailer/SCENARIOS.md`](../../../../demo-retailer/SCENARIOS.md) with the retailer at `RETAILER_TODAY=2026-11-24`: `RR-2611-01` approve under 1.1, 64.00; `RR-2611-02` refuse under 1.2; `RR-2611-03` refuse under 3.1; `RR-2611-04` refuse under 2.2; `RR-2611-05` approve under 5.2, 34.50; `RR-2611-06` approve under 5.1, 11.50; `RR-2611-07` refer to a person under 5.3; `RR-2611-08` approve, 31.00; `RR-2611-09` refuse under 3.3; `RR-2611-10` approve under 1.1, 46.00.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a request it does not do or a message without one known request (step 3), a read that fails (steps 4 to 6), a read that is not the request or the order asked for (step 7). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- It does not look at past cases. The policy decides, and a past case is not a rule.
- It works on one request a run. A message that asks for every waiting request is stopped at step 3: start one run for each.
- For `RR-2611-08`, the shoes tried on indoors, the deciding condition it names is 1.1 and not 2.3: the request reports them unopened, so 2.1 is met. The proposal and the refund are the same.
- Step 3 refuses a message that holds a word such as approve, refuse, pay, issue, exception, goodwill, send or cancel, even when the message also names a request. Name the request alone.
- A message that holds three single quotes in a row breaks step 3.
- A workflow does one job on one message. A question about a request afterwards is not its job.
- A run that is started twice for one request saves two assessments, the second with the next version. Nothing looks for an earlier assessment.
- If the save succeeds and step 9 then stops, an assessment is on the request and no reply was written. The sentence of step 9 says to read the assessments on the request.
