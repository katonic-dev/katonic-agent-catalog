# Onboarding Readiness

Each working day, for a starter whose start date falls in the next ten working days, sets out each onboarding task ON-1 to ON-8 with its owner, its due date and what the records show (done, reported done, open, due today, late), with the working days to the start date and one proposed action per task, each as the company's people system works it out, so that the onboarding coordinator chases the right person first. A note on the case withheld as holding personal details is named in a row of its own and never described, and a right to work check is given only as its category. It completes no task, orders nothing and moves no start date.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | The clock each working day at 08:00, or the onboarding coordinator naming an onboarding case |
| How people meet it | An onboarding readiness check: the Hiring and onboarding desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's people system: the list of cases starting in the next ten working days, and for one case the starter from the register, the start date, each task with its owner and record, and the system's measure of each task with its due date and proposed action, in one read |
| Changes | Saves a draft onboarding readiness check. The draft completes no task |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the case, every time. One read gives the case as held (the starter with the position, the entity and the manager, the start date, whether the starter is rejoining, each task with its record and any report a person made) and what the system worked out: the working days to the start date, each task's due date counted back in working days, whether it is done, reported done, open, due today or late, the working days late, and one proposed action for each.
- Run by the clock, which names no case, lists the cases starting in the next ten working days and checks the first one the list gives. It names the other cases listed as not checked in that run.
- Writes one row for each task the system measures, in order, with the system's sentence, its proposed action and its standing as the mark: done, reported done, open, due today, late, disagree, rules silent or personal data point. It judges no row again and works out no due date or working days.
- Marks a task whose due date is today as due today, never late, and a task a person reported done with no record as reported done, never done or checked. A start on the tenth working day is inside the window.
- Where a task's report and its record disagree, shows both and chooses neither.
- Where the rules hold nothing for the case, such as system accounts kept from a rejoining starter's earlier employment, marks the task rules silent and gives the due date without calling it late.
- Names a note the system withheld as holding personal details as a personal data point, and never quotes or describes it.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: on track; tasks due today; tasks late; the records disagree; or the rules do not cover it.

## What it does not do

- Complete or mark a task, order or deliver equipment, request accounts, name a buddy, book an induction, set up payroll or move a start date.
- Work out a due date, working days or lateness of its own, or mark a row by its own reading.
- Check more than one case in a run.
- Judge a person, or name a motive the records do not show.
- Guarantee the same words on every run. The check is a draft for the onboarding coordinator. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's people system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The agent lists the cases due only when a message names no case.
- The Hiring and onboarding desk, which sends the case's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the three tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_onboarding_readiness` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft onboarding readiness. For the onboarding coordinator. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Task cell is never a dash) with one row for each task and withheld note, and a last line that starts "Proposal:".
5. The twelve tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Onboarding Readiness (automation)".
- **The form.** One field, "Onboarding case", which may be left empty for the first case due.
- **What a run does.** One work step hands the agent the message "Check onboarding readiness for" with the case's id, or with nothing in its place. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A clock, each working day at 08:00, with the field left empty. A clock cannot carry a case's id, so each clock run checks one case, the first the list gives; the other cases in the window are named in its result and are checked by hand from the form, or by a clock that the company's list would need to support.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, and one real start by the clock.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `ONB-5401`: system accounts due today, not late, and an induction reported done with no booking. Proposal: tasks due today.
- `ONB-5402`: equipment delivery and payroll late, a right to work category only, and a note withheld. Proposal: tasks late.
- `ONB-5403`: a start on the tenth working day, every open task not yet due. Proposal: on track.
- `ONB-5404`: the contract reported done, the signature record not signed: disagree. Proposal: the records disagree.
- `ONB-5405`: a rejoining starter's accounts suspended, not closed: rules silent. Proposal: the rules do not cover it.
- No case named: the list gives five cases from 1 Dec to 14 Dec 2026, and the first, `ONB-5402`, is checked.
- `ONB-5499`: the system holds no such case. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

Each task's owner records that a task is done. The onboarding coordinator decides whom to chase and settles a disagreement between a report and its record. The agent decides nothing, judges no one and changes nothing.
