### Late Production Order List

Late order lists of the planning groups PLG-6101 to PLG-6105; PLG-6199 is not held. The released orders PRO-7211 to PRO-7217 started on or before the company date, so none falls in a shortage outlook. The customer orders CSO-6201 to CSO-6204 and the confirmations OPC-7211 to OPC-7271 are added. PRO-7215 is complete and so not listed. `get_late_order_list` gives the whole case in one call; `get_late_order_rules` gives PJ-1 to PJ-5, `list_customer_orders` and `list_confirmations` list the records.

| Rule | What is worked out |
|---|---|
| PJ-1 | Released orders of the group, at its plant, started on or before the company date and not complete. |
| PJ-2 | The operation behind: the first confirmed for less than the order quantity. |
| PJ-3 | Hours left: setup where nothing is confirmed, plus run hours times the quantity left; 8 hours a working day, rounded up. |
| PJ-4 | Late when due before the company date; likely late when the working days to the due day, both counted, are fewer than needed; exactly enough is on time; no due day or routing cannot be told. |
| PJ-5 | The proposal: late orders to act on; otherwise cannot tell, records missing; otherwise no order late or likely late. |

Table heading `Draft late order list. For the production planner. No date changed.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `late`, `likely late`, `on time`, `cannot tell`, `none`. Proposals, the first that applies: `for the production planner, late orders to act on`; `for the production planner, cannot tell: records missing`; `for the production planner, no order late or likely late`. Saved with `save_late_order_list` (draft); `list_late_order_lists` lists the drafts; `get_late_order_group` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| PLG-6101 | an order past its due day, with the operation behind and the customer order | 2 rows. order PRO-7211 (PJ-4) late: PRO-7211, 40 of ITM-2401 Bearing bracket, CP-40 for CSO-6201 of CUS-5101 Marlow Reach Water, promised 4 Dec 2026: due 27 Nov 2026, before the company date; OP-20 fit the grease nipples behind, 25 of 40 confirmed; 0.75 hours left, 1 working day needed. | for the production planner, late orders to act on |
| PLG-6102 | an order due today with two working days of work left, likely late | 1 rows. order PRO-7213 (PJ-4) likely late: PRO-7213, 60 of ITM-2402 Coupling guard, CP-65 for CSO-6202 of CUS-5104 Northgate Building Services, promised 3 Dec 2026: due 30 Nov 2026, 1 working day to it; OP-10 assemble the guard behind, 10 of 60 confirmed; 10 hours left, 2 working days needed. | for the production planner, late orders to act on |
| PLG-6103 | exactly enough working days is on time, and a complete order is not listed | 2 rows. Every row on time | for the production planner, no order late or likely late |
| PLG-6104 | an order with no due day cannot be told | 1 rows. order PRO-7217 (PJ-4) cannot tell: PRO-7217, 24 of ITM-2404 Stuffing box, GV-50 for CSO-6204 of CUS-5103 Brackwater Irrigation Co-operative, promised 7 Dec 2026: OP-10 pack the stuffing box behind, 6 of 24 confirmed; 2.7 hours left, 1 working day needed; no due day is recorded, so whether it is late cannot be told. | for the production planner, cannot tell: records missing |
| PLG-6105 | no released order started | 1 rows. Every row none | for the production planner, no order late or likely late |
| PLG-6199 | not held | `get_late_order_list` answers 404: "No planning group with id PLG-6199. The ERP holds no planning group with that id. Nothing else was looked up and nothing was saved." | nothing saved |
