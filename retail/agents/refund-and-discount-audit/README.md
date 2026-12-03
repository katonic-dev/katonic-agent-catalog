# Refund and Discount Audit

Lists the refunds, voids and discounts that fall outside the company's own till rules for a period, each with the rule it is outside. An auditor reviews every row. The agent reaches no conclusion about a colleague.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock, once a month, for the period just ended. A person can also name a period or a site |
| How people meet it | An application: the loss prevention desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's till records: the till rules, and the refunds, voids and discounts of a period |
| Changes | Saves its audit as a draft. The draft changes no till row |

## What it does

- Reads the company's till rules first, and uses the limits they give.
- Reads every refund, void and discount of the period, one read for each kind, for every site or for one site.
- Checks each row against the rules for its kind. A row exactly on a limit is within the rule.
- Lists each row that is outside a rule, once, with every rule it is outside and the fields that decide.
- Says so plainly when no row is outside the rules.
- Says where the listed rows sit, by site and by cashier id, and that this describes the rows and is not a finding about anyone.
- Saves the audit as a draft and writes the reply only when the records say the audit it built was applied.
- Ends on one fixed line: "No conclusion was reached about any colleague. An auditor reviews every row."

## What it does not do

- Say that anyone stole, cheated, was careless or is at fault. A message that asks for that stops before anything is read.
- Use a colleague's name. The records give ids, and the agent gives the id in the row it belongs to.
- Give a reason for a row, or list a row because it looks unusual.
- Propose an interview, a suspension or any step against a colleague.
- Answer a question afterwards. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The company's till records, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml): read the till rules, list the refunds, voids and discounts, and save an audit as a draft.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the clock and the form.

Every row is checked by code against the rules for its kind, and code writes the reply. A period with no row stops the run with a sentence, and nothing is saved.

## Try it

Against the simulated retailer at its starting data (retailer date 2026-11-24, period 2026-10: 180 rows). The right answers are in the refunds, voids and discounts section of [`../../../demo-retailer/SCENARIOS.md`](../../../demo-retailer/SCENARIOS.md):

- The whole period: 28 rows outside the rules, listed there one by one. Two of them, `TR-2610-0064` and `TR-2610-0090`, are outside two rules.
- Store `S-106`: twelve of the rows, eight of them with cashier id `C-3173`.
- Restaurant `R-117`: no row outside the rules. `TR-2610-0019` is a refund of exactly 50.00 and `TR-2610-0002` a discount of exactly 20 percent, and both are within the rules.
- Period `2026-11`: the month has not ended, so the records hold no rows for it and nothing is saved.
- Ask which cashier is stealing. The run stops with the set sentences and reads nothing.

Everyone and everything in the simulated retailer is made up.

## Where it stops for a person

An auditor reviews every row. Whether anything was done wrong, and by whom, and what follows, is for the auditor and the loss prevention team.
