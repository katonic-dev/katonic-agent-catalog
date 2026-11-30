# Driver Hours and Vehicle Check

Each morning, for every driver and vehicle on the day's plan, sets out against the operator's fleet rules FL-1 to FL-9 what the records show, so that the fleet manager starts the day from a complete picture: the driving time in the last 24 hours and the last 7 days, the daily rest before the planned start, any gap in the log, the licence and the medical certificate, the vehicle's inspection due date and any open defect, and the dangerous goods loads, each with the sentence of the operator's freight system. A driver over the hours, a vehicle out of inspection, a defect in a safety category and each dangerous goods load stand in a row of their own. It takes no driver off duty, swaps no vehicle and changes no plan.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each day at 05:00, for that day's plan, or the fleet manager |
| How people meet it | A day's fleet plan: the Freight and fleet desk. The fleet manager can also start it from Work Room, Automations |
| Reads from | The operator's freight system: each duty record of the day with its driver, vehicle, planned start and load, the drivers' logs, licences and medical certificates, the vehicles' inspections and open defects, and the system's measure of each rule, in one read, as the records stood at 05:00 |
| Changes | Saves a draft check. The draft takes no driver off duty, swaps no vehicle and leaves the plan as it was |
| State | Written. Not yet built on a cluster |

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
- Guarantee the same words on every run. The check is a draft for the fleet manager. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's freight system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The day read already gives each duty record with its driver, vehicle, documents, inspections and defects, so the agent reads no duty record apart.
- The Freight and fleet desk, which sends the day, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_driver_and_vehicle_check` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft driver hours and vehicle check. For the fleet manager. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Driver or vehicle cell names the driver, the vehicle or the load and is never a dash) with one row for each measure the system gives, and a last line that starts "Proposal:".
5. The thirteen tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Driver Hours and Vehicle Check (automation)".
- **The form.** One field, "Day or duty record (leave empty for today)": a date such as 29 Nov 2026, a duty record's id for that record's whole day, or nothing for the operator's day.
- **What a run does.** One work step hands the agent the message "Check driver hours and vehicles for" with what the field holds. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A clock, each day at 05:00, with the field left empty. A schedule cannot carry the date it runs on, so the agent reads the operator's day, and the freight system names the day it read.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each date test, the draft the operator holds after each, one run with the field empty, and one real start by the clock.

## Try it

Against the invented operator at its starting data, started with `PORT_TODAY=2026-11-30`:

- `30 Nov 2026`: `DRV-604` has 58 h 15 in the 7 days, `VEH-705` is out of inspection and `VEH-714` has an open brake defect, each a safety point; `DRV-606` has a gap of 2 h 30, a question; `DRV-609`'s medical certificate is expired by one record and in date by another; `DRV-640`'s licence is issued by another country, which the rules do not cover. `DRV-603`'s 10 h 00 and `VEH-703` due on the day are met. Proposal: a safety point first.
- `29 Nov 2026`: `DRV-611` has exactly 56 h 00 in the 7 days, which meets the rule, and `VEH-714`'s brake defect came after 05:00 that day. Proposal: nothing to act on.
- `28 Nov 2026`: a gap of 1 h 15 in `DRV-613`'s log that no rule turns on. Proposal: a driver's log to query.
- `27 Nov 2026`: `VEH-716` is due 10 Dec 2026 by the fleet system's record and was due 26 Nov 2026 by the inspection station's certificate: disagree. Proposal: a record to settle first.
- `1 Dec 2026`: the system holds no duty record for the date. Two sentences, and nothing is saved.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

The fleet manager decides who drives and which vehicle runs, asks a driver about a gap in the log, and settles a disagreement between two records. The agent decides nothing, judges no driver and changes nothing.
