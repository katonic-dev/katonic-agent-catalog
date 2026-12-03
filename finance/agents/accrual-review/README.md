# Accrual Review

At a month's end, reads the purchase order lines still open at the month's last day and lists the accruals to book, one row for each line, so that the management accountant starts from a complete picture: the quantity received by the month's end from the goods receipts and signed service confirmations, the quantity invoiced, and the accrual at the order's price the ledger works out, each with the ledger's sentence. A line the requester recorded as received with no support, a receipt over the order and a line whose order holds no price are named in rows of their own, as the records that hold them, judging no one. The last row gives the accruals to book, added up by entity. It books no accrual and posts no journal.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock on the second working day of each month, for the month before, or the management accountant |
| How people meet it | The Close and controls desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's ledger: the month's accrual worksheet with each open purchase order line, its order and price, the vendor and entity, the requester, the goods receipts and service confirmations with their dates, the quantity invoiced, and the ledger's measure of each line and the total, in one read |
| Changes | Saves a draft accrual review. The draft books nothing |

## What it does

- Reads the month's worksheet, every time. One read gives each open purchase order line as held and what the ledger worked out: the quantity received by the month's last day, the accrual at the order's price, and a standing and a sentence for each line, then the accruals to book.
- Writes one row for each line the ledger measures, with the ledger's sentence and its standing as the mark: to accrue, nothing to accrue, no support, over the order, cannot tell, then worked out for the total. It judges no row again and works out no accrual or total.
- Leaves out a receipt dated after the month's end and names it as counting for the next month.
- Names a line the requester recorded as received with no goods receipt or signed service confirmation as having no support, with its value at the order's price, and accrues none of it.
- Accrues a line received over the order only up to the order, and names the quantity over it for the buyer.
- Marks a line whose order holds no price as cannot tell, and leaves it out of the total.
- Saves the review as a draft, and says it was saved only if the ledger's reply says so.
- Ends with one proposal line: ready to book; lines with no support first; receipts over the order first; or lines that cannot be told first.

## What it does not do

- Book an accrual, post a journal or change a purchase order.
- Write to a requester, a buyer or a vendor.
- Work out a quantity, an accrual or a total of its own, or mark a row by its own reading.
- Judge a person, or say why a record is as it is.

## What you set up

- No model: the workflow has no model step.
- The company's ledger, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The review read already gives the orders, receipts and confirmations, so the agent reads no purchase order apart.
- The Close and controls desk, which sends the month, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the ledger's read gives every finding, figure and sentence the reply needs, and code writes the reply in the shape [`instructions.md`](instructions.md) sets. A month with no worksheet ends the run at its read step, with the ledger's own words, and nothing is saved.

- **Where staff start it.** In Work Room, Automations, as "Accrual Review".
- **The form.** One field, "Month": the month and the year, or empty for the last month ended.
- **What else starts it.** A clock, on the second working day of each month, with the field empty.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- October 2026: two lines to accrue (250 steel bar lengths received by GR-7801 and a gearbox service confirmed by SCF-7801), a line invoiced in full and a receipt dated 3 Nov 2026 left for November. USD 7,825.00 to book. Proposal: ready to book.
- September 2026: one line to accrue, USD 1,530.00, and two lines recorded as received with no support: racking bays with no goods receipt, and a deep clean whose service confirmation is not signed. Proposal: lines with no support first.
- August 2026: 540 pallets received against 500 ordered: 500 accrued and 40 named for the buyer. Proposal: receipts over the order first.
- July 2026: welding gas on a call-off order with no price: cannot tell. Proposal: lines that cannot be told first.
- June 2026: the ledger holds no worksheet. The run stops with the ledger's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The management accountant books the accruals and settles each line with no support with its requester. The buyer deals with a receipt over the order. The agent decides nothing, judges no one and changes nothing.
