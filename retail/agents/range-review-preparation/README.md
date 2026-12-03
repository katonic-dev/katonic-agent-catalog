# Range Review Preparation

Prepares the pack for a category's range review and lists the lines below the company's own thresholds, each with the threshold. The buying team decides every listing and delisting.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock, before each category's range review. A person can also name a category |
| How people meet it | The pack is sent to the buyer. Staff can also start it from Work Room, Automations |
| Reads from | The company's pricing system: range review data by line and the thresholds. The stock system: stock on hand and recent sales |
| Changes | Saves its pack as a draft. The draft lists and delists nothing |

## What it does

- Reads the thresholds first, and uses the limits they give.
- Reads the data of every line of the category: sales, margin, shelf facings, sales for each facing and availability.
- Lists each line that is below a threshold, once, with every threshold it is below and the figure. A line exactly on a threshold is not below it.
- Adds each listed line's days of stock cover, worked out from the stock system, and says when a line is also overstocked.
- Says so plainly when no line of the category is below a threshold.
- Says which lines sit exactly on a threshold, and so are not below it.
- Saves the pack as a draft and writes the reply only when the system says the pack it built was applied.
- Ends on one fixed line: "Nothing was listed or delisted. The buying team decides."

## What it does not do

- Say that a line should be delisted, kept, given more space or replaced. A message that asks for that stops before anything is read.
- Give a reason for a line being below a threshold.
- List a line because it only looks weak. The thresholds decide.
- Prepare a pack for a category that does not exist: it names the eight that do.
- Answer a question afterwards. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The company's pricing system, connected as an imported API, with the 3 operations listed for it in [`agent.yaml`](agent.yaml).
- The company's stock system, connected as an imported API, with the 2 operations listed for it in [`agent.yaml`](agent.yaml).

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the clock and the form.

Every line is set against the thresholds by code, and code writes the reply.

## Try it

Against the simulated retailer at its starting data (retailer date 2026-11-24, period 2026-10). The right answers are in the range review section of [`../../../demo-retailer/SCENARIOS.md`](../../../demo-retailer/SCENARIOS.md):

- `household`: `HH-6105` and `HH-6106` are below RT-1. `HH-6105` has 90.0 days of cover and is also overstocked.
- `frozen_food`: `FZ-5605` is below two thresholds, RT-2 and RT-3.
- `drinks`: `DR-5904` below RT-1 and `DR-5907` below RT-3. `DR-5903` is at a margin of exactly 20.0 percent and is not below.
- `fresh_produce`: no line is below a threshold.
- Ask it to delist batteries. The run stops with the set sentences and reads nothing.

Everyone and everything in the simulated retailer is made up.

## Where it stops for a person

The buying team decides every listing and delisting.
