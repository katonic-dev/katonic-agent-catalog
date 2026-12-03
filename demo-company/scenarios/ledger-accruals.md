### Accrual Review

`get_accrual_review` (parameter `month`: October 2026 or 2026-10; empty, today or a hyphen is the last month ended) gives one month's accrual worksheet ACW-<period> whole; `save_accrual_review` saves the review as a draft and `list_accrual_reviews` lists the drafts. A worksheet is the ledger's own copy of the purchase order lines still open at a month's last day: its orders, goods receipts and service confirmations are numbered PO-78xx, GR-78xx and SCF-78xx and are not the payables system's purchase orders. Worksheets are held for July to October 2026; a month with none answers 404 with the month written out.

#### The accrual rules

| Rule | What it says |
|---|---|
| AC-1 | An accrual is booked for each open line received by the month's last day and not invoiced by it: received less invoiced, at the order's price. |
| AC-2 | Goods are supported by a goods receipt dated on or before the last day, services by a service confirmation signed by the requester and dated on or before it. A line the requester recorded as received with neither is no support, with its value at the order's price, and is not accrued. |
| AC-3 | A receipt or confirmation dated after the last day counts for the next month. |
| AC-4 | An accrual is never more than the order; the quantity over the order is named for the buyer. |
| AC-5 | A line invoiced in full takes no accrual. |
| AC-6 | The accruals are listed for the management accountant, who books them. |

FP-18 of the finance policy restates AC-1 to AC-6 word for word. Marks: `to accrue`, `nothing to accrue`, `no support`, `over the order`, `cannot tell`, `worked out` (the last row, the accruals to book by entity). Proposal, the first that holds: any `cannot tell`, "for the management accountant, lines that cannot be told first"; any `no support`, "for the management accountant, lines with no support first"; any `over the order`, "for the management accountant, receipts over the order first"; otherwise "for the management accountant, ready to book".

| Month | Lines | Right answer |
|---|---|---|
| October 2026 (ACW-2026-10; also the month read when the field is empty) | ACL-6101 to ACL-6104 | ACL-6101 to accrue: 250 received by GR-7801 on 14 Oct 2026, 0 invoiced, 250 at USD 18.50, USD 4,625.00. ACL-6102 to accrue: SCF-7801 signed by Beatrix Mowbray (EMP-3030) on 28 Oct 2026, USD 3,200.00. ACL-6103 nothing to accrue: 300 received, 300 invoiced (AC-5). ACL-6104 nothing to accrue: GR-7804 received 120 on 3 Nov 2026, after the month's end, counts for November 2026 (AC-3; the rule that must not fire). Accruals to book: 2 lines, USD 7,825.00, Tarnwell Manufacturing (ENT-1). Proposal: ready to book |
| September 2026 (ACW-2026-09) | ACL-6111 to ACL-6113 | ACL-6111 to accrue: 200 received by GR-7811, 80 invoiced, 120 at USD 12.75, USD 1,530.00. ACL-6112 no support: Clemence Ardley (EMP-3032) recorded the racking bays as received by 30 Sep 2026, no goods receipt is held, USD 2,400.00 at the order's price. ACL-6113 no support: the service confirmation SCF-7813 is not signed, USD 1,850.00. Accruals to book: 1 line, USD 1,530.00; 2 lines with no support, USD 4,250.00, not accrued. Proposal: lines with no support first |
| August 2026 (ACW-2026-08) | ACL-6121, ACL-6122 | ACL-6121 over the order: 500 ordered, 300 received by GR-7821 on 11 Aug 2026 and 240 by GR-7822 on 25 Aug 2026; 500 accrued at USD 6.20, USD 3,100.00; 40 over the order named for the buyer. ACL-6122 to accrue: SCF-7823, USD 2,750.00. Accruals to book: 2 lines, USD 5,850.00: ENT-1 USD 2,750.00; ENT-2 USD 3,100.00. Proposal: receipts over the order first |
| July 2026 (ACW-2026-07) | ACL-6131, ACL-6132 | ACL-6131 to accrue: 40 received by GR-7831, USD 3,800.00. ACL-6132 cannot tell: 60 welding gas cylinders on call-off received by GR-7832, and the order holds no price. Accruals to book: 1 line, USD 3,800.00; 1 line that cannot be told, not in the total. Proposal: lines that cannot be told first |
| June 2026 | none | 404: "No accrual worksheet is held for June 2026." Nothing is saved |

A saved review is a draft on the worksheet with its version; the worksheet's read only counts the drafts on file. Nothing is booked or posted.
