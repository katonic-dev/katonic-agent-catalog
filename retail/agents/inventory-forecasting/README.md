# Inventory Forecasting

Finds the lines that run out before their next delivery, works out the cases to order under the company's own rules, and drafts a purchase order for each supplier. A buyer approves the plan before any order is placed.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock, once a week. A person can also ask for the plan and about some lines |
| How people meet it | An application: the pricing and replenishment desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's stock system: stock on hand, recent sales, supply terms with open orders and whether the purchasing system holds each supplier, and the replenishment rules |
| Changes | Saves its plan as a draft, with draft purchase orders. The draft places no order |

## What it does

- Reads the replenishment rules first, and uses the method and the limits they give.
- Works out the forecast and the days of cover of every line from the last four weeks' sales, and calls the forecast a forecast.
- Finds the lines whose cover is shorter than the days to their next delivery: the earliest open order, or the lead time when nothing is on order.
- Works out the cases for each of those lines, with stock on hand and units on order taken off, rounded up to whole cases.
- Says when the purchasing system holds no record of a supplier, as the supply terms give it.
- For each line the message names, gives its figures, its open orders, the rule that decides and the working of its cases.
- Lists the overstocked lines for the buyer, with no order.
- Saves the plan as a draft and writes the reply only when the system says the plan it built was applied.
- Ends on one fixed line: "No order was placed. A buyer approves the plan."

## What it does not do

- Place an order, approve a plan or tell a supplier anything. A message that asks for that stops before anything is read.
- Order for a line that does not run out, however low it looks.
- Adjust a quantity for a promotion, the weather or a hunch. The rules give the quantity and the buyer changes it.
- Answer a question afterwards. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The company's stock system, connected as an imported API, with the 4 operations listed for it in [`agent.yaml`](agent.yaml). The operation that approves a plan (`approve_replenishment_plan`) stays out of this agent on purpose.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the clock and the form.

Every line is worked out under the rules by code, and code writes the reply.

## Try it

Against the simulated retailer at its starting data (retailer date 2026-11-24, period 2026-10). The right answers are in the replenishment section of [`../../../demo-retailer/SCENARIOS.md`](../../../demo-retailer/SCENARIOS.md):

- The whole plan: five lines run out (`AG-4408` 75 cases, `CH-5502` 87, `CH-5505` 73, `FP-5801` 75, `FP-5802` 145), in three draft orders, for SUP-301, SUP-303 and SUP-304.
- `FP-5801` Green peppers: 360 units are already on order, due in four days, and come off the quantity.
- `CH-5503` Unsalted butter: 2.5 days of cover, and an order due in two days. It does not run out, so no order.
- `AG-4410` Pizza flour: exactly 5.0 days of cover and a lead time of 5 days. No order.
- Three lines are overstocked: `DR-5904`, `FZ-5604` and `HH-6105`. `PC-6606` at exactly 56.0 days is not.
- Ask it to approve the plan and send the orders. The run stops with the set sentences and reads nothing.

Everyone and everything in the simulated retailer is made up.

## Where it stops for a person

A buyer approves every plan before an order is placed, and may change any quantity.
