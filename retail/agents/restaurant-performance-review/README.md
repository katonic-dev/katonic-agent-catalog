# Restaurant Performance Review

Sets a restaurant's sales, labour and food waste for a period against its plan and its peer group, and lists where it departs, with the figures. The area manager draws the conclusions.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock, once a month for each restaurant, for the period just ended. Staff can also start it from Work Room, Automations with a restaurant and a period |
| How people meet it | Inside the company's own system: the review is sent to the area manager |
| Reads from | The company's reporting on restaurant performance (figures, plan, peer group, the company's rules) and its restaurant list |
| Changes | Saves its review as a draft. The draft changes no figure |

## What it does

- Reads the restaurant's sales, labour cost, labour hours and food waste for the period, each with its plan, and the figures of its peer group.
- Applies the company's own rules, in code, as they come with the figures: how far from plan counts as a departure, and how many times the peer average.
- Lists each departure with the restaurant's figure, the plan figure or the peer average, and the difference.
- Lists a figure that is well ahead of plan as a departure too, and says that it is ahead.
- Says so plainly when nothing departs.
- Gives the difference from plan for the two months before, figures only.
- Writes at most three questions for the area manager to look into, with no answer in them.
- Saves the review as a draft and writes the reply only when the system says the review it built was applied.
- Ends on one fixed line: "The figures show what departs, not why. The area manager draws the conclusions."

## What it does not do

- Say why a figure departs. A message that asks why, who is to blame or for an action stops before any figure is read.
- Say anything about a restaurant manager or any colleague.
- Propose an action, a roster change or a new plan.
- Rank restaurants or give a score of its own.
- Review more than one restaurant in a run.
- Answer a question afterwards. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The company's reporting on restaurant performance, connected as an imported API, with the four operations listed in [`agent.yaml`](agent.yaml): list the periods, read a restaurant's figures, read its peer group's figures, and save a review as a draft.
- The company's store and restaurant list, connected as an imported API, with the one operation that reads a site.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the clock and the form.

Every departure is found by code from the system's figures and rules, and code writes the reply. A store, a restaurant the system does not hold and a month that has not ended end the run at the read of the figures, with the system's own words, and nothing is saved.

## Try it

Against the simulated retailer at its starting data (retailer date 2026-11-24, period 2026-10). The right answers are in the restaurant performance section of [`../../../demo-retailer/SCENARIOS.md`](../../../demo-retailer/SCENARIOS.md):

- `R-047`: sales 18.6 percent below plan, labour cost 8.5 percent above, labour hours 9.0 percent above. Nothing against the peer group.
- `R-031`: food waste 110.1 percent above plan, and 2.10 times the average of the other restaurants in its group.
- `R-022`: ahead of plan. Sales 7.4 percent above and food waste 12.0 percent below are both listed as departures.
- `R-058`: no departure.
- `S-101`: a store. The run ends with the system's words that it holds figures for restaurants only, and nothing is saved.
- Ask who is to blame at `R-047`. The run stops with the set sentences and reads nothing.

Everyone and everything in the simulated retailer is made up.

## Where it stops for a person

The area manager draws the conclusions, finds out why a figure departs, and agrees the actions with the restaurant.
