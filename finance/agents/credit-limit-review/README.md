# Credit Limit Review

Reviews a request to set or raise a customer's credit limit when it is logged, one row for each credit rule, so that the credit controller starts from a complete picture: the request, the exposure and the headroom under the limit asked that the company's receivables system works out, days sales outstanding, late payments in the 12 months, any invoice more than 60 days past due, the approver's credit authority, whether the customer is new, the credit insurance cap, and a statement of account that gives another balance, each with the system's sentence. An approver whose authority is below the limit asked, or the person who asked named as the approver, is a control point in a row of its own, as the record that holds it, accusing no one. It sets no limit, extends no credit and contacts no customer.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A request to set or raise a customer's credit limit being logged, or the request handed to the desk |
| How people meet it | A credit limit request: the Receivables and planning desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's receivables system: the customer's open request, the customer and its terms, the credit record with its insurance cap, the open invoices and orders, the invoices of the 90 days, the payment history, any statement of account attached, and the system's measure of each credit rule, in one read |
| Changes | Saves a draft credit limit review. The draft sets no limit and leaves the request open |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the customer's open request, every time. One read gives the request as held (the limit on file and the limit asked, standing or temporary, who asked and when, the reason, the approver named) with the customer, its credit record, its invoices, orders and payment history, and what the system worked out: the exposure, the headroom, the days sales outstanding, the late payments, the invoices past due, the approver's authority, the day the customer stops being new, the insurance cap, and a standing and a sentence for each check.
- Writes nine rows, always in the same order: request, exposure, days sales outstanding, payment history, overdue, approver, new customer, credit insurance, balance. Each gives the system's sentence and its standing as the mark: met, not met, control point, does not apply, disagree or rules silent. It judges no row again and works out no figure.
- Counts nothing for an order the customer has prepaid in full, and says what the exposure would have been with it.
- Marks a figure exactly on its limit as met, with the system's sentence: days sales outstanding exactly at the terms plus 15 days, an invoice exactly 60 days past due, a customer whose account opened exactly 6 months ago.
- Where the customer's statement of account gives another open balance, shows the figures by the system and by the statement and chooses neither.
- Where the rules hold nothing for the request, such as a temporary limit for a period, marks the request rules silent and gives the other checks against the figure asked.
- Names an approver over their authority, or the person who asked named as the approver, in a row of its own, marked control point, and names no motive.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: every rule met; rules not met to weigh; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Set, raise or lower a credit limit, approve or decline a request, or extend credit.
- Contact a customer.
- Work out an exposure, a headroom, a days sales outstanding, a count of late payments or a number of days of its own, or mark a row by its own reading.
- Judge a customer or a person, say whether a customer is a good or a bad risk, or name a motive the records do not show.
- Guarantee the same words on every run. The review is a draft for the credit controller. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's receivables system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The review read already gives the customer, the credit record, the invoices, the orders, the payment history and the approver's authority, so the agent reads neither the register nor the rules apart.
- The Receivables and planning desk, which sends the customer's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_credit_limit_review` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft credit limit review. For the credit controller. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Check cell is never a dash) with nine rows, and a last line that starts "Proposal:".
5. The twelve tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Credit Limit Review (automation)".
- **The form.** One field, "Customer": the customer's id.
- **What a run does.** One work step hands the agent the message "Review credit limit request for" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When a credit limit request is logged, the arrival `credit-limit-request` calls the workflow's webhook. On the invented company, `POST /admin/simulate/credit-limit-request` makes one arrive for the next of CUS-640 to CUS-644, numbered from `CLR-9540`. Its message names the customer; its item id is the request's id, so the webhook's mapping takes the customer's id from the message (see the note in the workflow file).
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `CUS-601`: a raise to USD 60,000.00 with an exposure of USD 57,000.00, since a prepaid order counts nothing. Proposal: every rule met.
- `CUS-602`: days sales outstanding 64.3 against 45, four late payments, an invoice 65 days past due and the limit asked USD 5,000.00 over the insurance cap. Proposal: rules not met to weigh.
- `CUS-603`: the credit controller named as approver for USD 90,000.00, USD 40,000.00 over that role's authority: a control point. Days sales outstanding exactly 60.0 and an invoice exactly 60 days past due both meet their rules. Proposal: a control point first.
- `CUS-604`: the customer's statement gives USD 12,000.00 open, the system USD 21,500.00: disagree. Proposal: the records disagree.
- `CUS-605`: a temporary limit for 60 days, which the rules do not cover. Proposal: the rules do not cover it.
- `CUS-606`: no request is open. Two sentences, and nothing is saved.
- `CUS-699`: the register holds no such customer. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The approver named on the request sets a credit limit, after the credit controller has read the review. The credit controller settles a disagreement between the system and a customer's statement. The agent decides nothing, judges no one and changes nothing.
