# Theatre List Readiness Check

For each theatre list of the next day, checks every case against the theatre readiness rules TR-1 to TR-3, one row for each case, so that the theatre manager sees at once which case is not ready: a consent form for the procedure signed by the patient, a pre-assessment that found the patient fit for the procedure no more than 84 days before the day of the list, and every item of equipment the case lists confirmed by the theatre store. Each case is marked ready, not ready or cannot tell, with the sentence of the organisation's inpatient system. It moves, cancels and books nothing; the theatre manager decides whether a case stays on the list.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each day at 14:00, once for each theatre list of the next day, or the theatre coordinator by hand |
| How people meet it | A readiness check in Work Room, Automations |
| Reads from | The organisation's inpatient system: the theatre list with each case, the consent form, the pre-assessment, the equipment listed and the theatre store's confirmations, and the system's measure of each rule for each case, in one read |
| Changes | Saves a draft check. The draft moves, cancels and books nothing |

## What it does

- Reads the theatre list, every time. One read gives the list as received and what the system worked out: a heading sentence and one row for each case with a standing and a sentence that gives each rule with its standing and record.
- Writes one row for each case, in the order of the list, with the system's sentence and its standing as the mark: ready, not ready or cannot tell. It judges no case again and works out no figure or date.
- Marks a pre-assessment exactly 84 days before the day of the list as met, with the system's sentence that says so.
- Counts a consent form only when it is signed: a form printed and not signed does not meet TR-1.
- Where a case does not say what equipment it needs, marks it cannot tell and names no equipment of its own.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line for the theatre manager: every case ready; a case not ready; or a case the records cannot settle.

## What it does not do

- Move, cancel or book a case, change the order of a list, or order equipment.
- Give clinical advice or judge whether a patient is fit for surgery.
- Name equipment, a cause or a fault that no record gives.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the inpatient system's fields and sentences.
- The organisation's inpatient system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft theatre list readiness check. For the theatre manager. Not issued.", a five-column table (# , Case, What the records show, Source, Mark) with one row for each case, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Theatre List Readiness Check".
- **The form.** One field, "Theatre list": the list's id.
- **What else starts it.** A clock, each day at 14:00, once for each theatre list of the next day.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated organisation at its starting data, started with `HEALTH_TODAY=2026-11-30`. Every list is for 1 Dec 2026.

- `THL-4101`: Theatre 1, three cases, every case ready; case 1's pre-assessment is exactly 84 days before the list, which meets the rule. Proposal: every case ready.
- `THL-4102`: case 2's consent form is printed and not signed. Proposal: a case not ready.
- `THL-4103`: case 2's pre-assessment is 85 days before the list. Proposal: a case not ready.
- `THL-4104`: case 1's hip implant set is not confirmed by the theatre store; the store's note says it is on order. Proposal: a case not ready.
- `THL-4105`: case 1 does not say what equipment it needs. Proposal: a case the records cannot settle.
- `THL-4199`: the system holds no such list. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated organisation is made up.

## Where it stops for a person

The theatre manager decides whether a case that is not ready stays on the list, and how a case the records cannot settle is dealt with. The agent decides nothing, gives no clinical advice and changes nothing.
