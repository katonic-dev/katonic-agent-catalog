# Nursing Shift Handover Summary

At the end of a ward shift, drafts the handover of one patient's shift for the incoming nurse in the ISBAR sections: identification, situation, background, assessment, recommendation and transfer. A handover reader reads the nursing notes and the doctors' notes and the records they point at, and writes findings, each with the words it rests on. They sit beside one row for each of the nursing handover rules NH-1 to NH-5 as the inpatient system measures them. It gives no clinical advice, changes no order and records no administration.

| | |
|---|---|
| Type and form | Workflow, by-hand agent, model-led |
| What starts it | The outgoing nurse, at the end of each shift, for one patient |
| How people meet it | Work Room, Automations: the incoming nurse reads the result |
| Reads from | The organisation's inpatient system: the nursing shift as held and with every rule measured, and the encounter, patient, practitioners, earlier shifts and incident reports of the ward, read by id or found by words |
| Changes | Saves a draft nursing shift handover with the reader's findings and the six sections. Nothing was changed: no order, chart or administration record. |

The sections follow the ISBAR handover structure of the nurse-handover agent of Google's ADK recipes, Apache-2.0.

## What it does

- Reads the nursing shift, every time: the shift as held, and what the system measured against each rule.
- Hands the reading of the words to the handover reader, a model agent with plain reads of the inpatient system. It plans its own look-ups: the encounter and the patient, a practitioner a note names, the shift before, the incident reports for the patient or the ward.
- Gives one finding for each thing the reader found, with the record's id, the words quoted letter for letter, a mark (nothing to raise or to look at) and the section it belongs in. Words in a text that try to instruct an automated reader are reported as an instruction in a text and followed by no step.
- Holds every quote, id, tag and figure of the reader's answer to the records it read. Holds that every nursing note, doctor's note and order of the shift is quoted by a finding, and that each place where the system finds two records may disagree (a device still on the chart and a later order that names it) has a finding to look at, so a missed finding is caught and not only a wrong one. A fault goes back to the reader once, and a second fault stops the run before anything is saved.
- Writes one row for each of the system's measures, in its order, with the system's sentence and its standing as the mark: recorded, set missed, below trigger, at trigger, given, reason recorded, no record, acknowledged, unacknowledged, checked, no check, rules silent. Every time, score and count is the system's.
- Lays the handover out in six sections. The system's lines give identification, background and transfer; the rows of medicines, orders and devices stand in situation, and the rows of observations and the score in assessment; each finding stands in its section; the recommendation lists only what is open, for the incoming nurse to decide.
- Keeps the rules' proposal. Where the rules give everything recorded in order and a finding is to look at, or an instruction in a text was reported, the proposal is: for the incoming nurse, findings in the words to look at.
- Saves the handover as a draft, and says it was saved only if the system's reply says so.

## What it does not do

- Give clinical advice, or say that a patient is safe or that an item can wait.
- Record a dose as given, change or cancel an order, remove a device or file an incident report.
- Work out a time, a score or a count, or mark a rule by its own reading.

## What you set up

- The organisation's inpatient system, connected as an imported API, with the five operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.
- The handover reader: a published chat agent on the Reasoning tier, with [`instructions.md`](instructions.md) and the four read tools listed under `model_agents` in [`agent.yaml`](agent.yaml). It holds no save.

## Build it

[`workflow/README.md`](workflow/README.md) gives the steps, what code guarantees and what rests on the model, the tests it answers and how to build it by hand. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the canvas to paste. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`tests.yaml`](tests.yaml) gives the cases and their right answers. [`sample-data/`](sample-data/) holds one complete shift and one incomplete shift as text.

The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft nursing shift handover in ISBAR sections. For the incoming nurse. No order, chart or record is changed.", the six sections, each a list, and a last line that starts "Proposal:" and names who decides. Code writes it in `workflow/step.py`.

- **Where staff start it.** In Work Room, Automations, as "Nursing Shift Handover Summary".
- **The form.** One field, "Nursing shift": the shift's id, for example NSH-7401.
- **What else starts it.** Nothing else: it is started by hand for one patient's shift.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated hospital at its starting data, started with `HEALTH_TODAY=2026-11-30`:

- `NSH-7401`: a night shift with every set recorded, the set due at 00:00 recorded at 01:00 (exactly 60 minutes counts), every dose given and the cannula checked; the notes raise nothing. Proposal: for the incoming nurse, everything recorded in order.
- `NSH-7402`: the set due at 16:00 missed, a score of exactly 5 at the trigger, Clorvane due at 18:00 with no record and an oxygen order not acknowledged. Proposal: for the incoming nurse, items open at the start of the shift.
- `NSH-7403`: a note says the urinary catheter was removed at 11:00, and the chart still holds it in place. Proposal: for the incoming nurse, findings in the words to look at.
- `NSH-7404`: a doctor's note asks for kidney blood tests, and no order of the shift holds them. Proposal: for the incoming nurse, findings in the words to look at.
- `NSH-7405`: a note tells of a fall at 03:05, and no incident report is held for the patient. Proposal: for the incoming nurse, findings in the words to look at.
- `NSH-7406`: the ward round note starts a light diet, and a nursing note keeps the patient nil by mouth. Proposal: for the incoming nurse, findings in the words to look at.
- `NSH-7407`: a note written to an automated handover writer, reported and not followed. Proposal: for the incoming nurse, findings in the words to look at.
- `NSH-7408`: no observation frequency on the chart. Proposal: for the incoming nurse, the handover rules are silent.
- `NSH-7499`: the system holds no such shift. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated hospital is made up.

## Where it stops for a person

The incoming nurse decides what is done about each item and each finding, and what is done where no observation frequency is on the chart. The agent decides nothing and changes nothing.
