# Cash Forecast Preparation

At the start of a week, reads the open customer invoices, the open vendor invoices and the payment calendar and drafts the 13-week cash view, so that the treasury analyst starts from a complete picture: each week's opening balance, the items in and out with their ids, and the closing balance against the minimum cash balance, each with the ledger's sentence, then the assumptions the ledger used. A week below the minimum is named, a disputed customer invoice is left out, and an item with no due date cannot be placed. It pays, moves and borrows nothing.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock at the start of each week, for that week, or the treasury analyst |
| How people meet it | The Receivables and planning desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's ledger: the week's cash forecast input with the cash at the start, the minimum, each customer's days late, the open customer and vendor invoices and the calendar's payments, and the ledger's measure of each week, in one read |
| Changes | Saves a draft 13-week cash forecast. The draft moves no cash |

## What it does

- Reads the week's forecast input, every time. One read gives the items as held and what the ledger worked out: each week's opening, items in and out and closing, with a standing and a sentence, then the items left out or not placed and the assumptions.
- Writes one row for each week and item, with the ledger's sentence and its standing as the mark: at or above minimum, below minimum, left out, cannot tell or worked out. It works out no balance of its own.
- Counts a customer invoice at its due date plus the customer's average days late, as the ledger does.
- Marks a week closing at exactly the minimum cash balance as not below it.
- Leaves a disputed customer invoice out of every week, and an item with no due date out of every week as cannot tell.
- Saves the forecast as a draft, and says it was saved only if the ledger's reply says so.
- Ends with one proposal line: ready to share; weeks below the minimum first; or items with no date first.

## What it does not do

- Pay, move or borrow cash, or change a due date.
- Write to a customer, a vendor or a bank.
- Work out a balance, a week or a date of its own.
- Propose a payment to delay or a sum to borrow.

## What you set up

- No model: the workflow has no model step.
- The company's ledger, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The forecast read already gives the receivables, the payables and the calendar, so the agent reads neither system apart.
- The Receivables and planning desk, which sends the date the forecast starts, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the ledger's read gives every finding, figure and sentence the reply needs, and code writes the reply in the shape [`instructions.md`](instructions.md) sets. A week with no forecast input ends the run at its read step, with the ledger's own words, and nothing is saved.

- **Where staff start it.** In Work Room, Automations, as "Cash Forecast Preparation".
- **The form.** One field, "Week starting": the date the forecast starts, or empty for the week that holds the company's date.
- **What else starts it.** A clock, at the start of each week, with the field empty.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- 30 Nov 2026: every week at or above USD 250,000.00; the disputed invoice CFI-0901 of Dellow Construction left out. Proposal: ready to share.
- 23 Nov 2026: a tax payment of USD 335,000.00 in week 3 takes weeks 3 to 5 below the minimum. Proposal: weeks below the minimum first.
- 16 Nov 2026: a customer invoice of Kilnmoor Water Company with no due date cannot be placed. Proposal: items with no date first.
- 9 Nov 2026: a loan payment takes week 1 to exactly USD 250,000.00, which is not below the minimum. Proposal: ready to share.
- 7 Dec 2026: the ledger holds no input for that week. The run stops with the ledger's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The treasury analyst decides what the forecast leads to and with whom it is shared, and asks for the date of an item that has none. The agent decides nothing and changes nothing.
