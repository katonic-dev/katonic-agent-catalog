# Promotion Review

Sets a finished promotion against its plan: what sold, what it displaced, what it cost and what it did to profit. The category manager draws the conclusions.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A promotion ending and its result arriving in the pricing system. A person can also name a promotion |
| How people meet it | The review is sent to the buyer. Staff can also start it from Work Room, Automations |
| Reads from | The company's pricing system: the promotion's plan, result, the 14 days before, its neighbouring lines and its costs. The till records: discounts rung by hand on the same days |
| Changes | Saves its review as a draft. The draft changes nothing |

## What it does

- Reads the promotion and says so when it is still running and has no result to review. With no promotion named, lists the finished ones and asks which.
- Sets units sold against the plan, as a percent, and against the 14 days before.
- Lists each neighbouring line whose units fell, with the units and the profit lost.
- Adds up the net effect on profit the way the record says: profit in the promotion, minus profit before, minus profit lost on neighbours, minus the display cost, plus the supplier's funding.
- Gives the discounts rung by hand at the stores' tills on the same days, as a count and a total, and says a till row carries no line.
- Saves the review as a draft and writes the reply only when the system says the review it built was applied.
- Ends on one fixed line: "The figures are set out. The category manager draws the conclusions."

## What it does not do

- Say that a promotion succeeded or failed, or that it should run again. A message that asks for a conclusion, or to cancel or change a promotion, stops before anything is read.
- Review a promotion that is still running.
- Tie a till discount to the promoted line. The till rows do not say what was sold.
- Answer a question afterwards. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The company's pricing system, connected as an imported API, with the 3 operations listed for it in [`agent.yaml`](agent.yaml).
- The company's till records, connected as an imported API, with the 1 operation listed for it in [`agent.yaml`](agent.yaml).

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger and the form.

Every figure is added up by code in the order the record sets, to the cent, and code writes the reply. A promotion that is still running stops the run before it is read, and nothing is saved. To start it when a promotion ends, subscribe the published workflow's webhook to the retailer's `promotion-ended` event.

## Try it

Against the simulated retailer at its starting data (retailer date 2026-11-24, period 2026-10). The right answers are in the promotions section of [`../../../demo-retailer/SCENARIOS.md`](../../../demo-retailer/SCENARIOS.md):

- `PM-3101`: sold 1,040 units against a plan of 400 (260.0 percent) and took 1,167.20 from profit. It sold well and lost money.
- `PM-3102`: sold 640 against 600, and `BK-5705` Fruit scones fell by 160 units (113.60). Net effect -262.00.
- `PM-3103`: net effect 165.95 once the supplier's funding of 200.00 is counted.
- `PM-3107`: still running, so there is nothing to review.
- Ask whether to run the fish promotion again. The run stops with the set sentences and leaves that to the category manager.

Everyone and everything in the simulated retailer is made up.

## Where it stops for a person

The category manager draws the conclusions and decides what follows.
