# Month-End Close Checklist

For a month, sets out each close task that is not plain done, so that the finance controller starts from a complete picture before chasing the close or setting the lock date: its owner, its due date worked out from its working day, whether it is done with its evidence, a dependency on a task still open, whether a reconciliation named as evidence ties, and the lock date, which is set last, each with the sentence of the company's ledger. The lock date always takes a row, and the last row gives the working days of the close left. A lock date set before the other tasks were done is named in a row of its own, as the record that holds it, accusing no one. It marks nothing done, names no owner and sets no lock date.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each working day of the close window at 08:00, for the month whose window holds the day, or the finance controller |
| How people meet it | A close checklist: the Close and controls desk. The finance controller can also start it from Work Room, Automations |
| Reads from | The company's ledger: the month's close window and its twenty tasks with owners, due days, states, evidence and dependencies, the lock dates, and the system's measure of each task not plain done, the lock date and the days of the close left, in one read |
| Changes | Saves a draft close checklist review. The draft marks no task done, names no owner and sets no lock date |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the month's checklist, every time. One read gives the close window and the close day, each task as recorded (its title, owner or none, due working day, state, who marked it done and when, its evidence and its dependencies) and the lock dates, and what the system worked out: each task's due date and timing, a standing, a sentence and a dependency cell for each task that is not plain done, for the lock date and for the working days of the close left, with the bank and intercompany reconciliations named as evidence already checked.
- Writes one row for each task that is not plain done, then the lock date and the days of the close left, with the system's sentence, the system's dependency cell and its standing as the mark: met, due today, not yet due, overdue, blocked, evidence missing, no owner named, control point, disagree, rules silent or worked out. It judges no row again and works out no due date or count of working days.
- Marks a lock date not yet set while tasks are open, and a lock date set on the close day after the sign-off, as the system does: neither is a finding.
- Puts no one in for a task with no owner named.
- Where a task is marked done and the reconciliation named as its evidence does not tie, shows both and chooses neither.
- Where the reconciliation's own rules are silent, marks the task rules silent: whether it ties cannot be told.
- Names a lock date set while other tasks were not done in its row, marked control point, with the tasks and the times, and names no motive.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: nothing to chase; tasks to chase; a control point first; the records disagree; or the checklist does not cover it.

## What it does not do

- Mark a task done, reopen it, name or change an owner, set or move a lock date, or post a journal.
- Choose an owner for a task with none named.
- Work out a due date, a count of working days or a count of tasks of its own, or mark a row by its own reading.
- Judge a person, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The review is a draft for the finance controller. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's ledger, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The checklist read already checks the bank and intercompany reconciliations named as evidence, so the agent reads neither apart.
- The Close and controls desk, which sends the month, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_close_checklist_review` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft close checklist review. For the finance controller. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Task cell is never a dash) with one row for each task not plain done, the lock date and the days of the close left, and a last line that starts "Proposal:".
5. The fourteen tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Month-End Close Checklist (automation)".
- **The form.** One field, "Month (leave empty for the month in its close window)", written as the month and the year.
- **What a run does.** One work step hands the agent the message "Check the close checklist for" with that month. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A clock, each working day of the close window at 08:00. A schedule cannot carry the month, so it leaves the field empty, and the ledger reads the month whose close window holds the company's day.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each month test, the draft the company holds after each, one run with the field left empty, and one real start by the clock.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `November 2026`, or the field left empty: a task 2 working days overdue, a task blocked behind it, a task marked done with no evidence and a task with no owner named; the lock date not yet set, as the rules ask; 5 working days of the close left. Proposal: tasks to chase.
- `October 2026` and `August 2026`: the intercompany reconciliation marked done does not tie. Proposal: the records disagree.
- `September 2026`: the lock date set before two tasks were done. Proposal: a control point first.
- `July 2026`: the reconciliation's own rules are silent, so whether it ties cannot be told. Proposal: the checklist does not cover it.
- `June 2026`: every task done and the lock date set last on the close day. Proposal: nothing to chase.
- `December 2026`: no checklist is open yet. The sentences that say so, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

Each task's owner marks it done. The finance controller names an owner where none is named, chases the tasks, settles a disagreement between two records and sets the lock date. The agent decides nothing, judges no one and changes nothing.
