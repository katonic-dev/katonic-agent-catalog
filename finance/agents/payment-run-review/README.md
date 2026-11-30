# Payment Run Review

For the payment run proposed for a day, sets out each payment named by the vendor with its invoices, due dates and the early-payment discount, so that the finance controller starts from a complete picture before releasing the run: the vendors with a bank change in the last 30 days or a change request open, a payment over the finance controller's limit, a vendor invoice number that appears twice, and the run total against the cash available, each with the sentence of the company's payables system. Each control point is named in a row of its own, as the record that holds it, accusing no one. It releases nothing, removes no payment and moves no money.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each Tuesday and Thursday at 10:00, for the run proposed for that day, or the finance controller |
| How people meet it | A payment run: the Payables desk. The finance controller can also start it from Work Room, Automations |
| Reads from | The company's payables system: the run with who proposed it and its state, each payment with its vendor, terms and invoices, the discounts, the bank changes and open requests, the amount over the limit, any open credit note, the cash records and the system's measure of each payment, control point and the run total, in one read |
| Changes | Saves a draft payment run review. The draft releases nothing and leaves the run as it was |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the day's run, every time. One read gives the run as held (who proposed it and when, its state, each payment with its invoices, the treasury's forecast and the bank's balance where one was recorded) and what the system worked out: the discount taken or missed, the amount after discount, the bank changes and open requests, the amount over the limit, any open credit note, the run total against each cash record, and a standing and a sentence for each payment, each control point and the run total.
- Writes one row for each payment, named by the vendor, one for each control point and the run total last, with the system's sentence and its standing as the mark: clear, discount taken, discount missed, over the limit, control point, short, disagree or rules silent. It judges no row again and works out no discount, due date or total.
- Marks a discount taken on its last date, a payment of exactly USD 250,000.00 and a bank change 31 days before the run as the system does, with the system's sentence: none of them is a finding.
- Where the treasury's forecast and the bank's balance fall on different sides of the run total, shows both and chooses neither.
- Where the rules hold nothing for the case, such as an open credit note from a vendor in the run, marks the payment rules silent and gives the system's figures both ways.
- Names each recent bank change, open change request and vendor invoice number twice in a row of its own, marked control point, with the record that holds it, and names no motive.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: ready to release; findings to clear first; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Release a run, take a payment out, hold, add or change a payment, or set a credit note against one.
- Move money, or approve a payment above the finance controller's limit.
- Work out a discount, a due date, a count of days or a total of its own, or mark a row by its own reading.
- Judge a person, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The review is a draft for the finance controller. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's payables system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The review read already gives the vendors with their terms, the bank changes and the cash records, so the agent reads neither the register nor the rules apart.
- The Payables desk, which sends the run's date, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_payment_run_review` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft payment run review. For the finance controller. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Payment or check cell is never a dash) with one row for each payment, each control point and the run total, and a last line that starts "Proposal:".
5. The eleven tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Payment Run Review (automation)".
- **The form.** One field, "Run date (leave empty for today)", written as day, short month and year.
- **What a run does.** One work step hands the agent the message "Review the payment run for" with that date. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A clock, each Tuesday and Thursday at 10:00. A schedule cannot carry the date it runs on, so it leaves the field empty, and the agent asks the payables system for the run of the company's day. On a day with no run proposed the reply is two sentences and nothing is saved.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each date test, the draft the company holds after each, one run with the field left empty, and one real start by the clock.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `1 Dec 2026`: an open bank change request, a bank change 19 days before the run and an invoice number entered twice, three control points; a payment USD 36,400.00 over the limit; a discount taken on its last date. Proposal: a control point first.
- `3 Dec 2026`: a discount of USD 840.00 missed, and the run total USD 51,962.00 short of the forecast. Proposal: findings to clear first.
- `26 Nov 2026`: a payment of exactly USD 250,000.00 and a bank change 31 days before the run, neither a finding. Proposal: ready to release.
- `24 Nov 2026`: spare by the treasury's forecast, short by the bank's balance: disagree. Proposal: the records disagree.
- `19 Nov 2026`: an open credit note from a vendor in the run: rules silent, with the figures both ways. Proposal: the rules do not cover it.
- An empty date on 30 Nov 2026, a Monday, and `2 Dec 2026`: no run is proposed. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The finance controller releases a run, changes its payments and settles a disagreement between two records. The chief financial officer approves a payment above the finance controller's limit as well. The agent decides nothing, judges no one and changes nothing.
