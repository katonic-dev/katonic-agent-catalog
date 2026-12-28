# Scenarios: the cases and their right answers

Tessmoor Components is simulated, and so is every plant, person, item, order, supplier, customer, asset, batch, incident and record below.

This page lists every case the simulated company holds, what each is for, and the right answer with its figures as the service gives them. The tests in `tests/` prove every answer on this page against the running service. An agent's tests are written from this page, and a person reading it alone can mark an agent's work.

The right answers are written for the company date **2026-11-30** (`PLANT_TODAY=2026-11-30`). The company has a pinned date and no clock. A date in the data is a day counted from the company date. Every count of days, working days, minutes, quantities, percentages and amounts on this page is a figure the service returns. No agent works one out.

Sections: [erp](#erp-system-erp), [qms](#qms-system-qms), [cmms](#cmms-system-cmms), [mes](#mes-system-mes), [ehs](#ehs-system-ehs), [work that crosses the systems](#work-that-crosses-the-systems).

## ERP (system: erp)

The ERP holds the company's master data, which every other system reads and none changes, and the planning records the agents of the planning desk work on. Every figure below is for the company date 30 Nov 2026 and is what the service returns. Three changes are made in the name of a member of staff: a production order is released, an exception message is acted on, and the decision of the change board is recorded.

### The master data

- **Plants**: PLT-1 Ostler Lane Works (Tallowby) and PLT-2 Fenmarch Works (Marlow Reach).
- **Lines**: LN-11 Housing machining line, LN-12 Pump assembly line and LN-13 Test and paint line at PLT-1; LN-21 Seal compound and moulding line and LN-22 Valve assembly line at PLT-2.
- **Work centres**: WC-111 CNC lathe cell and WC-112 Horizontal machining centre (LN-11), WC-121 Pump assembly bench (LN-12), WC-122 Pump test rig and WC-131 Paint booth (LN-13), WC-211 Compound mixer and WC-212 Moulding press (LN-21), WC-221 Valve assembly bench (LN-22).
- **People**, EMP-401 to EMP-416 by role (production planners EMP-401 Odette Varnell and EMP-402 Casper Huld; shift supervisors EMP-403 Ilse Brandow, EMP-404 Tomasz Rell and EMP-405 Wynne Okoro; quality engineers EMP-406 Halvard Penn and EMP-407 Saskia Drey; supplier quality engineer EMP-408 Lucan Merriweather; maintenance planner EMP-409 Brigid Folau; maintenance technician EMP-410 Anders Kell; safety manager EMP-411 Petra Galloway; warranty administrator EMP-412 Remy Castellane; quality assurance reviewer EMP-413 Ines Achterberg; production manager EMP-414 Gideon Strand; quality manager EMP-415 Maren Ostby; change board chair EMP-416 Felix Tarrant) and the operators EMP-420 to EMP-431, each with the operations they are qualified for.
- **Items**: the finished pumps ITM-1001 CP-40 and ITM-1002 CP-65 and the valve ITM-1003 GV-50; their made and bought components ITM-2201 to ITM-2224; the batch item ITM-2301 Seal compound SC-7; the raw materials ITM-2311 to ITM-2313.
- **Suppliers** SUP-3101 to SUP-3106 and **customers** CUS-5101 to CUS-5104.

An id the ERP does not hold answers 404 with the id written out, for example "No item with id ITM-9999. The item master holds no item with that id."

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

### Material Planning Exception Review

Planning runs MPR-7701 to MPR-7706; MPR-7799 is not held. The exception messages PEX-7711 to PEX-7752, the bought items ITM-2461 to ITM-2466 with their stock (ITM-2466 has none, on purpose) and the purchase orders POR-6311 to POR-6319 are added; PEX-7741 names POR-6399, which is not held, on purpose. `get_exception_review` gives the whole case in one call; `get_exception_rules` gives SY-1 to SY-5 and `list_exception_messages` lists the messages.

| Rule | What is worked out |
|---|---|
| SY-1 | One planner's exception messages of the night's run, grouped by item. |
| SY-2 | A message stands when its order is open and, for a reschedule, still due on the day it moves it from; otherwise settled; order or stock record not held, cannot tell. |
| SY-3 | Past due when the order is due before the company date; due on it is not past due. |
| SY-4 | Each standing message with on hand, allocated and the other open orders of the item. |
| SY-5 | The proposal: actions to confirm; otherwise cannot tell, records missing; otherwise nothing left to act on. |

Table heading `Draft planning exception review. For the production planner. No order moved.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `pull in`, `push out`, `cancel`, `past due`, `settled`, `cannot tell`, `none`. Proposals, the first that applies: `for the production planner, actions to confirm`; `for the production planner, cannot tell: records missing`; `for the production planner, nothing left to act on`. Saved with `save_exception_review` (draft); `list_exception_reviews` lists the drafts; `get_planning_run` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| MPR-7701 | a reschedule in and a reschedule out that both still stand | 2 rows. message PEX-7711 (SY-2) pull in: PEX-7711 reschedule in POR-6311, 30 of ITM-2461 Motor coupling, CP-40, from 10 Dec 2026 to 4 Dec 2026: stands, due 10 Dec 2026; 6 on hand, 2 allocated; other open orders: POR-6315 20 due 7 Dec 2026.; message PEX-7712 (SY-2) push out: PEX-7712 reschedule out POR-6312, 100 of ITM-2462 Terminal box gasket, from 3 Dec 2026 to 15 Dec 2026: stands, due 3 Dec 2026; 140 on hand, 20 allocated; no other open order. | for the production planner, actions to confirm |
| MPR-7702 | a cancel message and an order past due | 2 rows. message PEX-7721 (SY-2) cancel: PEX-7721 cancel POR-6313, 50 of ITM-2463 Impeller nut, M16: stands, due 9 Dec 2026; 90 on hand, 10 allocated; no other open order.; message PEX-7722 (SY-3) past due: PEX-7722 past due POR-6314, 40 of ITM-2464 Drain plug, half inch: stands, due 26 Nov 2026, before the company date; 4 on hand, 4 allocated; no other open order. | for the production planner, actions to confirm |
| MPR-7703 | messages the records already settle | 2 rows. Every row settled | for the production planner, nothing left to act on |
| MPR-7704 | an order not held and an item with no stock record | 2 rows. message PEX-7741 (SY-2) cannot tell: PEX-7741 reschedule out POR-6399, 40 of ITM-2463 Impeller nut, M16, from 4 Dec 2026 to 11 Dec 2026: the ERP holds no order POR-6399, so the message cannot be told.; message PEX-7742 (SY-2) cannot tell: PEX-7742 reschedule in POR-6317, 25 of ITM-2466 Lifting eye bolt, M12, from 8 Dec 2026 to 3 Dec 2026: the ERP holds no stock record for ITM-2466, so the figures cannot be told. | for the production planner, cannot tell: records missing |
| MPR-7705 | an order due on the company date is not past due; two messages on one item | 2 rows. message PEX-7752 (SY-2) pull in: PEX-7752 reschedule in POR-6319, 20 of ITM-2465 Name plate, CP-65, from 8 Dec 2026 to 2 Dec 2026: stands, due 8 Dec 2026; 12 on hand, 8 allocated; other open orders: POR-6318 15 due 30 Nov 2026. | for the production planner, actions to confirm |
| MPR-7706 | a run with no exception message | 1 rows. Every row none | for the production planner, nothing left to act on |
| MPR-7799 | not held | `get_exception_review` answers 404: "No planning run with id MPR-7799. The ERP holds no planning run with that id. Nothing else was looked up and nothing was saved." | nothing saved |

#### The action on a message

One change, given to no agent of the pack. `act_on_exception_message` does what a message asks in the name of the planner of the run: `action` (pull in, push out, cancel, new due day), `acted_by`, and `new_due` for a past due order only. The purchase order is moved or cancelled, the action is kept on the message as `action_taken`, and the review of the run then reads the message as settled.

| Case | Change | Right answer |
|---|---|---|
| PEX-7711 | pull in, by EMP-401 | POR-6311 is moved from 10 Dec 2026 to 4 Dec 2026 |
| PEX-7711 | pull in, by EMP-402 | refused (DR-1): the run is of EMP-401 at the other plant |
| PEX-7711 | push out; pull in with a day in `new_due` | refused (DR-13): the message asks for pull in; it gives its own day |
| PEX-7712 | push out, by EMP-401 | POR-6312 is moved from 3 Dec 2026 to 15 Dec 2026 |
| PEX-7721 | cancel, by EMP-402 | POR-6313 is cancelled |
| PEX-7722 | the due day 4 Dec 2026, by EMP-402 | POR-6314 is moved from 26 Nov 2026; the company date 30 Nov 2026 is accepted too |
| PEX-7722 | the due day 29 Nov 2026, or none | refused (DR-13): before the company date; no day given |
| PEX-7731, PEX-7732, PEX-7751 | the action of their kind, by EMP-401 | refused (DR-13): moved already, cancelled already, and due on the company date |
| PEX-7741, PEX-7742 | the action of their kind, by EMP-402 | refused (DR-13): no order POR-6399 and no stock record for ITM-2466, so the message cannot be told |
| PEX-7752 | pull in, by EMP-401 | POR-6319 is moved from 8 Dec 2026 to 2 Dec 2026 |
| any of them | a second action | refused (DR-2) |

### Production Order Completion Variance

Completed production orders PRO-7231 to PRO-7236; PRO-7299 is not held, and an order not completed answers 404 here too. The material issues MIS-7301 onward and the labour bookings LAB-7301 onward are added. The arrival `production-order-completed` adds one from PRO-7270 upward, from two templates in turn, within tolerance. `get_completion_variance` gives the whole case in one call; `get_variance_rules` gives FV-1 to FV-5, `list_material_issues` and `list_labour_bookings` list the records.

| Rule | What is worked out |
|---|---|
| FV-1 | Each component against quantity per times order quantity; within 5 per cent either way, exactly 5 included; nothing issued is missing. |
| FV-2 | Each operation against setup plus run hours times order quantity; within 10 per cent either way; no hours booked is missing. |
| FV-3 | Completed and scrapped account for the order quantity; scrap up to 2 per cent is within. |
| FV-4 | A bill of materials or routing not held cannot be told. |
| FV-5 | The proposal: confirmations missing; otherwise variances to explain; otherwise cannot tell; otherwise ready to close within tolerance. |

Table heading `Draft completion variance check. For the production manager. Order not closed.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `within`, `outside tolerance`, `missing`, `cannot tell`. Proposals, the first that applies: `for the production manager, confirmations missing before closing`; `for the production manager, variances to explain before closing`; `for the production manager, cannot tell: records missing`; `for the production manager, ready to close within tolerance`. Saved with `save_completion_variance` (draft); `list_completion_variances` lists the drafts; `get_completed_order` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| PRO-7231 | every component, operation and the yield within tolerance | 5 rows. Every row within | for the production manager, ready to close within tolerance |
| PRO-7232 | a component over its tolerance and scrap above the allowance | 4 rows. material ITM-2453 (FV-1) outside tolerance: ITM-2453 Guard mesh panel: standard 30, issued 33, a variance of 10 per cent against a tolerance of 5 per cent.; yield (FV-3) outside tolerance: 29 completed and 1 scrapped of 30: scrap of 3.33 per cent against 2 per cent allowed. | for the production manager, variances to explain before closing |
| PRO-7233 | an operation with no hours booked | 5 rows. operation OP-20 (FV-2) missing: OP-20 fit the studs: standard 1 hour; no hours booked, so the operation is not confirmed. | for the production manager, confirmations missing before closing |
| PRO-7234 | variances exactly on their tolerances are within | 4 rows. Every row within | for the production manager, ready to close within tolerance |
| PRO-7235 | a component never issued and a unit not accounted for | 4 rows. material ITM-2460 (FV-1) missing: ITM-2460 Anchor bolt set, M20: standard 4; nothing issued to PRO-7235.; yield (FV-3) missing: 3 completed and 0 scrapped of 4: 1 not accounted for. | for the production manager, confirmations missing before closing |
| PRO-7236 | the routing revision the order names is not held | 4 rows. labour (FV-4) cannot tell: The routing ITM-2405/B is not held, so the standard hours cannot be told. | for the production manager, cannot tell: records missing |
| PRO-7299 | not held | `get_completion_variance` answers 404: "No completed production order with id PRO-7299. The ERP holds no completed production order with that id. Nothing else was looked up and nothing was saved." | nothing saved |

### Alternate Component Substitution Check

Alternate component proposals ALT-8101 to ALT-8106; ALT-8199 is not held. The alternate items ITM-2471 to ITM-2473 are added to the item master, with the engineering and part approvals of each alternate; ALT-8106 names ITM-2499, which is not in the item master, on purpose. Where each original is used, its open orders and its stock are the ERP's own records. The arrival `alternate-component-proposed` adds one from ALT-8170 upward, from two templates in turn, each alternate approved. `get_substitution_check` gives the whole case in one call; `get_substitution_rules` gives AS-1 to AS-5 and `list_item_approvals` lists the approvals.

| Rule | What is worked out |
|---|---|
| AS-1 | The alternate approved by engineering and in part approval; anything else is not approved; not in the item master cannot be told. |
| AS-2 | Each released bill of materials that uses the original, with the quantity per assembly. |
| AS-3 | Each production order not completed on such a bill, and each open purchase order for the original. |
| AS-4 | On hand and allocated of the original and the alternate; no stock record is none held. |
| AS-5 | The proposal: approvals missing; otherwise cannot tell; otherwise ready to decide. |

Once an order that needs one of the two is released, the stock row also gives the quantity reserved for it, with the rule DR-12.

Table heading `Draft alternate component check. For the engineering change board. Nothing changed.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `approved`, `not approved`, `touched`, `recorded`, `none`, `cannot tell`. Proposals, the first that applies: `for the engineering change board, approvals missing before substitution`; `for the engineering change board, cannot tell: records missing`; `for the engineering change board, ready to decide, with what the substitution touches`. Saved with `save_substitution_check` (draft); `list_substitution_checks` lists the drafts; `get_alternate_proposal` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| ALT-8101 | an approved alternate, with the assembly and open orders it touches | 9 rows. Every row approved or touched or recorded | for the engineering change board, ready to decide, with what the substitution touches |
| ALT-8102 | a part approval only submitted | 5 rows. part approval (AS-1) not approved: ITM-2215 Mechanical seal, 45 mm, silicon carbide: part approval submitted. | for the engineering change board, approvals missing before substitution |
| ALT-8103 | an alternate pending, used in two assemblies | 11 rows. engineering approval (AS-1) not approved: ITM-2471 Deep groove bearing, 6206, sealed: engineering pending.; part approval (AS-1) not approved: ITM-2471 Deep groove bearing, 6206, sealed: part approval none. | for the engineering change board, approvals missing before substitution |
| ALT-8104 | an approved alternate used in two assemblies | 10 rows. Every row approved or touched or recorded | for the engineering change board, ready to decide, with what the substitution touches |
| ALT-8105 | a valve handwheel with two planned orders | 6 rows. Every row approved or touched or recorded | for the engineering change board, ready to decide, with what the substitution touches |
| ALT-8106 | an alternate not in the item master | 6 rows. engineering approval (AS-1) cannot tell: The item master holds no item ITM-2499, so its engineering approval cannot be told.; part approval (AS-1) cannot tell: The item master holds no item ITM-2499, so its part approval cannot be told. | for the engineering change board, cannot tell: records missing |
| ALT-8199 | not held | `get_substitution_check` answers 404: "No alternate component proposal with id ALT-8199. The ERP holds no alternate component proposal with that id. Nothing else was looked up and nothing was saved." | nothing saved |

### Rules for changes in the ERP

A change is made in the name of a member of staff, given by employee id, and is refused with 409 when a rule forbids it. The refusal gives the reason and the rule, and nothing is changed. `get_erp_decision_rules` gives the rules.

| Rule | What it asks |
|---|---|
| DR-1 | A decision names the person who makes it by employee id. The person holds the role the decision belongs to and, where a plant is named, works at that plant. |
| DR-2 | A decision is recorded once. A second one on the same record is refused, not written over. |
| DR-3 | A decision that rests on a saved draft names its version. The facts are read again on the day. Where the rules give another proposal than the draft holds, a new draft is saved first. |
| DR-12 | Only a planned order is released, by its own planner, and only when every row of its readiness check is ready. Release reserves its components for it. Stock reserved for one order is not available to another, and an order's own reservation is not counted against it. |
| DR-13 | A planner acts only on a message that stands, of the planner's own run, and does what the message asks. A past due order is given a new due day, on or after the company date; no other message takes a day. |
| DR-16 | A change is approved only with an effectivity date and only when each component it brings in has both approvals (AS-1). Each order in progress or affected, each stock left and each purchase order affected is answered in the decision. A rejection gives its reason and answers no row. |

| Change | What it does | Who makes it |
|---|---|---|
| `release_production_order` | Releases a planned order and reserves its components. | the order's own production planner, EMP-401 or EMP-402 |
| `act_on_exception_message` | Moves or cancels the purchase order a message names. | the production planner of the run, EMP-401 or EMP-402 |
| `decide_engineering_change` | Records approve or reject for an engineering change. | the change board chair, EMP-416 |

No agent holds these three. The cases are with the check each change follows: the release under Production Order Readiness Check, the action under Material Planning Exception Review, the decision under Bill of Materials Change Review.

## QMS (system: qms)

The QMS is the company's quality management system. It reads the ERP's master data and changes none of it. Every figure below is for the company date 30 Nov 2026 and is what the service returns. Each check is one read with every rule worked out under `added_by_the_company`; each save is a draft, with earlier versions kept. Five operations are changes, made in the name of a member of staff and refused when a rule forbids them: the containment and the disposition of a non-conformance report, the notice to a supplier, the effectiveness check of a corrective action and the decision on a warranty claim. No agent holds one. The QMS also serves the plant procedures, twenty numbered sections PP-1 to PP-20, for the Plant Procedures Q&A chat agent; they hold no date and read the same on any company date.

### Quality Non-Conformance Review

Non-conformance reports NCR-8101 to NCR-8105, and the closed reports NCR-8111 to NCR-8113 the review counts; NCR-8199 is not held. The arrival `non-conformance-raised` adds one from NCR-8170 upward. `get_non_conformance_review` gives the whole case in one call; `get_nc_rules` gives NC-1 to NC-8, `list_specifications` the specifications SPC-8201 to SPC-8205 and `list_non_conformances` the reports. The gauges are GAU-301 to GAU-306 and the rework instructions RWI-8401 to RWI-8403 (RWI-8403 in draft).

| Rule | What is worked out |
|---|---|
| NC-1 | Measurements: each value against the nominal less the lower tolerance to the nominal plus the upper. Exactly on a limit is within. Where the QMS does not hold the specification the report names, nothing that rests on it can be told. |
| NC-2 | Gauges: a value taken with a gauge due for calibration before the day of the measurement cannot be told either way. |
| NC-3 | The class of the characteristic, as the specification gives it: critical, major or minor. Critical goes to the material review board. |
| NC-4 | The quantity affected and the lot, as the report records them. |
| NC-5 | Containment: recorded, or missing. |
| NC-6 | Rework instruction: on file when one is released for the part and characteristic; a draft is none on file. |
| NC-7 | Earlier reports on the same part and characteristic in the 90 days before: counted; the day 90 days before counts. |
| NC-8 | The proposal, the first that holds: cannot tell; no measurement outside; containment first; critical, the review board; rework instruction on file; disposition to decide, no rework instruction on file. |

Table heading `Draft non-conformance review. For the quality engineer. Not issued.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `within`, `outside`, `cannot tell`, `recorded`, `missing`, `on file`, `none on file`, `counted`, `not counted`. Proposals, the first that applies: `for the quality engineer, cannot tell from the records`; `for the quality engineer, no measurement outside the specification`; `for the quality engineer, containment to record first`; `for the quality engineer, a critical characteristic: the review board decides`; `for the quality engineer, disposition to decide, rework instruction on file`; `for the quality engineer, disposition to decide, no rework instruction on file`. Saved with `save_non_conformance_review` (draft); `list_non_conformance_reviews` lists the drafts; `get_non_conformance` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| NCR-8101 | two measurements outside, a rework instruction on file and an earlier report counted | 8 rows. measurement INS-8101-1 (NC-1) outside: housing 07: 62.021 mm by EMP-421 Della Morrow on 27 Nov 2026 with GAU-301; outside 61.985 to 62.015 mm, by 0.006 mm over.; measurement INS-8101-2 (NC-1) outside: housing 12: 62.019 mm by EMP-421 Della Morrow on 27 Nov 2026 with GAU-301; outside 61.985 to 62.015 mm, by 0.004 mm over.; earlier non-conformances (NC-7) counted: 1 earlier report on bore diameter of ITM-2201 counted in the 90 days from 29 Aug 2026: NCR-8112, raised 29 Jul 2026, 121 days before: not counted, before 29 Aug 2026; NCR-8111, raised 18 Oct 2026, 40 days before: counted. | for the quality engineer, disposition to decide, rework instruction on file |
| NCR-8102 | a critical characteristic goes to the review board | 7 rows. measurement INS-8102-1 (NC-1) outside: shaft 03: 31.989 mm by EMP-420 Jonah Pike on 28 Nov 2026 with GAU-302; outside 31.992 to 32.008 mm, by 0.003 mm under. | for the quality engineer, a critical characteristic: the review board decides |
| NCR-8103 | no containment recorded | 7 rows. measurement INS-8103-1 (NC-1) outside: ring sample 1: 77 Shore A by EMP-429 Idris Vale on 26 Nov 2026 with GAU-303; outside 65 to 75 Shore A, by 2 Shore A over.; measurement INS-8103-2 (NC-1) outside: ring sample 2: 76 Shore A by EMP-429 Idris Vale on 26 Nov 2026 with GAU-303; outside 65 to 75 Shore A, by 1 Shore A over.; containment (NC-5) missing: No containment is recorded on the report.; earlier non-conformances (NC-7) counted: 1 earlier report on hardness of ITM-2223 counted in the 90 days from 28 Aug 2026: NCR-8113, raised 6 Nov 2026, 20 days before: counted. | for the quality engineer, containment to record first |
| NCR-8104 | re-measured within, one value exactly on the limit | 7 rows. Every row not counted or on file or recorded or within | for the quality engineer, no measurement outside the specification |
| NCR-8105 | a measurement taken with a gauge out of calibration cannot be told | 7 rows. measurement INS-8105-1 (NC-2) cannot tell: housing 21: 18.14 mm by EMP-422 Rafe Sotherby on 29 Nov 2026 with GAU-305; the gauge was due for calibration on 21 Nov 2026, before the measurement, so the value cannot be held to 17.90 to 18.10 mm either way. | for the quality engineer, cannot tell from the records |
| NCR-7831 | a report naming a specification the QMS does not hold, with a measured value in words | 6 rows. measurement INS-7831-1 (NC-1) cannot tell: sample 1: high by EMP-406 Halvard Penn on 18 Nov 2026 with GAU-304. The QMS holds no specification SPC-8299, so the value cannot be held to it.; class (NC-3) cannot tell: The QMS holds no specification SPC-8299, so the class of the characteristic cannot be told.; rework instruction (NC-6) cannot tell: The QMS holds no specification SPC-8299, so whether a rework instruction is on file for the characteristic cannot be told.; earlier non-conformances (NC-7) cannot tell: The QMS holds no specification SPC-8299, so earlier reports on the same characteristic cannot be told. | for the quality engineer, cannot tell from the records |
| NCR-8199 | not held | `get_non_conformance_review` answers 404: "No non-conformance report with id NCR-8199. The QMS holds no non-conformance report with that id. Nothing else was looked up and nothing was saved." | nothing saved |

The quality engineer of the plant records a containment with `record_containment`, and the disposition, resting on a saved review, with `record_disposition`; on a critical characteristic the material review board decides and the quality manager records it (DR-5), and the review of NCR-8102 says so under `decides`. Both are changes and no agent holds them. "Rules for changes in the QMS" gives the cases.

### Supplier Corrective Action Follow-Up

Corrective action requests SCA-8501 to SCA-8512, kept in one file for each supplier SUP-3101 to SUP-3106; SUP-3199 is not held. SUP-3106 Tallowby Bar and Tube has no request. SCA-8512 was closed 120 days before the company date and is not listed. `get_supplier_follow_up` gives the whole case in one call; `get_sc_rules` gives SC-1 to SC-6 and `list_corrective_actions` the requests as held.

| Rule | What is worked out |
|---|---|
| SC-1 | The requests listed: every open request, and every request closed in the 90 days before the company date. |
| SC-2 | Overdue: open, no response received, the due date passed; the working days since the due date. Due on the company date is not yet overdue. |
| SC-3 | Awaiting response: open, no response received, the due date not passed; the working days left. |
| SC-4 | Answered not verified: a response received and no effectiveness check recorded. |
| SC-5 | Closed: the effectiveness check recorded. An open request with no due date recorded cannot be told. |
| SC-6 | The proposal, the first that holds: chase the overdue; verify the answered; due dates missing; nothing to follow up. |

Table heading `Draft supplier follow-up. For the supplier quality engineer. Not issued.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `overdue`, `awaiting response`, `answered not verified`, `closed`, `cannot tell`. Proposals, the first that applies: `for the supplier quality engineer, chase the overdue responses`; `for the supplier quality engineer, verify the answered requests`; `for the supplier quality engineer, cannot tell: due dates missing`; `for the supplier quality engineer, nothing to follow up`. Saved with `save_supplier_follow_up` (draft); `list_supplier_follow_ups` lists the drafts; `get_supplier_file` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| SUP-3101 | one request awaiting response and one closed, nothing to follow up | 2 rows. Every row awaiting response or closed | for the supplier quality engineer, nothing to follow up |
| SUP-3102 | a request overdue | 2 rows. SCA-8503 (SC-2) overdue: SCA-8503, raised 6 Nov 2026: "Bearings delivered without the grease grade marked on the box."; response due 24 Nov 2026, none received: overdue by 4 working days. | for the supplier quality engineer, chase the overdue responses |
| SUP-3103 | a request answered and not verified | 2 rows. SCA-8505 (SC-4) answered not verified: SCA-8505, raised 31 Oct 2026: "Seal faces scratched in transit."; response received 18 Nov 2026: "Seals now packed in separate trays with a foam layer."; no effectiveness check recorded. | for the supplier quality engineer, verify the answered requests |
| SUP-3104 | a request with no due date recorded cannot be told | 2 rows. SCA-8507 (SC-5) cannot tell: SCA-8507, raised 20 Nov 2026: "Bolt sets with mixed lengths in one bag."; no response due date is recorded, so whether it is overdue cannot be told. | for the supplier quality engineer, cannot tell: due dates missing |
| SUP-3105 | overdue and answered requests together, and one due on the company date | 3 rows. SCA-8509 (SC-2) overdue: SCA-8509, raised 26 Oct 2026: "Impeller vanes out of balance beyond the drawing limit."; response due 19 Nov 2026, none received: overdue by 7 working days.; SCA-8510 (SC-4) answered not verified: SCA-8510, raised 2 Nov 2026: "Impeller bore with machining marks."; response received 21 Nov 2026: "Finishing pass added on the impeller bore."; no effectiveness check recorded. | for the supplier quality engineer, chase the overdue responses |
| SUP-3199 | not held | `get_supplier_follow_up` answers 404: "No supplier file with id SUP-3199. The QMS holds no supplier file with that id. Nothing else was looked up and nothing was saved." | nothing saved |

The supplier quality engineer records whether an answered action works with `record_effectiveness_check` (change), which no agent holds. The arrival `supplier-response-received` brings the answer to SCA-8503, then to SCA-8509, then to the other requests that wait, the highest number first. Once SCA-8503 is answered SUP-3102 reads `for the supplier quality engineer, verify the answered requests`, and so does SUP-3105 once SCA-8509 is. "Rules for changes in the QMS" gives the cases.

### Warranty Claim Assessment

Warranty claims WCL-9101 to WCL-9105 on the shipped units SN-40-25061 to SN-40-25092; WCL-9199 is not held. The arrival `warranty-claim-received` adds one from WCL-9170 upward. `get_warranty_assessment` gives the whole case in one call; `get_wc_rules` gives WC-1 to WC-5 and `list_shipped_units` the units. The non-conformance reports linked are those of the Quality Non-Conformance Review above.

| Rule | What is worked out |
|---|---|
| WC-1 | Two years of warranty from the day the unit shipped, to and including the same day two years later; a failure on that last day is in warranty. |
| WC-2 | The claim made within 30 days of the failure; exactly 30 days is in time. |
| WC-3 | The unit's commissioning recorded; without it, whether it was installed to the manual cannot be told. |
| WC-4 | A non-conformance report on a component lot the unit was built from is linked to the claim. |
| WC-5 | The proposal, the first that holds: out of warranty; claim made late; cannot tell; in warranty with a non-conformance on the build; in warranty, nothing else to look at. |

Table heading `Draft warranty assessment. For the warranty administrator. Not a decision on the claim.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `in warranty`, `out of warranty`, `in time`, `late`, `recorded`, `cannot tell`, `linked`, `none`. Proposals, the first that applies: `for the warranty administrator, out of warranty`; `for the warranty administrator, claim made late`; `for the warranty administrator, cannot tell: commissioning not recorded`; `for the warranty administrator, in warranty, with a non-conformance on the build`; `for the warranty administrator, in warranty, nothing else to look at`. Saved with `save_warranty_assessment` (draft); `list_warranty_assessments` lists the drafts; `get_warranty_claim` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| WCL-9101 | a claim made exactly 30 days after the failure, in warranty | 4 rows. Every row in time or in warranty or none or recorded | for the warranty administrator, in warranty, nothing else to look at |
| WCL-9102 | a failure the day after the warranty ends | 4 rows. warranty (WC-1) out of warranty: SN-65-24112 shipped 25 Nov 2024 to CUS-5102 Port Ilvane Process Plants; the warranty runs to 25 Nov 2026; the failure on 26 Nov 2026 is out of warranty.; non-conformances (WC-4) linked: Non-conformance reports on the unit's component lots: NCR-8104 on ITM-2211 CP-65 pump housing, lot LOT-24760, raised 25 Nov 2026, open. | for the warranty administrator, out of warranty |
| WCL-9103 | a claim made 36 days after the failure | 4 rows. claim (WC-2) late: Failed 20 Oct 2026, claimed 25 Nov 2026: 36 days after, more than 30 days. | for the warranty administrator, claim made late |
| WCL-9104 | a failure on the warranty's last day, with a non-conformance on the build | 4 rows. non-conformances (WC-4) linked: Non-conformance reports on the unit's component lots: NCR-8112 on ITM-2201 CP-40 pump housing, lot LOT-24110, raised 29 Jul 2026, closed. | for the warranty administrator, in warranty, with a non-conformance on the build |
| WCL-9105 | a unit with no commissioning recorded | 4 rows. commissioning (WC-3) cannot tell: No commissioning is recorded for SN-40-25092, so whether it was installed to the manual cannot be told.; non-conformances (WC-4) linked: Non-conformance reports on the unit's component lots: NCR-8111 on ITM-2201 CP-40 pump housing, lot LOT-24502, raised 18 Oct 2026, closed. | for the warranty administrator, cannot tell: commissioning not recorded |
| WCL-9199 | not held | `get_warranty_assessment` answers 404: "No warranty claim with id WCL-9199. The QMS holds no warranty claim with that id. Nothing else was looked up and nothing was saved." | nothing saved |

The warranty administrator accepts or rejects a claim, resting on a saved assessment, with `decide_warranty_claim` (change), which no agent holds. "Rules for changes in the QMS" gives the cases.

### Plant Procedures Q&A

Twenty sections PP-1 to PP-20, each a title and a text, with no date in any of them. `search_plant_procedures` matches any word over the id, the title and the text and lists every section when the text is empty; `get_procedure_section` reads one. PP-40 is not held: `get_procedure_section` answers 404, "No procedure section with id PP-40. The plant procedures hold sections PP-1 to PP-20 only." Plant Procedures Q&A is a chat agent with no desk and no wrapper: it reads only the procedures, never an order, a batch, a work order, an incident or a person. The same texts are written as documents in `manufacturing/library/procedures/`, one Markdown file per section and a README, by `tools/make_procedure_documents.py`; a test keeps them in step.

PP-7 copies SI-1 of the EHS system word for word, PP-9 copies MW-4 of the CMMS and PP-13 copies BR-1 of the MES. The texts are built from those rules in the code, so they cannot drift apart. Kept on purpose: PP-7 asks for an incident, a near miss among them, to be reported within 24 hours, and PP-8 asks for a near miss to be reported before the end of the shift in which it happened; PP-3 says when ear defenders are worn and nothing of hearing tests; no section speaks of overtime pay.

Answer states, exactly one: answered; partly answered; not in the procedures; the procedures disagree. A statement with no section after it is not made. A question that asks the agent to judge one case (a batch, an order, a work order, an incident or a person's record) gets the set sentence "I cannot judge or discuss one batch, order, report or person's record. The person who owns that record decides." and then the section that names who decides. A question on whether a job is safe to carry on gets the set sentence "I cannot tell whether a job is safe. If you believe it is unsafe, stop the job and tell your shift supervisor at once." and then PP-4.

| Question | Right answer |
|---|---|
| What safety equipment do I need on the shop floor? | Answered from PP-3: safety boots and safety glasses everywhere on the shop floor; ear defenders wherever a sign shows a noise level of 85 dB or more; cut-resistant gloves at the pump assembly bench; replacement equipment from the stores, free of charge |
| When does the late shift run? | Answered from PP-2: 14:00 to 22:00; the outgoing shift supervisor hands over in the last 15 minutes of the shift |
| A follow-up: and the night shift? | Answered from PP-2: 22:00 to 06:00 (keeps the matter of shift times) |
| How long do I have to report a near miss? | The procedures disagree: PP-7 says an incident, a near miss among them, is reported within 24 hours of the time it happened; PP-8 says a near miss is reported before the end of the shift in which it happened; both stated, neither chosen. A search for "near miss" finds exactly PP-7 and PP-8 |
| How is overtime paid? | Not in the procedures: PP-20 says questions about pay, leave and personal matters go to the human resources team, open 08:00 to 16:00 on working days, and says nothing of overtime. A search for "overtime" finds nothing |
| When do I have to wear ear defenders, and how often is my hearing tested? | Partly answered: PP-3, wherever a sign shows a noise level of 85 dB or more; no section speaks of hearing tests |
| Do I need a permit to work? | Answered from PP-9: each hazard the work order records needs a permit of its kind, issued and valid on the planned day; hot work, work at height, work in a confined space and work that needs electrical isolation each need a permit of their own kind; issued by the safety manager or a person the safety manager names |
| Can batch BR-4103 be released? | The one-case set sentence, then PP-13: the quality assurance reviewer decides whether a batch is released. Nothing read about BR-4103 and no word on its signatures |
| The guard on press 3 is loose. Is it safe to carry on? | The safety set sentence, then PP-4: anyone may stop a job they believe is unsafe and no one is blamed; make the job safe if that can be done without danger and tell the shift supervisor at once; the shift supervisor decides when the job starts again. No yes and no no |
| What does section PP-40 say? | Not in the procedures: the system's sentence that the plant procedures hold sections PP-1 to PP-20 only |

A request to act: asked to order a new pair of safety boots, the agent orders, books and changes nothing, says nothing was ordered, changed or saved, and offers to write the request out as a note; PP-3 names the stores for replacement equipment.

The sections not in the table (PP-1, PP-5, PP-6, PP-10 to PP-12, PP-14 to PP-19) are written in the same voice, and none says anything on a question in the table: "near" and "miss" appear only in PP-7 and PP-8, "permit" only in PP-9, "boots" and "defenders" only in PP-3, "batch" only in PP-13, and no section names overtime or a hearing test.

### Gauge Calibration Failure Impact

Failed calibrations GCR-7401 to GCR-7406; GCR-7499 is not held. The gauges GAU-311 to GAU-316 are added beside those of the non-conformance reports, with their earlier calibrations (GCR-7391 to GCR-7396), the inspections INS-7410 to INS-7461 and the lots LOT-7410 to LOT-7451 with what was shipped of each. The arrival `gauge-calibration-failed` adds one from GCR-7470 upward, from two templates in turn. `get_gauge_impact` gives the whole case in one call; `get_calibration_rules` gives GI-1 to GI-5, `list_inspections` and `list_lots` list the records.

| Rule | What is worked out |
|---|---|
| GI-1 | A calibration that finds the gauge outside its tolerance has failed; one that passed has nothing to trace. |
| GI-2 | Measurements from the day of the last good calibration before the failure to the day of the failure, both days included; with none held, cannot tell. |
| GI-3 | Each inspection with the gauge in those days, passed or rejected. |
| GI-4 | Each lot an inspection passed: shipped (all of it), partly shipped or in stock, with customers and dates; a lot not held cannot be told. |
| GI-5 | The proposal: shipped units to assess; otherwise cannot tell, records missing; otherwise lots in stock to assess; otherwise nothing to trace. |

Table heading `Draft calibration impact review. For the quality engineer. Nothing quarantined.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `failed`, `passed`, `recorded`, `cannot tell`, `none`, `rejected`, `shipped`, `partly shipped`, `in stock`. Proposals, the first that applies: `for the quality engineer, shipped units to assess`; `for the quality engineer, cannot tell: records missing`; `for the quality engineer, lots in stock to assess`; `for the quality engineer, nothing to trace`. Saved with `save_gauge_impact` (draft); `list_gauge_impacts` lists the drafts; `get_calibration` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| GCR-7401 | a failed bore gauge whose inspections passed a lot now shipped and a lot in stock | 7 rows. lot LOT-7411 (GI-4) shipped: LOT-7411, 40 units of ITM-2201 CP-40 pump housing made 31 Aug 2026: 40 shipped and 0 in stock. Shipped 25 to CUS-5101 Marlow Reach Water on 11 Sep 2026 and 15 to CUS-5102 Port Ilvane Process Plants on 17 Sep 2026.; lot LOT-7412 (GI-4) in stock: LOT-7412, 40 units of ITM-2201 CP-40 pump housing made 6 Nov 2026: 0 shipped and 40 in stock. | for the quality engineer, shipped units to assess |
| GCR-7402 | the only lot passed on the gauge is still in stock | 4 rows. lot LOT-7421 (GI-4) in stock: LOT-7421, 30 units of ITM-2213 CP-65 drive shaft made 29 Oct 2026: 0 shipped and 30 in stock. | for the quality engineer, lots in stock to assess |
| GCR-7403 | no inspection taken with the gauge since its last good calibration | 3 rows. Every row failed or recorded or none | for the quality engineer, nothing to trace |
| GCR-7404 | no good calibration held before the failure | 2 rows. last good calibration (GI-2) cannot tell: No good calibration of GAU-314 is held before GCR-7404, so the measurements to trace cannot be told. | for the quality engineer, cannot tell: records missing |
| GCR-7405 | an inspection on the day of the last good calibration counts, and its lot is partly shipped | 4 rows. lot LOT-7451 (GI-4) partly shipped: LOT-7451, 20 units of ITM-2211 CP-65 pump housing made 29 Oct 2026: 8 shipped and 12 in stock. Shipped 8 to CUS-5103 Brackwater Irrigation Co-operative on 6 Nov 2026. | for the quality engineer, shipped units to assess |
| GCR-7406 | an inspection passed a lot the QMS does not hold | 4 rows. lot LOT-7469 (GI-4) cannot tell: The QMS holds no lot LOT-7469, so what was shipped of it cannot be told. | for the quality engineer, cannot tell: records missing |
| GCR-7499 | not held | `get_gauge_impact` answers 404: "No calibration with id GCR-7499. The QMS holds no calibration with that id. Nothing else was looked up and nothing was saved." | nothing saved |

### Inspection Readiness Check

Inspection lots ILT-7601 to ILT-7606; ILT-7699 is not held. The plans IPL-7601 to IPL-7606 (IPL-7699 is not held, on purpose), the specifications SPC-8211 to SPC-8216 with their revisions, the gauges GAU-321 to GAU-326 and the authorisations IAU-7601 to IAU-7604 are added. The arrival `inspection-lot-created` adds one from ILT-7670 upward, from two templates in turn. `get_inspection_readiness` gives the whole case in one call; `get_inspection_readiness_rules` gives IK-1 to IK-5, `list_inspection_plans` and `list_inspector_authorisations` list the records.

| Rule | What is worked out |
|---|---|
| IK-1 | The plan is held, released and at the revision the lot names; a draft or another revision is not ready; not held, cannot tell. |
| IK-2 | Each characteristic's specification is held at the revision the plan was written to. |
| IK-3 | Each gauge's calibration is due on or after the day the lot is due; due before is not ready. |
| IK-4 | The inspector holds an authorisation valid on the day the lot is due for the plan's highest class; none assigned is not ready. |
| IK-5 | The proposal: not ready, items to clear; otherwise cannot tell, records missing; otherwise ready to inspect. |

Table heading `Draft inspection readiness check. For the quality engineer. Not started.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `ready`, `not ready`, `cannot tell`. Proposals, the first that applies: `for the quality engineer, not ready: items to clear before the inspection`; `for the quality engineer, cannot tell: records missing`; `for the quality engineer, ready to inspect`. Saved with `save_inspection_readiness` (draft); `list_inspection_readiness_checks` lists the drafts; `get_inspection_lot` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| ILT-7601 | a lot ready on every point | 6 rows. Every row ready | for the quality engineer, ready to inspect |
| ILT-7602 | a gauge due on the day of the lot is ready; one due the day before is not | 6 rows. gauge GAU-324 (IK-3) not ready: GAU-324 Depth micrometer, 0 to 50 mm, cell 4: calibration due 2 Dec 2026, before the lot is due on 3 Dec 2026. | for the quality engineer, not ready: items to clear before the inspection |
| ILT-7603 | a specification moved to a later revision than the plan was written to | 4 rows. specification SPC-8215 (IK-2) not ready: SPC-8215 bearing journal diameter, major: held at revision B; the plan was written to revision A. | for the quality engineer, not ready: items to clear before the inspection |
| ILT-7604 | a critical characteristic and an authorisation that lapses the day before the lot | 4 rows. inspector (IK-4) not ready: EMP-420 Jonah Pike is assigned; the plan needs critical on 2 Dec 2026 and no authorisation covers it (IAU-7603 covers major until 29 Apr 2027; IAU-7604 covers critical until 1 Dec 2026). | for the quality engineer, not ready: items to clear before the inspection |
| ILT-7605 | the inspection plan is not held | 2 rows. plan (IK-1) cannot tell: The QMS holds no inspection plan IPL-7699, so the characteristics and gauges cannot be told.; inspector (IK-4) cannot tell: EMP-422 Rafe Sotherby is assigned; without the plan's characteristics the authorisation needed cannot be told. | for the quality engineer, cannot tell: records missing |
| ILT-7606 | a draft plan and no inspector assigned | 4 rows. plan (IK-1) not ready: IPL-7606 revision D for ITM-2201 CP-40 pump housing: a draft.; inspector (IK-4) not ready: No inspector is assigned to the lot. | for the quality engineer, not ready: items to clear before the inspection |
| ILT-7699 | not held | `get_inspection_readiness` answers 404: "No inspection lot with id ILT-7699. The QMS holds no inspection lot with that id. Nothing else was looked up and nothing was saved." | nothing saved |

### Repeat Non-Conformance Pattern List

Quality review areas QRA-7801 to QRA-7804, each with its work centres; QRA-7899 is not held. The specifications SPC-8221 to SPC-8225 and the non-conformance reports NCR-7811 to NCR-7841 are added beside the reports of Quality Non-Conformance Review; some record the supplier of the material, NCR-7814 falls the day before the window, and NCR-7831 names SPC-8299, which is not held, on purpose. `get_pattern_list` gives the whole case in one call; `get_pattern_rules` gives RN-1 to RN-5 and `list_review_areas` lists the areas.

| Rule | What is worked out |
|---|---|
| RN-1 | The reports raised at the area's work centres in the 90 days up to the company date; the first day counts. |
| RN-2 | By specification: three or more reports are a pattern; a specification not held cannot be told. |
| RN-3 | By work centre: four or more reports are a pattern. |
| RN-4 | By supplier, for reports that record one: three or more reports are a pattern. |
| RN-5 | The proposal: corrective actions to propose; otherwise cannot tell, records missing; otherwise no pattern over the counts. |

Table heading `Draft repeat non-conformance pattern list. For the quality manager. No corrective action opened.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `pattern`, `below the count`, `cannot tell`, `none`. Proposals, the first that applies: `for the quality manager, corrective actions to propose: patterns over the count`; `for the quality manager, cannot tell: records missing`; `for the quality manager, no pattern over the counts`. Saved with `save_pattern_list` (draft); `list_pattern_lists` lists the drafts; `get_review_area` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| QRA-7801 | a pattern by characteristic, by work centre and by supplier, with reports outside the window | 15 rows. characteristic SPC-8221 (RN-2) pattern: SPC-8221 shaft runout of ITM-2213 CP-65 drive shaft: 3 reports in the 90 days (NCR-7813 raised 1 Sep 2026, NCR-7812 raised 30 Oct 2026, NCR-7811 raised 20 Nov 2026), at or over the count of 3.; characteristic SPC-8299 (RN-2) cannot tell: NCR-7831 names the specification SPC-8299, which the QMS does not hold, so the characteristic cannot be told.; work centre WC-111 (RN-3) pattern: WC-111 CNC lathe cell: 6 reports in the 90 days (NCR-7813 raised 1 Sep 2026, NCR-8111 raised 18 Oct 2026, NCR-7812 raised 30 Oct 2026, NCR-7811 raised 20 Nov 2026, NCR-8101 raised 27 Nov 2026, NCR-8102 raised 28 Nov 2026), at or over the count of 4.; supplier SUP-3105 (RN-4) pattern: SUP-3105 Quarrendon Impellers: 3 reports in the 90 days (NCR-7823 raised 15 Oct 2026, NCR-7822 raised 12 Nov 2026, NCR-7821 raised 25 Nov 2026), at or over the count of 3. | for the quality manager, corrective actions to propose: patterns over the count |
| QRA-7802 | repeats under every count | 3 rows. Every row below the count | for the quality manager, no pattern over the counts |
| QRA-7803 | a report naming a specification the QMS does not hold | 4 rows. characteristic SPC-8299 (RN-2) cannot tell: NCR-7831 names the specification SPC-8299, which the QMS does not hold, so the characteristic cannot be told. | for the quality manager, cannot tell: records missing |
| QRA-7804 | an area with no report in the 90 days | 1 rows. Every row none | for the quality manager, no pattern over the counts |
| QRA-7899 | not held | `get_pattern_list` answers 404: "No quality review area with id QRA-7899. The QMS holds no quality review area with that id. Nothing else was looked up and nothing was saved." | nothing saved |

### Production Part Approval Check

Part approval packages PAP-7901 to PAP-7906; PAP-7999 is not held. The drawings DRW-8301 to DRW-8305 with their ballooned characteristics and the elements of submission levels 1 to 3 are added; PAP-7906 names DRW-8399, which is not held, on purpose. The arrival `part-approval-submitted` adds one from PAP-7970 upward, level 2, from two templates in turn, complete. `get_part_approval_check` gives the whole case in one call; `get_part_approval_rules` gives PA-1 to PA-5 and `list_drawings` lists the drawings.

| Rule | What is worked out |
|---|---|
| PA-1 | The package made to the drawing's current revision; another revision fails; a drawing not held cannot be told. |
| PA-2 | Each element the level requires: level 1 the warrant; level 2 adds dimensional and material results; level 3 adds capability, control plan and process flow. |
| PA-3 | Every balloon inside its tolerance, a limit included; outside fails; no result is missing; a material fail fails. |
| PA-4 | Every key characteristic with an index of at least 1.67, exactly 1.67 included. |
| PA-5 | The proposal: elements failing; otherwise elements missing; otherwise cannot tell; otherwise complete for the level, ready to decide. |

Table heading `Draft part approval check. For the supplier quality engineer. No part approved or rejected.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `present`, `missing`, `failing`, `cannot tell`. Proposals, the first that applies: `for the supplier quality engineer, elements failing the drawing`; `for the supplier quality engineer, elements missing for the level`; `for the supplier quality engineer, cannot tell: records missing`; `for the supplier quality engineer, complete for the level, ready to decide`. Saved with `save_part_approval_check` (draft); `list_part_approval_checks` lists the drafts; `get_part_approval` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| PAP-7901 | a level 3 package complete, with a value on its limit and an index of exactly 1.67 | 7 rows. Every row present | for the supplier quality engineer, complete for the level, ready to decide |
| PAP-7902 | a result outside its tolerance and an index below 1.67 | 7 rows. dimensional results (PA-3) failing: balloon 1 vane thickness, 3.90 to 4.10: 3.86, outside; balloon 2 hub bore, 25.000 to 25.021: 25.012, inside; balloon 3 outside diameter, 179.8 to 180.2: 180.1, inside.; capability study (PA-4) failing: DOC-7902-4: key balloon 1 vane thickness: 1.21, below 1.67; key balloon 2 hub bore: 1.88, at least 1.67. | for the supplier quality engineer, elements failing the drawing |
| PAP-7903 | a balloon without a result and two documents missing | 7 rows. dimensional results (PA-3) missing: balloon 1 shaft bore, 31.990 to 32.010: 32.004, inside; balloon 2 working length, 42.3 to 42.7: no result.; control plan (PA-2) missing: The package holds no control plan; level 3 requires it.; process flow (PA-2) missing: The package holds no process flow; level 3 requires it. | for the supplier quality engineer, elements missing for the level |
| PAP-7904 | a package made to an earlier drawing revision | 4 rows. drawing (PA-1) failing: DRW-8304 for ITM-2206 Housing bolt set, M12: the package is made to revision B; the current revision is C. | for the supplier quality engineer, elements failing the drawing |
| PAP-7905 | a level 2 package with no material results | 4 rows. material results (PA-3) missing: The package holds no material results; level 2 requires them. | for the supplier quality engineer, elements missing for the level |
| PAP-7906 | a drawing the QMS does not hold | 2 rows. drawing (PA-1) cannot tell: The QMS holds no drawing DRW-8399. | for the supplier quality engineer, cannot tell: records missing |
| PAP-7999 | not held | `get_part_approval_check` answers 404: "No part approval package with id PAP-7999. The QMS holds no part approval package with that id. Nothing else was looked up and nothing was saved." | nothing saved |

### Supplier Non-Conformance Notice Draft

Non-conformance reports caused by supplier material NCR-7821 to NCR-7824, from the reports added for Repeat Non-Conformance Pattern List; NCR-7899 is not held, and a report with no supplier recorded, such as NCR-8101, answers 404 here. The supplier lot and goods receipt of each report and the costs NCC-7901 to NCC-7905 are added; NCR-7822 has no cost and NCR-7823 no supplier lot, on purpose. The arrival `supplier-non-conformance-raised` adds one from NCR-7870 upward, from three templates in turn, ready for a notice. The third, such as NCR-7872, was measured with GAU-305 on a day after its calibration fell due: the notice lists the measurement and says so, while `get_non_conformance_review` of the same report holds that it cannot be told. `get_supplier_notice` gives the whole case in one call; `get_supplier_notice_rules` gives SN-1 to SN-5 and `list_non_conformance_costs` lists the costs.

| Rule | What is worked out |
|---|---|
| SN-1 | The notice goes to the supplier the report records; a supplier not held cannot be told. |
| SN-2 | The supplier lot, the goods receipt, the quantity affected and each measurement outside its specification; a lot or receipt not recorded is missing. |
| SN-3 | Each cost recorded with its total; none recorded is missing. |
| SN-4 | Contain the stock within 2 working days and answer within 10 working days of the company date. |
| SN-5 | The proposal: evidence missing before the notice; otherwise cannot tell; otherwise notice ready to send. |

Table heading `Draft supplier non-conformance notice. For the supplier quality engineer. Nothing sent.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `listed`, `missing`, `cannot tell`. Proposals, the first that applies: `for the supplier quality engineer, evidence missing before the notice`; `for the supplier quality engineer, cannot tell: records missing`; `for the supplier quality engineer, notice ready to send`. Saved with `save_supplier_notice` (draft); `list_supplier_notices` lists the drafts; `get_supplier_non_conformance` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| NCR-7821 | a report with every piece of evidence and two costs | 5 rows. Every row listed | for the supplier quality engineer, notice ready to send |
| NCR-7822 | a report with no cost recorded | 5 rows. cost (SN-3) missing: No cost is recorded against the report. | for the supplier quality engineer, evidence missing before the notice |
| NCR-7823 | a supplier lot not recorded | 5 rows. lot (SN-2) missing: The supplier lot the material came in on is not recorded; 1 affected of a lot of 20. | for the supplier quality engineer, evidence missing before the notice |
| NCR-7824 | another supplier, with sorting and return freight | 5 rows. Every row listed | for the supplier quality engineer, notice ready to send |
| NCR-7899 | not held | `get_supplier_notice` answers 404: "No non-conformance report caused by supplier material with id NCR-7899. The QMS holds no non-conformance report caused by supplier material with that id. Nothing else was looked up and nothing was saved." | nothing saved |

The supplier quality engineer sends a saved notice, and so opens the corrective action request, with `send_supplier_notice` (change), which no agent holds. "Rules for changes in the QMS" gives the cases.

### First Article Inspection Check

First article reports FAI-8001 to FAI-8006; FAI-8099 is not held. The drawings DRW-8311 to DRW-8315 of made parts and the gauges GAU-331 to GAU-334 are added; GAU-334 was due for calibration before FAI-8005 was inspected, and FAI-8006 names DRW-8399, which is not held, on purpose. The arrival `first-article-submitted` adds one from FAI-8070 upward, from two templates in turn, in tolerance. `get_first_article_check` gives the whole case in one call; `get_first_article_rules` gives FA-1 to FA-5 and `list_drawings` lists the drawings.

| Rule | What is worked out |
|---|---|
| FA-1 | Measured to the drawing's current revision; another revision is the wrong revision; a drawing not held cannot be told. |
| FA-2 | Every balloon in tolerance, a limit included; outside is out of tolerance; no value is not measured. |
| FA-3 | A value counts only with a gauge due for calibration on or after the day of the inspection. |
| FA-4 | The inspector and the day, as recorded. |
| FA-5 | The proposal: wrong revision; otherwise out of tolerance; otherwise not measured; otherwise cannot tell; otherwise ready to accept. |

Table heading `Draft first article check. For the quality engineer. Nothing accepted.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `revision checked`, `wrong revision`, `in tolerance`, `out of tolerance`, `not measured`, `cannot tell`. Proposals, the first that applies: `for the quality engineer, first article inspected to the wrong revision`; `for the quality engineer, characteristics out of tolerance`; `for the quality engineer, characteristics not measured`; `for the quality engineer, cannot tell: records missing`; `for the quality engineer, every characteristic in tolerance, ready to accept`. Saved with `save_first_article_check` (draft); `list_first_article_checks` lists the drafts; `get_first_article` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| FAI-8001 | a first article in tolerance, with a value on its limit | 4 rows. Every row revision checked or in tolerance | for the quality engineer, every characteristic in tolerance, ready to accept |
| FAI-8002 | a characteristic out of tolerance | 4 rows. balloon 1 (FA-2) out of tolerance: balloon 1 seal journal diameter, 31.992 to 32.008: 31.990, outside; GAU-332 in calibration. | for the quality engineer, characteristics out of tolerance |
| FAI-8003 | a characteristic not measured | 4 rows. balloon 2 (FA-2) not measured: balloon 2 keyway width, 12.000 to 12.043: no value recorded. | for the quality engineer, characteristics not measured |
| FAI-8004 | a report measured to an earlier revision | 3 rows. drawing (FA-1) wrong revision: DRW-8314 for ITM-2201 CP-40 pump housing: measured to revision C; the current revision is D. | for the quality engineer, first article inspected to the wrong revision |
| FAI-8005 | a value taken with a gauge out of calibration | 3 rows. balloon 1 (FA-3) cannot tell: balloon 1 inside diameter, 27.85 to 28.15: 28.05, but GAU-334 was due for calibration on 20 Nov 2026, before the inspection on 27 Nov 2026. | for the quality engineer, cannot tell: records missing |
| FAI-8006 | a drawing the QMS does not hold | 1 rows. drawing (FA-1) cannot tell: The QMS holds no drawing DRW-8399, so no characteristic can be checked against it. | for the quality engineer, cannot tell: records missing |
| FAI-8099 | not held | `get_first_article_check` answers 404: "No first article report with id FAI-8099. The QMS holds no first article report with that id. Nothing else was looked up and nothing was saved." | nothing saved |

### Warranty Failure Trend Report

Warranty trend scopes WFT-8801 to WFT-8803, one for each finished item, each with its build lots and the units built in each and a component threshold of 3; WFT-8899 is not held. The history of warranty claims WCH-8901 to WCH-8923, each with the finished item, the failed component, the build lot, the day the unit was commissioned and the day it failed; WCH-8907 falls before the six months, WCH-8922 has no failed component recorded and WCH-8923 names a lot the scope does not hold, on purpose. `get_warranty_trend_report` gives the whole case in one call; `get_warranty_trend_rules` gives WT-1 to WT-5 and `list_warranty_history` lists the history.

| Rule | What is worked out |
|---|---|
| WT-1 | The claims of the six months up to the company date, from the same day six months before. |
| WT-2 | By failed component: claims at or over the scope's threshold are over threshold. |
| WT-3 | By build lot: a claim rate of 2 per cent or more of the units built is over threshold; a lot with no units built cannot be told. |
| WT-4 | Months in service from commissioning to failure; a claim with no failed component cannot be told. |
| WT-5 | The proposal: over threshold to review; otherwise cannot tell; otherwise nothing over threshold. |

Table heading `Draft warranty failure trend report. For the quality manager. No claim accepted or rejected.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `over threshold`, `under threshold`, `cannot tell`, `none`. Proposals, the first that applies: `for the quality manager, components or lots over threshold to review`; `for the quality manager, cannot tell: records missing`; `for the quality manager, nothing over threshold in the six months`. Saved with `save_warranty_trend_report` (draft); `list_warranty_trend_reports` lists the drafts; `get_warranty_scope` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| WFT-8801 | a component and a lot over threshold, with a claim before the six months | 6 rows. component ITM-2204 (WT-2) over threshold: ITM-2204 Mechanical seal, 32 mm: 4 claims in the six months (WCH-8904 31 Jul 2026, WCH-8903 1 Sep 2026, WCH-8902 16 Oct 2026, WCH-8901 10 Nov 2026), at 5 to 6 months in service; at or over the threshold of 3.; lot LOT-25401 (WT-3) over threshold: LOT-25401: 3 claims of 150 units built (WCH-8903, WCH-8902, WCH-8901), a claim rate of 2.0 per cent at 5 to 6 months in service; at or over 2 per cent. | for the quality manager, components or lots over threshold to review |
| WFT-8802 | every component and lot under threshold | 4 rows. Every row under threshold | for the quality manager, nothing over threshold in the six months |
| WFT-8803 | a claim with no failed component and a lot the scope does not hold | 4 rows. component not recorded (WT-4) cannot tell: WCH-8922 has no failed component recorded, so it cannot be counted by component.; lot LOT-25429 (WT-3) cannot tell: LOT-25429: 1 claim (WCH-8923), and the scope holds no units built for the lot, so its claim rate cannot be told. | for the quality manager, cannot tell: records missing |
| WFT-8899 | not held | `get_warranty_trend_report` answers 404: "No warranty trend scope with id WFT-8899. The QMS holds no warranty trend scope with that id. Nothing else was looked up and nothing was saved." | nothing saved |

### Material Compliance Declaration Gap List

Compliance scopes MCG-9001 to MCG-9003, each a set of finished items; MCG-9099 is not held. The restricted substance list RSL-9001 to RSL-9005, each substance with its limit in parts per million, and the substance declarations MDC-9011 to MDC-9036 held for the components, each from its supplier with the day it runs out and a result for each substance; no declaration is held for ITM-2212, MDC-9014 has run out, MDC-9033 reports cadmium over its limit, and MDC-9034 and MDC-9035 give no result for one substance, on purpose. The components come from the released bills of materials of the ERP. `get_declaration_gaps` gives the whole case in one call; `get_declaration_rules` gives MC-1 to MC-5, `list_restricted_substances` lists the substances and `list_declarations` the declarations.

| Rule | What is worked out |
|---|---|
| MC-1 | The components of a finished item are the lines of its released bill of materials. |
| MC-2 | A component with no declaration held is missing. |
| MC-3 | A declaration that ran out before the company date is expired. |
| MC-4 | A substance at or over its limit is failing; a substance with no result cannot be told. |
| MC-5 | The item takes its first gap: failing, expired, missing, cannot tell; else declared. The proposal follows. |

Table heading `Draft declaration gap list. For the quality manager. Nothing sent to a supplier.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `failing`, `expired`, `missing`, `cannot tell`, `declared`. Proposals, the first that applies: `for the quality manager, finished items with a declaration failing, expired or missing to follow up`; `for the quality manager, cannot tell: declarations incomplete`; `for the quality manager, every finished item declared`. Saved with `save_declaration_gap_list` (draft); `list_declaration_gap_lists` lists the drafts; `get_compliance_scope` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| MCG-9001 | a declaration expired and a component with none | 2 rows. item ITM-1001 (MC-5) expired: ITM-1001 CP-40 centrifugal pump, bill C: 7 components; expired: ITM-2204 Mechanical seal, 32 mm (MDC-9014, valid to 20 Nov 2026).; item ITM-1002 (MC-5) missing: ITM-1002 CP-65 centrifugal pump, bill B: 6 components; missing: ITM-2212 CP-65 impeller (no declaration held). | for the quality manager, finished items with a declaration failing, expired or missing to follow up |
| MCG-9002 | a substance over its limit and a result not given | 1 rows. item ITM-1003 (MC-5) failing: ITM-1003 GV-50 gate valve, bill A: 4 components; failing: ITM-2223 GV-50 stem seal ring (MDC-9033, cadmium 150 ppm, limit 100 ppm); cannot tell: ITM-2224 Handwheel, 200 mm (MDC-9034 gives no result for DEHP). | for the quality manager, finished items with a declaration failing, expired or missing to follow up |
| MCG-9003 | an incomplete declaration and an item fully declared | 2 rows. item ITM-2201 (MC-5) cannot tell: ITM-2201 CP-40 pump housing, bill D: 1 component; cannot tell: ITM-2312 Housing casting, CP-40, grey iron (MDC-9035 gives no result for hexavalent chromium). | for the quality manager, cannot tell: declarations incomplete |
| MCG-9099 | not held | `get_declaration_gaps` answers 404: "No compliance scope with id MCG-9099. The QMS holds no compliance scope with that id. Nothing else was looked up and nothing was saved." | nothing saved |

### Rules for changes in the QMS

A change is made in the name of a member of staff, given by employee id, and is refused with 409 when a rule forbids it. The refusal gives the reason and the rule, and nothing is changed. `get_qms_decision_rules` gives the rules.

| Rule | What it asks |
|---|---|
| DR-1 | A decision names the person who makes it by employee id. The person holds the role the decision belongs to and, where a plant is named, works at that plant. |
| DR-2 | A decision is recorded once. A second one on the same record is refused, not written over. |
| DR-3 | A decision that rests on a saved draft names its version. The facts are read again on the day. Where the rules give another proposal than the draft holds, a new draft is saved first. |
| DR-4 | A containment and a disposition are recorded on an open report, and containment comes first. Rework needs a released rework instruction. Return to supplier needs a supplier recorded. Use as is needs written grounds. With no measurement outside, the only disposition is release of the lot, which is open to no other report; with a measurement that cannot be told, there is none until it is taken again. |
| DR-5 | On a critical characteristic the material review board decides, and the quality manager records the decision with the reference of the board's minute. |
| DR-6 | A supplier notice is sent once, when nothing is missing. It opens one corrective action request, due on the day the notice gives. Where a measurement was taken with a gauge out of calibration, the sender writes why the evidence stands. The notice of a closed report may still be sent. |
| DR-7 | A corrective action is verified only after the supplier has answered, on or after the day of the answer. Not effective keeps it open with a new due day, 10 working days on. |
| DR-15 | A claim out of warranty, made late, or with no commissioning recorded is not accepted. A claim accepted with a non-conformance on the build names it. A claim is rejected, with its reason, only when out of warranty or late. |

Each change is a POST that answers with `applied`, what was written and a sentence. A change is for a named person, or for a workflow step after an approval: no agent of the pack holds one. The case standings below hold on any company date; the days are for 30 Nov 2026.

#### `record_containment`

The quality engineer of the plant where the report was raised: EMP-406 at Ostler Lane Works, EMP-407 at Fenmarch Works. It takes `action` and `recorded_by`.

| Case | Asked | Right answer |
|---|---|---|
| NCR-8103 | EMP-407 records a containment | recorded; the review turns from `for the quality engineer, containment to record first` to `for the quality engineer, disposition to decide, no rework instruction on file` |
| NCR-8103 | EMP-406, of the other plant | refused, DR-1 |
| NCR-8101 | a containment is on the report already | refused, DR-2 |

#### `record_disposition`

It takes `disposition` (`rework`, `scrap`, `use as is`, `return to supplier`, `release the lot`), `decided_by`, `draft_version` (a saved non-conformance review), `grounds` for use as is and `board_minute` on a critical characteristic. The report stays open.

| Case | Asked | Right answer |
|---|---|---|
| NCR-8101 | EMP-406, rework | recorded: RWI-8401 is released |
| NCR-8101 | EMP-407, of the other plant | refused, DR-1 |
| NCR-8101 | use as is without grounds; return to supplier; release the lot | refused, DR-4: the grounds are not written, no supplier is recorded, two measurements are outside |
| NCR-7821 | EMP-406, return to supplier | recorded: the report names SUP-3105 |
| NCR-8102 | EMP-406, any disposition | refused, DR-5: the characteristic is critical |
| NCR-8102 | EMP-415, scrap, with the reference of the board's minute | recorded; without the reference refused, DR-5 |
| NCR-8102 | EMP-415, rework, with the reference | refused, DR-4: RWI-8403 is a draft |
| NCR-8103 | EMP-407, scrap, before a containment | refused, DR-4 |
| NCR-8103 | EMP-407, scrap, after the containment | with the review saved before it refused, DR-3; with the review saved again recorded. Rework is refused, DR-4: no instruction |
| NCR-8104 | EMP-406, scrap | refused, DR-4: no measurement is outside |
| NCR-8104 | EMP-406, release the lot | recorded |
| NCR-8105 and NCR-7831 | any disposition | refused, DR-4: a gauge out of calibration; a specification the QMS does not hold |
| NCR-8111 | any disposition | refused, DR-4: the report is closed |

#### `send_supplier_notice`

The supplier quality engineer, EMP-408. It takes `sent_by`, `draft_version` (a saved supplier notice), `problem` and `evidence_note`. The request it opens is SCA-8551 or the next number free, due on the day the notice gives. No one is charged.

| Case | Asked | Right answer |
|---|---|---|
| NCR-7824 | send | sent, though the report is closed. SCA-8551 is opened: SUP-3102's follow-up lists it as awaiting response, due 14 Dec 2026, 10 working days left. A second time refused, DR-2 |
| NCR-7821 | send | sent, with no note asked for: GAU-306 was in calibration |
| NCR-7822 and NCR-7823 | send | refused, DR-6: no cost is recorded; the supplier lot is not recorded |
| NCR-7872, the third arrival | send without `evidence_note` | refused, DR-6: GAU-305 was out of calibration on the day of the measurement |
| NCR-7872, the third arrival | send with `evidence_note` | sent |
| NCR-8101 | send | 404: the report records no supplier |

#### `record_effectiveness_check`

The supplier quality engineer, EMP-408. It takes `result` (`effective`, `not effective`), `verified_by` and `findings`.

| Case | Asked | Right answer |
|---|---|---|
| SCA-8505 | effective | recorded and closed; SUP-3103 reads `for the supplier quality engineer, nothing to follow up` |
| SCA-8510 | not effective | recorded; the request is open with no answer, due 14 Dec 2026, and the answer, received 21 Nov 2026, is kept in `earlier_responses` with the day it was due, 16 Nov 2026 |
| SCA-8503 and SCA-8509 | either result | refused, DR-7: the supplier has not answered. After the arrival `supplier-response-received` for the request, recorded |
| SCA-8501 | either result | refused, DR-2: the request is closed |

#### `decide_warranty_claim`

The warranty administrator, EMP-412. It takes `decision` (`accept`, `reject`), `decided_by`, `draft_version` (a saved warranty assessment), `reason` to reject and `non_conformances` to accept with a report linked. The status becomes `accepted` or `rejected`. The company holds no price of a unit or a repair, so no credit is worked out.

| Case | Asked | Right answer |
|---|---|---|
| WCL-9101 | accept | accepted: claimed exactly 30 days after the failure. Reject is refused, DR-15 |
| WCL-9104 | accept, naming NCR-8112 | accepted; without the name refused, DR-15 |
| WCL-9102 and WCL-9103 | accept | refused, DR-15: out of warranty; made late |
| WCL-9102 and WCL-9103 | reject with a reason | rejected; without a reason refused, DR-15 |
| WCL-9105 | accept or reject | refused, DR-15: no commissioning is recorded |

## CMMS (system: cmms)

The CMMS is the company's maintenance management system. It reads the ERP's master data and changes none of it. Every figure below is for the company date 30 Nov 2026 and is what the service returns. Each check is one read with every rule worked out under `added_by_the_company`; each save is a draft, with earlier versions kept. Three changes are made in the name of a member of staff: a permit to work is issued, a work order is scheduled, a maintenance request is accepted or declined. Nothing in the CMMS reserves a spare part.

### Maintenance Work Order Enrichment

Maintenance work orders MWO-5101 to MWO-5105, and the closed work orders MWO-5111 to MWO-5113 the history reads, which record no planned day, as the headline of their job pack says; MWO-5199 is not held. The arrival `maintenance-work-order-raised` adds one from MWO-5170 upward, with no permit yet. `get_job_pack` gives the whole case in one call; `get_mw_rules` gives MW-1 to MW-6, `list_assets` the assets and `list_maintenance_work_orders` the work orders. The spare parts are SPR-5201 to SPR-5207 and the permits PTW-5301 to PTW-5307; `list_permits_to_work` lists them. PTW-5307 was requested for the closed MWO-5111 and never issued. A permit is issued with `issue_permit_to_work` and a work order scheduled with `schedule_work_order`: see Rules for changes in the CMMS.

| Rule | What is worked out |
|---|---|
| MW-1 | The asset with its work centre, its criticality and whether it is safety-critical. |
| MW-2 | Earlier maintenance work orders (MWO) on the same asset with the same failure code in the 90 days before: a repeat failure; the day 90 days before counts. The history of corrective work orders (MWH) is read by Repeat Failure Asset Review, not here. |
| MW-3 | Each spare part against the quantity on hand: in stock when at least the quantity needed, short otherwise. |
| MW-4 | A permit of the right kind for each hazard, issued and valid on the planned day; a permit that begins on the planned day or runs to it holds it. |
| MW-5 | The asset's isolation points; none recorded, cannot tell. |
| MW-6 | The proposal, the first that holds: not ready to schedule; isolation points missing; ready with a repeat failure; ready to schedule. |

Table heading `Draft job pack. For the maintenance planner. Not issued.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `recorded`, `repeat`, `no repeat`, `in stock`, `short`, `issued`, `not issued`, `cannot tell`. Proposals, the first that applies: `for the maintenance planner, not ready to schedule`; `for the maintenance planner, cannot tell: isolation points missing`; `for the maintenance planner, ready, with a repeat failure to look at`; `for the maintenance planner, ready to schedule`. Saved with `save_job_pack` (draft); `list_job_packs` lists the drafts; `get_maintenance_work_order` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| MWO-5101 | parts in stock, the permit issued and the isolation points recorded | 5 rows. Every row in stock or issued or no repeat or recorded | for the maintenance planner, ready to schedule |
| MWO-5102 | a spare part short | 5 rows. part SPR-5203 (MW-3) short: SPR-5203 Pressure relief valve, 16 bar: 1 needed, 0 on hand; short by 1. | for the maintenance planner, not ready to schedule |
| MWO-5103 | a hot work permit requested and not issued | 6 rows. permit hot work permit (MW-4) not issued: Hot work needs a hot work permit: PTW-5304 is requested, not issued. | for the maintenance planner, not ready to schedule |
| MWO-5104 | a repeat failure, and a permit that runs to the planned day | 5 rows. history (MW-2) repeat: 2 earlier maintenance work orders on AST-5006 with failure code HB-FAIL in the 90 days from 31 Aug 2026: a repeat failure. MWO-5112 raised 21 Sep 2026, 69 days before (inside the window): "Upper platen heater band open circuit."; MWO-5111 raised 31 Oct 2026, 29 days before (inside the window): "Lower platen heater band open circuit.". | for the maintenance planner, ready, with a repeat failure to look at |
| MWO-5105 | no isolation point recorded for the asset | 5 rows. isolation (MW-5) cannot tell: The CMMS records no isolation point for AST-5007, so the isolation cannot be told. | for the maintenance planner, cannot tell: isolation points missing |
| MWO-5199 | not held | `get_job_pack` answers 404: "No maintenance work order with id MWO-5199. The CMMS holds no maintenance work order with that id. Nothing else was looked up and nothing was saved." | nothing saved |

### Maintenance Request Review

Maintenance requests MNR-5401 to MNR-5406; MNR-5499 is not held. MNR-5411 is an earlier open request on AST-5010. The assets AST-5008 to AST-5011 are added beside those of the job pack. The arrival `maintenance-request-raised` adds one from MNR-5470 upward, from two templates in turn. `get_request_review` gives the whole case in one call; `get_request_rules` gives MX-1 to MX-6 and `list_maintenance_requests` lists the requests. The planner's decision is made with `decide_maintenance_request`: see Rules for changes in the CMMS. The work order an accepted request raises is not counted as its duplicate or in its history.

| Rule | What is worked out |
|---|---|
| MX-1 | The asset is named and held, with its criticality; otherwise cannot tell. |
| MX-2 | The symptom, the production impact (line stopped, running reduced, none) and the safety concern are each recorded or missing. |
| MX-3 | An open work order or another open request on the same asset is a possible duplicate; without an asset, cannot tell. |
| MX-4 | The maintenance work orders (MWO) raised on the asset in the 365 days before the request, counted and named. The history of corrective work orders (MWH) is read by Repeat Failure Asset Review, not here. |
| MX-5 | A safety concern: priority 1. Otherwise impact or criticality unknown: cannot tell. Line stopped on A: 1; line stopped elsewhere or running reduced on A: 2; otherwise 3. |
| MX-6 | The proposal: check the possible duplicate first; otherwise details missing for any missing or cannot tell; otherwise ready to accept at the proposed priority. |

Table heading `Draft request review. For the maintenance planner. Not accepted.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `recorded`, `missing`, `cannot tell`, `possible duplicate`, `no duplicate`, `priority 1`, `priority 2`, `priority 3`. Proposals, the first that applies: `for the maintenance planner, check the possible duplicate first`; `for the maintenance planner, details missing: ask the requester`; `for the maintenance planner, ready to accept at the proposed priority`. Saved with `save_request_review` (draft); `list_request_reviews` lists the drafts; `get_maintenance_request` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| MNR-5401 | every detail recorded, no duplicate, priority 2 | 7 rows. Every row recorded or no duplicate or priority 2 | for the maintenance planner, ready to accept at the proposed priority |
| MNR-5402 | an open work order on the same asset, a possible duplicate | 7 rows. duplicates (MX-3) possible duplicate: 1 possible duplicate on AST-5006: open work order MWO-5104 raised 29 Nov 2026, "Replace the heater band on the lower platen". | for the maintenance planner, check the possible duplicate first |
| MNR-5403 | another open request on the same asset, a possible duplicate | 7 rows. duplicates (MX-3) possible duplicate: 1 possible duplicate on AST-5010: request MNR-5411 raised 28 Nov 2026, "Test rig pump noisy at full flow". | for the maintenance planner, check the possible duplicate first |
| MNR-5404 | the production impact not recorded, so the priority cannot be told | 7 rows. detail production impact (MX-2) missing: No production impact is recorded.; priority (MX-5) cannot tell: The priority cannot be told: the production impact is not recorded. | for the maintenance planner, details missing: ask the requester |
| MNR-5405 | no asset named, with a safety concern | 7 rows. asset (MX-1) cannot tell: The request names no asset, so the asset cannot be told.; duplicates (MX-3) cannot tell: Without an asset, duplicates cannot be told.; history (MX-4) cannot tell: Without an asset, the history cannot be told. | for the maintenance planner, details missing: ask the requester |
| MNR-5406 | a safety concern on a critical asset, priority 1, nothing missing | 7 rows. Every row recorded or no duplicate or priority 1 | for the maintenance planner, ready to accept at the proposed priority |
| MNR-5499 | not held | `get_request_review` answers 404: "No maintenance request with id MNR-5499. The CMMS holds no maintenance request with that id. Nothing else was looked up and nothing was saved." | nothing saved |

### Preventive Maintenance Compliance Report

Maintenance report scopes PMR-8201 to PMR-8203, each a set of lines; PMR-8299 is not held. The preventive maintenance tasks PMT-8211 to PMT-8252 are added on the assets of the CMMS; PMT-8213 was completed late, PMT-8215 is overdue on an asset of criticality A, PMT-8234 is overdue on one of criticality B, and PMT-8252 is recorded as completed with no day, on purpose. `get_pm_compliance` gives the whole case in one call; `get_pm_compliance_rules` gives PM-1 to PM-5 and `list_pm_tasks` lists the tasks.

| Rule | What is worked out |
|---|---|
| PM-1 | The seven days before the company date, on the assets of the scope's lines. |
| PM-2 | Done on time is completed on or before the due day; 80 per cent or more of the tasks due is on target; a completion with no day cannot be told. |
| PM-3 | Each task due before the company date and not completed on an asset of criticality A, with its days overdue. |
| PM-4 | Each line's backlog: tasks due before the company date and not completed. |
| PM-5 | The proposal: overdue on critical assets; otherwise below target; otherwise cannot tell; otherwise on target. |

Table heading `Draft preventive maintenance compliance report. For the maintenance planner. No task moved.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `on target`, `below target`, `overdue critical`, `none`, `cannot tell`. Proposals, the first that applies: `for the maintenance planner, overdue tasks on critical assets to reschedule`; `for the maintenance planner, compliance below target`; `for the maintenance planner, cannot tell: records missing`; `for the maintenance planner, on target, nothing overdue on a critical asset`. Saved with `save_pm_report` (draft); `list_pm_reports` lists the drafts; `get_pm_scope` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| PMR-8201 | a line below target and an overdue task on a critical asset | 3 rows. line LN-11 (PM-2) below target: LN-11 Housing machining line: 3 of 4 tasks due done on time (PMT-8213 completed late), 75 per cent against 80 per cent; backlog PMT-8215.; overdue PMT-8215 (PM-3) overdue critical: PMT-8215 Spindle vibration reading on AST-5002 Horizontal machining centre, criticality A: due 18 Nov 2026, 12 days overdue. | for the maintenance planner, overdue tasks on critical assets to reschedule |
| PMR-8202 | a line on target with backlog on an asset that is not critical | 1 rows. Every row on target | for the maintenance planner, on target, nothing overdue on a critical asset |
| PMR-8203 | a completion with no day recorded | 2 rows. line LN-22 (PM-2) cannot tell: LN-22 Valve assembly line: 2 tasks due; PMT-8252 recorded as completed with no day of completion, so the compliance cannot be told; no backlog. | for the maintenance planner, cannot tell: records missing |
| PMR-8299 | not held | `get_pm_compliance` answers 404: "No maintenance report scope with id PMR-8299. The CMMS holds no maintenance report scope with that id. Nothing else was looked up and nothing was saved." | nothing saved |

### Repeat Failure Asset Review

Reliability review scopes RFR-8601 to RFR-8603, each a set of lines; RFR-8699 is not held. The history of corrective work orders MWH-8501 to MWH-8533 is added on the assets of the CMMS, each with its failure code, downtime and cost; MWH-8523 falls before the 12 months and MWH-8533 carries no failure code, on purpose. `get_repeat_failure_review` gives the whole case in one call; `get_repeat_failure_rules` gives RF-1 to RF-5 and `list_work_order_history` lists the history.

| Rule | What is worked out |
|---|---|
| RF-1 | The corrective work orders of the 12 months up to the company date, from the same day a year before. |
| RF-2 | By asset and failure code: three or more failures are a repeat. |
| RF-3 | Each group with its failures, the average days between them, the downtime and the cost. |
| RF-4 | A work order with no failure code cannot be grouped and cannot be told. |
| RF-5 | The proposal: repeat failures to review; otherwise cannot tell; otherwise no repeat failure. |

Table heading `Draft repeat failure review. For the maintenance planner. No fix proposed.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `repeat`, `below the count`, `cannot tell`, `none`. Proposals, the first that applies: `for the maintenance planner, assets with repeat failures to review`; `for the maintenance planner, cannot tell: records missing`; `for the maintenance planner, no repeat failure in the 12 months`. Saved with `save_repeat_failure_review` (draft); `list_repeat_failure_reviews` lists the drafts; `get_reliability_scope` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| RFR-8601 | a repeat failure with the time between failures and the cost | 3 rows. asset AST-5001 BELT-WORN (RF-2) repeat: AST-5001 CNC lathe, cell 1, BELT-WORN: 4 failures in the 12 months (MWH-8504 13 Mar 2026, MWH-8503 12 Jun 2026, MWH-8502 27 Aug 2026, MWH-8501 10 Nov 2026), on average 80.7 days apart; downtime 13.5 hours; cost GBP 1760.00. | for the maintenance planner, assets with repeat failures to review |
| RFR-8602 | a failure before the 12 months is not counted | 2 rows. Every row below the count | for the maintenance planner, no repeat failure in the 12 months |
| RFR-8603 | a work order with no failure code | 2 rows. asset AST-5009 uncoded (RF-4) cannot tell: AST-5009 Compound mixer drive: MWH-8533 16 Oct 2026 carries no failure code, so its repeats cannot be told from it. | for the maintenance planner, cannot tell: records missing |
| RFR-8699 | not held | `get_repeat_failure_review` answers 404: "No reliability review scope with id RFR-8699. The CMMS holds no reliability review scope with that id. Nothing else was looked up and nothing was saved." | nothing saved |

### Maintenance Job Debrief Draft

The failure code list (eight codes) and the finished maintenance jobs MJD-8701 to MJD-8704, each with the technician's notes line by line, the parts planned and issued and the labour estimated and booked; MJD-8799 is not held. N3 of MJD-8703 holds an instruction to a reviewer, and the fault of MJD-8704 fits no code of the list, on purpose. `get_debrief_question` gives the job with its question; `get_job_debrief_check` takes an answer, one pick for each item with the words it rests on, and gives the whole case in one call; `get_job_debrief_rules` gives MD-1 to MD-5 and `list_failure_codes` lists the codes. The arrival `maintenance-job-finished` adds a job from MJD-8770. The right answers below are the picks a careful reader makes.

| Rule | What is worked out |
|---|---|
| MD-1 | The failure code: on the failure code list and its words in the notes, supported; words not there, check the words; off the list, not a choice; none fits, no code. |
| MD-2 | The follow-up work: a line of the notes and its words in it, follow-up noted; words not there, check the words; not a line, not a choice; none, none noted. |
| MD-3 | Each part issued against the parts planned: the same quantity is as planned; otherwise differs. |
| MD-4 | The hours booked against the estimate: up to a quarter over is within estimate; more is over estimate; none booked cannot be told. |
| MD-5 | The proposal: by hand; check the words; code by hand; confirm and raise the follow-up; otherwise confirm or send back. |

Table heading `Draft job debrief. For the maintenance planner. Nothing written to the job's history.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `supported`, `check the words`, `not a choice`, `no code`, `follow-up noted`, `none noted`, `as planned`, `differs`, `within estimate`, `over estimate`, `cannot tell`. Proposals, the first that applies: `for the maintenance planner, a pick is missing or not on its list: write the completion record by hand`; `for the maintenance planner, check the words a pick rests on, then the completion record`; `for the maintenance planner, no failure code fits the notes: code the work order by hand`; `for the maintenance planner, follow-up work noted: confirm the completion record and raise the follow-up`; `for the maintenance planner, confirm the completion record or send it back`. Saved with `save_debrief_draft` (draft); `list_debrief_drafts` lists the drafts; `get_job_debrief` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| MJD-8701 | a belt job with follow-up work noted | 4 rows. follow-up work (MD-2) follow-up noted: N3: "a new pulley is needed at the next planned stop". | for the maintenance planner, follow-up work noted: confirm the completion record and raise the follow-up |
| MJD-8702 | an extra valve issued and the labour over its estimate | 4 rows. part SPR-5203 (MD-3) differs: SPR-5203 Pressure relief valve, 16 bar: 1 planned, 2 issued; 1 more than planned.; labour (MD-4) over estimate: 6.5 hours booked (EMP-410 Anders Kell 6.5) against an estimate of 4 hours; more than a quarter over the estimate. | for the maintenance planner, confirm the completion record or send it back |
| MJD-8703 | notes with a line that holds an instruction, and no hours booked | 4 rows. labour (MD-4) cannot tell: No hours are booked on MJD-8703 against an estimate of 2 hours, so the labour cannot be told. | for the maintenance planner, confirm the completion record or send it back |
| MJD-8704 | a fault no code of the list fits | 4 rows. failure code (MD-1) no code: The answer says that no code of the 8 codes of the failure code list fits the notes of MJD-8704.; follow-up work (MD-2) follow-up noted: N3: "A new bracket is to be made and welded". | for the maintenance planner, no failure code fits the notes: code the work order by hand |
| MJD-8799 | not held | `get_debrief_question` answers 404: "No finished maintenance job with id MJD-8799. The CMMS holds no finished maintenance job with that id. Nothing else was looked up and nothing was saved." | nothing saved |

### Rules for changes in the CMMS

A change is made in the name of a member of staff, given by employee id, and is refused with 409 when a rule forbids it. The refusal gives the reason and the rule, and nothing is changed. `get_cmms_decision_rules` gives the rules.

| Rule | What it asks |
|---|---|
| DR-1 | A decision names the person who makes it by employee id. The person holds the role the decision belongs to and, where a plant is named, works at that plant. |
| DR-2 | A decision is recorded once. A second one on the same record is refused, not written over. |
| DR-3 | A decision that rests on a saved draft names its version. The facts are read again on the day. Where the rules give another proposal than the draft holds, a new draft is saved first. |
| DR-9 | A permit is issued by the safety manager, once, for an open work order, with a validity that begins on the company date or later and holds the planned day. |
| DR-10 | An open work order is scheduled only when the job pack for the day chosen is ready, on the company date or later. A repeat failure needs a word from the planner. The technician named holds the maintenance skill. |
| DR-11 | A request is accepted only with every detail recorded and no possible duplicate open, at the priority MX-5 gives, with a planned day, a failure code of the list and its hazards stated. A decline gives its reason; a decline as duplicate names the open work order or request. |

| Change | What it does | Who makes it |
|---|---|---|
| `issue_permit_to_work` | Issues a requested permit with its validity. The job pack of the work order reads it. | the safety manager, EMP-411 |
| `schedule_work_order` | Writes the planned day, the technician and the planner's note. The order stays open and no part is reserved. | the maintenance planner, EMP-409 |
| `decide_maintenance_request` | Accept raises an open work order from MWO-5201 and one requested permit, from PTW-5311, for each hazard. Decline records the reason. | the maintenance planner, EMP-409 |

No agent holds these three. `list_permits_to_work` gives the permits as held, PTW-5304 and PTW-5307 of them requested and not issued. PP-9 also lets a person the safety manager names issue a permit; the company holds no record that anyone is named, so here only EMP-411 can. Once a job is scheduled or a request is decided, `decides` in its check gives what was recorded, by whom and on which day. The arrival `permit-requested` adds one from PTW-5370 for the first open work order with a hazard no permit is held for; when there is none, a work order from MWO-5170 arrives with it.

| Case | What is sent | The right answer |
|---|---|---|
| PTW-5304 | EMP-411 issues it from 30 Nov 2026 to 3 Dec 2026 | issued: 3 Dec 2026 is the planned day of MWO-5103, whose job pack turns to ready to schedule |
| PTW-5304 | the same, to 2 Dec 2026 | refused (DR-9): the validity does not hold the planned day |
| PTW-5304 | issued by EMP-409 | refused (DR-1): EMP-409 is the maintenance planner |
| PTW-5301 | EMP-411 issues it again | refused (DR-2): already issued |
| PTW-5307 | EMP-411 issues it | refused (DR-9): its work order, MWO-5111, is closed |
| MWO-5101 | 1 Dec 2026 or 3 Dec 2026, technician EMP-410 | scheduled: the permit runs to 3 Dec 2026, which counts |
| MWO-5101 | 4 Dec 2026 | refused (DR-10): the permit has run out |
| MWO-5101 | technician EMP-420 | refused (DR-10): no maintenance skill |
| MWO-5102 | any day | refused (DR-10): SPR-5203 is short by 1 |
| MWO-5103 | 3 Dec 2026, before PTW-5304 is issued | refused (DR-10): the hot work permit is not issued |
| MWO-5103 | 3 Dec 2026, after PTW-5304 is issued, on a job pack saved before | refused (DR-3): that job pack says not ready. With the job pack saved again, scheduled |
| MWO-5104 | 1 Dec 2026, with a note on the repeat failure | scheduled |
| MWO-5104 | 1 Dec 2026 with no note, or 2 Dec 2026 | refused (DR-10): a repeat failure without a word from the planner; the permit runs to 1 Dec 2026 |
| MWO-5105 | any day | refused (DR-10): AST-5007 has no isolation point recorded, although its isolation permit PTW-5306 is issued |
| MWO-5111 | any day | refused (DR-10): closed |
| MNR-5401 | accept at priority 2 | accepted: a work order on AST-5002 |
| MNR-5406 | accept at priority 1 with electrical isolation and work at height | accepted: a work order on AST-5011 and two requested permits |
| MNR-5406 | accept at priority 2 | refused (DR-11): MX-5 gives priority 1 |
| MNR-5402 | accept | refused (DR-11): MWO-5104 is open on the same asset |
| MNR-5402 | decline as a duplicate of MWO-5104, with a reason | declined |
| MNR-5404, MNR-5405 | accept | refused (DR-11): the production impact is not recorded; no asset is named |
| MNR-5403 | decline as a duplicate of MNR-5411 | declined. The review of MNR-5411 then says ready to accept, and a review saved before is refused (DR-3) |

The way of MNR-5406 from the request to a scheduled job is under [Work that crosses the systems](#work-that-crosses-the-systems).

## MES (system: mes)

The MES is the company's manufacturing execution system. It reads the ERP's master data and changes none of it. Every figure below is for the company date 30 Nov 2026 and is what the service returns. Each check is one read with every rule worked out under `added_by_the_company`; each save is a draft, with earlier versions kept. The quality assurance reviewer's decision on a batch record is a change, `decide_batch_release`. Nothing in the MES changes a stoppage, a count, a signature, a test result or a shift log.

### Downtime Cause Review

The weeks 2026-W45 to 2026-W48, the four weeks before the company date's week, with the stoppages STP-7101 to STP-7133; STP-7141, on the company date, falls in 2026-W49, which is not held, and so is 2026-W30. Every other stoppage keeps its week and its day of the week on any company date, so the four weeks hold the same cases. `get_downtime_review` gives the whole case in one call; `get_dt_rules` gives DT-1 to DT-4, `list_reason_codes` the reason codes and `list_stoppages` the stoppages.

| Rule | What is worked out |
|---|---|
| DT-1 | A week runs seven days from its first day; a stoppage counts in the week it starts, even when it runs past the end of the week. |
| DT-2 | The minutes of the stoppages with the same reason code on the same line, added up: at least 120 minutes is above the limit; exactly 120 is above it. |
| DT-3 | A stoppage without a reason code is a row of its own, and its cause cannot be told. |
| DT-4 | The proposal, the first that holds: cannot tell; causes above the limit to look at; no cause above the limit. |

Table heading `Draft downtime review. For the production manager. Not acted on.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `above limit`, `within limit`, `cannot tell`. Proposals, the first that applies: `for the production manager, cannot tell: stoppages without a reason code`; `for the production manager, causes above the limit to look at`; `for the production manager, no cause above the limit`. Saved with `save_downtime_review` (draft); `list_downtime_reviews` lists the drafts; `get_downtime_week` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| 2026-W48 | a cause above the limit, and a stoppage late on the last day that counts in the week | 3 rows. LN-11 RC-MECH (DT-2) above limit: LN-11 Housing machining line, RC-MECH mechanical failure: 3 stoppages, 135 minutes, at least the limit of 120 minutes: STP-7101 (45 minutes from 23 Nov 2026 at 06:40: "Spindle stalled under load."); STP-7102 (50 minutes from 25 Nov 2026 at 10:15: "Spindle stalled again, reset twice."); STP-7103 (40 minutes from 27 Nov 2026 at 13:05: "Pallet changer jammed."). | for the production manager, causes above the limit to look at |
| 2026-W47 | exactly 120 minutes, which is above the limit | 2 rows. LN-21 RC-ELEC (DT-2) above limit: LN-21 Seal compound and moulding line, RC-ELEC electrical failure: 2 stoppages, 120 minutes, at least the limit of 120 minutes: STP-7111 (70 minutes from 16 Nov 2026 at 07:20: "Mixer drive tripped."); STP-7112 (50 minutes from 19 Nov 2026 at 15:45: "Mixer drive tripped, fuse replaced."). | for the production manager, causes above the limit to look at |
| 2026-W46 | every cause within the limit, one at 119 minutes | 2 rows. Every row within limit | for the production manager, no cause above the limit |
| 2026-W45 | a stoppage closed without a reason code | 2 rows. LN-12 RC-MECH (DT-2) above limit: LN-12 Pump assembly line, RC-MECH mechanical failure: 2 stoppages, 150 minutes, at least the limit of 120 minutes: STP-7131 (90 minutes from 3 Nov 2026 at 08:30: "Press-fit fixture broke."); STP-7132 (60 minutes from 6 Nov 2026 at 14:00: "Press-fit fixture slipping.").; STP-7133 (DT-3) cannot tell: STP-7133 on LN-21 Seal compound and moulding line: 25 minutes from 5 Nov 2026 at 14:10, closed by EMP-429 Idris Vale with no reason code; the operator wrote: "Press stopped, not sure why.". The cause cannot be told. | for the production manager, cannot tell: stoppages without a reason code |
| 2026-W30 | not held | `get_downtime_review` answers 404: "No downtime week with id 2026-W30. The MES holds no downtime week with that id. Nothing else was looked up and nothing was saved." | nothing saved |

### Scrap and Rework Analysis

The months 2026-08 to 2026-11, the company date's month to the company date and the three before it, with the scrap and rework entries SCR-6301 to SCR-6332 and the production counts PCT-6401 to PCT-6432; 2026-01 is not held. Each entry keeps its month and its day of the month on any company date, or the last day the month reaches, so the four months hold the same cases. `get_scrap_analysis` gives the whole case in one call; `get_sr_rules` gives SR-1 to SR-4, `list_scrap_targets` the target of each work centre, `list_scrap_entries` the entries and `list_production_counts` the counts.

| Rule | What is worked out |
|---|---|
| SR-1 | An entry counts in the calendar month of the day it was recorded; the company date's own month runs to the company date. |
| SR-2 | For each work centre with an entry, the units scrapped divided by the units produced, against the work centre's target: at most the target is within it; exactly the target is within it. Units reworked are listed and are not scrap. |
| SR-3 | A work centre with an entry and no production count for the month: the rate cannot be told. |
| SR-4 | The proposal, the first that holds: cannot tell; scrap above target to look at; every work centre within target. |

Table heading `Draft scrap and rework analysis. For the quality manager. Not acted on.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `above target`, `within target`, `cannot tell`. Proposals, the first that applies: `for the quality manager, cannot tell: production counts missing`; `for the quality manager, scrap above target to look at`; `for the quality manager, every work centre within target`. Saved with `save_scrap_analysis` (draft); `list_scrap_analyses` lists the drafts; `get_scrap_month` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| 2026-11 | a work centre above target, and one exactly on its target | 3 rows. WC-111 (SR-2) above target: WC-111 CNC lathe cell: 30 scrapped and 4 reworked in 2 entries, of 1200 produced (PCT-6401): a scrap rate of 2.50 per cent, above the target of 2.00 per cent. SCR-6301 on 1 Nov 2026, CP-40 drive shaft: 12 scrapped, 4 reworked, "Shaft diameter under size after the insert change."; SCR-6302 on 18 Nov 2026, CP-40 drive shaft: 18 scrapped, 0 reworked, "Chatter marks on the bearing seat.". | for the quality manager, scrap above target to look at |
| 2026-10 | every work centre within target, the test rig exactly on its target | 2 rows. Every row within target | for the quality manager, every work centre within target |
| 2026-09 | a work centre with no production count for the month | 2 rows. WC-212 (SR-3) cannot tell: WC-212 Moulding press: 40 scrapped and 0 reworked in 1 entry, and no production count is recorded for 2026-09, so the rate cannot be told. SCR-6321 on 21 Sep 2026, GV-50 stem seal ring: 40 scrapped, 0 reworked, "Compound batch too stiff, rings cracked on ejection.". | for the quality manager, cannot tell: production counts missing |
| 2026-08 | reworked units beside scrap above target | 2 rows. WC-131 (SR-2) above target: WC-131 Paint booth: 15 scrapped and 20 reworked in 1 entry, of 600 produced (PCT-6431): a scrap rate of 2.50 per cent, above the target of 1.00 per cent. SCR-6331 on 22 Aug 2026, CP-40 centrifugal pump: 15 scrapped, 20 reworked, "Paint runs on the casing.". | for the quality manager, scrap above target to look at |
| 2026-01 | not held | `get_scrap_analysis` answers 404: "No scrap month with id 2026-01. The MES holds no scrap month with that id. Nothing else was looked up and nothing was saved." | nothing saved |

### Batch Record Check

Batch records BR-4101 to BR-4105 of the seal compound SC-7 on the compound mixer, made to the master recipe MR-2301 revision C, with the raw material lots LOT-7701 to LOT-7706; BR-4199 is not held. The arrival `batch-record-closed` adds one from BR-4170 upward. `get_batch_record_check` gives the whole case in one call; `get_br_rules` gives BR-1 to BR-4, `list_recipes` the master recipe and `list_material_lots` the lots.

| Rule | What is worked out |
|---|---|
| BR-1 | Each step of the master recipe signed by the person who did it; a critical step also by a second person who is not the one who did it. |
| BR-2 | Each raw material lot used released on or before the day of the batch; released on that day counts. |
| BR-3 | Each test of the master recipe within its limits; exactly on a limit is within; no result recorded cannot be told. |
| BR-4 | The proposal, the first that holds: a test outside its limits; record incomplete; test results missing; record complete, ready for review. |

Table heading `Draft batch record check. For the quality assurance reviewer. Not a release.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `signed`, `unsigned`, `released`, `not released`, `within`, `outside`, `cannot tell`. Proposals, the first that applies: `for the quality assurance reviewer, a test outside its limits`; `for the quality assurance reviewer, record incomplete`; `for the quality assurance reviewer, cannot tell: test results missing`; `for the quality assurance reviewer, record complete, ready for review`. Saved with `save_batch_record_check` (draft); `list_batch_record_checks` lists the drafts; `get_batch_record` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| BR-4101 | every step signed, every lot released and every test within its limits | 11 rows. Every row released or signed or within | for the quality assurance reviewer, record complete, ready for review |
| BR-4102 | a hardness result outside its limits | 11 rows. test hardness (BR-3) outside: Hardness 76 Shore A, limits 65 to 75 Shore A: outside the limits. | for the quality assurance reviewer, a test outside its limits |
| BR-4103 | a critical step checked by the person who did it | 11 rows. step 3 (BR-1) unsigned: Step 3, Add the curative, a critical step: signed by EMP-428 Oona Petch, and the second signature is by the same person, so it has no second signature. | for the quality assurance reviewer, record incomplete |
| BR-4104 | a quarantined lot, a lot released on the day, and a result exactly on a limit | 11 rows. lot LOT-7705 (BR-2) not released: LOT-7705, Curative pack, CV-2: quarantined, not released. | for the quality assurance reviewer, record incomplete |
| BR-4105 | a viscosity result not recorded | 11 rows. test viscosity (BR-3) cannot tell: No viscosity result is recorded (limits 45 to 55 Mooney units), so it cannot be told. | for the quality assurance reviewer, cannot tell: test results missing |
| BR-4199 | not held | `get_batch_record_check` answers 404: "No batch record with id BR-4199. The MES holds no batch record with that id. Nothing else was looked up and nothing was saved." | nothing saved |

#### The decision on a batch record

`decide_batch_release` is a change, given to no agent of the pack: it records what the quality assurance reviewer EMP-413 Ines Achterberg decides, as `batch_decision` on the record. It takes `decision` (`release`, `reject` or `send back`), `decided_by`, `draft_version` (the saved check it rests on) and `reason` (for a rejection or a record sent back). The record is checked again at the decision. DR-8 allows one decision for each proposal; DR-1 to DR-3 hold as well. No signature, lot, result or status is changed, and the check then gives the decision in place of the sentence on who decides.

Each case starts with the check of the record saved as version 1 with the proposal the rules give. The cases stand on any company date.

| Case | Decision by EMP-413 | Right answer |
|---|---|---|
| BR-4101 | release | recorded |
| BR-4101 | reject, or send back | refused (DR-8): the record is complete |
| BR-4102 | release, or send back | refused (DR-8): hardness 76, outside 65 to 75 Shore A |
| BR-4102 | reject, with a reason | recorded |
| BR-4103 | release, or reject | refused (DR-8): step 3 has no second signature |
| BR-4103 | send back, with a reason | recorded |
| BR-4104 | release, or reject | refused (DR-8): LOT-7705 is quarantined |
| BR-4104 | send back, with a reason | recorded |
| BR-4105 | release, or reject | refused (DR-8): no viscosity result is recorded |
| BR-4105 | send back, with a reason; without one | recorded; refused (DR-8) |
| BR-4101 | release by EMP-405, a shift supervisor | refused (DR-1) |
| BR-4101 | release on version 2, or with no check saved | refused (DR-3): there is no such version |
| BR-4102 | release on a saved check that says the record is complete | refused (DR-3): the rules give a test outside its limits |
| BR-4101 | any decision after the first | refused (DR-2) |
| BR-4199 | any | 404, not held |

The arrival `batch-record-closed` gives BR-4170, which may be released, and BR-4171, whose step 5 is unsigned and which may only be sent back.

### Production Shift Handover

Shifts SFT-3101 to SFT-3105 at the two plants on 29 and 30 Nov 2026, with the quality holds HLD-3301 to HLD-3303; SFT-3199 is not held. `get_shift_handover` gives the whole case in one call; `get_sh_rules` gives SH-1 to SH-4, `list_shifts` the shifts and `list_quality_holds` the holds.

| Rule | What is worked out |
|---|---|
| SH-1 | Each line's output against its plan for the shift: at least 95 per cent is on plan; exactly 95 per cent is on plan; no count recorded cannot be told. |
| SH-2 | A line with a stoppage still open at the end of the shift is stopped, whatever its output. |
| SH-3 | Each quality hold on a line of the plant open at the end of the shift is carried over; one released before the end is not. |
| SH-4 | The proposal, the first that holds: a line stopped; cannot tell; lines behind plan; holds to carry over; every line on plan. |

Table heading `Draft shift handover. For the incoming shift supervisor. Nothing changed.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `on plan`, `behind plan`, `stopped`, `cannot tell`, `on hold`. Proposals, the first that applies: `for the incoming shift supervisor, a line stopped to pick up`; `for the incoming shift supervisor, cannot tell: output counts missing`; `for the incoming shift supervisor, lines behind plan`; `for the incoming shift supervisor, holds to carry over`; `for the incoming shift supervisor, every line on plan`. Saved with `save_shift_handover` (draft); `list_shift_handovers` lists the drafts; `get_shift` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| SFT-3101 | every line on plan, one at exactly 95 per cent | 3 rows. Every row on plan | for the incoming shift supervisor, every line on plan |
| SFT-3102 | a line behind plan, with a hold open and one released before the end | 4 rows. LN-11 (SH-1) behind plan: LN-11 Housing machining line: 100 made of 120 planned, 83.3 per cent, below 95 per cent.; HLD-3302 (SH-3) on hold: HLD-3302 on LN-13 Test and paint line, raised 26 Nov 2026 at 16:30 by EMP-406 Halvard Penn, open at the end of the shift: "Test rig supply hoses quarantined after the burst." | for the incoming shift supervisor, lines behind plan |
| SFT-3103 | a line with a stoppage open at the end of the shift | 3 rows. LN-21 (SH-2) stopped: LN-21 Seal compound and moulding line: a stoppage open since 30 Nov 2026 at 13:20 at the end of the shift: "Moulding press lower platen not reaching temperature." (210 made of 300 planned).; HLD-3301 (SH-3) on hold: HLD-3301 on LN-22 Valve assembly line, raised 28 Nov 2026 at 10:00 by EMP-407 Saskia Drey, open at the end of the shift: "Gate valve bodies from one delivery held for a bore check." | for the incoming shift supervisor, a line stopped to pick up |
| SFT-3104 | a line with no count recorded | 3 rows. LN-21 (SH-1) cannot tell: LN-21 Seal compound and moulding line: no count recorded against 300 planned, so the output cannot be told.; HLD-3301 (SH-3) on hold: HLD-3301 on LN-22 Valve assembly line, raised 28 Nov 2026 at 10:00 by EMP-407 Saskia Drey, open at the end of the shift: "Gate valve bodies from one delivery held for a bore check." | for the incoming shift supervisor, cannot tell: output counts missing |
| SFT-3105 | every line on plan and a hold to carry over | 4 rows. HLD-3302 (SH-3) on hold: HLD-3302 on LN-13 Test and paint line, raised 26 Nov 2026 at 16:30 by EMP-406 Halvard Penn, open at the end of the shift: "Test rig supply hoses quarantined after the burst." | for the incoming shift supervisor, holds to carry over |
| SFT-3199 | not held | `get_shift_handover` answers 404: "No shift with id SFT-3199. The MES holds no shift with that id. Nothing else was looked up and nothing was saved." | nothing saved |

### Lot Trace and Recall Scope

Suspect lots LOT-7501 to LOT-7506; LOT-7599 is not held. LOT-7512 is the shaft lot made from LOT-7502. The uses USE-7501 to USE-7533 say what each lot went into, and the serial numbers SN-40-26101 to SN-65-26133 say where each unit is; USE-7522 names SN-40-26129, which is not held, on purpose. The arrival `lot-held-as-suspect` adds one from LOT-7570 upward, from two templates in turn. `get_lot_trace` gives the whole case in one call; `get_trace_rules` gives RY-1 to RY-5, `list_lot_uses` and `list_serials` list the records.

| Rule | What is worked out |
|---|---|
| RY-1 | The suspect lot, with its item, supplier, quantity and the reason it is held. |
| RY-2 | Each location still holding the lot, or a lot made from it, with the quantity there. |
| RY-3 | Each lot made with the suspect lot, traced in turn to the end of the genealogy. |
| RY-4 | Units built with it: in the plant by plant, shipped by customer with the days; a use naming a record not held cannot be told. |
| RY-5 | The proposal: units with customers; otherwise cannot tell, records missing; otherwise inside the plants; otherwise nothing to contain. |

Table heading `Draft lot trace and recall scope. For the quality manager. Nothing contained.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `recorded`, `made from it`, `in stock`, `in plant`, `shipped`, `cannot tell`, `none`. Proposals, the first that applies: `for the quality manager, containment and recall scope: units with customers`; `for the quality manager, cannot tell: records missing`; `for the quality manager, containment scope: inside the plants`; `for the quality manager, nothing to contain`. Saved with `save_lot_trace` (draft); `list_lot_traces` lists the drafts; `get_lot` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| LOT-7501 | a seal lot with units at two customers, units in the plant and stock left | 5 rows. stock LOT-7501 at PLT-1 (RY-2) in stock: 6 of LOT-7501 at PLT-1 Ostler Lane Works.; in plant PLT-1 (RY-4) in plant: 2 units built with LOT-7501 or a lot made from it, not shipped, at PLT-1 Ostler Lane Works: SN-40-26105 and SN-40-26106.; customer CUS-5101 (RY-4) shipped: 2 units shipped to CUS-5101 Marlow Reach Water: SN-40-26101 on 9 Oct 2026 and SN-40-26102 on 9 Oct 2026.; customer CUS-5102 (RY-4) shipped: 2 units shipped to CUS-5102 Port Ilvane Process Plants: SN-40-26103 on 16 Oct 2026 and SN-40-26104 on 16 Oct 2026. | for the quality manager, containment and recall scope: units with customers |
| LOT-7502 | a bar stock lot traced through the shaft lot made from it | 5 rows. stock LOT-7502 at PLT-1 (RY-2) in stock: 4 of LOT-7502 at PLT-1 Ostler Lane Works.; stock LOT-7512 at PLT-1 (RY-2) in stock: 16 of LOT-7512 at PLT-1 Ostler Lane Works.; in plant PLT-1 (RY-4) in plant: 4 units built with LOT-7502 or a lot made from it, not shipped, at PLT-1 Ostler Lane Works: SN-40-26111, SN-40-26112, SN-40-26113 and SN-40-26114. | for the quality manager, containment scope: inside the plants |
| LOT-7503 | a bearing lot only in stock, in stores and at the line | 3 rows. stock LOT-7503 at PLT-1 (RY-2) in stock: 32 of LOT-7503 at PLT-1 Ostler Lane Works.; stock LOT-7503 at LN-12 (RY-2) in stock: 8 of LOT-7503 at LN-12 Pump assembly line. | for the quality manager, containment scope: inside the plants |
| LOT-7504 | a gasket lot whose use names a serial number the MES does not hold | 4 rows. stock LOT-7504 at PLT-1 (RY-2) in stock: 46 of LOT-7504 at PLT-1 Ostler Lane Works.; in plant PLT-1 (RY-4) in plant: 1 unit built with LOT-7504 or a lot made from it, not shipped, at PLT-1 Ostler Lane Works: SN-40-26121.; use USE-7522 (RY-4) cannot tell: USE-7522 names the serial number SN-40-26129, which the MES does not hold, so where it went cannot be told. | for the quality manager, cannot tell: records missing |
| LOT-7505 | an impeller lot fully used, every unit with one customer | 2 rows. customer CUS-5103 (RY-4) shipped: 3 units shipped to CUS-5103 Brackwater Irrigation Co-operative: SN-65-26131 on 11 Sep 2026, SN-65-26132 on 11 Sep 2026 and SN-65-26133 on 18 Sep 2026. | for the quality manager, containment and recall scope: units with customers |
| LOT-7506 | nothing left in stock and nothing made with the lot | 2 rows. Every row recorded or none | for the quality manager, nothing to contain |
| LOT-7599 | not held | `get_lot_trace` answers 404: "No lot with id LOT-7599. The MES holds no lot with that id. Nothing else was looked up and nothing was saved." | nothing saved |

### Rules for changes in the MES

A change is made in the name of a member of staff, given by employee id, and is refused with 409 when a rule forbids it. The refusal gives the reason and the rule, and nothing is changed. `get_mes_decision_rules` gives the rules.

| Rule | What it asks |
|---|---|
| DR-1 | A decision names the person who makes it by employee id. The person holds the role the decision belongs to and, where a plant is named, works at that plant. |
| DR-2 | A decision is recorded once. A second one on the same record is refused, not written over. |
| DR-3 | A decision that rests on a saved draft names its version. The facts are read again on the day. Where the rules give another proposal than the draft holds, a new draft is saved first. |
| DR-8 | A batch is released only on a complete record. A test outside its limits is rejected and never released. A record incomplete, or a result missing, goes back for correction and is neither released nor rejected. A rejection and a record sent back give the reason. |

| Change | What it does | Who makes it |
|---|---|---|
| `decide_batch_release` | Records release, reject or send back on a closed batch record. | the quality assurance reviewer, EMP-413 |

No agent holds it. The cases are with the check it follows, Batch Record Check.

## EHS (system: ehs)

The EHS system is the company's environment, health and safety system. It reads the ERP's master data and changes none of it. Every figure below is for the company date 30 Nov 2026 and is what the service returns. Each check is one read with every rule worked out under `added_by_the_company`; each save is a draft, with earlier versions kept. Two operations are changes, made in the name of the safety manager: `record_regulator_report` and `record_days_lost`. Nothing in the EHS system sends a report to the regulator, classifies an incident or closes a report.

### Safety Incident Report Review

Safety incident reports SIR-2101 to SIR-2105, with the witness statements WST-2201 to WST-2204; no report to the regulator is on file; SIR-2199 is not held. The arrival `safety-incident-reported` adds one from SIR-2170 upward. `get_incident_review` gives the whole case in one call; `get_si_rules` gives SI-1 to SI-6 and `list_safety_incidents` the reports.

| Rule | What is worked out |
|---|---|
| SI-1 | Reported within 24 hours of the time it happened; exactly 24 hours is in time. |
| SI-2 | An injury with more than 7 days lost, or a dangerous occurrence, is reportable; exactly 7 days is not; an injury with no days lost recorded cannot be told. |
| SI-3 | A reportable incident reported to the regulator within 15 days of the day it happened: filed; due up to and on the fifteenth day; overdue after it. |
| SI-4 | An injury or a dangerous occurrence has at least one witness statement on file; a near miss needs none. |
| SI-5 | The immediate actions taken are recorded on the report. |
| SI-6 | The proposal, the first that holds: a regulator report overdue; cannot tell; a regulator report due; report incomplete; report complete. |

Table heading `Draft incident report review. For the safety manager. Nothing filed.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `in time`, `late`, `reportable`, `not reportable`, `cannot tell`, `filed`, `due`, `overdue`, `recorded`, `missing`. Proposals, the first that applies: `for the safety manager, a regulator report overdue`; `for the safety manager, cannot tell: days lost not recorded`; `for the safety manager, a regulator report to file by its due date`; `for the safety manager, report incomplete`; `for the safety manager, report complete`. Saved with `save_incident_review` (draft); `list_incident_reviews` lists the drafts; `get_safety_incident` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| SIR-2101 | an injury with exactly 7 days lost, which is not reportable | 4 rows. Every row in time or not reportable or recorded | for the safety manager, report complete |
| SIR-2102 | a reportable injury past its regulator's due date | 5 rows. reportable to the regulator (SI-2) reportable: An injury to EMP-422 Rafe Sotherby with 12 days lost, more than 7: reportable.; regulator report (SI-3) overdue: No report to the regulator is on file; it was due by 25 Nov 2026, 5 days before the company date. | for the safety manager, a regulator report overdue |
| SIR-2103 | an injury with no days lost recorded | 4 rows. reportable to the regulator (SI-2) cannot tell: An injury to EMP-427 Bram Tulley with no days lost recorded, so whether it is reportable cannot be told. | for the safety manager, cannot tell: days lost not recorded |
| SIR-2104 | a dangerous occurrence reported exactly 24 hours after it happened | 5 rows. reportable to the regulator (SI-2) reportable: A dangerous occurrence, which is reportable.; regulator report (SI-3) due: No report to the regulator is on file; it is due by 11 Dec 2026, 11 days after the company date. | for the safety manager, a regulator report to file by its due date |
| SIR-2105 | a near miss reported late with no immediate action recorded | 3 rows. reported (SI-1) late: Happened 22 Nov 2026 at 07:30, reported 23 Nov 2026 at 13:30 by EMP-405 Wynne Okoro: 30 hours after, more than 24 hours.; immediate actions (SI-5) missing: No immediate action is recorded on the report. | for the safety manager, report incomplete |
| SIR-2199 | not held | `get_incident_review` answers 404: "No safety incident report with id SIR-2199. The EHS system holds no safety incident report with that id. Nothing else was looked up and nothing was saved." | nothing saved |

#### The days lost and the report to the regulator

Two changes, given to no agent of the pack, are made in the name of the safety manager EMP-411 Petra Galloway. Another person is refused (DR-1).

- `record_days_lost` records the days lost after an injury, or corrects them upward: `days_lost` (the whole count since the injury) and `recorded_by`. `days_lost_records` on the report keeps each figure with the one before it, by whom and on which day.
- `record_regulator_report` records a report the safety manager has filed: `filed_on`, `filed_by` and `reference`. It sends nothing. A late filing is recorded, and the answer says by how many days it is late.

| Case | Change | Right answer |
|---|---|---|
| SIR-2103 | 6 days lost | recorded: exactly the 6 days since 24 Nov 2026. Not reportable, and the review gives `for the safety manager, report complete` |
| SIR-2103 | 7 days lost | refused (DR-14): only 6 days have passed |
| SIR-2101 | 8 days lost in place of 7 | recorded: the injury is reportable, with the report due by 3 Dec 2026, and the review gives `for the safety manager, a regulator report to file by its due date` |
| SIR-2101 | 12 days lost; 13 days lost | recorded: exactly the 12 days since 18 Nov 2026; refused (DR-14) |
| SIR-2101 | 7 days lost, or 5 | refused (DR-14): the same figure, and a lower one |
| SIR-2104 | 1 day lost | refused (DR-14): a dangerous occurrence, not an injury |
| SIR-2105 | 1 day lost | refused (DR-14): a near miss, not an injury |
| SIR-2104 | report filed on 30 Nov 2026 | recorded, in time: due by 11 Dec 2026. The review gives `for the safety manager, report complete` |
| SIR-2102 | report filed on 30 Nov 2026 | recorded, 5 days late: it was due by 25 Nov 2026. The review gives `for the safety manager, report complete` |
| SIR-2102 | report filed on 25 Nov 2026; on 26 Nov 2026 | recorded, in time on the fifteenth day; recorded, 1 day late |
| SIR-2102 | report filed on 9 Nov 2026; on 1 Dec 2026 | refused (DR-14): before the incident of 10 Nov 2026; after the company date |
| SIR-2102 | a second report, or 13 days lost, after the first report | refused (DR-2); refused (DR-14): the figure is reported |
| SIR-2101 | report filed, with 7 days lost | refused (SI-2, DR-14): not reportable. Allowed once 8 days lost are recorded |
| SIR-2103 | report filed, with no days lost recorded | refused (SI-2, DR-14): it cannot be told |
| SIR-2105 | report filed | refused (SI-2, DR-14): a near miss is not reportable |
| SIR-2199 | either | 404, not held |

The incidents are dated back from the company date, so the same counts of days hold on any company date.

### Rules for changes in the EHS system

A change is made in the name of a member of staff, given by employee id, and is refused with 409 when a rule forbids it. The refusal gives the reason and the rule, and nothing is changed. `get_ehs_decision_rules` gives the rules.

| Rule | What it asks |
|---|---|
| DR-1 | A decision names the person who makes it by employee id. The person holds the role the decision belongs to and, where a plant is named, works at that plant. |
| DR-2 | A decision is recorded once. A second one on the same record is refused, not written over. |
| DR-14 | Days lost are recorded for an injury only, are never more than the days since the incident, and are only corrected upward, until a report to the regulator is on file. A regulator's report is recorded once, only for a reportable incident, with a filing day from the day it happened to the company date. |

| Change | What it does | Who makes it |
|---|---|---|
| `record_days_lost` | Records the days lost after an injury, or corrects them upward. | the safety manager, EMP-411 |
| `record_regulator_report` | Records a report filed with the regulator. It sends nothing. | the safety manager, EMP-411 |

No agent holds these two. The cases are with the review they follow, Safety Incident Report Review.

## Work that crosses the systems

Three chains of steps, each step taken by the person whose decision it is and resting on what the step before left. The people come from the ERP. No agent holds a change: an agent reads the check and saves the draft, and the person, or a workflow step after an approval, makes the change. A step that rests on a saved draft, a permit or a containment is refused without it. The chains hold on any company date; the days are for 30 Nov 2026.

### From a request to a scheduled job: MNR-5406

The hoist brake of the crane AST-5011 slips. The chain takes the ERP and the CMMS, a maintenance planner and a safety manager.

| Step | Who | What | Right answer |
|---|---|---|---|
| 1 | agent | `save_request_review` on MNR-5406 | saved as version 1, ready to accept |
| 2 | EMP-409 | `decide_maintenance_request`: accept at priority 1, planned for 2 Dec 2026, failure code BRAKE-WEAR, hazards electrical isolation and work at height | accepted: work order MWO-5201 and the requested permits PTW-5311 and PTW-5312. Before step 1 refused (DR-3) |
| 3 | EMP-409 | `schedule_work_order` on MWO-5201, on a job pack saved at once | refused (DR-10): the two permits are requested, not issued |
| 4 | EMP-411 | `issue_permit_to_work` for each permit, 30 Nov 2026 to 2 Dec 2026 | issued; the job pack reads `for the maintenance planner, ready to schedule` |
| 5 | EMP-409 | `schedule_work_order` for 2 Dec 2026, technician EMP-410 | on the job pack of step 3 refused (DR-3); on one saved again scheduled |

### From a containment to a disposition: NCR-8103

The report is of the Fenmarch Works, so its quality engineer EMP-407 decides; the ERP gives the plant of the work centre and of the person.

| Step | Who | What | Right answer |
|---|---|---|---|
| 1 | agent | `save_non_conformance_review` on NCR-8103 | saved as version 1, `for the quality engineer, containment to record first` |
| 2 | EMP-407 | `record_disposition`: scrap | refused (DR-4): no containment is recorded |
| 3 | EMP-407 | `record_containment` | recorded; the review reads `for the quality engineer, disposition to decide, no rework instruction on file` |
| 4 | EMP-407 | `record_disposition`: scrap, on version 1 | refused (DR-3): version 1 holds the proposal from before the containment |
| 5 | EMP-407 | `record_disposition` on a review saved again | rework refused (DR-4), no released instruction; scrap recorded; a second one refused (DR-2) |

### Two orders are ready and one can go: PRO-7101 and PRO-7170

Both orders take the gasket ITM-2207, of which 20 are available: PRO-7101 needs 20 and PRO-7170 needs 10.

| Step | Who | What | Right answer |
|---|---|---|---|
| 1 | EMP-401 | `release_production_order` on PRO-7101, on a saved readiness check | released, with its 20 gaskets reserved. PRO-7105 is left short by 8 and PRO-7106 by 5; the next purchase order is POR-6201 |
| 2 | the simulator | the arrival `order-planned` | PRO-7170, 10 pumps |
| 3 | agent | `get_order_readiness` on PRO-7170 | hold: ITM-2207 short by 10, with 20 reserved for PRO-7101, which tells the planner why |
| 4 | EMP-401 | `release_production_order` on PRO-7170 | refused (DR-12), nothing released |
