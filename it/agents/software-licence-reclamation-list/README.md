# Software Licence Reclamation List

Reads a reclamation run, the monthly usage scan of one software product, and lists each seat it found with a mark, so that the IT asset manager decides from a complete picture: take back where the seat has not been used for 90 days and the holder's line manager has been told, tell the manager first where no message is on file, keep where the seat was used within the 90 days, and rules silent where a line manager asked to keep it, each with the sentence of the company's assets system and the year's cost of the seats to take back. It takes no seat back and tells no one.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The assets system, when the monthly usage scan of a software product finishes |
| How people meet it | Work Room, Automations, with the form; the IT asset manager reads the result |
| Reads from | The company's assets system: the reclamation run as scanned, and the product and each seat it found with the system's measure, in one read |
| Changes | Saves a draft seat reclamation list. The run and the seats are unchanged; no seat is taken back and no one is told. |

## What it does

- Reads the reclamation run, every time. One read gives the run as scanned (the product, the day of the scan, the seats it found) and what the system worked out: the seats bought, assigned and in use, the year's cost of the seats to take back, and one standing and one sentence for each seat.
- Writes one row for each seat the scan found, in the scan's order, with the system's sentence and its standing as the mark: take back, tell the manager first, keep or rules silent. It works out no count of days and no cost.
- Marks a seat last used exactly 90 days before as not used for 90 days, with the system's sentence that says so.
- Marks a seat past the 90 days with no message to the line manager as tell the manager first, never as take back.
- Marks a seat whose line manager asked to keep it as a case the rules hold nothing for.
- Saves the seat reclamation list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Take a seat back or remove software from a device.
- Tell a line manager or a holder anything.
- Weigh whether a holder needs the software.
- Work out a count of days or a cost of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the assets system's fields and sentences.
- The company's assets system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft seat reclamation list. For the IT asset manager. Not issued.", a five-column table (#, Seat, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Software Licence Reclamation List".
- **The form.** One field, "Reclamation run": the reclamation run's id.
- **What else starts it.** A webhook. When the assets system finishes the monthly usage scan of a software product, the arrival `reclamation-run` calls the workflow's webhook with the reclamation run's id. On the simulated company, `POST /admin/simulate/reclamation-run` makes one arrive, numbered from `RCL-8901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RCL-8001`: The statistics package scan found one seat, last used 75 days before the review: keep, no seat to take back. Proposal: for the IT asset manager, no seat to take back.
- `RCL-8002`: Two PDF editor seats in sales, one last used exactly 90 days before and one 121 days before, with their line manager told: both take back, USD 144.00 a year. Proposal: for the IT asset manager, take back the seats marked take back.
- `RCL-8003`: Two diagramming tool seats: one never used since it was assigned 40 days before, and one 100 days without use with no message to the line manager: keep, and tell the manager first. Proposal: for the IT asset manager, tell the line managers first.
- `RCL-8004`: A project planning seat 104 days without use, whose line manager answered that it should be kept for the supplier review: rules silent. Proposal: for the IT manager, the rules do not cover a seat.
- `RCL-8005`: Two design package seats in quality, one 95 days without use and one never used in 131 days, with their line managers told: both take back, USD 3,680.00 a year. Proposal: for the IT asset manager, take back the seats marked take back.
- `RCL-8099`: the system holds no such reclamation run. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The IT asset manager decides which seats are taken back, once the line managers have been told. The IT manager decides where the reclamation rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
