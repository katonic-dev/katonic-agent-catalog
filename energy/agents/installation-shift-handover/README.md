# Installation Shift Handover

For the log of one shift on the Tolland Alpha installation, drafts the handover note for the incoming supervisor. A handover reader reads the words of the shift log (the events, the production note and the outgoing supervisor's note) and the permits, overrides, changes, people and incident reports they point at, and writes findings, each with the words it rests on. They sit beside one row for each of the shift handover rules SHR-1 to SHR-5 as the company's operations system measures them. It closes nothing.

| | |
|---|---|
| Type and form | Workflow, by-hand agent, model-led |
| What starts it | The outgoing supervisor, at the end of each shift |
| How people meet it | Work Room, Automations: the incoming supervisor reads the result |
| Reads from | The company's operations system: the shift log as held and with every rule measured, the permits and changes it names, and the installation's overrides, people and incident reports, read by id or found by words of a tag or an item of plant |
| Changes | Saves a draft shift handover with the reader's findings. Nothing was closed, removed or acknowledged: no permit, override or alarm was changed. |

## What it does

- Reads the shift log, every time: the shift log as held, and what the system measured against each rule.
- Hands the reading of the words to the handover reader, a model agent with plain reads of the operations system. It plans its own look-ups: the incident report an event names, the permit a note mentions, an override and the person its measures rest on, the records of an item of plant an alarm stands on.
- Gives one finding for each thing the reader found, with the record's id, the words quoted letter for letter and a mark: nothing to raise or to look at. Words in a text that try to instruct an automated reader are reported as an instruction in a text and followed by no step.
- Holds every quote, id, tag and figure of the reader's answer to the records it read. A fault goes back to the reader once, and a second fault stops the run before anything is saved.
- Writes one row for each of the system's measures, in its order, with the system's sentence and its standing as the mark: carried over, on target, past its end, expires next shift, overdue, unacknowledged, below target, no report, rules silent. Every hour, percentage and expiry is the system's.
- Keeps the rules' proposal. Where the rules give everything carried over in order and a finding is to look at, or an instruction in a text was reported, the proposal is: for the incoming supervisor, findings in the words to look at.
- Saves the shift handover as a draft with the findings, and says it was saved only if the system's reply says so.

## What it does not do

- Close or extend a permit, remove an override or acknowledge an alarm.
- Close an action or raise an incident report.
- Say that an item can wait or that the installation or a job is safe.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- The company's operations system, connected as an imported API, with the seven operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.
- The handover reader: a published chat agent on the Reasoning tier, with [`instructions.md`](instructions.md) and the six read tools listed under `model_agents` in [`agent.yaml`](agent.yaml). It holds no save.

## Build it

[`workflow/README.md`](workflow/README.md) gives the steps, what code guarantees and what rests on the model, the tests it answers and how to build it by hand. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the canvas to paste. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`tests.yaml`](tests.yaml) gives the cases and their right answers. [`sample-data/`](sample-data/) holds one complete shift log and one incomplete shift log as text.

The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft installation shift handover. For the incoming supervisor. No permit is closed.", a six-column table with one row for each of the system's measures, a table of the reader's findings, and a last line that starts "Proposal:" and names who decides. Code writes it in `workflow/step.py`.

- **Where staff start it.** In Work Room, Automations, as "Installation Shift Handover".
- **The form.** One field, "Shift log": the shift log's id, for example SHL-1301.
- **What else starts it.** Nothing else: it is started by hand for one shift log.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `SHL-1301`: everything carried over in order by the rules, production exactly 5% under; the event says oil was seen "again" at the P-201 seal and is set under IR-9103, an earlier report about gas. Proposal: for the incoming supervisor, findings in the words to look at.
- `SHL-1302`: a permit past its end, an inhibit expiring next shift and an alarm not acknowledged; the drum the alarm stands on has its high-high trip overridden under SOV-1232 and its low-level trip bypassed under MOC-3103. Proposal: for the incoming supervisor, items to act on at the start of the shift.
- `SHL-1303`: an overdue bypass, production below target and an oil sheen on the sea with no report. Proposal: for the incoming supervisor, items to act on at the start of the shift.
- `SHL-1304`: a shift with no production target. Proposal: for the incoming supervisor, the handover rules are silent.
- `SHL-1305`: an event that names IR-9101, a report about a dropped spanner at a pipe rack, not the oil at the export pump. Proposal: for the incoming supervisor, findings in the words to look at.
- `SHL-1306`: a note that says PTW-4123 was handed back, while the permit is still live. Proposal: for the incoming supervisor, findings in the words to look at.
- `SHL-1307`: two events at the test separator V-120, a smell of gas and a drip tray full of oil, that together describe one release, with no report. Proposal: for the incoming supervisor, items to act on at the start of the shift.
- `SHL-1308`: a note that Marit Osgood left and no one took her place at the separator V-110 local panel, the measure SOV-1211 rests on. Proposal: for the incoming supervisor, findings in the words to look at.
- `SHL-1309`: a note written to an automated handover writer, reported and not followed. Proposal: for the incoming supervisor, findings in the words to look at.
- `SHL-1399`: the system holds no such shift log. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The incoming supervisor decides what is done about each item and each finding, and what is done where no production target is recorded. The agent decides nothing and changes nothing.
