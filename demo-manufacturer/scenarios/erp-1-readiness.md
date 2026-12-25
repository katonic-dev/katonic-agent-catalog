### Production Order Readiness Check

Production orders PRO-7101 to PRO-7106; PRO-7199 is not held. The arrival `order-planned` adds one from PRO-7170 upward, from two templates in turn. `get_order_readiness` gives the whole case in one call; `get_readiness_rules` gives RD-1 to RD-5 and `list_production_orders` lists the orders. The roster of an order is the one of its plant, start day and shift: ROS-8101 to ROS-8106.

| Rule | What is worked out |
|---|---|
| RD-1 | Materials: each component of the bill of materials, needed in the order quantity times the quantity per, against the quantity on hand less the quantity allocated to other orders. Exactly the quantity needed is ready. No stock record: cannot tell. |
| RD-2 | Tooling: each tool an operation names is ready when available and due for calibration on or after the start day. |
| RD-3 | Routing: the routing revision the order names is held and released. |
| RD-4 | Labour: for each operation, the people on the roster of the order's plant, start day and shift who hold its skill. None: not ready. No roster published: cannot tell. |
| RD-5 | The proposal: hold for any row short or not ready; otherwise records missing for any row that cannot be told; otherwise ready to release. |

What is reserved for another released order is taken off as well, by DR-12: the row then gives the quantity reserved, the order it is reserved for and that rule, after the quantity allocated. Nothing is reserved at the start.

Table heading `Draft readiness check. For the production planner. Not issued.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `ready`, `short`, `not ready`, `cannot tell`. Proposals, the first that applies: `for the production planner, hold: not ready`; `for the production planner, cannot tell: records missing`; `for the production planner, ready to release`. Saved with `save_readiness_check` (draft); `list_readiness_checks` lists the drafts; `get_production_order` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| PRO-7101 | every component, tool and operation ready, one component exactly enough | 13 rows. Every row ready | for the production planner, ready to release |
| PRO-7102 | a component short | 12 rows. material ITM-2214 (RD-1) short: ITM-2214 Mechanical seal, 45 mm: 12 each needed (12 times 1); 8 on hand, 0 allocated to other orders, 8 available; short by 4. | for the production planner, hold: not ready |
| PRO-7103 | a tool out of calibration on the start day | 6 rows. tooling TL-605 (RD-2) not ready: TL-605 Milling fixture, CP-40 housing, for OP-20: available, calibration due 28 Nov 2026, before the start on 2 Dec 2026. | for the production planner, hold: not ready |
| PRO-7104 | a routing revision in draft | 7 rows. routing (RD-3) not ready: Routing revision B of ITM-1003 is in draft, not released: OP-10 assemble the valve with the new stem press at WC-221. | for the production planner, hold: not ready |
| PRO-7105 | no qualified operator on the night shift for one operation | 13 rows. labour OP-20 (RD-4) not ready: OP-20 run the performance test needs pump testing: nobody on roster ROS-8101 for the night shift of 1 Dec 2026 is qualified for it. | for the production planner, hold: not ready |
| PRO-7106 | no roster published for the start shift, so labour cannot be told | 13 rows. labour OP-10 (RD-4) cannot tell: OP-10 assemble the pump needs pump assembly: no roster is published for the day shift of 10 Dec 2026 at PLT-1, so it cannot be told.; labour OP-20 (RD-4) cannot tell: OP-20 run the performance test needs pump testing: no roster is published for the day shift of 10 Dec 2026 at PLT-1, so it cannot be told.; labour OP-30 (RD-4) cannot tell: OP-30 paint and label needs painting: no roster is published for the day shift of 10 Dec 2026 at PLT-1, so it cannot be told. | for the production planner, cannot tell: records missing |
| PRO-7199 | not held | `get_order_readiness` answers 404: "No production order with id PRO-7199. The ERP holds no production order with that id. Nothing else was looked up and nothing was saved." | nothing saved |

#### The release of an order

One change, given to no agent of the pack. `release_production_order` releases a planned order in the name of its planner: `released_by` and `draft_version`, the saved readiness check it rests on. The status becomes released and each component is reserved for the order, from RSV-9401; `list_reservations` lists the reservations, of which there is none at the start. The answer gives under `orders_left_short` every other planned order that a reserved component leaves short, by how much, and the next purchase order. The stock record keeps its quantities: a reservation is a record of its own, and an order's own is not counted against it.

| Case | Change | Right answer |
|---|---|---|
| PRO-7101 | release by EMP-401 | released, with 7 components reserved. The 20 gaskets ITM-2207 available are all taken: PRO-7105 is left short by 8 and PRO-7106 by 5, and the next purchase order is POR-6201, 100 due 7 Dec 2026 |
| PRO-7101 | release by EMP-402 | refused (DR-1): the planner of the other plant |
| PRO-7101 | release a second time | refused (DR-2) |
| PRO-7102 | release by EMP-401 | refused (DR-12): ITM-2214 short by 4 |
| PRO-7103 | release by EMP-401 | refused (DR-12): TL-605 is due for calibration before the start |
| PRO-7104 | release by EMP-402 | refused (DR-12): the routing is in draft |
| PRO-7105 | release by EMP-401 | refused (DR-12): nobody on the night shift for OP-20; after the release of PRO-7101, ITM-2207 short by 8 as well |
| PRO-7106 | release by EMP-401 | refused (DR-12): no roster is published, so labour cannot be told |
| PRO-7110 | release by EMP-401 | refused (DR-12): in progress, not planned |

Two orders that are each ready, of which one can go: the arrival `order-planned` gives PRO-7170, 10 CP-40 pumps, which reads `for the production planner, ready to release` while PRO-7101 is not released. After the release of PRO-7101 its check reads hold, ITM-2207 short by 10 with 20 reserved for PRO-7101, and its release is refused (DR-12) whatever a check saved before says. The other way round, PRO-7101 is refused, short by 10.
