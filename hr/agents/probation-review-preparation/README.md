# Probation Review Preparation

Each working day, prepares a probation review whose review by date falls in the next ten working days, from the records and the probation rules PB-1 to PB-7, one row for each rule, so that the line manager comes to the review meeting with a complete picture: the probation end date and the review by date as the system works them out, whether the meeting is booked, the objectives with their latest ratings as recorded, the check-ins with their dates and ratings as recorded, the training completed, the absence shown only as approved leave or not, and any extension used. Approved leave is never a performance point: a check-in that cites a day of approved leave is a fairness point in a row of its own, and a note withheld as holding personal details is a personal data point. It gives no overall rating, suggests no outcome and ends or extends no probation.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | The clock each working day at 08:00, or the line manager or the HR team naming a probation review |
| How people meet it | A probation review: the Employee relations desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's people system: the reviews due in the next ten working days, and for one review the employee and the first day by each record, the objectives, the check-ins, any extension, the training, the approved leave as dates only and the system's measure of each rule, in one read |
| Changes | Saves a draft probation review preparation. The draft records no outcome and no extension |

## What it does

- Reads the probation review, every time. One read gives the review as held (the employee from the register, the first day by the signed contract where it differs, the grade table's probation length, the objectives, the check-ins, any extension, the training required, the approved leave in the probation as dates only, the meeting booked) and what the system worked out: the probation end date and the review by date under each record of the first day, the objectives against their last date, the check-ins against the minimum, the courses, the absence covered by approved leave, the extension, and a standing and a sentence for each rule.
- Run by the clock, lists the reviews due in the next ten working days and prepares the first one; it names the others as not prepared in that run.
- Writes one row for each rule the system measures, with the system's sentence and its standing as the mark. It judges no row again and counts no month, working day or check-in.
- Gives each objective's latest rating and each check-in's ratings as the line manager recorded them. It gives no overall rating.
- Marks check-ins exactly at the minimum, objectives recorded on their last date, a meeting on the review by date and an extension of exactly 3 months as meeting their rules.
- Gives absence only as working days covered by approved leave and not covered, never with a type or a reason, and never as a performance point. A check-in that cites a day of approved leave takes a row of its own, marked fairness point; the rating stands as recorded and the row gives no view.
- Where the register and the signed contract give a different first day, shows each date after its record and chooses neither.
- Where the rules hold nothing for the case, such as a long run of approved leave inside the probation, marks the row rules silent and moves no date from a guess.
- Names a note withheld as holding personal details in a row of its own, marked personal data point, without saying or guessing what it holds.
- Saves the preparation as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: ready for the review; points to complete before the review; the review is overdue; the records disagree; or the rules do not cover it.

## What it does not do

- Give an overall rating, score the employee, suggest an outcome or say whether the employee should pass.
- Record an outcome, end a probation, extend one or book a meeting.
- Give the reason for an absence or its type, or treat approved leave as a performance point.
- Use, guess or give age, sex, family, health or any other protected trait, or judge a person.
- Write the reply with a model. Code writes every row and every line from the people system's fields and sentences.

## What you set up

- The company's people system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The preparation read already gives the employee, the training, the approved leave and the extension, so the workflow reads neither the register nor the leave requests apart.
- A tool approval policy that auto-approves `save_probation_review_prep`: it saves a draft only.
- The Employee relations desk, which sends the review's id, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps with no model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. The reply keeps the shape [`instructions.md`](instructions.md) sets, which is the contract the desk reads.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `PRB-5701`: check-ins exactly at the minimum, three days of approved leave shown as approved leave and nothing more, the meeting booked. Proposal: ready for the review.
- `PRB-5702`: the meeting not booked, one check-in short, a course not recorded, and a check-in that cites two days of approved leave for an objective: a fairness point. Proposal: points to complete before the review.
- `PRB-5703`: the register and the signed contract give first days a week apart, so the end date and the review by date disagree. Proposal: the records disagree.
- `PRB-5704`: an extension of exactly 3 months already used, and the review by date passed with no outcome. Proposal: the review is overdue.
- `PRB-5705`: 25 working days of approved leave inside the probation, on which the rule is silent, and a note withheld. Proposal: the rules do not cover it.
- The message with no review named: the list of reviews due, PRB-5703 prepared, PRB-5701, PRB-5705 and PRB-5702 named as not prepared.
- `PRB-5799`: the system holds no such review. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is simulated.

## Where it stops for a person

The line manager reads the preparation, holds the review meeting, decides the outcome and settles a disagreement between two records with the HR team. The HR business partner agrees any extension. The agent decides nothing, rates no one, judges no one and changes nothing.
