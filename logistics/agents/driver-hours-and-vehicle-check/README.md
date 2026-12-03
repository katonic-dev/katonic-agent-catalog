# Driver Hours and Vehicle Check

Each morning, for every driver and vehicle on the day's plan, sets out against the operator's fleet rules FL-1 to FL-9 what the records show, so that the fleet manager starts the day from a complete picture: the driving time in the last 24 hours and the last 7 days, the daily rest before the planned start, any gap in the log, the licence and the medical certificate, the vehicle's inspection due date and any open defect, and the dangerous goods loads, each with the sentence of the operator's freight system. A driver over the hours, a vehicle out of inspection, a defect in a safety category and each dangerous goods load stand in a row of their own. It takes no driver off duty, swaps no vehicle and changes no plan.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each day at 05:00, for that day's plan, or the fleet manager |
| How people meet it | A day's fleet plan: the Freight and fleet desk. The fleet manager can also start it from Work Room, Automations |
| Reads from | The operator's freight system: each duty record of the day with its driver, vehicle, planned start and load, the drivers' logs, licences and medical certificates, the vehicles' inspections and open defects, and the system's measure of each rule, in one read, as the records stood at 05:00 |
| Changes | Saves a draft check. The draft takes no driver off duty, swaps no vehicle and leaves the plan as it was |

## What it does

- Reads the day, every time. One read gives each duty record of the day and what the system worked out as the records stood at 05:00: the driving in the 24 hours and the 7 days, the rest before the planned start, each gap in the log, the licence and the medical certificate by each record, the inspection due date by each record, the open defects with their category, the dangerous goods load against the training and the equipment, and a standing and a sentence for each row.
- For each duty record writes a row for the driver saying what is met, a row of its own for each finding about the driver, a row for the vehicle, a row of its own for each finding about the vehicle, and a row for each dangerous goods load, with the system's sentence and its standing as the mark. It works out no driving time, no rest and no gap.
- Marks driving or rest exactly on its limit, an inspection due on the day and a document expiring on the day as met, with the system's sentence.
- Names a driver over the hours, a vehicle out of inspection, an open defect in a safety category and each dangerous goods load in a row of its own, marked safety point.
- Writes a gap of 30 minutes or more in a log as a question for the driver, never a breach, with the rest without and with the gap where a rule turns on it.
- Where two records give a different date, such as two copies of a medical certificate, shows both and chooses neither.
- Where the rules hold nothing for the case, such as a licence issued by another country, marks the row rules silent.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: nothing to act on; a safety point first; a driver's log to query; or a record to settle first.

## What it does not do

- Take a driver off duty, put a driver in another vehicle, swap or stand down a vehicle, or change a planned start or a load.
- Close a defect or book an inspection.
- Work out a driving time, a rest or a gap of its own, or mark a row by its own reading.
- Judge a driver, or name a cause or a motive the records do not show.
- Answer a question after the check. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The operator's freight system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The day read already gives each duty record with its driver, vehicle, documents, inspections and defects, so the agent reads no duty record apart.
- The Freight and fleet desk, which sends the day, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the freight system's read gives every driver, vehicle, figure, standing and sentence the reply needs, and code writes the reply. A day the system does not hold ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

## Try it

Against the simulated operator at its starting data, started with `PORT_TODAY=2026-11-30`:

- `30 Nov 2026`: `DRV-604` has 58 h 15 in the 7 days, `VEH-705` is out of inspection and `VEH-714` has an open brake defect, each a safety point; `DRV-606` has a gap of 2 h 30, a question; `DRV-609`'s medical certificate is expired by one record and in date by another; `DRV-640`'s licence is issued by another country, which the rules do not cover. `DRV-603`'s 10 h 00 and `VEH-703` due on the day are met. Proposal: a safety point first.
- `29 Nov 2026`: `DRV-611` has exactly 56 h 00 in the 7 days, which meets the rule, and `VEH-714`'s brake defect came after 05:00 that day. Proposal: nothing to act on.
- `28 Nov 2026`: a gap of 1 h 15 in `DRV-613`'s log that no rule turns on. Proposal: a driver's log to query.
- `27 Nov 2026`: `VEH-716` is due 10 Dec 2026 by the fleet system's record and was due 26 Nov 2026 by the inspection station's certificate: disagree. Proposal: a record to settle first.
- `1 Dec 2026`: the system holds no duty record for the date. The run stops at the read with the system's own words, and nothing is saved.
- The date left empty: the check of the operator's day, 30 Nov 2026. `DTY-7403`: that duty record's whole day.

Everyone and everything in the simulated operator is made up.

## Where it stops for a person

The fleet manager decides who drives and which vehicle runs, asks a driver about a gap in the log, and settles a disagreement between two records. The agent decides nothing, judges no driver and changes nothing.
