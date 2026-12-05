# Repeat Non-Conformance Pattern List

Each week, sets out from the records of the company's QMS the non-conformance reports of the last 90 days at one quality review area's work centres, grouped by characteristic, by work centre and by supplier, each group with its count against the count the rules set (three, four and three), against the rules RN-1 to RN-5. Each pattern over the count is listed as a corrective action to propose, with its reports. So the quality manager sees the repeats in one list. It opens no corrective action and names no cause.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | The weekly clock, once for each quality review area, or a quality manager starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's QMS: the quality review area as held, and the system's row for each characteristic, work centre and supplier, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft pattern list. The draft opens no corrective action |

## What it does

- Reads the quality review area, every time. One read gives the area as held and what the QMS worked out for the company date: a row for each group, each with a standing and a sentence, the headline, who decides and the proposal the rules give.
- Writes one row for each characteristic, work centre and supplier, with the system's sentence and its standing as the mark.
- Lists each pattern as a corrective action to propose, with its reports.
- Names the reports raised before the window as not counted.
- Saves the list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: corrective actions to propose; cannot tell, records missing; or no pattern over the counts.

## What it does not do

- Open a corrective action.
- Name a cause.
- Change a non-conformance report.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the QMS's fields and sentences.
- The company's QMS, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft repeat non-conformance pattern list. For the quality manager. No corrective action opened.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Repeat Non-Conformance Pattern List".
- **The form.** One field, "Quality review area": the quality review area's id.
- **What else starts it.** A clock. Each Monday at 07:00 the clock starts one run for each quality review area, with the area's id in the field.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `QRA-7801`: the shaft runout repeats three times, the lathe cell six, and one impeller supplier three; the report on the first day of the window counts and the one the day before does not. Proposal: corrective actions to propose: patterns over the count.
- `QRA-7802`: the moulding press has three reports and the seal ring hardness two: no pattern over the counts. Proposal: no pattern over the counts.
- `QRA-7803`: one report at the test rig names a specification not on file, so its characteristic cannot be told. Proposal: cannot tell: records missing.
- `QRA-7804`: the compound mixer raised no report in the window. Proposal: no pattern over the counts.
- `QRA-7899`: the system holds no such quality review area. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The quality manager opens any corrective action the list proposes. The agent decides nothing and changes nothing.
