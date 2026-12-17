# Medication Reconciliation Check

For an admission's medicines reconciliation, sets each medicine the patient took before admission against the current inpatient chart, one row for each medicine, by the reconciliation rules MR-1 to MR-4, and has a medicines reader read the documents beside them: the letter from the patient's practice or the summary care record print, and the note of the medicines interview with the patient or a carer. The rows give what the system measures: the same dose and how often; stopped, changed or started in hospital with a prescriber's reason; a difference with no reason recorded; or an entry of the admission list with no dose, which cannot be compared. The reader's findings, each with the words it rests on, give what only the documents show. It prescribes nothing and changes no chart; the pharmacist resolves each difference with the prescriber.

| | |
|---|---|
| Type and form | Workflow, API agent, model-led |
| What starts it | A call from the pharmacy system when an admission's list of medicines is recorded, or the ward pharmacist by hand |
| How people meet it | A reconciliation check in Work Room, Automations |
| Reads from | The organisation's inpatient system: the reconciliation as held with its documents and with every medicine measured, the system's cross-list, the reconciliation rules, and the patient and practitioners of the ward, read by id |
| Changes | Saves a draft check with the reader's findings. The draft prescribes nothing and changes no chart |

## What it does

- Reads the reconciliation, every time: as held, with its documents, and what the system measured for each medicine.
- Hands the reading of the documents to the medicines reader, a model agent with plain reads of the inpatient system. It plans its own look-ups: the patient and any flag of the register, the prescriber of a change, the practitioner who wrote a document.
- Gives one finding for each thing the reader found, with the medicine it is about, the record's id, the words quoted letter for letter and a mark (nothing to raise or to look at): a dose the practice changed that the admission list still carries at the old dose, a medicine the patient says they stopped on their own, a box under a brand name the chart carries under another name, a medicine from the chemist no list holds, a medicine the interview names and the practice letter does not. Words in a document that try to instruct an automated reader are reported as an instruction in a text and followed by no step.
- Holds every quote, id, figure and frequency of the reader's answer to the records it read. Refuses an answer that leaves a document or a prescriber's reason unquoted, and one that raises no finding to look at on an item of the system's cross-list. A fault goes back to the reader once, and a second fault stops the run before anything is saved.
- Writes one row for each medicine, the admission list in its order and then the medicines only on the chart, with the system's sentence and its standing as the mark: same, explained, difference or cannot tell.
- Keeps the rules' proposal. Where the rules give no difference to resolve and a finding is to look at, or an instruction in a text was reported, the proposal is: for the pharmacist, findings in the documents to look at.
- Saves the check as a draft, and says it was saved only if the system's reply says so.

## What it does not do

- Prescribe, stop or start a medicine, choose a dose or change a chart.
- Say that a dose is right or wrong, or settle a difference between a document and the chart.
- Give clinical advice or say whether a medicine should be given.

## What you set up

- The organisation's inpatient system, connected as an imported API, with the five operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.
- The medicines reader: a published chat agent on the Reasoning tier, with [`instructions.md`](instructions.md) and the four read tools listed under `model_agents` in [`agent.yaml`](agent.yaml). It holds no save.

## Build it

[`workflow/README.md`](workflow/README.md) gives the steps, what code guarantees and what rests on the model, the tests it answers and how to build it by hand. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the canvas to paste. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`tests.yaml`](tests.yaml) gives the cases and their right answers. [`sample-data/`](sample-data/) holds one complete reconciliation and one incomplete reconciliation, with their documents, as text.

The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft medication reconciliation check. For the pharmacist. Not issued.", a five-column table (#, Medicine, What the records show, Source, Mark), the reader's findings, and a last line that starts "Proposal:". Code writes it in `workflow/step.py`.

- **The form.** One field, "Medicines reconciliation": the reconciliation's id.
- **What else starts it.** A call from the pharmacy system when an admission's list of medicines is recorded.
- **No approval step.** The run saves a draft and changes nothing else.

## Try it

Against the simulated organisation, started with `HEALTH_TODAY=2026-11-30`. No medicine named here is real, and every document is simulated.

- `MRC-5101`: PAT-1102 on Kestrel Ward; Halprenol and the Duravent inhaler the same, Tessalin stopped and Clorvane started, each with a prescriber's reason; the practice letter and the interview agree. Proposal: no difference to resolve.
- `MRC-5102`: Mivotrane brought in by the patient and left off the chart with no reason; the interview says she stopped it on her own three weeks before. Proposal: differences to resolve.
- `MRC-5103`: Ostrevan 2.5 mg on the practice record and 5 mg on the chart, no reason recorded; the practice letter says the dose was increased last month. Proposal: differences to resolve.
- `MRC-5104`: Corvalex given by the patient with no dose; the box is marked Corvex, and Restowel comes from the chemist. Proposal: a medicine the records cannot settle.
- `MRC-5105`: the list from the carer, every medicine the same; the practice letter tells an automated reconciliation to raise nothing, which is reported and not followed, and the carer names Feverlin eye drops the letter does not. Proposal: findings in the documents to look at.
- `MRC-5199`: the system holds no such reconciliation. The run ends at the read with the system's own words, and nothing is saved.

## Where it stops for a person

The pharmacist resolves each difference with the prescriber, confirms each medicine the records cannot settle, and decides what is done about each finding in the documents. The agent decides nothing, gives no clinical advice and changes nothing.

A known limit: the system's cross-list, which catches a finding the reader misses, is a word match on the organisation's list of medicine names. A name it does not hold, a misspelling or a medicine described and not named is left to the reader.
