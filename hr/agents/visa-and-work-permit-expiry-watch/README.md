# Visa and Work Permit Expiry Watch

Each week, lists every work permit and visa that expires in the next 90 days, or has expired, against the permit rules WP-1 to WP-5, with the days to the expiry, the kind's renewal lead time and the latest date to apply, as the company's people system works them out, so that the HR officer starts each renewal in time. A permit with no expiry date, or of a kind with no lead time, is named as one that cannot be told, and a note withheld as holding personal details takes a row of its own. It applies for no renewal and changes no record.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each Monday at 07:30, from that day, or the HR officer, for a date or for one employee |
| How people meet it | Work Room, Automations |
| Reads from | The company's people system: each work permit and visa with the employee, the kind and its renewal lead time, the expiry date and any renewal applied for, and the system's measure of each permit rule, in one read. A permit's number and the holder's nationality are not held |
| Changes | Saves a draft watch for the date. The draft applies for no renewal and changes no record |

## What it does

- Reads the permits, every time. One read gives every permit of the scope as held and what the system worked out: the days to each expiry, the latest date to apply, one row for each finding with a standing and a sentence, the summary and the proposal.
- Writes one row for each row the system gives, with the system's sentence and its standing as the mark: expired, renewal late, renewal due, renewal applied, cannot tell, personal data point or none expiring. It judges no row again and counts no day.
- Lists a permit expiring on the 90th day and gives no row for one expiring on the 91st, as the system does.
- Quotes a renewal applied for with its date, and judges no outcome.
- Where the expiry date or the kind's lead time is not held, marks the row cannot tell and gives no date.
- Names a note withheld as holding personal details in a row of its own, marked personal data point, without saying or guessing what it holds.
- Saves the watch as a draft for the date and the scope, and says it was saved only if the system's reply says so.
- Ends with one proposal line: nothing expires in the next 90 days; an expired permit: right to work to settle now; late renewals to start now; permit records to complete; renewals to start by the dates shown; or renewals in hand.

## What it does not do

- Apply for a renewal, record one or change a permit record.
- Say whether an employee may go on working: the HR officer settles the right to work with the line manager.
- Read, ask for or give a permit's number, the holder's nationality, or any other protected trait.
- Work out a day or a date of its own, or mark a row by its own reading.
- Write the reply with a model. Code writes every row and every line from the people system's fields and sentences.

## What you set up

- The company's people system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The read already gives every permit and kind, so the workflow reads no single permit or rule apart.
- A tool approval policy that auto-approves `save_permit_expiry_watch`: it saves a draft only.

## Build it

This agent is a workflow of fixed steps with no model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. The reply keeps the shape [`instructions.md`](instructions.md) sets.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `30 Nov 2026`, or the field left empty: an expired permit, a late renewal, two renewals due (one expiring on the 90th day), a renewal applied for, two permits that cannot be told and a note withheld; a permit expiring on the 91st day takes no row. Proposal: an expired permit: right to work to settle now.
- `EMP-3027`: a residence visa expiring in 2028. Proposal: nothing expires in the next 90 days.
- `EMP-3029`: a residence visa expiring 10 Feb 2027, apply by 27 Dec 2026. Proposal: renewals to start by the dates shown.
- `EMP-3209`: a seasonal work permit, a kind with no lead time held. Proposal: permit records to complete.
- `1 Oct 2026`: before the company date. The run ends with the system's sentence, and nothing is saved.
- `EMP-4299`: an employee the register does not hold. The run ends with the system's own words.

Everyone and everything in the simulated company is simulated.

## Where it stops for a person

The HR officer starts each renewal and settles the right to work of an employee whose permit has expired, with the line manager, and completes a record that cannot be told. The agent decides nothing, judges no one and changes nothing.
