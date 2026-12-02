# Credit Limit Review

Reviews a request to set or raise a customer's credit limit when it is logged, one row for each credit rule, so that the credit controller starts from a complete picture: the request, the exposure and the headroom under the limit asked that the company's receivables system works out, days sales outstanding, late payments in the 12 months, any invoice more than 60 days past due, the approver's credit authority, whether the customer is new, the credit insurance cap, and a statement of account that gives another balance, each with the system's sentence. An approver whose authority is below the limit asked, or the person who asked named as the approver, is a control point in a row of its own, as the record that holds it, accusing no one. It sets no limit, extends no credit and contacts no customer.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A request to set or raise a customer's credit limit being logged, or the request handed to the desk |
| How people meet it | A credit limit request: the Receivables and planning desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's receivables system: the customer's open request, the customer and its terms, the credit record with its insurance cap, the open invoices and orders, the invoices of the 90 days, the payment history, any statement of account attached, and the system's measure of each credit rule, in one read |
| Changes | Saves a draft credit limit review. The draft sets no limit and leaves the request open |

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

## What you set up

- No model: the workflow has no model step.
- The company's receivables system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The review read already gives the customer, the credit record, the invoices, the orders, the payment history and the approver's authority, so the agent reads neither the register nor the rules apart.
- The Receivables and planning desk, which sends the customer's id, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the company's read gives every finding, figure and sentence the reply needs, and code writes the reply in the shape [`instructions.md`](instructions.md) sets. A record the system does not hold ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

- **Where staff start it.** In Work Room, Automations, as "Credit Limit Review", with one field, "Customer": the customer's id.
- **What else starts it.** A webhook. When a credit limit request is logged, the arrival `credit-limit-request` calls the workflow's webhook. On the simulated company, `POST /admin/simulate/credit-limit-request` makes one arrive for the next of CUS-640 to CUS-644, numbered from `CLR-9540`. Its item id is the request's id and its message names the customer: the workflow is handed the message, and its first step takes the customer's id from it.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `CUS-601`: a raise to USD 60,000.00 with an exposure of USD 57,000.00, since a prepaid order counts nothing. Proposal: every rule met.
- `CUS-602`: days sales outstanding 64.3 against 45, four late payments, an invoice 65 days past due and the limit asked USD 5,000.00 over the insurance cap. Proposal: rules not met to weigh.
- `CUS-603`: the credit controller named as approver for USD 90,000.00, USD 40,000.00 over that role's authority: a control point. Days sales outstanding exactly 60.0 and an invoice exactly 60 days past due both meet their rules. Proposal: a control point first.
- `CUS-604`: the customer's statement gives USD 12,000.00 open, the system USD 21,500.00: disagree. Proposal: the records disagree.
- `CUS-605`: a temporary limit for 60 days, which the rules do not cover. Proposal: the rules do not cover it.
- `CUS-606`: no request is open. The run stops with the system's sentence and "Nothing was reviewed or saved.", and nothing is saved.
- `CUS-699`: the register holds no such customer. The run ends at its read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The approver named on the request sets a credit limit, after the credit controller has read the review. The credit controller settles a disagreement between the system and a customer's statement. The agent decides nothing, judges no one and changes nothing.
