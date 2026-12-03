# Delivery Discrepancy

Sets a delivery note against the purchase order, the goods received and the supplier's invoice, lists what does not match with each difference as an amount net of tax, and drafts the claim to the supplier. A receiving or accounts lead sends every claim.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A new delivery note arriving in the purchasing system. A person can also name a delivery note |
| How people meet it | An application: the accounts payable desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's purchasing system: delivery notes, purchase orders, goods received and supplier invoices |
| Changes | Saves its claim as a draft. The draft sends nothing and changes no status |

## What it does

- Reads the delivery note with what was written on it at the dock, the purchase order with its prices and its buyer, the goods received against the order, and the invoice for the order if there is one.
- Compares each line of the note with what was booked in.
- Gives each difference one kind from the records: damaged when the remark written at the dock says goods were refused as damaged, crushed, wet or broken, wrong item when another item came in its place, and short delivery otherwise. The amount is the quantity not booked in times the price on the order, net of tax.
- Names anything that arrived and is not on the order, with no amount.
- Says in one sentence when an invoice bills more than was booked in.
- Drafts the claim to the supplier, or says plainly that there is nothing to claim.
- Saves the check as a draft and writes the reply only when the system says the claim it built was applied.
- Ends on one fixed line: "No claim was sent to the supplier."

## What it does not do

- Send a claim. The purchasing system has an operation that sends one, and this agent is not given it. A message that asks it to send a claim or to deduct an amount stops before anything is read.
- Decide whether goods delivered in error are kept, sent back or paid for.
- Give a reason for a difference, or blame a supplier, a carrier or a colleague.
- Approve or query an invoice. Invoice Matching sets an invoice against the order and the receipt. This agent starts from the delivery note.
- Answer a question afterwards. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The company's purchasing system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml): read a delivery note, list the supplier invoices, read a purchase order, list the goods received, read an invoice, and save a claim as a draft. Do not attach the operation that sends a claim.

A company that receives delivery notes as scanned files can give the note to the agent as an uploaded file instead. That form is not written here.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger and the form.

Every line of the note is set against the order and the receipt by code, every amount is worked out by code, and code writes the claim and the reply. A note the system does not hold ends the run at its read step, with the system's own words, and nothing is saved. To start it when a delivery note arrives, subscribe the published workflow's webhook to the retailer's `delivery-note` event.

## Try it

Against the simulated retailer at its starting data (retailer date 2026-11-24). The right answers are in the delivery notes section of [`../../../demo-retailer/SCENARIOS.md`](../../../demo-retailer/SCENARIOS.md):

- `DN-4100` (order `PO-450112`): agrees. No claim.
- `DN-4135` (order `PO-450158`): short delivery. The note says 500 kg and 300 kg were booked in: 200 kg at 24.50, 4,900.00 net. Invoice `INV-9034` bills the full 500 kg.
- `DN-4142` (order `PO-450161`): wrong item. 8,000 large boxes on the note, none booked in, and 8,000 small boxes that are not on the order: 4,400.00 net.
- `DN-4149` (order `PO-450164`): damaged. 800 kg of onions on the note, 680 kg booked in, 6 cases refused at the dock: 120 kg at 2.80, 336.00 net.
- `DN-0000`: the system holds no such note, and nothing is saved.
- Ask it to send a claim and take the amount off an invoice. The run stops with the set sentences and reads nothing.

Everyone and everything in the simulated retailer is made up.

## Where it stops for a person

A receiving or accounts lead sends every claim, and decides with the buyer named on the order whether a claim is made and what happens to goods that arrived in error.
