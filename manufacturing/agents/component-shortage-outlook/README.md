# Component Shortage Outlook

Each working day, for one planning group, sets out from the records of the company's ERP each component that the group's open production orders starting in the next ten working days need, against the stock available and the open purchase orders with their due dates, each against the rules KS-1 to KS-5: covered, covered by a purchase order, short with the orders it holds up and the earliest supply, or cannot tell. So the production planner starts the day from one list of what is short. It reschedules no order and expedites no purchase.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | The daily clock, once for each planning group, or a planner starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's ERP: the planning group as held, and the system's row for each component its orders need, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft shortage outlook. The draft reschedules nothing and leaves every order, purchase order and stock record as it was |

## What it does

- Reads the planning group, every time. One read gives the group as held (name, plant, planner, the made items it plans) and what the ERP worked out: one row for each component with a standing and a sentence, the headline, who decides and the proposal the rules give.
- Writes one row for each component the orders in the outlook need, in the system's order, with the system's sentence and its standing as the mark: covered, covered by a purchase order, short or cannot tell. It works out no quantity of its own.
- Counts a purchase order for an order only when it is due on or before the order's start, as the system does.
- Names, for a component short, each order it holds up with the shortfall and the earliest supply, or says that none is on order.
- Says that a component with no stock record cannot be told, and guesses no quantity.
- Saves the outlook as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: shortages to act on; cannot tell, records missing; or no shortage in the ten working days.

## What it does not do

- Reschedule, cancel or release an order.
- Raise, change or expedite a purchase order.
- Move or allocate stock.
- Work out a quantity, a shortfall or a date of its own.
- Name another component, supplier or quantity to buy.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the ERP's fields and sentences.
- The company's ERP, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft shortage outlook. For the production planner. Not acted on.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Component Shortage Outlook".
- **The form.** One field, "Planning group": the planning group's id.
- **What else starts it.** A clock. Each working day at 06:00 the clock starts one run for each planning group the ERP holds, with the group's id in the field.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `PLG-6101`: 1 order, PRO-7201 for 20 bearing brackets on 3 Dec 2026: both components covered by stock. Proposal: no shortage in the ten working days.
- `PLG-6102`: 2 orders: the guard mesh panel ITM-2453 has 18 available for 25 needed, and POR-6301 for 30 is due on 4 Dec 2026, before PRO-7203 starts on 7 Dec 2026. Proposal: no shortage in the ten working days.
- `PLG-6103`: the bonnet forging ITM-2455 has 5 available for the 12 PRO-7204 needs on 3 Dec 2026; POR-6302 is due on 8 Dec 2026. Proposal: shortages to act on.
- `PLG-6104`: the gland packing ITM-2457 covers PRO-7205 but leaves PRO-7206 short by 15 m, and no purchase order is open. Proposal: shortages to act on.
- `PLG-6105`: the anchor bolt set ITM-2460 has no stock record. Proposal: cannot tell: records missing.
- `PLG-6199`: the system holds no such planning group. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The production planner decides what to reschedule and what to ask the buyer to expedite. The agent decides nothing, reschedules nothing and changes nothing.
