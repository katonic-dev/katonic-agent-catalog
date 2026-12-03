# Medication Reconciliation Check

For an admission's medicines reconciliation, sets each medicine the patient took before admission against the current inpatient chart, one row for each medicine, by the reconciliation rules MR-1 to MR-4, so that the ward pharmacist sees at once what differs: the same dose and how often; stopped, changed or started in hospital with a prescriber's reason; a difference with no reason recorded; or an entry of the admission list with no dose, which cannot be compared. It prescribes nothing and changes no chart; the pharmacist resolves each difference with the prescriber.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | A call from the pharmacy system when an admission's list of medicines is recorded, or the ward pharmacist by hand |
| How people meet it | A reconciliation check in Work Room, Automations |
| Reads from | The organisation's inpatient system: the admission list with its source, the chart, each change a prescriber recorded, and the system's measure of each medicine, in one read |
| Changes | Saves a draft check. The draft prescribes nothing and changes no chart |

## What it does

- Reads the reconciliation, every time, in one read.
- Writes one row for each medicine, the admission list in its order and then the medicines only on the chart, with the system's sentence and its standing as the mark: same, explained, difference or cannot tell.
- Counts a change as explained only where a prescriber recorded it with a reason, and quotes the reason whole.
- Where two doses differ with no reason recorded, shows both and chooses neither.
- Where an entry of the admission list has no dose, says the two cannot be compared and gives no dose of its own.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line for the pharmacist: no difference to resolve; differences to resolve; or a medicine the records cannot settle.

## What it does not do

- Prescribe, stop or start a medicine, choose a dose or change a chart.
- Give clinical advice or say whether a medicine should be given.

## What you set up

- No model: the workflow has no model step.
- The organisation's inpatient system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`instructions.md`](instructions.md) sets the reply's shape: a "Summary" whose last line starts "Saved:", the heading "Draft medication reconciliation check. For the pharmacist. Not issued.", a five-column table (#, Medicine, What the records show, Source, Mark), and a last line that starts "Proposal:".

- **The form.** One field, "Medicines reconciliation": the reconciliation's id.
- **No approval step.** The run saves a draft and changes nothing else.

## Try it

Against the simulated organisation, started with `HEALTH_TODAY=2026-11-30`. No medicine named here is real.

- `MRC-5101`: PAT-1102 on Kestrel Ward; Halprenol and the Duravent inhaler the same, Tessalin stopped and Clorvane started, each with a prescriber's reason. Proposal: no difference to resolve.
- `MRC-5102`: Mivotrane brought in by the patient and left off the chart with no reason. Proposal: differences to resolve.
- `MRC-5103`: Ostrevan 2.5 mg on the practice record and 5 mg on the chart, no reason recorded. Proposal: differences to resolve.
- `MRC-5104`: Corvalex given by the patient with no dose. Proposal: a medicine the records cannot settle.
- `MRC-5199`: the system holds no such reconciliation. The run ends at the read with the system's own words, and nothing is saved.

## Where it stops for a person

The pharmacist resolves each difference with the prescriber and confirms each medicine the records cannot settle. The agent decides nothing, gives no clinical advice and changes nothing.
