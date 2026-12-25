### Component Shortage Outlook

Planning groups PLG-6101 to PLG-6105; PLG-6199 is not held. Each group plans made items at one plant: ITM-2401 to ITM-2405, with bills of materials and routings of revision A, their components ITM-2451 to ITM-2460, stock records STK-2451 to STK-2459 (ITM-2460 has none), open purchase orders POR-6301 to POR-6304 and production orders PRO-7201 to PRO-7208. The outlook runs from the company date to the tenth working day after it (14 Dec 2026); PRO-7208 starts after it. `get_shortage_outlook` gives the whole case in one call; `get_shortage_rules` gives KS-1 to KS-5 and `list_purchase_orders` lists the purchase orders.

| Rule | What is worked out |
|---|---|
| KS-1 | The orders in the outlook: the group's open orders (planned or released) of its items at its plant starting from the company date to the tenth working day after it. |
| KS-2 | Each component is needed in the order quantity times the quantity per; orders take what they need in start order. |
| KS-3 | Available is on hand less allocated; an open purchase order adds its quantity on its due day, counted for an order that starts on or after it. |
| KS-4 | Covered by stock alone; covered by a purchase order; short, with the orders held up and the earliest supply after the first of them, or none on order; cannot tell without a stock record. |
| KS-5 | The proposal: shortages to act on for any short; otherwise records missing for any cannot tell; otherwise no shortage in the ten working days. |

What is reserved for a released order that is not in the outlook is taken off as well, by DR-12, and the row says so with that rule.

Table heading `Draft shortage outlook. For the production planner. Not acted on.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `covered`, `covered by a purchase order`, `short`, `cannot tell`. Proposals, the first that applies: `for the production planner, shortages to act on`; `for the production planner, cannot tell: records missing`; `for the production planner, no shortage in the ten working days`. Saved with `save_shortage_outlook` (draft); `list_shortage_outlooks` lists the drafts; `get_planning_group` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| PLG-6101 | every component covered by stock | 2 rows. Every row covered | for the production planner, no shortage in the ten working days |
| PLG-6102 | a component covered only with a purchase order due in time | 2 rows. Every row covered or covered by a purchase order | for the production planner, no shortage in the ten working days |
| PLG-6103 | a component short, its purchase order due after the order starts | 2 rows. component ITM-2455 (KS-4) short: ITM-2455 Bonnet forging, carbon steel: 12 each needed (PRO-7204 12 on 3 Dec 2026); 8 on hand, 3 allocated, 5 available; holds up PRO-7204 short by 7; the earliest supply is POR-6302, 20 each due 8 Dec 2026. | for the production planner, shortages to act on |
| PLG-6104 | a component short for the second order, with no purchase order open | 2 rows. component ITM-2457 (KS-4) short: ITM-2457 Gland packing, braided, 12 mm: 75 m needed (PRO-7205 45 on 4 Dec 2026 and PRO-7206 30 on 9 Dec 2026); 70 on hand, 10 allocated, 60 available; holds up PRO-7206 short by 15; no purchase order is open for it. | for the production planner, shortages to act on |
| PLG-6105 | a component with no stock record, so it cannot be told | 2 rows. component ITM-2460 (KS-4) cannot tell: ITM-2460 Anchor bolt set, M20: 6 sets needed (PRO-7207 6 on 4 Dec 2026); the ERP holds no stock record for it, so whether it is covered cannot be told. | for the production planner, cannot tell: records missing |
| PLG-6199 | not held | `get_shortage_outlook` answers 404: "No planning group with id PLG-6199. The ERP holds no planning group with that id. Nothing else was looked up and nothing was saved." | nothing saved |

#### The outlook after a release

An order in the outlook counts as need whether it is planned or released, so its own reservation is not taken off the stock a second time. PRO-7202 is released by EMP-401 with 15 guard mesh panels ITM-2453 reserved: the outlook of PLG-6102 reads the same as before, ITM-2453 covered by POR-6301 due 4 Dec 2026. The readiness check of PRO-7203 reads the stock of the day alone: ITM-2453 short by 7, with 15 reserved for PRO-7202.
