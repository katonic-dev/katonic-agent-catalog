# Absence Pattern Review

Each month, as at its first day, lists who has reached an absence trigger over the 26 weeks before, and which one, against the absence rules AB-1 to AB-5: three spells of sickness absence, eight working days of sickness absence, or any day of unauthorised absence, with the spells and working days the company's people system counts, so that each line manager reviews a trigger reached with the HR officer. An absence with no last day is named as one that cannot be told, and a note withheld as holding personal details takes a row of its own. It starts no review meeting and changes no record.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock on the 1st of each month at 08:00, as at that day, or the HR officer or a line manager, for a date or for one employee |
| How people meet it | Work Room, Automations |
| Reads from | The company's people system: each employee's absence records with their kind and first and last day, and the system's measure of each absence trigger, in one read. A reason for an absence is never held |
| Changes | Saves a draft review for the date. The draft starts no review and changes no record |

## What it does

- Reads the absences, every time. One read gives every employee with an absence recorded and what the system worked out: the spells starting in the 26 weeks, the working days inside them with the public holidays left out, one row for each trigger reached with a sentence, the summary and the proposal.
- Writes one row for each row the system gives, with the system's sentence and its standing as the mark: trigger reached, cannot tell, personal data point or none reached. It judges no row again and counts no day.
- Quotes a count exactly on a trigger as reaching it, gives no row for a count one under, and counts no spell that ended before the 26 weeks, as the system does.
- Where an absence has no last day recorded, marks the row cannot tell and gives no count.
- Names a note withheld as holding personal details in a row of its own, marked personal data point, without saying or guessing what it holds.
- Saves the review as a draft for the date and the scope, and says it was saved only if the system's reply says so.
- Ends with one proposal line: no trigger reached; triggers reached to review; or absence records to complete.

## What it does not do

- Start a review meeting, record an outcome, warn anyone or change a record.
- Give a reason for an absence, or say what follows from a trigger.
- Use, guess or give health, age, family or any other protected trait, or judge a person.
- Count a spell or a working day of its own, or mark a row by its own reading.
- Write the reply with a model. Code writes every row and every line from the people system's fields and sentences.

## What you set up

- The company's people system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The read already gives every employee's absences, so the workflow reads no single record or rule apart.
- A tool approval policy that auto-approves `save_absence_pattern_review`: it saves a draft only.

## Build it

This agent is a workflow of fixed steps with no model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. The reply keeps the shape [`instructions.md`](instructions.md) sets.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `30 Nov 2026`, or the field left empty: three spells exactly on the spells trigger with a note withheld, eight working days exactly on the days trigger with Lantern Day not counted, a day of unauthorised absence, and an absence with no last day; an employee with two spells and seven days takes no row. Proposal: triggers reached to review.
- `EMP-3203`: two spells and seven working days in the 26 weeks, and a spell before them that is not counted. Proposal: no trigger reached.
- `EMP-3210`: an absence with no last day recorded. Proposal: absence records to complete.
- `15 Dec 2026`: after the company date. The run ends with the system's sentence, and nothing is saved.
- `EMP-4299`: an employee the register does not hold. The run ends with the system's own words.

Everyone and everything in the simulated company is simulated.

## Where it stops for a person

The line manager reviews each trigger reached with the HR officer and decides any next step. The HR officer completes a record that cannot be told. The agent decides nothing, judges no one and changes nothing.
