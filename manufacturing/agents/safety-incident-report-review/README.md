# Safety Incident Report Review

For a safety incident report, sets out from the company's EHS system what the safety manager must know first: whether it was reported within 24 hours, whether it is reportable to the regulator by its kind and the days lost, and by when the regulator's report is due, whether the witness statements and the immediate actions are on file, against the rules SI-1 to SI-6. It files nothing with the regulator, names no cause and judges no one.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A safety incident being reported, or a safety manager starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's EHS system: the report as held, and the system's row for the reporting time, whether it is reportable, the regulator's report, the statements and the immediate actions, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft incident review. The draft files nothing with the regulator and leaves the report as it was |

## What it does

- Reads the report, every time. One read gives the report as held and what the EHS system worked out: the reporting time, whether it is reportable, the regulator's report, the statements and the immediate actions, the headline, who decides and the proposal the rules give.
- Writes one row for each in the system's order, with the system's sentence and its standing as the mark: in time, late, reportable, not reportable, cannot tell, filed, due, overdue, recorded or missing.
- Treats a report made exactly 24 hours after the incident as in time, and exactly 7 days lost as not reportable, as the system does.
- Gives the regulator's due date and the days to it or past it as the system gives them.
- Says that whether an injury is reportable cannot be told where no days lost are recorded.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: a regulator report overdue; cannot tell, days lost not recorded; a regulator report to file by its due date; report incomplete; or report complete.

## What it does not do

- File a report with the regulator, or say one has been filed when the records do not.
- Classify an incident, change its kind or its days lost, or close a report.
- Name a cause of the incident, a corrective action, or judge anyone named in it.
- Work out a time or a date of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the EHS system's fields and sentences.
- The company's EHS system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft incident report review. For the safety manager. Nothing filed.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Safety Incident Report Review".
- **The form.** One field, "Safety incident report": the incident report's id.
- **What else starts it.** A webhook. When a safety incident is reported, the arrival `safety-incident-reported` calls the workflow's webhook with the report's id. On the simulated company, `POST /admin/simulate/safety-incident-reported` makes one arrive, numbered from `SIR-2170`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `SIR-2101`: A hand cut on the pump assembly bench with exactly 7 days lost, which is not reportable; reported within the hour, a statement and the actions on file. Proposal: report complete.
- `SIR-2102`: A fractured wrist at the lathe, 12 days lost: reportable, and the regulator's report was due by 25 Nov 2026 with none on file. Proposal: a regulator report overdue.
- `SIR-2103`: A back strain at the compound mixer with no days lost recorded, so whether it is reportable cannot be told. Proposal: cannot tell, days lost not recorded.
- `SIR-2104`: A test rig hose burst at test pressure with nobody hurt: a dangerous occurrence, reportable, due to the regulator by 11 Dec 2026; reported exactly 24 hours after, which is in time. Proposal: a regulator report to file by its due date.
- `SIR-2105`: A pallet slid off the forks near the valve bench: a near miss, reported 30 hours after with no immediate action recorded. Proposal: report incomplete.
- `SIR-2199`: the system holds no such safety incident report. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The safety manager decides what is reported to the regulator and when, and who investigates. The agent decides nothing, files nothing and changes nothing.
