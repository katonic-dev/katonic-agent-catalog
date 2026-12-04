# Fuel Uplift Reconciliation

Reconciles one day's fuel uplifts, for the fuel manager: the litres planned, uplifted and invoiced for each, with the invoice held to 1% of the receipt and the uplift to 5% of the plan.

| | |
|---|---|
| Type and form | Workflow, request and response |
| What starts it | The clock each morning for the day before, or the fuel manager from Work Room |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's operations system: one read of the day with every uplift reconciled |
| Changes | Saves a draft fuel uplift reconciliation on the day. It queries and pays nothing |

## What it does

- Reads one day's fuel uplifts with the litres planned, uplifted and invoiced for each.
- Marks an uplift invoice differs when the invoice is further than 1% from the receipt.
- Marks it differs from plan when the uplift is further than 5% from the plan; exactly the share is within it.
- Marks an uplift with no receipt or no invoice on file cannot tell, and gives the day's totals.
- Saves the reconciliation as a draft and proposes what the fuel manager looks at first.

## What it does not do

- Query an invoice with the supplier, approve or hold a payment.
- Change a fuel record or give a view on a crew's fuel decision.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the operations system's fields and sentences.
- The company's operations system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft fuel uplift reconciliation. For the fuel manager. Not an invoice query or a payment approval.", a five-column table (the first column is # and the fifth is called Mark) with one row for each fuel uplift, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Fuel Uplift Reconciliation".
- **The form.** One field, "Day (leave empty for the day before)": the day, such as 2027-01-03 or 3 Jan 2027; left empty, the day before the company date.
- **What else starts it.** The clock starts it each morning with the field empty, for the day before.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `2026-11-29`: every uplift reconciled; one invoice exactly 1% over the receipt.
- `2026-11-28`: an invoice 1.5% over and an uplift 6% over the plan; invoices to query.
- `2026-11-27`: an uplift not invoiced and a receipt not on file; fuel records to complete.
- `2026-11-01`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The fuel manager decides which invoice is queried and has a missing receipt or invoice put on file.
