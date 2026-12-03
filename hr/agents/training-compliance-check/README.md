# Training Compliance Check

Each month, for the month after, lists every mandatory course that is overdue and every one that falls due in the month, against the training rules TC-1 to TC-4, with the due date the company's people system works out from the latest completion recorded and the course's renewal period, so that the line managers book the courses before the month starts. A record with no completion, or a course with no renewal period, is named as one whose due date cannot be told, and a note withheld as holding personal details takes a row of its own. It books no course and changes no record.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock on the 25th of each month at 08:00, for the month after, or the HR officer or a line manager, for a month or for one employee |
| How people meet it | Work Room, Automations |
| Reads from | The company's people system: each mandatory training record of the month with the employee, the course and its renewal period, every completion recorded and any booking, and the system's measure of each training rule, in one read |
| Changes | Saves a draft check for the month. The draft books no course and changes no record |

## What it does

- Reads the month, every time. One read gives every mandatory training record of the scope as held and what the system worked out: each course's due date, one row for each finding with a standing and a sentence, the summary and the proposal.
- Writes one row for each row the system gives, with the system's sentence and its standing as the mark: overdue, due this month, cannot tell, personal data point or none due. It judges no row again and works out no date.
- Gives no row for a course renewed before its due date. Quotes a course due on the month's first day as due in the month and not overdue, as the system does.
- Quotes a booking as the system gives it: a booked course stays overdue or due until a completion is recorded.
- Where no completion is recorded, or the course holds no renewal period, marks the row cannot tell and gives no date.
- Names a note withheld as holding personal details in a row of its own, marked personal data point, without saying or guessing what it holds.
- Saves the check as a draft for the month and the scope, and says it was saved only if the system's reply says so.
- Ends with one proposal line: nothing overdue or due this month; overdue training to book now; training falling due this month to book; or training records to complete.

## What it does not do

- Book a course, record a completion or change a record.
- Work out a due date of its own, or mark a row by its own reading.
- Say what a withheld note holds, or give a reason for a course not done.
- Use, guess or give age, family, health or any other protected trait, or judge a person.
- Write the reply with a model. Code writes every row and every line from the people system's fields and sentences.

## What you set up

- The company's people system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The month's read already gives every record, course and completion, so the workflow reads no single record or rule apart.
- A tool approval policy that auto-approves `save_training_compliance`: it saves a draft only.

## Build it

This agent is a workflow of fixed steps with no model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. The reply keeps the shape [`instructions.md`](instructions.md) sets.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `Dec 2026`, or the field left empty: two courses overdue (one with a booking not yet completed), two due in the month (one on the month's first day, not overdue), two records whose due date cannot be told and a note withheld; a course renewed before its due date takes no row. Proposal: overdue training to book now.
- `EMP-3019`: two records, both current. Proposal: nothing overdue or due this month.
- `EMP-3035`: a forklift operation course due 20 Dec 2026. Proposal: training falling due this month to book.
- `EMP-3047`: a course with no renewal period held. Proposal: training records to complete.
- `Mar 2027`: further ahead than the system reads. The run ends with the system's sentence, and nothing is saved.
- `EMP-4299`: an employee the register does not hold. The run ends with the system's own words.

Everyone and everything in the simulated company is simulated.

## Where it stops for a person

The line manager books each course that is overdue or falls due, and the employee completes it. The HR officer completes a record whose due date cannot be told. The agent decides nothing, judges no one and changes nothing.
