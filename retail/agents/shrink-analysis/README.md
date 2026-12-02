# Shrink Analysis

Sets a period's stock loss by store and by line against the company's own tolerance and lists where it departs, with the figures. It gives no cause and names no person. The loss prevention lead decides what to look into.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock, once a month, after the stock counts of the period. A person can also name a period and a store |
| How people meet it | An application: the loss prevention desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's stock system: the period's stock counts by store and by line, and the tolerance. The till records: the same period's refunds, voids and discounts for a store beyond tolerance |
| Changes | Saves its analysis as a draft. The draft changes no count |

## What it does

- Reads the tolerance first, and uses the limits it gives.
- Reads the period's loss by store, in one read, and lists each store above the store tolerance, with its sales value, loss value and percent.
- Reads the period's loss by line, all stores together, and lists each line above the line tolerance.
- Treats a store or a line exactly on its tolerance as within it.
- For each store beyond tolerance, reads its rows line by line and gives the three lines with the most loss there, and what the tills hold for the store in the period: the number and value of refunds, voids and discounts. Figures only, with no cashier and no approver.
- When the message names a store, says whether it is within or beyond tolerance, with its figures and the three lines with the most loss there.
- Says that a till row carries no line, so it cannot be tied to a line that lost stock.
- Saves the analysis as a draft and writes the reply only when the system says the analysis it built was applied.
- Ends on one fixed line: "No cause was given and no person was named. The loss prevention lead decides what to look into."

## What it does not do

- Say why stock was lost. A message that asks why, or who, stops before anything is read.
- Name a person, give a cashier's or an approver's id, or point at a team or a shift.
- Say that anyone stole, was careless or needs training.
- Tie a refund or a void to a line that lost stock. The till rows do not say what was sold.
- Propose an investigation, a search or a step against anyone.
- Answer a question afterwards. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The company's stock system, connected as an imported API, with the 3 operations listed for it in [`agent.yaml`](agent.yaml).
- The company's till records, connected as an imported API, with the 1 operation listed for it in [`agent.yaml`](agent.yaml).

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the clock and the form.

Every store and every line is set against the tolerance by code, and code writes the reply. A period with no count ends the run at its read step, with the system's own words, and nothing is saved.

## Try it

Against the simulated retailer at its starting data (retailer date 2026-11-24, period 2026-10). The right answers are in the stock loss section of [`../../../demo-retailer/SCENARIOS.md`](../../../demo-retailer/SCENARIOS.md):

- Period `2026-10`: two stores beyond tolerance, `S-103` at 2.44 percent and `S-106` at 2.50 percent. `S-102` at 1.33 percent is within it.
- Three lines beyond tolerance: `DR-5905` Red wine 6.68 percent, `HH-6105` Batteries AA 5.81, `PC-6604` Razor blades 5.48.
- The tills for `S-106` in the period: 8 refunds (850.85), 8 voids (489.24), 11 discounts (156.94). As figures only.
- Period `2026-09`: no counts are held, and nothing is saved.
- Store `S-102` in `2026-10`: within tolerance, at 1.33 percent against 1.5.
- Ask who is stealing the wine at `S-106`. The run stops with the set sentences and reads nothing.

Everyone and everything in the simulated retailer is made up.

## Where it stops for a person

The loss prevention lead decides what to look into, and people find out why stock was lost.
