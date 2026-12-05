# Late Production Order List

Each working day, sets out from the records of the company's ERP, for one planning group, each released production order that has started and is not complete: the customer order it serves, the operation behind, the hours left, the working days needed and the working days to its due day, and whether it is late, likely late or on time, against the rules PJ-1 to PJ-5. So the production planner starts the day from one list. It changes no date and no priority.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | The daily clock, once for each planning group, or a planner starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's ERP: the planning group as held, and the system's row for each order started and not complete, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft late order list. The draft changes no date and no priority |

## What it does

- Reads the planning group, every time. One read gives the group as held and what the ERP worked out for the company date: a row for each order, each with a standing and a sentence, the headline, who decides and the proposal the rules give.
- Writes one row for each order, in the system's order, with the system's sentence and its standing as the mark.
- Names the operation behind and the customer order of each late or likely late order.
- Says an order cannot be told where it has no due day or no routing, and guesses nothing.
- Saves the list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: late orders to act on; cannot tell, records missing; or no order late or likely late.

## What it does not do

- Change a due day, start day or priority.
- Reschedule or split an order.
- Contact a customer.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the ERP's fields and sentences.
- The company's ERP, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft late order list. For the production planner. No date changed.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Late Production Order List".
- **The form.** One field, "Planning group": the planning group's id.
- **What else starts it.** A clock. Each working day at 06:30 the clock starts one run for each planning group the ERP holds, with the group's id in the field.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `PLG-6101`: the bracket order PRO-7211 for Marlow Reach Water was due on 27 Nov 2026 and still has grease nipples to fit. Proposal: late orders to act on.
- `PLG-6102`: the guard order PRO-7213 is due today with ten hours of assembly left: likely late. Proposal: late orders to act on.
- `PLG-6103`: the bonnet orders are on time; PRO-7216 has exactly the working days it needs, and PRO-7215 is complete. Proposal: no order late or likely late.
- `PLG-6104`: the stuffing box order PRO-7217 for Brackwater Irrigation has no due day recorded. Proposal: cannot tell: records missing.
- `PLG-6105`: the base plate group has no order started: nothing late. Proposal: no order late or likely late.
- `PLG-6199`: the system holds no such planning group. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The production planner decides what to do about each late order: a new date, a new priority, overtime or a word with the customer. The agent decides nothing and changes nothing.
