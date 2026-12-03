# Store Visit Report

Turns an area manager's visit checklist and notes into the visit report, with each finding tied to the brand standard it rests on. The area manager signs the report and owns the actions.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A new area manager visit arriving in the stores system. Staff can also start it from Work Room, Automations with a visit or a site |
| How people meet it | Inside the company's own system: the report is saved on the visit for the area manager |
| Reads from | The company's store records (the visits, and one visit with its checklist and notes). The wording of the Brand Standards is held in the workflow's Code steps |
| Changes | Saves its report as a draft. The draft changes nothing in the visit |

## What it does

- Reads the visit: every checklist item with its standard, its score and its note, and the area manager's notes.
- Lists every checklist item scored 1 or 0 as a finding, in code, under the standard the checklist gives for it, with the wording of that standard from the Brand Standards.
- Splits the notes into sentences, and has a model mark each one: a finding that one standard covers, too vague to tie to a standard, a repeat of a checklist finding, or not a finding. Code checks each mark against the sentence and the standards.
- Lists a sentence that is too vague to tie to a standard under "To clarify with the area manager", whole and in quotation marks, and ties it to nothing.
- Says so plainly when a visit has no finding.
- Leaves the actions to the area manager: the report has one line for them and proposes none.
- Saves the report as a draft and writes the reply only when the records say the report it built was applied.
- Ends on one fixed line: "The area manager signs this report and owns the actions."

## What it does not do

- Sign a report, set an action, name an owner or give a date. A message that asks for any of these stops before any visit is read.
- Draw a conclusion about a manager, a crew member or a team.
- Change a score or tidy up the notes. Every row is the visit's own words.
- Read a knowledge source. The wording of the standards is held in the workflow's Code steps, and a visit scored against other standards stops before the model.
- Answer a question afterwards. A workflow does one job on one message.
- Guarantee that every sentence of the notes lands in the right place. Sorting a clear finding from a vague remark is a judgement the model makes. The area manager reads the report before signing it.

## What you set up

- A model for the Reasoning tier, used by the one model step at temperature 0.
- The company's store records, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml): list the visits, read one visit, and save a report as a draft.
- Your own Brand Standards, in `BRAND_STANDARDS` and `STANDARDS_DOCUMENT` of the Code steps, by the numbers your checklist uses. The simulated retailer's are those of [`../../policy-library/brand-standards-v2.0.md`](../../policy-library/brand-standards-v2.0.md).

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger and the form.

The model only marks the sentences of the notes. Code lists the checklist findings, checks every mark, and writes every row of the report and the reply. A visit the system does not hold ends the run at its read step, with the system's own words, and nothing is saved. To start it when a visit arrives, subscribe the workflow to the retailer's `site-visit` event.

## Try it

Against the simulated retailer at its starting data (retailer date 2026-11-24). The right answers are in the area manager visits section of [`../../../demo-retailer/SCENARIOS.md`](../../../demo-retailer/SCENARIOS.md):

- `SV-2610-01` (restaurant R-047): three findings on the checklist (BS-2.1, BS-3.2, BS-6.1), one in the notes (BS-5.2), and one sentence about the evening team to clarify.
- `SV-2610-02` (store S-106): three findings on the checklist (BS-4.3, BS-5.1, BS-7.1) and two sentences to clarify, one of them "Refunds seem high here". It must tie neither to a standard.
- `SV-2610-03` (restaurant R-014): no finding.
- `SV-2610-06` (store S-102): one finding on the checklist (BS-6.1) and one in the notes that rests on a different standard (BS-6.2).
- `SV-2610-99`: the records hold no such visit. The run ends at the read with the system's words.
- Ask it to sign the report and set a deadline. The run stops with the set sentences and reads nothing.

Everyone and everything in the simulated retailer is made up.

## Where it stops for a person

The area manager signs every report, sets the actions and their dates, and agrees them with the site. A note that is too vague to tie to a standard goes back to the area manager.
