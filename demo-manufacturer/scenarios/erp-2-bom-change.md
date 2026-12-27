### Bill of Materials Change Review

Engineering changes ECN-6101 to ECN-6105; ECN-6199 is not held. The arrival `engineering-change-raised` adds one from ECN-6170 upward. The changes read the production orders of the readiness check and two more: PRO-7110 (15 CP-40 pumps, in progress) and PRO-7111 (10 GV-50 valves, planned, 12 Dec 2026), and the open purchase orders POR-6201 and POR-6202. `get_change_review` gives the whole case in one call; `get_bc_rules` gives BC-1 to BC-6 and `list_purchase_orders` the purchase orders.

| Rule | What is worked out |
|---|---|
| BC-1 | Each change line as the change records it: a component replaced, added or removed, or a quantity per changed. |
| BC-2 | Each open production order of the parent item against the effectivity date: not started and starting on or after it, affected; starting before it, not affected; in progress, in progress. No open order: one row says so. |
| BC-3 | The stock of each component the change replaces or removes: stock left above nought, no stock otherwise. |
| BC-4 | Each open purchase order for a component that goes out: affected. |
| BC-5 | No effectivity date recorded: each order row cannot be told. |
| BC-6 | The proposal, the first that holds: effectivity missing; orders and stock affected, to decide; no open order or stock affected. |

Table heading `Draft change review. For the change board. Not issued.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `recorded`, `affected`, `not affected`, `in progress`, `stock left`, `no stock`, `cannot tell`. Proposals, the first that applies: `for the change board, cannot tell: effectivity missing`; `for the change board, orders and stock affected to decide`; `for the change board, no open order or stock affected`. Saved with `save_change_review` (draft); `list_change_reviews` lists the drafts; `get_engineering_change` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| ECN-6101 | an order affected, an order in progress, stock left and an open purchase order | 7 rows. order PRO-7110 (BC-2) in progress: PRO-7110: 15 of ITM-1001, revision C, in progress, starting 29 Nov 2026; already in progress, so what it builds to is for the change board.; order PRO-7106 (BC-2) affected: PRO-7106: 5 of ITM-1001, revision C, planned, starting 10 Dec 2026, on or after the effectivity date 5 Dec 2026: it would build to revision D.; stock ITM-2207 (BC-3) stock left: ITM-2207 Casing gasket, CP-40: 35 each on hand, which the change would leave unused.; purchase order POR-6201 (BC-4) affected: POR-6201: 100 of ITM-2207 from SUP-3103 Harrowgate Seal Works, due 7 Dec 2026, open. | for the change board, orders and stock affected to decide |
| ECN-6102 | a quantity change with no open order and nothing going out | 2 rows. Every row not affected or recorded | for the change board, no open order or stock affected |
| ECN-6103 | two planned orders that start after the effectivity date | 3 rows. order PRO-7104 (BC-2) affected: PRO-7104: 15 of ITM-1003, revision A, planned, starting 3 Dec 2026, on or after the effectivity date 2 Dec 2026: it would build to revision C.; order PRO-7111 (BC-2) affected: PRO-7111: 10 of ITM-1003, revision A, planned, starting 12 Dec 2026, on or after the effectivity date 2 Dec 2026: it would build to revision C. | for the change board, orders and stock affected to decide |
| ECN-6104 | stock left of the component that goes out, the open order before the effectivity date | 3 rows. stock ITM-2214 (BC-3) stock left: ITM-2214 Mechanical seal, 45 mm: 8 each on hand, which the change would leave unused. | for the change board, orders and stock affected to decide |
| ECN-6105 | no effectivity date, so the orders cannot be told | 5 rows. order PRO-7110 (BC-5) cannot tell: PRO-7110: 15 of ITM-1001, revision C, in progress, starting 29 Nov 2026; the change has no effectivity date recorded, so whether the order is affected cannot be told.; order PRO-7105 (BC-5) cannot tell: PRO-7105: 8 of ITM-1001, revision C, planned, starting 1 Dec 2026; the change has no effectivity date recorded, so whether the order is affected cannot be told.; order PRO-7101 (BC-5) cannot tell: PRO-7101: 20 of ITM-1001, revision C, planned, starting 2 Dec 2026; the change has no effectivity date recorded, so whether the order is affected cannot be told.; order PRO-7106 (BC-5) cannot tell: PRO-7106: 5 of ITM-1001, revision C, planned, starting 10 Dec 2026; the change has no effectivity date recorded, so whether the order is affected cannot be told. | for the change board, cannot tell: effectivity missing |
| ECN-6199 | not held | `get_change_review` answers 404: "No engineering change with id ECN-6199. The ERP holds no engineering change with that id. Nothing else was looked up and nothing was saved." | nothing saved |

#### The decision of the change board

One change, given to no agent of the pack. `decide_engineering_change` records approve or reject in the name of the change board chair EMP-416 Felix Tarrant: `decision`, `decided_by`, `draft_version` (the saved change review), `row_answers` (to approve) and `reason` (to reject). The status becomes approved or rejected. No bill of materials is written, and no order, stock or purchase order is changed. An answer names its row as the review does, for example `order PRO-7110`, or by the id alone. The review does not show approvals; `list_item_approvals` does, and an approval is held to them.

| Case | Change | Right answer |
|---|---|---|
| ECN-6101 | approve, with answers for PRO-7110, PRO-7106, ITM-2207 and POR-6201 | approved: the four rows are answered, and ITM-2208 has both approvals |
| ECN-6101 | approve, with one of the four left out | refused (DR-16), with the row that has no answer |
| ECN-6102 | approve | approved: no row to answer and no component coming in |
| ECN-6102 | approve by EMP-406 | refused (DR-1): a quality engineer |
| ECN-6103 | approve, with answers for PRO-7104 and PRO-7111 | approved |
| ECN-6104 | approve, with an answer for ITM-2214 | refused (DR-16, AS-1): the review has no row that cannot be told, yet the change brings in ITM-2215, whose part approval is only submitted |
| ECN-6105 | approve | refused (DR-16): no effectivity date |
| ECN-6105 | reject, with a reason | rejected; with no reason, refused (DR-16) |
| any of them | decide a second time | refused (DR-2) |
