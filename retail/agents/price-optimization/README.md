# Price Optimization

Recommends a decrease, an increase or a hold for each line that has a published competitor price, with the reason, and proposes no price the company's pricing rules forbid. A merchant approves every change.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock, once a week. A person can also ask for the whole price file or for some lines |
| How people meet it | An application: the pricing and replenishment desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's pricing system: the price file, the competitors' published prices and the pricing rules. The stock system: stock on hand and recent sales |
| Changes | Saves its recommendations as a draft. The draft changes no price |

## What it does

- Reads the pricing rules first, and uses the limits and the method they give.
- Takes the lower published competitor price as the reference price of a line, and works out the gap.
- Recommends a hold inside the band, and a move to the reference price outside it.
- Checks the move against every rule: the floor margin, the price endings, the maximum weekly move, and the rule that a line running short is not reduced. The last one needs days of cover, which it works out from the stock system's stock and sales.
- Where a rule forbids the move, recommends a hold and names the rule. It puts no other price in its place.
- Gives the reason for every line, with the figures.
- Saves the recommendations as a draft and writes the reply only when the system says the set it built was applied.
- Ends on one fixed line: "No price was changed. A merchant approves every change."

## What it does not do

- Change a price, or approve its own recommendations. A message that asks for that stops before anything is saved, with what the rules give for the lines it names.
- Propose a price the rules forbid, or a price of its own between ours and the competitor's.
- Recommend anything for a line with no published competitor price.
- Say what a competitor will do next.
- Answer a question afterwards. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The company's pricing system, connected as an imported API, with the 4 operations listed for it in [`agent.yaml`](agent.yaml). The operation that writes approved changes to the price file (`approve_price_changes`) stays out of this agent on purpose.
- The company's stock system, connected as an imported API, with the 1 operation listed for it in [`agent.yaml`](agent.yaml).

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the clock and the form.

Every line is worked out under the method and the rules by code, and code writes the reply.

## Try it

Against the simulated retailer at its starting data (retailer date 2026-11-24, period 2026-10). The right answers are in the prices section of [`../../../demo-retailer/SCENARIOS.md`](../../../demo-retailer/SCENARIOS.md):

- The whole price file: three changes the rules allow (`DR-5901` down to 2.49, `HH-6102` down to 8.49, `FP-5804` up to 1.25) and four holds a rule forces (`BK-5701` PR-1, `PC-6604` PR-3, `CH-5502` PR-4, `HH-6103` PR-3).
- `CH-5502` Salted butter: the price rules alone would allow a cut to 2.29. Its 2.5 days of stock cover forbid it.
- `FZ-5602` Garden peas: exactly 5.0 percent above the reference price, so a hold.
- `AG-4403` Pasta sauce: no competitor publishes a price, so no recommendation, and nothing is saved.
- Ask it to approve the changes. The run stops with the set sentences and saves nothing.

Everyone and everything in the simulated retailer is made up.

## Where it stops for a person

A merchant approves every price change, and decides what to do where the rules forbid the move the method asks for.
