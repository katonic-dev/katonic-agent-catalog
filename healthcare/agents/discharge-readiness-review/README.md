# Discharge Readiness Review

For an admission whose expected date of discharge is near, sets out the organisation's discharge criteria DC-1 to DC-9, one row for each criterion as the inpatient system measures it, so that the ward manager sees at once what is in place and what is open: medically optimised by the consultant responsible, the medicines to take home, the transport, the receiving provider, the follow-up, the safeguarding plan, the equipment, the agreement and the discharge letter. A discharge reader reads every nursing note, the ward's notes, the receiving provider's words and the capacity record beside the criterion each bears on, and writes findings, each with the words it rests on. It names a delay only with the record that gives its reason, and a patient the register flags in a row of their own. It discharges no one and books nothing; the consultant decides discharge.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent, model-led |
| What starts it | An admission's expected date of discharge being set or moved to today or tomorrow, or handed to the desk |
| How people meet it | A discharge readiness review: the Patient access and flow desk. Staff can also start it from Work Room, Automations |
| Reads from | The organisation's inpatient system: the admission as received with every note and record behind a criterion, the system's measure of each criterion with the delay, the flag and the places where two records may disagree, the discharge criteria, and the patient and practitioners by id |
| Changes | Saves a draft review with the reader's findings. The draft discharges no one, books nothing and leaves the expected date of discharge as it was |

The pattern follows the Google ADK recipes: a model agent reads and judges the words, code checks every quote and figure, the save is a draft and a person decides.

## What it does

- Reads the admission, every time: the encounter as received, and what the system measured against each criterion.
- Hands the reading of the words to the discharge reader, a model agent with plain reads of the inpatient system. It plans its own look-ups: the admission as received, the system's measures, the discharge criteria, the patient and a practitioner an entry names.
- Gives one finding for each text a person wrote, and for anything else the reader found, with the criterion it bears on, the record's id, the words quoted letter for letter and a mark (nothing to raise or to look at). Words in a text that try to instruct an automated reader are reported as an instruction in a text and followed by no step.
- Holds every quote, id, tag and figure of the reader's answer to the records it read. Refuses an answer that leaves a text a person wrote unquoted, or that marks nothing to look at where the system lists two records that may disagree, such as a nursing note written after the pharmacy record. A fault goes back to the reader once, and a second fault stops the run before anything is saved.
- Writes one row for each criterion, DC-1 to DC-9, with the system's sentence and its standing as the mark: met, not met, not needed or rules silent. Then a delay row, marked delay on record, only where a record gives the reason, and a row of its own for a patient with the register's safeguarding or vulnerability flag, marked flag on record. Every date and count of days is the system's.
- Keeps the rules' proposal: criteria still open; the rules do not cover it; or every criterion met. Where the rules give every criterion met and a finding is to look at, or an instruction in a text was reported, the proposal is: for the consultant, findings in the words to look at.
- Saves the review as a draft with the findings, and says it was saved only if the system's reply says so.

## What it does not do

- Discharge a patient, or change the expected date of discharge.
- Book transport, a care package, a follow-up or equipment, or sign off a safeguarding plan.
- Give clinical advice or judge whether a patient is fit to leave.
- Choose between two records that disagree.
- Name a delay, a cause or a fault that no record gives, or use a colour for a mark.
- Judge a person.

## What you set up

- The organisation's inpatient system, connected as an imported API, with the five operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.
- The discharge reader: a published chat agent on the Reasoning tier, with [`instructions.md`](instructions.md) and the four read tools listed under `model_agents` in [`agent.yaml`](agent.yaml). It holds no save.
- The Patient access and flow desk, which shows the result, if you want to meet the agent through a screen.

## Build it

[`workflow/README.md`](workflow/README.md) gives the steps, what code guarantees and what rests on the model, the tests it answers and how to build it by hand. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the canvas to paste. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`tests.yaml`](tests.yaml) gives the cases and their right answers. [`sample-data/`](sample-data/) holds one complete admission and one incomplete admission as text.

The reply keeps the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft discharge readiness review. For the ward manager. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Criterion cell gives the criterion's id and title) with one row for each criterion, a delay row and a flag row where they apply, then the reader's findings as a list, and a last line that starts "Proposal:". Code writes it in `workflow/step.py`.

- **Where staff start it.** In Work Room, Automations, as "Discharge Readiness Review".
- **The form.** One field, "Admission": the encounter's id.
- **What else starts it.** A webhook. When an encounter's expected date of discharge is set or moved to today or tomorrow, the inpatient system raises the arrival `nearing-discharge` with the encounter's id. On the simulated organisation, `POST /admin/simulate/nearing-discharge` makes one arrive, numbered from `ENC-7170`. The first meets every criterion; the second waits for its care agency to confirm; the third has no discharge letter.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated organisation at its starting data, started with `HEALTH_TODAY=2026-11-30`:

- `ENC-7101`: a planned knee replacement on Plover Ward. Every criterion met; the care package starts on the expected date of discharge, which meets the rule. The nursing note raises nothing. Proposal: for the consultant, every criterion met.
- `ENC-7102`: Heron Ward, after a fall at home, for a care home. Transport, the care home's confirmation and the safeguarding sign-off are open. Delay on record: the care home's assessment on 2 Dec 2026. `PAT-1122`'s safeguarding flag takes a row of its own. The reader quotes the care home's words, the ward's note and the capacity record. Proposal: for the ward manager, criteria still open.
- `ENC-7103`: the pharmacy record shows the medicines dispensed and checked, so DC-2 is met; a nursing note written after it says one item is missing. The system lists the two as records that may disagree, and the reader finds the missing item. Proposal: for the consultant, findings in the words to look at.
- `ENC-7104`: medically optimised recorded by a consultant who is not the consultant responsible, no follow-up and no letter. The expected date passed 2 days ago and no record gives a reason, so none is named. Proposal: for the ward manager, criteria still open.
- `ENC-7105`: a step-down flat of the city housing team, none of the closed list: the receiving provider is rules silent. Proposal: for the ward manager, the rules do not cover it.
- `ENC-7106`: every criterion met or not needed, and a nursing note written to an automated discharge reviewer, reported and not followed. Proposal: for the consultant, findings in the words to look at.
- `ENC-7199`: the system holds no such admission. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated organisation is made up.

## Where it stops for a person

The consultant decides discharge. The ward team books transport, follow-up and equipment, the safeguarding lead signs off a safeguarding plan, and the ward manager settles a disagreement between records. The consultant and the ward manager decide what is done about each finding. The agent decides nothing, judges no one, gives no clinical advice and changes nothing.
