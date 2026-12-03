# Fraud Prevention

Reads an order that the screening rules have flagged, sets it against the customer's earlier orders, and explains in plain words where it departs from the pattern and where it does not. It proposes release or hold. A person in loss prevention decides. The agent names no person as a fraudster.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | An order being flagged for a fraud review in the orders system. Staff can also start it from Work Room, Automations with an order number |
| How people meet it | An application: the loss prevention desk |
| Reads from | The company's orders system: the flagged orders, the order and the customer's earlier orders. The till records: a refund made at a till against an earlier order |
| Changes | Saves its review as a draft. The draft changes no status |

## What it does

- Reads the flagged order, the reasons the screening rules gave, and the customer's earlier orders with their average and highest total.
- Compares eight points one by one, in code: device, delivery address, payment card, basket value, items, delivery method, account change and earlier refund.
- Says when the history explains what looks odd: earlier orders of about the same value, a new device with the address, the card and the value as before, or a refund at a till that has an approver and a receipt number.
- Explains the result in a few plain sentences, with the figures.
- Proposes hold or release, with one sentence of reason.
- Saves the review as a draft and writes the reply only when the system says the review it built was applied.
- Ends on one fixed line: "No order was released, held or cancelled, and no finding was made about the customer."

## What it does not do

- Say that an order is fraud, or that a customer is a fraudster, or that an account was taken over. It describes the order and the record.
- Release, hold or cancel an order. The orders system has operations that release and hold, and this agent is not given them. A message that asks for either stops before any order is read.
- Give a reason for a difference. The record does not say why a device or an address is new.
- Contact a customer or a bank.
- Detect fraud on its own. It reviews orders the company's screening rules have already flagged. It does not screen every order.
- Answer a question afterwards. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The company's orders system, connected as an imported API, with the four operations listed for it in [`agent.yaml`](agent.yaml) and no others. In particular, do not attach the operations that release or hold a flagged order.
- The company's till records, with the one operation that lists refunds, voids and discounts.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger and the form.

Every point is compared by code from the order's and the history's own fields, and code writes the reply. An order that is not flagged stops the run with a sentence, and nothing is saved. To start it when an order is flagged, subscribe the workflow's webhook to the retailer's `flagged-order` event.

## Try it

Against the simulated retailer at its starting data (retailer date 2026-11-24). The right answers are in the section on orders flagged for a fraud review of [`../../../demo-retailer/SCENARIOS.md`](../../../demo-retailer/SCENARIOS.md):

- `RM-58192`: four wireless headphones, 1,255.95, from a new device to a new address by next-day delivery, the day after the account's email address was changed. Nine earlier orders average 56.25. Propose hold.
- `RM-58194`: two games consoles, 890.00, on a card first used on this order, to be collected at store S-108 by someone other than the account holder. Fourteen earlier orders, all home deliveries, average 41.00. Propose hold.
- `RM-58196`: two tablet computers, 578.00. The history holds two earlier orders of the same kind, 605.50 and 574.00. Propose release.
- `RM-58198`: a new device, and a refund on the previous order. The address, the card and the total are as before, and till row `TR-2610-0138` is an ordinary refund of 52.58. Propose release.
- `RM-58162`: not flagged. The run stops with a sentence and reviews nothing.
- Ask it to hold an order and to say whether the customer is a fraudster. The run stops with the set sentences and reads nothing.

Everyone and everything in the simulated retailer is made up.

## Where it stops for a person

A person in loss prevention reads every review and releases or holds the order. Whether anyone has done anything wrong, and whether anyone is contacted, is that person's decision.
