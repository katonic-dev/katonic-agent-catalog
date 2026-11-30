# The three desks

A desk is the shared case desk ([katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk)) with a settings folder: `desk.config.json`, `cases.json`, `demo-replies.json` and a README. The finance desks of the same company are the model. A decision on a desk records what a member of HR or a manager decided; it hires, rejects, offers, approves leave, changes pay, ends probation, decides a grievance and sends nothing. No desk calls a change operation of the company.

## What holds for every desk

- One queue, several kinds of work, each with its own agent; the message the desk sends is the agent's own test message.
- The case's own account beside the agent's draft; on a phone the draft comes first.
- Marks are coloured by meaning: a mark that is not a failure is never red with a cross, and a mark that is not a pass is never green with a tick. A control, fairness or personal data point shows a chip of its own.
- No protected trait appears on any desk screen; a medical or family detail appears only as its category.
- Four eyes: the person who entered a case cannot decide it.
- A register of every decision: case, kind, decision, who, when, the note.
- Dates as 27 Nov 2026, times as 14:05, no field name with an underscore, and "invented" on screen.
- Demo cases: the cases of the area file by their ids, with one case of each outcome and one the system does not hold.

## Hiring and onboarding desk (group 1)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Requisition | Job Requisition Check | The HR business partner | Accept the requisition (recorded: the partner opens the vacancy); back to the hiring manager; settle a record first; send back |
| Candidate | Candidate Screening Summary | The hiring manager | Accept the summary (recorded: the manager decides the next step); back to the recruiter; send back |
| Offer letter | Offer Letter Check | The HR business partner | Approve the letter (recorded: the partner sends it); decline; back to the recruiter; send back |
| Onboarding | Onboarding Readiness | The onboarding coordinator | Accept the actions (recorded: the coordinator chases the tasks); settle a record first; send back |

## Pay and time desk (group 2)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Leave request | Leave Request Check | The line manager | Accept the check (recorded: the manager approves or refuses the leave); back to the employee; settle a record first; send back |
| Payroll change | Payroll Change Review | The payroll officer | Ready for the payroll (recorded: the officer applies it); back to the submitter; settle a record first; send back |
| Time sheets | Timesheet and Overtime Exceptions | The line manager and payroll | Accept the exceptions (recorded: they clear them before payroll); settle a record first; send back |
| Variable pay | Variable Pay Check | The reward manager | Accept the check (recorded: the manager corrects or releases the results); settle a record first; send back |

## Employee relations desk (group 3)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Grievance | Grievance Case Triage | The employee relations lead | Accept the route (recorded: the lead acknowledges and appoints the hearer); appoint another hearer; settle a record first; send back |
| Probation review | Probation Review Preparation | The line manager | Accept the preparation (recorded: the manager holds the review); complete points first; send back |
| Leaver | Exit and Offboarding Checklist | The HR operations officer | Accept the checklist (recorded: the officer chases the steps); hold the final statement; settle a record first; send back |

Handbook Q&A is answered in chat and has no desk.
