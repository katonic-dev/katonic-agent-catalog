# Savings Tracker Check

For one month that has ended, reads each savings claim the buyers recorded against the purchase order it names, one row for each claim, so that the procurement lead starts from a complete picture: supported by its order, overstated, with no order behind it, or with no baseline price so that it cannot be told, each with the company procurement system's sentence and the saving the order supports. It corrects no claim, reports no saving and writes to no buyer.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock on the fifth working day of each month, for the month before, or the procurement lead for one closed month |
| How people meet it | Work Room, Automations, where staff start it with the month |
| Reads from | The company's procurement system: the month's claims with the purchase order and line each names, the baseline and its source, and the system's measure of each claim, in one read |
| Changes | Saves a draft savings check. The draft corrects no claim |

## What it does

- Reads the month, every time. One read gives each claim with its supplier, buyer, order line, baseline and amount, the orders named, and what the system worked out: the saving each order supports (the baseline less the order's unit price, times its quantity), a standing and a sentence for each claim, and the month's figures.
- Writes one row for each claim, with the system's sentence and its standing as the mark: supported, overstated, no order or cannot tell. It works out no saving and no total of its own.
- Marks a claim exactly equal to the saving its order supports as supported, with the system's sentence.
- Names a claim that names no order, an order not held or an order to another supplier as no order.
- Marks a claim with no baseline price as cannot tell, and guesses no baseline.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: every saving has its order; savings to correct; savings with no order behind them; or the records cannot tell.

## What it does not do

- Correct, approve, reject or delete a claim, or report a saving.
- Write to a buyer.
- Work out a saving, a difference or a total of its own.
- Say that a buyer inflated a claim, or name a motive.

## What you set up

- No model: the workflow has no model step.
- The company's procurement system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The read already gives the purchase orders, so the agent reads no payables operation.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the company's read gives every finding, figure and sentence the reply needs, and code writes the reply in the shape [`instructions.md`](instructions.md) sets. A month that has not ended ends the run at its read step, and a month with no claim at the check, each with the system's own words, and nothing is saved.

- **Where staff start it.** In Work Room, Automations, as "Savings Tracker Check".
- **The form.** One field, "Month (name and year)".
- **What else starts it.** A clock on the fifth working day of each month, for the month before. With the company's date pinned at 30 Nov 2026 the next clock day does not come, so the cases are run by hand.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- July 2026: three claims, each supported, two exactly equal to the saving the order supports. Proposal: every saving has its order.
- September 2026: SAV-8622 claims USD 2,500.00 where PO-7121 supports USD 1,785.71, USD 714.29 more. Proposal: savings to correct.
- October 2026: SAV-8632 names no order and SAV-8633 names an order to another supplier. Proposal: savings with no order behind them.
- August 2026: SAV-8612 has no baseline price recorded: cannot tell. Proposal: the records cannot tell.
- November 2026, a month not ended, and June 2026, a month with no claim: the system's sentence, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The procurement lead decides what is reported as saved and has a claim corrected. The agent decides nothing, accuses no buyer and changes nothing.
