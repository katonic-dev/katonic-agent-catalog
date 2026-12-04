# Installation Shift Handover

For the log of one shift on the Tolland Alpha installation, drafts the handover note from the shift handover rules SHR-1 to SHR-5 as the company's operations system measures them, so that the incoming supervisor sees every permit live at the end of the shift, every override in force, every standing alarm, the production against its target and every event recorded, with what must be acted on at the start of the shift marked. It closes nothing.

| | |
|---|---|
| Type and form | Workflow, by-hand agent |
| What starts it | The outgoing supervisor, at the end of each shift |
| How people meet it | Work Room, Automations: the incoming supervisor reads the result |
| Reads from | The company's operations system: the shift log with its live permits, overrides in force, standing alarms, production and events, the permits and override registers they name, and the system's measure of each item, in one read |
| Changes | Saves a draft shift handover. Nothing was closed, removed or acknowledged: no permit, override or alarm was changed. |

## What it does

- Reads the shift log, every time, in one read: the shift log as held and what the system worked out.
- Gives one row for each live permit, override in force, standing alarm and event, and one for the production.
- Marks a permit still live after its end time, and an override expiring by the end of the next shift or overdue.
- Marks production exactly 5% under its target as within the tolerance, with the system's sentence that says so.
- Names an event recorded in the shift with no incident report.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: carried over, on target, past its end, expires next shift, overdue, unacknowledged, below target, no report, rules silent. It judges no rule again and works out no date or figure.
- Saves the shift handover as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the incoming supervisor, the handover rules are silent; for the incoming supervisor, items to act on at the start of the shift; for the incoming supervisor, everything carried over in order.

## What it does not do

- Close or extend a permit, remove an override or acknowledge an alarm.
- Close an action or raise an incident report.
- Say that an item can wait or that the installation is safe.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the operations system's fields and sentences.
- The company's operations system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft installation shift handover. For the incoming supervisor. No permit is closed.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Installation Shift Handover".
- **The form.** One field, "Shift log": the shift log's id, for example SHL-1301.
- **What else starts it.** Nothing else: it is started by hand for one shift log.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `SHL-1301`: everything carried over in order, production exactly 5% under. Proposal: for the incoming supervisor, everything carried over in order.
- `SHL-1302`: a permit past its end, an inhibit expiring next shift and an alarm not acknowledged. Proposal: for the incoming supervisor, items to act on at the start of the shift.
- `SHL-1303`: an overdue bypass, production below target and an event with no report. Proposal: for the incoming supervisor, items to act on at the start of the shift.
- `SHL-1304`: a shift with no production target. Proposal: for the incoming supervisor, the handover rules are silent.
- `SHL-1399`: the system holds no such shift log. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The incoming supervisor decides what is done about each item, and what is done where no production target is recorded. The agent decides nothing and changes nothing.
