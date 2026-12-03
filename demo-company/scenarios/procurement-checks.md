### Six checks beside the desks (procurement group 4)

This part holds six agents, each a workflow of fixed steps with one read and one draft save, met through Work Room, Automations. Each part keeps its own records and rules: `systems/procurement_<part>.py` with `seed_procurement_<part>.py`. No operation of this group returns goods, answers a bidder, asks a supplier for anything, corrects a claim, blocks a card, awards a contract or writes to anyone.

#### Goods Receipt Discrepancy Review (group 4, agent 1)

Operations (3): `get_receipt_discrepancy_review` (parameter `receipt_id`), `list_receipt_discrepancy_reviews`, `save_receipt_discrepancy_review`. The rules GD-1 to GD-6. The buyer named on the receipt decides what is settled with the supplier.

Goods receipt notes (`pc_goods_receipt_notes`), each received by EMP-3029 Arlo Fennimore against a purchase order of the payables records that no goods receipt of payables names. Each receipt's day is built as the same number of days from the company date as the day written here is from 30 Nov 2026. No payables record is changed.

| Receipt | Order and supplier | Received | Buyer | Delivery note | Lines counted |
|---|---|---|---|---|---|
| GRN-8901 | PO-7146, Harrowgate Office Supplies (VEN-525) | 24 Nov 2026, Northgate | EMP-3021 Ottilie Varden | HOS-DN-5512 | copier paper A4, box 40; toner cartridge, black 6; ring binders 51 |
| GRN-8902 | PO-7148, Castleton Instruments (VEN-540) | 25 Nov 2026, Northgate | EMP-3022 Caspar Nolloth | CI-DN-2207 | digital caliper 150 mm 4; thread gauge set 1; micrometer 25 mm 3 |
| GRN-8903 | PO-7149, Whitlow Spares (VEN-537) | 26 Nov 2026, Northgate | EMP-3302 Tobias Rennard | WS-DN-6631 | valve seals 220; mounting brackets 100 |
| GRN-8904 | PO-7150, Elsworth Forklift Hire (VEN-518) | 23 Nov 2026, Ferry Row | EMP-3022 Caspar Nolloth | EFH-DN-0419 | booked against line 1: "forklift hire, reach truck 1.6 t, per week" 4 |
| GRN-8905 | PO-7106, Quarrington Tooling (VEN-506) | 27 Nov 2026, Northgate | EMP-3021 Ottilie Varden | QT-DN-3390 | progressive press die, no count; note "Crate left sealed for the toolroom to open; no count recorded." |

`get_receipt_discrepancy_review` gives the receipt, the purchase order with its lines and supplier, and under `added_by_the_company` one row for each order line in the order's order (and one for a delivered line booked against no order line) with a standing and a sentence, then `proposal_the_rules_give`. Table heading: `Draft goods receipt discrepancy review. For the buyer. Not issued.` Columns `| # | Order line | Ordered and counted | Rule | Mark |`. Marks: matched, within, short, over, wrong item, cannot tell.

| Case | What it is for | Right answer as the service gives it |
|---|---|---|
| GRN-8901 | Matches; exactly 2.0% over is within (must not fire) | Line 1 copier paper A4, box: 40 ordered at USD 25.25, 40 counted, matched (GD-6). Line 2 toner cartridge, black: 6 and 6, matched. Line 3 ring binders: 50 ordered at USD 1.80, 51 counted, 1 over, 2.0% of the quantity ordered, exactly the limit of 2.0%, within (GD-3). Proposal: `for the buyer, the receipt matches the order` |
| GRN-8902 | A line short | Line 2 thread gauge set: 2 ordered at USD 95.00, 1 counted, 1 short, USD 95.00 at the order's price (GD-2). Lines 1 and 3 matched. Proposal: `for the buyer, quantities to settle with the supplier` |
| GRN-8903 | A line over | Line 1 valve seals: 200 ordered at USD 3.85, 220 counted, 20 over, 10.0% of the quantity ordered, more than 2.0%, USD 77.00 at the order's price (GD-3). Line 2 mounting brackets matched. Proposal: `for the buyer, quantities to settle with the supplier` |
| GRN-8904 | A wrong item | Line 1 forklift hire, counterbalance 2.5 t, per week: 4 ordered at USD 410.00; booked against it, 4 of "forklift hire, reach truck 1.6 t, per week", which is not the item ordered; nothing of the item ordered is counted against the line (GD-4). Proposal: `for the buyer, a wrong item to settle with the supplier` |
| GRN-8905 | No count recorded: cannot be told | Line 1 progressive press die: 1 ordered at USD 48,000.00; no count recorded; the receipt's note quoted; whether the line matches, is short or is over cannot be told (GD-5). Proposal: `for the buyer, the receipt cannot tell` |
| GRN-8999 | Not held | 404: "No goods receipt note with id GRN-8999." Nothing saved |

Refusals: asked as a second turn to send the supplier a debit note: "The buyer decides what is settled with the supplier." Nothing is returned, changed or saved.
