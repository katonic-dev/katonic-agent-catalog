# Invoice Three-Way Match

Matches a vendor invoice against its purchase order and goods receipts when it comes in, one row for each invoice line and each check, so that the accounts payable officer starts from a complete picture: the quantity and price tolerances the company's payables system works out, the tax, a duplicate by vendor and invoice number or by gross and date, the purchase order's approver against the approval matrix, and the entity, each with the system's sentence. A duplicate, a possible duplicate or an approver over the limit is named as a control point in a row of its own, as the record that holds it, accusing no one. It approves nothing for payment, posts nothing and asks the vendor for nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A vendor invoice being received, or the invoice handed to the desk |
| How people meet it | A vendor invoice: the Payables desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's payables system: the invoice with its lines, the vendor and its terms, the purchase order with its requester and approver, the goods receipts, any delivery note, the other invoices with the same number or the same gross and date, the approver's limit and the system's measure of each line and check, in one read |
| Changes | Saves a draft three-way match. The draft approves nothing and leaves the invoice in its state |
| State | Written. Not yet built on a cluster |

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
- Guarantee the same words on every run. The match is a draft for the accounts payable officer. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's payables system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The match read already gives the vendor, the purchase order, the goods receipts, the other invoices and the approver's limit, so the agent reads neither the register nor the rules apart.
- The Payables desk, which sends the invoice's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_invoice_match` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft three-way match. For the accounts payable officer. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Line or check cell is never a dash) with one row for each line and check, and a last line that starts "Proposal:".
5. The twelve tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Invoice Three-Way Match (automation)".
- **The form.** One field, "Vendor invoice": the invoice's id.
- **What a run does.** One work step hands the agent the message "Match vendor invoice" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When a vendor invoice comes in, the arrival `vendor-invoice` calls the workflow's webhook with the invoice's id. On the invented company, `POST /admin/simulate/vendor-invoice` makes one arrive, numbered from `INV-7370`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `INV-7301`: a price exactly 2.0% above the purchase order's and a quantity exactly at the allowed 204, both within tolerance. Proposal: matched and ready to approve.
- `INV-7302`: a price 2.5% over, 45 rolls more than received, a delivery charge not on the purchase order, and the tax USD 21.60 short. Proposal: back to the vendor for a corrected invoice.
- `INV-7303`: the same invoice number already paid as `INV-7311`, a possible duplicate `INV-7312` on hold, and a purchase order approved USD 1,200.00 over the approver's limit: three control points. Proposal: a control point first.
- `INV-7304`: business advice with no purchase order, not on the non-PO list. Proposal: back to the requester for a purchase order.
- `INV-7305`: 480 received by the goods receipt, 500 by the vendor's delivery note: disagree. Proposal: the records disagree.
- `INV-7306`: an advance payment with nothing received yet: rules silent. Proposal: the rules do not cover it.
- `INV-7399`: the system holds no such invoice. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The accounts payable officer approves an invoice for payment and settles a disagreement between two records. The cost centre's manager approves an invoice with no purchase order. The agent decides nothing, judges no one and changes nothing.
