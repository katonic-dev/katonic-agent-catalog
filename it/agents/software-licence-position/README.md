# Software Licence Position

Reads a licence position run, the software inventory of one product, and lists each install it found with a mark, so that the IT asset manager decides from a complete picture: covered where the device's holder holds a seat of the product, no seat where the holder holds none, remove where the device is in stock, and rules silent where the install is a viewer edition, each with the sentence of the company's assets system, and with the seats free, the seats short and a year's cost of the seats short. It removes no install and assigns or buys no seat.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The assets system, when the software inventory of a product finishes |
| How people meet it | Work Room, Automations, with the form; the IT asset manager reads the result |
| Reads from | The company's assets system: the licence position run as scanned, and the product, its seats and each install the scan found with the system's measure, in one read |
| Changes | Saves a draft licence position. The run, the installs and the seats are unchanged; no install is removed, no seat is assigned or bought, and no one is told. |

## What it does

- Reads the licence position run, every time. One read gives the run as scanned (the product, the day of the scan, the installs it found) and what the system worked out: the seats bought, assigned and free, the installs covered and without a seat, the seats short and their cost for a year, and one standing and one sentence for each install.
- Writes one row for each install the scan found, in the scan's order, with the system's sentence and its standing as the mark: covered, no seat, remove or rules silent. It works out no count of seats and no cost.
- Marks an install on a second device of the same holder as covered by the same seat, with the system's sentence that says so.
- Marks an install whose device's holder holds no seat as no seat, and gives the seats short as the system counts them.
- Marks an install on a device in stock as remove.
- Marks a viewer edition on the device of a person with no seat as a case the rules hold nothing for.
- Saves the licence position as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Remove an install or software from a device.
- Assign, move or buy a seat.
- Say who should get a free seat, or that a holder may not use the software.
- Work out a count of seats or a cost of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the assets system's fields and sentences.
- The company's assets system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft licence position. For the IT asset manager. Not issued.", a five-column table (#, Install, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Software Licence Position".
- **The form.** One field, "Licence position run": the licence position run's id.
- **What else starts it.** A webhook. When the assets system finishes the software inventory of a product, the arrival `licence-position-run` calls the workflow's webhook with the licence position run's id. On the simulated company, `POST /admin/simulate/licence-position-run` makes one arrive, numbered from `LPR-8901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `LPR-8601`: The maintenance planning tool, with nine installs for eight seats, one of them on a holder's second device: every install covered. Proposal: for the IT asset manager, every install is covered.
- `LPR-8602`: The statistics package, installed on three finance laptops whose holders hold no seat, with two seats free: one seat short, USD 960.00 a year. Proposal: for the IT asset manager, give a seat to each install without one, or remove it.
- `LPR-8603`: The design package, installed on the six seat holders' laptops and on a laptop in stock: remove the install on the stock laptop. Proposal: for the IT asset manager, remove the installs marked remove.
- `LPR-8604`: The screen recording tool, with twelve covered installs and a viewer edition on the customer service lead's laptop: the viewer is rules silent. Proposal: for the IT manager, the rules do not cover an install.
- `LPR-8699`: the system holds no such licence position run. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The IT asset manager decides which installs are removed and which are given a seat, and asks the contract owner where seats are to be bought. The IT manager decides where the position rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
