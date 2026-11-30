# Budget Variance Commentary

For a cost centre and a closed month, sets out each account line's budget, actual, variance and percent as the company's receivables system works them out, so that the finance business partner starts from a complete picture: which lines the threshold names, the explanations on record (accrual, timing, price, volume) whose parts the system adds up, and what is left unexplained, each with the system's sentence. It then writes a short commentary from those records only. A stop line over budget is a control point in a row of its own, naming the override held or that none is held, accusing no one. It adds no reason of its own, changes no budget and posts nothing.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | The clock on the sixth working day of each month, for the month before, or the finance business partner naming a cost centre and a month |
| How people meet it | A budget variance: the Receivables and planning desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's receivables system: the cost centre's budget line for the month with each account line's budget, action, actual, explanation parts, stop override and revision memo, any account with no budget line, and the system's measure of each line and the total, in one read |
| Changes | Saves a draft variance commentary. The draft changes no budget and posts nothing |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the month, every time. One read gives the budget line as held (the cost centre, the month, the budget holder, each account line with its budget, action and actual, each explanation part with its record, any override and any revision memo) and what the system worked out: the variance and the percent of each line, whether the threshold names it, the parts added up and the unexplained remainder, the cost centre total, and a standing and a sentence for each.
- Writes one row for each account line in account order and the cost centre total last, with the system's sentence and its standing as the mark: within threshold, explained, unexplained part, not checked, control point, disagree, rules silent or worked out. It judges no row again and works out no variance, percent, sum or remainder.
- Marks a line exactly 10.0% over, exactly USD 2,000.00 over, or more than 10.0% under but not more than USD 2,000.00, as within threshold, with the system's sentence, and marks a line whose action is ignore as not checked.
- Names a stop line over budget in a row of its own, marked control point, with the override held and who recorded it, or that none is held, and names no motive.
- Where a revision memo is held and not entered on the budget line, shows the line and the totals by each and chooses neither.
- Where an account holds an actual and no budget line, marks it rules silent, with the percent that cannot be told.
- Writes a commentary of one or two sentences for each line the system gives as commented, with each part on record and the unexplained remainder, in the system's figures, and adds no reason.
- Saves the table and the commentary as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: fully explained; unexplained variance to follow up; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Change a budget, enter a revision, record an override or post anything.
- Give a reason for a variance that the records do not give.
- Work out a variance, a percent, a sum of parts or a remainder of its own, or mark a row by its own reading.
- Judge a person, or name a motive the records do not show.
- Guarantee the same words on every run. The commentary is a draft for the finance business partner. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's receivables system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The read already gives the cost centre, the budget holder, every line with its explanations and the figures of the commentary, so the agent reads nothing apart.
- The Receivables and planning desk, which sends the cost centre and the month, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_variance_commentary` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft variance commentary. For the finance business partner. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Account line cell is never a dash) with one row for each line and the cost centre total last, the heading "The commentary" with the commentary, and a last line that starts "Proposal:".
5. The fourteen tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Budget Variance Commentary (automation)".
- **The form.** Two fields: "Cost centre", its id; and "Month", the month and the year, which may be left empty.
- **What a run does.** One work step hands the agent the message "Write the variance commentary for cost centre" with the id, "for" and the month. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A clock on the sixth working day of each month, one schedule for each cost centre, each leaving the month empty. The company reads an empty month as the last month ended, so each run covers the month before.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, and one real start by the clock.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `CC-115`, October 2026: temporary staff USD 7,800.00 over with USD 1,200.00 unexplained, and repairs exactly 10.0% over, not commented. Proposal: unexplained variance to follow up.
- `CC-117`, October 2026: fuel and repairs fully explained, temporary staff exactly USD 2,000.00 over, not commented, vehicle leasing set to ignore. Proposal: fully explained.
- `CC-109`, October 2026: repairs 44.0% over a stop line, with an override recorded by the budget holder and none by the finance controller: a control point. Proposal: a control point first.
- `CC-123`, October 2026: a revision memo approved and not entered on the line: disagree. Proposal: the records disagree.
- `CC-105`, October 2026: an actual on an account with no budget line: rules silent. Proposal: the rules do not cover it.
- `CC-115` with the month left empty: the last month ended, October 2026, with the same answer as above.
- `CC-115`, November 2026: the month is not closed. Two sentences, and nothing is saved.
- `CC-199`, October 2026: no such budget line. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The finance business partner decides what goes to the budget holder and settles a disagreement between a budget line and a revision memo. The finance controller enters a budget revision. The agent decides nothing, judges no one and changes nothing.
