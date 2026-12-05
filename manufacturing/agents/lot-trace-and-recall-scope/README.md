# Lot Trace and Recall Scope

When a lot is held as suspect, sets out from the records of the company's MES where it went: the lots made from it, the stock left in each location, the serial numbers built with it still in a plant, and those shipped to each customer with the days, each against the rules RY-1 to RY-5. So the quality manager starts from one scope by lot, location and customer. It contains nothing, recalls nothing and contacts no customer.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A lot being held as suspect, or a quality manager starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's MES: the lot as held, and the system's row for the lot, each lot made from it, each location with stock, the units in each plant and the units shipped to each customer, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft trace. The draft contains nothing and leaves the lots, stock and units as they were |

## What it does

- Reads the lot, every time. One read gives the lot as held and what the MES worked out: a row for each point, each with a standing and a sentence, the headline, who decides and the proposal the rules give.
- Writes one row for the lot, each lot made from it, each location with stock, the units in each plant and the units shipped to each customer, in the system's order.
- Names every customer with every serial number and the day it was shipped.
- Says what cannot be told where a use names a record the system does not hold, and guesses nothing.
- Saves the trace as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: units with customers; cannot tell, records missing; inside the plants; or nothing to contain.

## What it does not do

- Contain a lot or move stock.
- Recall a unit.
- Contact a customer.
- Say what caused the lot to be suspect.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the MES's fields and sentences.
- The company's MES, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft lot trace and recall scope. For the quality manager. Nothing contained.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Lot Trace and Recall Scope".
- **The form.** One field, "Lot": the lot's id.
- **What else starts it.** A webhook. When a lot is held as suspect, the arrival `lot-held-as-suspect` calls the workflow's webhook with the lot's id. On the simulated company, `POST /admin/simulate/lot-held-as-suspect` makes one arrive, numbered from `LOT-7570`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `LOT-7501`: a suspect seal lot: four pumps went to two customers, two are still in the plant and six seals are in stores. Proposal: containment and recall scope: units with customers.
- `LOT-7502`: suspect bar stock was machined into the shaft lot LOT-7512, and four pumps built with those shafts are still in the plant. Proposal: containment scope: inside the plants.
- `LOT-7503`: a suspect bearing lot is still in stores and at the line side; no pump was built with it. Proposal: containment scope: inside the plants.
- `LOT-7504`: one use of the gasket lot names a serial number the MES does not hold, so where that unit went cannot be told. Proposal: cannot tell: records missing.
- `LOT-7505`: every pump built with the impeller lot went to one customer. Proposal: containment and recall scope: units with customers.
- `LOT-7506`: nothing of the sleeve lot is in stock and nothing was built with it: nothing to contain. Proposal: nothing to contain.
- `LOT-7599`: the system holds no such lot. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The quality manager decides on containment and any recall, and on what is said to each customer. The agent decides nothing, contains nothing and contacts no customer.
