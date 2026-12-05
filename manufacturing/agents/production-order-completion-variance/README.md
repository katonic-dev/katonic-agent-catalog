# Production Order Completion Variance

When a production order is completed, sets out from the records of the company's ERP how it came out against its standards: each component issued against the bill of materials, each operation's hours booked against the routing, and the yield, each against the rules FV-1 to FV-5, with each variance over its tolerance and each missing confirmation. So the production manager sees what to explain before closing. It closes nothing and posts no correction.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A production order being completed, or a production manager starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's ERP: the completed order as held, and the system's row for each component, each operation and the yield, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft variance check. The draft closes nothing and leaves the order and its records as they were |

## What it does

- Reads the completed order, every time. One read gives the order as held and what the ERP worked out: a row for each component, operation and the yield, each with a standing and a sentence, the headline, who decides and the proposal the rules give.
- Writes one row for each component, each operation and the yield, in the system's order, with the system's sentence and its standing as the mark.
- Names each variance beyond its tolerance and each missing confirmation.
- Says what cannot be told where a bill or routing is not held, and guesses nothing.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: confirmations missing; variances to explain; cannot tell, records missing; or ready to close within tolerance.

## What it does not do

- Close an order.
- Post a correction to materials, labour or quantities.
- Say what caused a variance.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the ERP's fields and sentences.
- The company's ERP, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft completion variance check. For the production manager. Order not closed.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Production Order Completion Variance".
- **The form.** One field, "Completed production order": the order's id.
- **What else starts it.** A webhook. When a production order is completed, the arrival `production-order-completed` calls the workflow's webhook with the order's id. On the simulated company, `POST /admin/simulate/production-order-completed` makes one arrive, numbered from `PRO-7270`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `PRO-7231`: the bracket order came out exactly on its standards. Proposal: ready to close within tolerance.
- `PRO-7232`: ten per cent more guard mesh was issued than the standard, and one guard was scrapped. Proposal: variances to explain before closing.
- `PRO-7233`: nobody booked the stud fitting on the bonnet order. Proposal: confirmations missing before closing.
- `PRO-7234`: the packing issued and the hours booked land exactly on their tolerances. Proposal: ready to close within tolerance.
- `PRO-7235`: no anchor bolts were issued to the base plate order, and one base plate is neither completed nor scrapped. Proposal: confirmations missing before closing.
- `PRO-7236`: the order names routing revision B, which the ERP does not hold. Proposal: cannot tell: records missing.
- `PRO-7299`: the system holds no such completed production order. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The production manager closes the order, after the missing confirmations are made and the variances explained. The agent decides nothing, closes nothing and posts nothing.
