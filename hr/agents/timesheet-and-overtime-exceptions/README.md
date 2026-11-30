# Timesheet and Overtime Exceptions

Each Monday, for the week before, sets out every exception on the week's closed time sheets against the time rules TO-1 to TO-7, one row for each exception, so that the line managers and payroll clear them before payroll: hours over the weekly limit, overtime not pre-approved, a late entry and an early exit beyond the grace period, each in a row of its own, a missing day, a rest between shifts that is too short, and the overtime to pay with its split at the threshold of the assignment's conditions, as the company's people system works it out. A time sheet and a second record that disagree, a roster the conditions say nothing on, and a note withheld as holding personal details each take a row of their own. It approves no overtime, corrects no time sheet and pays nothing.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each Monday at 07:00, for the week before, or the line manager or payroll |
| How people meet it | A week of time sheets: the Pay and time desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's people system: each closed time sheet of the week with the employee, the roster and its conditions, the times as entered and any second record, the base salary, the overtime approvals, the leave records and public holidays, and the system's measure of each time rule, in one read |
| Changes | Saves a draft review of the week's exceptions. The draft approves no overtime and changes no time sheet |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the week, every time. One read gives every closed time sheet of the week as entered and what the system worked out: each day's hours with the break applied, the week's hours against the limit, the overtime and the hours pre-approved, each late entry, early exit, missing day and rest, the overtime split at the threshold with the rate and the pay, one row for each exception with a standing and a sentence, the summary and the proposal.
- Writes one row for each row the system gives, with the system's sentence and its standing as the mark: exception, overtime to pay, disagree, rules silent, personal data point or no exception. It judges no row again and works out no hours, overtime, rate or pay.
- Gives no row for a start inside the grace period, a week of exactly 48 hours, a public holiday or a day a leave record covers. Quotes overtime exactly at the threshold as paid at 1.5, and hours on a public holiday at 2.0, as the system does.
- Keeps a late entry and an early exit in rows of their own, and gives no reason for either.
- Where a time sheet and a second record of a day's times, or a time sheet and a leave record, disagree, shows each account after its record and chooses neither.
- Where the conditions say nothing on a roster, such as a split shift, marks the row rules silent and gives no pay figure.
- Names a note withheld as holding personal details in a row of its own, marked personal data point, without saying or guessing what it holds.
- Saves the review as a draft for the week, and says it was saved only if the system's reply says so.
- Ends with one proposal line: no exceptions; exceptions to clear before payroll; overtime to pay as approved; the records disagree; or the rules do not cover it.

## What it does not do

- Approve overtime, correct a time sheet or pay anything.
- Work out hours, overtime, a rate, pay or a rest of its own, or mark a row by its own reading.
- Give a reason for a late entry, an early exit or a missing day, or say what a withheld note holds.
- Use, guess or give age, family, health or any other protected trait, or judge a person.
- Guarantee the same words on every run. The review is a draft for the line managers and payroll. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's people system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The week's read already gives every time sheet, the base salary, the approvals and the leave records, so the agent reads no single time sheet, payslip or rule apart.
- The Pay and time desk, which sends the week, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_time_sheet_exceptions` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft time sheet exceptions. For the line manager and payroll. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Employee cell is never a dash) with one row for each row the system gives, and a last line that starts "Proposal:".
5. The fifteen tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Timesheet and Overtime Exceptions (automation)".
- **The form.** One field, "Week, given by its Monday (leave empty for the latest week ended)", written as day, short month and year.
- **What a run does.** One work step hands the agent the message "Review time sheets for the week of" with that Monday. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A clock, each Monday at 07:00, leaving the week empty. The people system reads an empty week as the latest week ended, so the run reviews the week before.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each week test, the draft the company holds after each, one run with the week left empty, and one real start by the clock.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- The week of `23 Nov 2026`: a short rest after a night shift, hours over the limit with overtime not pre-approved, a late entry and an early exit in rows of their own with a note withheld, a missing day, a time sheet the depot's sign-out record disagrees with, and a split shift the conditions say nothing on; a start inside the grace period and overtime exactly at the threshold take no exception row. Proposal: exceptions to clear before payroll.
- The week of `16 Nov 2026`: Charter Day and sick leave days that are not missing days, a day a time sheet shows worked and a leave request shows as sick leave, and holiday hours paid at 2.0. Proposal: the records disagree.
- The week of `9 Nov 2026`: exactly 48 hours, with overtime pre-approved. Proposal: overtime to pay as approved.
- The week of `2 Nov 2026`: three time sheets as rostered. Proposal: no exceptions.
- The week of `30 Nov 2026`: the week has not ended. One sentence, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The line manager approves overtime, settles a disagreement between two records and clears the exceptions before payroll, and payroll pays the overtime. The employee corrects a time sheet. The agent decides nothing, judges no one and changes nothing.
