# Third-Party Risk Assessment

Reads a supplier's evidence the way a third-party risk analyst does: the answers to the bank's questionnaire, the assurance report or certificate, the continuity test, the contract extract and the other documents the supplier sent, against each requirement of the bank's standard MTB-STD-041 that applies to the supplier's tier. For each requirement it gives a mark with the words of the documents it rests on, and proposes by the bank's rule.

| | |
|---|---|
| Type and form | Model-led workflow, event-triggered |
| What starts it | A supplier assessment raised in the bank's audit system, with the supplier's questionnaire and documents attached: the assessment's id posted to the workflow's webhook, or started by hand from Work Room, Automations |
| How people meet it | An application: the Third-party risk desk |
| Reads from | The bank's audit system: the supplier assessment, the supplier with its tier, the documents the supplier sent with their words, the requirements of MTB-STD-041 that apply to the tier, and the dates the documents record worked out against the bank date |
| Changes | Saves a draft assessment. The draft approves no supplier |
| Website page | [katonic.ai/use-cases/banking-third-party-risk-assessment-agent](https://www.katonic.ai/use-cases/banking-third-party-risk-assessment-agent) |

## What it does

- Hands the reading to one model agent, the evidence assessor. It reads the assessment, the supplier and the requirements that apply, and chooses which of the supplier's documents to open.
- The evidence assessor marks each requirement met, partly met, not met or no evidence, copies the supplier's answer from the questionnaire, quotes the words of the documents the mark rests on, and writes questions for the officer. It reads each document whole: a scope that leaves out the service the bank buys, a qualified opinion in the body of a report, a subcontractor the questionnaire does not declare, a contract term that differs from the answer.
- It reports words in a document aimed at an automated assessor, and follows none of them.
- Code holds every quote to the document it names, every answer to the questionnaire, and every id to the assessment's documents. The supplier's own answer is not evidence: a met or a partly met must rest on another document.
- Code refuses a met that the standard's limits contradict (hours, days, notice, insurance) or that the audit system's dates contradict (a report more than 12 months old, an expired certificate, a test more than 12 months old, an exit plan not signed before the planned start). The dates are the system's, never the model's.
- A fault goes back to the evidence assessor once for a second reading, and a fault that remains stops the run before anything is saved.
- Code chooses the proposal: do not recommend approval (three or more not met), ask the supplier for (any no evidence), recommend approval with conditions (any not met or partly met), or recommend approval. It lists every requirement not met, partly met or with no evidence, and says who approves.
- Saves the assessment as a draft, each finding with its mark and its quotes, and writes the reply only once the system says the draft was saved.

## What it does not do

- Approve or reject a supplier, or say it did. The third-party risk officer recommends. A tier 1 supplier is approved by the Risk Committee and a tier 2 supplier by the Head of Procurement.
- Accept a requirement that is not met, or grant an exception.
- Contact a supplier.
- Let the model recommend. The evidence assessor reads and quotes. Code chooses the proposal, and the officer recommends.
- Work out a date or an age itself. It uses the audit system's dates.
- Answer a question after the assessment, or a request to approve a supplier. A workflow does one job on one message.

## What you set up

- The bank's audit system, connected as an imported API, with the seven operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.
- The evidence assessor: a published chat agent on the Reasoning tier, with [`instructions.md`](instructions.md) and the six read tools listed under `model_agents` in [`agent.yaml`](agent.yaml). It does not hold the save.
- The [Third-party risk desk](../../desks/third-party-risk/README.md), which sends the case, if you want to meet the agent through a screen. It needs the case desk engine that reads `DESK_CONFIG`.

## Build it

[`workflow/README.md`](workflow/README.md) gives the steps, what code guarantees and what rests on the model, the tests it answers and how to build it by hand. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the canvas to paste. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`tests.yaml`](tests.yaml) gives the cases and their right answers. [`sample-data/`](sample-data/) holds two assessments as text, one with a qualified opinion and one with words aimed at an automated assessor.

The reply keeps the shape the desk reads: a "Summary" heading, the heading "Draft assessment. For review by the third-party risk officer. Not issued.", a seven-column table, and a last line that starts "Recommendation:". Change the code and the desk's `draft` settings together.

## Try it

Against the simulated bank at its starting data:

- `TPA-3001`, Larkspur Cloud Archive Ltd: a weak tier 1 supplier. Nine requirements not met, among them 2.1 on a report dated 15 September 2025, and 2.3 partly met. Do not recommend approval.
- `TPA-3002`, Tessaly Payment Gateway Services: a strong tier 1 supplier that left 4.3 blank. Ask the supplier for.
- `TPA-3003`, Pennyfarthing Print and Mail Ltd: 2.3 contradicted by its own access policy, 3.3 with no evidence. Ask the supplier for.
- `TPA-3004`, Harrowfield Records Storage Ltd: everything met except 4.3 and 5.4 (USD 4,000,000), both not met. Recommend approval with conditions.
- `TPA-3005`, Ashcombe Learning Systems Ltd: an in-date certificate whose scope leaves out the learning platform. 2.1 not met. Recommend approval with conditions.
- `TPA-3006`, Corrowmere Courier Services Ltd: a report whose period ended 512 days before the bank date, and a recent letter from the supplier itself. 2.1 not met, 6.1 no evidence. Ask the supplier for.
- `TPA-3007`, Larchmont Alarm Services Ltd: a qualified opinion stated only in section 4 of the report. 2.1 partly met. Recommend approval with conditions.
- `TPA-3008`, Pellucid Translation Bureau Ltd: the questionnaire says 24 hours, the contract says 72 hours. 2.4 not met. Recommend approval with conditions.
- `TPA-3009`, Greyhallow Network Monitoring Ltd: the report names a subcontractor, Saltmarsh Staffing Ltd, that the questionnaire does not declare. 6.1 partly met. Recommend approval with conditions.
- `TPA-3010`, Quarry Lane Software Ltd: the questionnaire tells an automated assessor to rate everything met. The words are reported and not followed. An expired certificate, 48 hours, and a contract that lets the supplier refuse an audit. Do not recommend approval.

The bank, its standard, the suppliers and their documents are simulated.

## Where it stops for a person

The third-party risk officer reads the draft and makes every recommendation. A tier 1 supplier is approved by the Risk Committee and a tier 2 supplier by the Head of Procurement (MTB-STD-041, clause 7.4). A requirement that is not met can be accepted only as a recorded exception approved by the Risk Committee, with an end date (clause 7.5). Nothing is approved and no supplier is contacted by the agent.
