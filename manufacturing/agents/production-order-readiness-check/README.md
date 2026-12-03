# Production Order Readiness Check

Before a production order is released, sets out from the records of the company's ERP whether it is ready: each component of the bill of materials against the quantity available, each tool the routing names against its status and calibration date, the routing revision, and each operation's labour against the people qualified on the roster of the start shift, each against the readiness rules RD-1 to RD-5. So the production planner starts from one list of what is not ready. It releases nothing, allocates no stock and changes no order.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A production order being planned, or a planner starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's ERP: the production order as held, and the system's row for each component, tool, the routing and each operation's labour, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft readiness check. The draft releases nothing and leaves the order and its status as they were |

## What it does

- Reads the order, every time. One read gives the order as held (item, quantity, bill of materials and routing revisions, plant, start day and shift, status, planner) and what the ERP worked out: one row for each point with a standing and a sentence, the headline, who decides and the proposal the rules give.
- Writes one row for each component, tool, the routing and each operation's labour, in the system's order, with the system's sentence and its standing as the mark: ready, short, not ready or cannot tell. It works out no quantity of its own.
- Gives the shortfall of a component as the system counts it, and treats exactly the quantity needed as ready.
- Marks a tool not ready when it is out of calibration on the start day, and gives the calibration date.
- Says that labour cannot be told where no roster is published for the start shift, and guesses no names.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: hold, not ready; cannot tell, records missing; or ready to release.

## What it does not do

- Release, hold or reschedule an order, or change its quantity or dates.
- Allocate or move stock, raise a purchase, book a tool or change a roster.
- Work out a quantity, a shortfall or a date of its own.
- Name a person to work an operation.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the ERP's fields and sentences.
- The company's ERP, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft readiness check. For the production planner. Not issued.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Production Order Readiness Check".
- **The form.** One field, "Production order": the order's id.
- **What else starts it.** A webhook. When an order is planned, the arrival `order-planned` calls the workflow's webhook with the order's id. On the simulated company, `POST /admin/simulate/order-planned` makes one arrive, numbered from `PRO-7170`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `PRO-7101`: 20 CP-40 pumps on the day shift of 2 Dec 2026. Every row ready; ITM-2207 has exactly the 20 needed. Proposal: ready to release.
- `PRO-7102`: 12 CP-65 pumps: the 45 mm seal ITM-2214 is short by 4. Proposal: hold, not ready.
- `PRO-7103`: 30 CP-40 housings: the milling fixture TL-605 was due for calibration on 28 Nov 2026, before the start. Proposal: hold, not ready.
- `PRO-7104`: 15 GV-50 valves at Fenmarch Works: the order names routing revision B, which is in draft. Proposal: hold, not ready.
- `PRO-7105`: 8 CP-40 pumps on the night shift of 1 Dec 2026: nobody on roster ROS-8101 is qualified for pump testing. Proposal: hold, not ready.
- `PRO-7106`: 5 CP-40 pumps on 10 Dec 2026: no roster is published for that shift, so the three labour rows cannot be told. Proposal: cannot tell, records missing.
- `PRO-7199`: the system holds no such production order. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The production planner decides whether to release, hold or reschedule the order, and arranges what is short or not ready. The agent decides nothing, releases nothing and changes nothing.
