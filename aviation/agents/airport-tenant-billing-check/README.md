# Airport Tenant Billing Check

Checks one tenant invoice of the terminal line by line against the tenant's lease, for the property accountant, from the leases, meter readings and turnover statements the airport keeps.

| | |
|---|---|
| Type and form | Workflow, request and response |
| What starts it | The property accountant asking for one invoice, from Work Room or by a call from another system |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airport system: one read of the invoice with each line measured against the lease |
| Changes | Saves a draft tenant billing check on the invoice. It bills, credits and changes nothing |

## What it does

- Reads one tenant invoice with its lines, and the tenant's lease.
- Gives one row for each line: the amount billed and the amount the lease gives, compared to the cent.
- Works electricity from the meter reading at the lease's rate, and turnover rent from the turnover statement above the lease's threshold.
- Marks a charge the lease does not allow not in the lease, and a line whose meter reading or turnover statement is not held cannot tell.
- Saves the check as a draft and proposes what the property accountant looks at first.

## What it does not do

- Issue a credit note, re-bill or change an invoice.
- Write to the tenant.
- Read a lease clause beyond the terms the system holds.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the airport system's fields and sentences.
- The company's airport system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft tenant billing check. For the property accountant. Not a credit note or a re-bill.", a five-column table (the first column is # and the fifth is called Mark) with one row for each invoice line, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Airport Tenant Billing Check".
- **The form.** One field, "Tenant invoice": the invoice's id, such as TBI-0000.
- **What else starts it.** Another system can start it by a call with the invoice's id, for example when an invoice is issued.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `TBI-7101`: four lines, every one as the lease gives; every line agrees with the lease.
- `TBI-7102`: electricity USD 42.00 over the meter reading; an invoice line that differs.
- `TBI-7103`: turnover rent on the whole turnover; an invoice line that differs.
- `TBI-7104`: a marketing levy the lease does not allow; a charge not in the lease.
- `TBI-7105`: no turnover statement; a tenant record to complete.
- `TBI-7199`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The property accountant decides on any credit note, re-bill or query to the tenant, and has a missing meter reading or turnover statement obtained.
