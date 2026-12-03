# Duplicate Payment Check

Reads an invoice proposed for payment against every other paid and proposed invoice of the same vendor, so that the accounts payable officer starts from a complete picture: the same vendor invoice number and amount, the same number written another way, and the same amount on the same date or within 7 calendar days under another number, each with the payables system's sentence and the other invoice's state. Each duplicate and likely duplicate stands in a row of its own, as the record that holds it, accusing no one. An invoice with no number cannot be checked by its number. It holds, rejects and pays nothing.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | The accounts payable officer, with an invoice proposed for payment |
| How people meet it | The Payables desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's payables system: the invoice in the payment record with its vendor, number, date, amount and state, the other paid and proposed invoices of the vendor, and the system's measure of each match, in one read |
| Changes | Saves a draft duplicate payment check. The draft holds and pays nothing |

## What it does

- Reads the invoice, every time. One read gives the invoice and the vendor's other paid and proposed invoices, and what the payables system worked out: each invoice found by the rules, with a standing and a sentence.
- Writes one row for each measure, with the system's sentence and its standing as the mark: nothing found, duplicate, likely duplicate or cannot tell. It compares no number, amount or date of its own.
- Names the same number written another way (spaces, dashes, slashes, full stops and leading zeros taken out) as a likely duplicate.
- Leaves an invoice of the same amount 8 or more days apart unmarked, and names it in the nothing-found row.
- Says the number checks cannot be told for an invoice with no vendor invoice number.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: no duplicate found; a duplicate first; likely duplicates first; or the invoice number is missing.

## What it does not do

- Hold, reject or pay an invoice, or cancel a payment.
- Write to a vendor.
- Compare a number, an amount or a date of its own.
- Judge a person, or say why an invoice is there twice.

## What you set up

- No model: the workflow has no model step.
- The company's payables system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- The Payables desk, which sends the invoice's id, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the payables system's read gives every finding, figure and sentence the reply needs, and code writes the reply in the shape [`instructions.md`](instructions.md) sets. An invoice the payables system does not hold ends the run at its read step, with the payables system's own words, and nothing is saved.

- **Where staff start it.** In Work Room, Automations, as "Duplicate Payment Check".
- **The form.** One field, "Invoice in the payment record": the invoice's id.
- **What else starts it.** Nothing else: the accounts payable officer starts it for an invoice proposed for payment.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `PYI-6301`: Pennard Coatings, USD 4,180.00; PYI-6302 holds the same amount 35 days apart, which the rules do not reach. Proposal: no duplicate found.
- `PYI-6311`: Calloway Fasteners, CF-88410, USD 6,512.40; PYI-6312 holds the same number and amount and is paid. Proposal: a duplicate first.
- `PYI-6321`: Varley Electrical Wholesale, VEW/00731; PYI-6322 holds VEW-731 and the same amount. Proposal: likely duplicates first.
- `PYI-6331`: Fenwick Freight, USD 3,860.00; PYI-6332 the same amount and date, PYI-6333 the same amount 6 days apart. Proposal: likely duplicates first.
- `PYI-6341`: Ulverston Van Hire with no vendor invoice number. Proposal: the invoice number is missing.
- `PYI-6399`: the payables system holds no such invoice. The run stops with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The accounts payable officer decides whether the invoice is held from the payment, and asks the vendor where a number is missing. The agent decides nothing, judges no one and changes nothing.
