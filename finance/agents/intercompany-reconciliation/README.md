# Intercompany Reconciliation

For a month, sets out for each pair of the three entities the balance each holds on the other at the month end, the difference the system works out and the items that explain it, so that the group reporting accountant starts from a complete picture before deciding on any entry: a settlement in transit, a charge booked in a different month by each side, and a currency difference at the system's rates, then what is left unexplained against the tolerance, each with the sentence of the company's ledger. A journal on an intercompany account with no link to its other side is named in a row of its own, as the record that holds it, accusing no one. It posts nothing, settles nothing and asks no entity to change anything.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock on the third working day of each month at 07:30, for the month before, or the group reporting accountant |
| How people meet it | Intercompany: the Close and controls desk. The group reporting accountant can also start it from Work Room, Automations |
| Reads from | The company's ledger: each pair's balances at the month end, the intercompany journals with their links, bank lines and notes, and the system's measure of each pair and each journal with no link, in one read |
| Changes | Saves a draft intercompany reconciliation. The draft posts nothing and settles nothing |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the month, every time. One read gives each pair's record with the balance each entity holds at the month end and each intercompany journal of the month with its link, its bank line and any note, and what the system worked out: for each pair the difference and its side, each item with its amount, what is left against the tolerance and the cell the table shows, a row for each journal with no link, and the proposal.
- Writes one row for each pair, and a control point row right after its pair, with the system's sentence, the system's unexplained cell and its standing as the mark: agree, explained, within tolerance, unexplained, control point, disagree or rules silent. It judges no row again and works out no difference, rate or amount left.
- Marks a pair left with exactly the tolerance as within tolerance, as the system does: it is not a finding.
- Where a settlement's journal and its bank line give different days, shows the pair worked out each way and chooses neither.
- Where the rules hold nothing for an item, such as a charge one entity disputes and has not booked, marks the pair rules silent and gives what is left with the charge set aside and with it counted.
- Names a journal on an intercompany account with no link to its other side in a row of its own, marked control point, with the record that holds it, and names no motive.
- Saves the reconciliation as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: the balances agree; differences explained; an unexplained difference; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Post a journal, settle a balance, book or reverse a charge, or ask an entity to change anything.
- Reconcile a month that has not ended, or one before the records start.
- Work out a difference, a currency amount, a rate difference or what is left of its own, or mark a row by its own reading.
- Say which entity made a mistake, judge a person, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The reconciliation is a draft for the group reporting accountant. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's ledger, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The month's read already gives every pair's record and every rule worked out, so the agent reads no pair record apart.
- The Close and controls desk, which sends the month, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_intercompany_reconciliation` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft intercompany reconciliation. For the group reporting accountant. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Pair cell is never a dash) with one row for each pair and each control point, and a last line that starts "Proposal:".
5. The fourteen tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Intercompany Reconciliation (automation)".
- **The form.** One field, "Month (leave empty for the last month ended)", written as the month and the year.
- **What a run does.** One work step hands the agent the message "Reconcile intercompany balances for" with that month. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A clock, on the third working day of each month at 07:30, leaving the month empty. The ledger reads an empty month as the last month ended, so the run reconciles the month before.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each month test, the draft the company holds after each, one run with the month left empty, and one real start by the clock.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `October 2026`, or the month left empty on 30 Nov 2026: a pair left with exactly USD 100.00, within tolerance; a pair with a currency difference of USD 320.00 and USD 600.00 unexplained. Proposal: an unexplained difference.
- `September 2026`: a charge booked in a different month and a currency difference explain both differences. Proposal: differences explained.
- `August 2026`: a settlement's journal says paid on the month end, its bank line shows the money leaving two days later. Proposal: the records disagree.
- `July 2026`: a charge one entity disputes and has not booked. Proposal: the rules do not cover it.
- `June 2026`: every pair agrees. Proposal: the balances agree.
- `May 2026`: a journal on the intercompany payable with no link, and USD 1,250.00 unexplained. Proposal: a control point first.
- `April 2026` and `November 2026`: before the records start, and not yet ended. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The group reporting accountant decides on any entry, any settlement and anything an entity is asked to change, and settles a disagreement between two records. The agent decides nothing, judges no one and changes nothing.
