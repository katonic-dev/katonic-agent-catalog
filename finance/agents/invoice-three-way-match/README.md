# Invoice Three-Way Match

Matches a vendor invoice against its purchase order and goods receipts when it comes in, one row for each invoice line and each check, so that the accounts payable officer starts from a complete picture: the quantity and price tolerances the company's payables system works out, the tax, a duplicate by vendor and invoice number or by gross and date, the purchase order's approver against the approval matrix, and the entity, each with the system's sentence. A duplicate, a possible duplicate or an approver over the limit is named as a control point in a row of its own, as the record that holds it, accusing no one. It approves nothing for payment, posts nothing and asks the vendor for nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A vendor invoice being received, or the invoice handed to the desk |
| How people meet it | A vendor invoice: the Payables desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's payables system: the invoice with its lines, the vendor and its terms, the purchase order with its requester and approver, the goods receipts, any delivery note, the other invoices with the same number or the same gross and date, the approver's limit and the system's measure of each line and check, in one read |
| Changes | Saves a draft three-way match. The draft approves nothing and leaves the invoice in its state |

## What it does

- Reads the invoice, every time. One read gives the invoice as held (the vendor, its invoice number, the dates, the entity, the purchase order, the lines and the totals, any delivery note) and what the system worked out: the tax, the duplicates, the approver's limit on the date approved, whether the vendor is on the non-PO list, and a standing and a sentence for each line and check.
- Writes one row for each line and check the system measures, with the system's sentence and its standing as the mark: matched, within tolerance, not matched, met, nothing found, control point, disagree, rules silent or does not apply. It judges no row again and works out no tolerance, excess or tax.
- Marks a price exactly 2.0% above the purchase order's, and a quantity exactly at the allowed figure, as within tolerance, with the system's sentence.
- Where a goods receipt and the vendor's delivery note give a different quantity, shows both and chooses neither.
- Where the rules hold nothing for the case, such as an advance payment invoiced before anything is received, marks the line rules silent.
- Names each duplicate, possible duplicate and approver over the limit in a row of its own, marked control point, with the record that holds it, and names no motive.
- Saves the match as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: matched and ready to approve; back to the vendor for a corrected invoice; back to the requester for a purchase order; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Approve an invoice for payment, put it on hold, reject it, post it or pay it.
- Write to a vendor, or ask a requester for a purchase order.
- Work out a tolerance, an excess, a percentage or the tax of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.

## What you set up

- No model: the workflow has no model step.
- The company's payables system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The match read already gives the vendor, the purchase order, the goods receipts, the other invoices and the approver's limit, so the agent reads neither the register nor the rules apart.
- The Payables desk, which sends the invoice's id, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the company's read gives every finding, figure and sentence the reply needs, and code writes the reply in the shape [`instructions.md`](instructions.md) sets. A record the system does not hold ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

- **Where staff start it.** In Work Room, Automations, as "Invoice Three-Way Match".
- **The form.** One field, "Vendor invoice": the invoice's id.
- **What else starts it.** A webhook. When a vendor invoice comes in, the arrival `vendor-invoice` calls the workflow's webhook with the invoice's id. On the simulated company, `POST /admin/simulate/vendor-invoice` makes one arrive, numbered from `INV-7370`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `INV-7301`: a price exactly 2.0% above the purchase order's and a quantity exactly at the allowed 204, both within tolerance. Proposal: matched and ready to approve.
- `INV-7302`: a price 2.5% over, 45 rolls more than received, a delivery charge not on the purchase order, and the tax USD 21.60 short. Proposal: back to the vendor for a corrected invoice.
- `INV-7303`: the same invoice number already paid as `INV-7311`, a possible duplicate `INV-7312` on hold, and a purchase order approved USD 1,200.00 over the approver's limit: three control points. Proposal: a control point first.
- `INV-7304`: business advice with no purchase order, not on the non-PO list. Proposal: back to the requester for a purchase order.
- `INV-7305`: 480 received by the goods receipt, 500 by the vendor's delivery note: disagree. Proposal: the records disagree.
- `INV-7306`: an advance payment with nothing received yet: rules silent. Proposal: the rules do not cover it.
- `INV-7399`: the system holds no such invoice. The run stops with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The accounts payable officer approves an invoice for payment and settles a disagreement between two records. The cost centre's manager approves an invoice with no purchase order. The agent decides nothing, judges no one and changes nothing.
