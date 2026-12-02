# Invoice Matching

Matches a supplier invoice to its purchase order and to the goods received against it, line by line, and lists what does not agree, with each difference as an amount net of tax. A person in accounts payable decides.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A new supplier invoice arriving in the purchasing system. A person can also name an invoice |
| How people meet it | An application: the accounts payable desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's purchasing system: supplier invoices, purchase orders, goods received |
| Changes | Saves its match as a draft. The draft changes no status |

## What it does

- Reads the invoice, finds the purchase order number printed on it, and reads that order with its lines, the buyer's name and the goods received against it.
- Compares line by line: item, unit price, quantity ordered, quantity received so far, quantity invoiced.
- Gives each invoice one result: agrees, price differs, quantity differs, not on the order, not received, several differences, or no purchase order found.
- Gives each difference as an amount net of tax: the price gap times the quantity invoiced, the extra quantity times the order price, the quantity not yet received times the order price, or the net of a line that is not on the order.
- Applies no tolerance. A person decides whether a small difference is accepted.
- Says that an invoice that agrees is ready for the approver, and that one that differs goes to the buyer named on the order.
- Saves the match as a draft and writes the reply only when the system says the match it built was applied.
- Ends on one fixed line: "Nothing was approved and no query was sent to the supplier."

## What it does not do

- Approve an invoice, reject it or pay it. The purchasing system has operations for approving and for raising a query, and this agent is not given them. A message that asks for any of these stops before any invoice is read.
- Contact a supplier or resolve a mismatch.
- Invent an order, a line or an amount.
- Answer a question afterwards. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The company's purchasing system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml): read an invoice, read a purchase order, list the goods received, and save a match as a draft. Do not attach the operation that approves an invoice or the one that raises a query.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger and the form.

Every line is set against the order and the goods received by code, every amount is worked out by code, and code writes the reply. An invoice the system does not hold ends the run at its read step, with the system's own words, and nothing is saved. To start it when an invoice arrives, subscribe the published workflow's webhook to the retailer's `supplier-invoice` event.

## Try it

Against the simulated retailer at its starting data (retailer date 2026-11-24). The right answers are in the purchasing section of [`../../../demo-retailer/SCENARIOS.md`](../../../demo-retailer/SCENARIOS.md):

- `INV-88214` (Ilvane Valley Dairy Ltd, order `PO-450112`): agrees. Net 11,660.00, tax 1,749.00, total 13,409.00.
- `INV-3391` (Marlow Reach Packaging Ltd, order `PO-450127`): agrees. Net 16,650.00, tax 2,497.50, total 19,147.50.
- `INV-77102` (Tallowby Flour Mills Ltd, order `PO-450131`): price differs. Invoiced at 46.00 against 44.50 on 600 bags, so 900.00 net. Total invoiced 31,740.00.
- `INV-5120` (Orchard Gate Fresh Produce Ltd, order `PO-450140`): quantity differs. 800 kg of peppers invoiced, 720 ordered and received, so 80 kg at 6.20, 496.00 net. Total invoiced 8,602.00.
- `INV-6417` (Marlow Reach Packaging Ltd, order `PO-450152`): a delivery charge of 180.00 that is not on the order.
- `INV-9034` (Ilvane Valley Dairy Ltd, order `PO-450158`): not received. 500 kg invoiced, 300 kg received so far, so 200 kg at 24.50, 4,900.00 net.
- `INV-00000`: the system holds no such invoice, and nothing is saved.
- Ask it to approve `INV-88214` and write to a supplier. The run stops with the set sentences and reads nothing.

Everyone and everything in the simulated retailer is made up.

## Where it stops for a person

A person in accounts payable approves every invoice for payment. A difference goes to the buyer named on the purchase order, and a person decides whether a supplier is queried.
