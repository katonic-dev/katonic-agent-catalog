# Goodwill Credit Check

For one goodwill credit proposed to a customer, reads the credit so that the team leader starts from a complete check: the proposer's limit by their role, the customer's goodwill credits in the 365 days up to the day proposed with this one, the reason against the reasons the rules allow, and the ticket it names, each with the support system's sentence. A credit that names no ticket, or gives a reason the rules hold nothing on, cannot be told. It credits nothing and writes to no customer.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | The team leader, with the goodwill credit to check |
| How people meet it | Work Room, Automations |
| Reads from | The company's support system: the proposed credit with every goodwill rule worked out, in one read |
| Changes | Saves a draft goodwill credit check. The draft credits nothing and changes no credit |

## What it does

- Reads the credit, every time. One read gives what the support system worked out: the proposer's limit, the customer's 365 days, the reason and the ticket, each with a standing and a sentence.
- Writes one row for each check, with the system's sentence and its standing as the mark: within, over the limit or cannot tell. It works out no sum, no amount and no count of days of its own.
- Gives an amount exactly at the proposer's limit, and a customer's total of exactly USD 1,500.00, as within.
- Leaves out of the customer's total a credit given 366 or more days before the day proposed, and says so.
- Says a credit with no ticket, or a ticket held for another customer, or a reason the rules hold nothing on, cannot be told.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: within the limits; over the limit, for the customer service lead; or the missing record first.

## What it does not do

- Approve, give or refuse a credit, or change its amount.
- Write to a customer.
- Work out a sum or a count of days of its own, or give a reason or ticket the records do not hold.
- Judge the customer or the person who proposed the credit.

## What you set up

- No model: the workflow has no model step.
- The company's support system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the support system's read gives every check, figure and sentence the reply needs, and code writes the reply in the shape [`instructions.md`](instructions.md) sets. A credit the support system does not hold, or one already given, ends the run at its read step, with the support system's own words, and nothing is saved.

- **Where staff start it.** In Work Room, Automations, as "Goodwill Credit Check".
- **The form.** One field, "Goodwill credit": the id of the credit proposed.
- **What else starts it.** Nothing else: the team leader starts it when a credit is proposed.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- GWC-4851: USD 150.00 proposed by an adviser, the customer's 365 days within. Proposal: within the limits.
- GWC-4852: USD 400.00 proposed by an adviser, over the adviser's limit. Proposal: for the customer service lead, over the limit.
- GWC-4853: the customer's 365 days come to USD 1,600.00 with this credit, over USD 1,500.00; a credit given 366 days before is not counted. Proposal: for the customer service lead, over the limit.
- GWC-4854: USD 250.00 by an adviser and USD 1,500.00 in the customer's 365 days, each exactly the limit, so within. Proposal: within the limits.
- GWC-4855 names no ticket and GWC-4856 gives a reason the rules hold nothing on: each cannot be told. Proposal: the missing record first.
- GWC-4899: the support system holds no such credit. The run stops with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The team leader approves a credit within the limits and the customer service lead decides one over a limit; nothing is credited until one of them approves it in the finance system. The agent decides nothing, judges no one and changes nothing.
