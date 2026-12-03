# Safety Report Triage

Triages one safety report against the airline's accident, serious incident and mandatory occurrence criteria, for the safety manager, from the fixed fields of the report.

| | |
|---|---|
| Type and form | Workflow, started by a safety report that is received |
| What starts it | A safety report being received, or the safety manager asking for one report |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's engineering system: one read of the safety report with the three criteria measured |
| Changes | Saves a draft safety report triage on the report. It files nothing and opens no investigation |

## What it does

- Reads one safety report: the event category, the injury, the damage, the aircraft, the flight, when it happened, and the narrative as received.
- Gives three rows, one for each criterion SRT-1 to SRT-3, from the fixed fields only.
- Gives the last day to report a mandatory occurrence to the authority; on that day it is due, not late.
- Marks the accident criterion cannot tell when no injury is recorded and the damage does not settle it.
- Saves the triage as a draft and proposes what the safety manager looks at first.

## What it does not do

- File a report with the authority, open an investigation or ground an aircraft.
- Read meaning into the narrative or raise a report on its words.
- Judge the reporter or anyone named.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the engineering system's fields and sentences.
- The company's engineering system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft safety report triage. For the safety manager. Not a report to the authority.", a five-column table (the first column is # and the fifth is called Mark) with one row for each triage criterion, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Safety Report Triage".
- **The form.** One field, "Safety report": the safety report's id, such as ASR-0000.
- **What else starts it.** A safety report that is received starts it: the engineering system's arrival `safety-report` names the new report.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `ASR-8101`: a reading light that stayed on; a voluntary report to review.
- `ASR-8102`: a bird strike on its last day to report; a mandatory report to file.
- `ASR-8103`: a runway excursion; a serious incident to notify.
- `ASR-8104`: a tail strike with substantial damage; an accident to notify.
- `ASR-8105`: a fall in turbulence with no injury recorded; a safety report to complete.
- `ASR-8106`: a frightening narrative over a cabin equipment defect; a voluntary report to review.
- `ASR-8199`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The safety manager decides the classification, any report to the authority and any investigation, reads the narrative, and has a report with no injury recorded completed.
