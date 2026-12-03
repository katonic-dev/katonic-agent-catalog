# Incident Report Review

For an incident reported, sets out from the records of the organisation's quality system whether the incident was actual or a near miss, the harm level as the reporter and as the reviewer recorded it, the timeline with detected kept apart from recorded, the contributing factors and mitigating actions as recorded, earlier incidents of the same category at the same place, and the duty of candour clock and the serious incident report clock as the system works them out, each against the incident framework IF-1 to IF-9. So the patient safety manager starts from the whole record. A patient the register flags is named in a row of their own. It grades no harm, names no cause and no fault, and sends nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | An incident being reported, or handed to the desk |
| How people meet it | An incident: the Quality and compliance desk. Staff can also start it from Work Room, Automations |
| Reads from | The organisation's quality system: the incident report as held with its four times and both harm levels, the patient from the register with any flag, the place, and the system's row for each point of the review with the timeline, the earlier incidents, the candour clock and the serious incident clock, in one read |
| Changes | Saves a draft review. The draft sets no harm level, sends no report and leaves the report and its status as they were |

## What it does

- Reads the report, every time. One read gives the report as held (the patient or a person who is not a patient, the ward or clinic, the category, actual or a near miss, the reporter's words, when it occurred, was detected, was recorded and was reviewed, the harm level by the reporter and by the reviewer, the factors and actions with who recorded each, any candour conversation and any board report recorded) and what the system worked out: the patient with any flag, one row for each point with a standing and a sentence, the timeline, the earlier incidents counted and not counted, and both clocks.
- Writes one row for each point, in the order of the table, with the system's sentence and its standing as the mark: actual, near miss, recorded, not yet, disagree, due, overdue, met, does not apply, counted, not counted, rules silent or safeguarding flag. It judges no point again and works out no date, window or count.
- Keeps the time an incident was detected apart from the time it was recorded, and gives the candour clock from the day detected, not the day it occurred.
- Lists an earlier incident that falls one day outside the 90 days as not counted, with the system's sentence that says so, and an incident of another category as not counted.
- Gives the system's sentence where no contributing factor is recorded, and invents none.
- Where the reporter's and the reviewer's harm levels differ, shows both and chooses neither: the patient safety manager sets the level of record.
- Where the framework holds nothing for the case, such as a visitor who fell, marks the clocks rules silent and gives no last date.
- Names a patient with the register's safeguarding or vulnerability flag in a row of their own, marked safeguarding flag, with the register's reason. The row changes no mark and no proposal.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: a serious incident to report; a candour conversation due; review and close; the records disagree; or the framework is silent.

## What it does not do

- Grade harm, set a level of record, close a report, hold a candour conversation or send a report to the board.
- Name a cause, a fault or a person to blame, or suggest a cause the records do not hold.
- Give clinical advice, or say how serious an injury is or whether a patient will recover.
- Work out a last date, a count of working days, a window or a count of incidents of its own.
- Judge a person.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the quality system's fields and sentences.
- The organisation's quality system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The review read already gives the patient from the register, the earlier incidents and both clocks, so the workflow reads neither the register nor the incident framework apart, and needs no search of reports. Auto-approve the draft save before the first publish.
- The Quality and compliance desk, which shows the result, if you want to meet the agent through a screen.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies, and is what the desk's instruction for the kind follows. The reply keeps the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft incident review. For the patient safety manager. Not issued.", a six-column table (the first column is # and the sixth is called Mark) with one row for each point and a row of its own for a flagged patient, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Incident Report Review".
- **The form.** One field, "Incident report": the report's id.
- **What else starts it.** A webhook. When an incident is reported, the arrival `incident-reported` calls the workflow's webhook with the report's id. On the simulated organisation, `POST /admin/simulate/incident-reported` makes one arrive, numbered from `INC-9170`, recorded on the organisation date with no reviewer's level yet.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated organisation at its starting data, started with `HEALTH_TODAY=2026-11-30`:

- `INC-9101`: an infusion that ran too fast on Kestrel Ward, moderate by both. The candour clock runs from 24 Nov 2026, the day detected: last date 8 Dec 2026, 6 working days left. `INC-9111` is counted; `INC-9112`, 91 days before, is not. Proposal: a candour conversation due.
- `INC-9102`: a near miss with a wristband on Plover Ward. No candour clock, no contributing factor recorded, and a row of its own for `PAT-1171`, whose register flag is safeguarding. Proposal: review and close.
- `INC-9103`: a fall on Heron Ward, low by the reporter and moderate by the reviewer: both stand. Two earlier falls counted; a medication incident not counted. Proposal: the records disagree.
- `INC-9104`: a medicine given twice on Osprey Ward, severe by both, detected on a Sunday. The report to the board is due by 1 Dec 2026, 1 working day left. Proposal: a serious incident to report.
- `INC-9105`: a visitor who fell at Northgate Clinic. The framework covers patients only, so both clocks are rules silent. Proposal: the framework is silent.
- `INC-9199`: the system holds no such report. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated organisation is made up.

## Where it stops for a person

The patient safety manager sets the harm level of record, decides on the review, holds or arranges the candour conversation and sends any report to the Meridia Patient Safety Board. The agent decides nothing, grades nothing, names no cause, judges no one, gives no clinical advice and changes nothing.
