# Fuel Tank Replenishment Proposal

For the stock position of one service station on one day, sets out each tank against the replenishment rules FRP-1 to FRP-4 as the company's retail system measures them, so that the supply planner sees each tank short within 3 days with the order that fills it, each tank a booked delivery already covers, each booked delivery that would overfill a tank, and each tank with too little sales history to judge. It places no order.

| | |
|---|---|
| Type and form | Workflow, by-hand agent |
| What starts it | The supply planner, each morning after the station dips are in |
| How people meet it | Work Room, Automations: the supply planner reads the result |
| Reads from | The company's retail system: the station's tanks with capacity, safety stock, dip and the last 7 days of sales, the booked deliveries, and the system's measure of each tank, in one read |
| Changes | Saves a draft replenishment proposal. No order was placed and no booking was changed. |

## What it does

- Reads the stock position, every time, in one read: the stock position as held and what the system worked out.
- Gives one row for each tank, with its days of cover and run-out date.
- Gives the order the system works out for a tank short within 3 days, filling it to 95% of its capacity.
- Marks a tank with exactly 3 days of cover as within the window, with the system's sentence that says so.
- Names a booked delivery that would take a tank over 95% of its capacity.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: no order needed, order proposed, covered by booking, booking over capacity, rules silent. It judges no rule again and works out no date or figure.
- Saves the replenishment proposal as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the supply planner, the replenishment rules are silent; for the supply planner, a booked delivery to check; for the supply planner, orders to place; for the supply planner, no order needed.

## What it does not do

- Place, change or cancel an order or a booked delivery.
- Change a quantity the system gives.
- Change a dip, a sales figure or a safety stock.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the retail system's fields and sentences.
- The company's retail system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft fuel tank replenishment proposal. For the supply planner. No order is placed.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Fuel Tank Replenishment Proposal".
- **The form.** One field, "Stock position": the stock position's id, for example TSP-8501.
- **What else starts it.** Nothing else: it is started by hand for one stock position.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `TSP-8501`: every tank beyond the window. Proposal: for the supply planner, no order needed.
- `TSP-8502`: a tank at exactly 3 days of cover and a tank a booking covers. Proposal: for the supply planner, orders to place.
- `TSP-8503`: a booked delivery that would overfill a tank. Proposal: for the supply planner, a booked delivery to check.
- `TSP-8504`: a tank with too few days of sales. Proposal: for the supply planner, the replenishment rules are silent.
- `TSP-8599`: the system holds no such stock position. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The supply planner decides which orders are placed, whether a booking is changed, and what is done about a tank with too little sales history. The agent decides nothing and changes nothing.
