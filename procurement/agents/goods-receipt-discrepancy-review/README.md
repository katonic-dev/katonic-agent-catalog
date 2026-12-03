# Goods Receipt Discrepancy Review

When a goods receipt note is posted, reads it against the purchase order it names, one row for each order line, so that the buyer starts from a complete picture: matched, within, short, over, a wrong item, or a line with no count that cannot be told, each with the company procurement system's sentence and the value of any difference at the order's price. It returns no goods, raises no debit note, changes no order and writes to no supplier.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A goods receipt note being posted at a site, or a buyer for one goods receipt note |
| How people meet it | Work Room, Automations, where staff start it with the receipt's id; the receiving system can call it |
| Reads from | The company's procurement system: the receipt with its lines counted and the order line each is booked against, the purchase order with its supplier and lines, and the system's measure of each order line, in one read |
| Changes | Saves a draft discrepancy review. The draft returns nothing and changes no order |

## What it does

- Reads the receipt, every time. One read gives the receipt as held (the purchase order, the day, the site, who received it, the buyer, the supplier's delivery note, each line counted with the item as delivered, and the receipt's note) and what the system worked out: a standing and a sentence for each order line.
- Writes one row for each order line, with the system's sentence and its standing as the mark: matched, within, short, over, wrong item or cannot tell. It works out no difference and no value of its own.
- Marks a line over by exactly 2.0% of the quantity ordered as within, with the system's sentence.
- Names a wrong item in the receiver's words, and says nothing of which item the company wanted.
- Marks a line with no count recorded as cannot tell, with the receipt's note, and guesses no count.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: the receipt matches the order; quantities to settle with the supplier; a wrong item to settle with the supplier; or the receipt cannot tell.

## What it does not do

- Return goods, reject a delivery, raise a debit note or a claim, or change or cancel an order.
- Write to a supplier.
- Work out a difference, a value or a percentage of its own, or mark a row by its own reading.
- Say why a delivery is short, over or wrong, or who is at fault.

## What you set up

- No model: the workflow has no model step.
- The company's procurement system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The review read already gives the purchase order and the supplier, so the agent reads neither payables nor the register apart.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the company's read gives every finding, figure and sentence the reply needs, and code writes the reply in the shape [`instructions.md`](instructions.md) sets. A receipt the system does not hold ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

- **Where staff start it.** In Work Room, Automations, as "Goods Receipt Discrepancy Review".
- **The form.** One field, "Goods receipt note": the receipt's id.
- **What else starts it.** A call from the receiving system at a site when a goods receipt note is posted, with the note's id. The simulated company raises no arrival for a receipt, so on it the runs are started by hand.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `GRN-8901`: three lines of PO-7146, two matched and the ring binders 1 over, exactly 2.0%, within. Proposal: the receipt matches the order.
- `GRN-8902`: the thread gauge set of PO-7148, 1 of 2 counted, 1 short, USD 95.00 at the order's price. Proposal: quantities to settle with the supplier.
- `GRN-8903`: the valve seals of PO-7149, 220 of 200 counted, 20 over, 10.0%. Proposal: quantities to settle with the supplier.
- `GRN-8904`: a reach truck booked against PO-7150's counterbalance forklift hire: a wrong item. Proposal: a wrong item to settle with the supplier.
- `GRN-8905`: the press die of PO-7106 with no count recorded, the crate left sealed: cannot tell. Proposal: the receipt cannot tell.
- `GRN-8999`: the system holds no such receipt. The run stops with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The buyer named on the receipt decides what is settled with the supplier and has an uncounted line counted. The agent decides nothing, blames no one and changes nothing.
