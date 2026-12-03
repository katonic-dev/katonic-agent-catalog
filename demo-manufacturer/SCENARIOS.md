# Scenarios: the cases and their right answers

Tessmoor Components is simulated, and so is every plant, person, item, order, supplier, customer, asset, batch, incident and record below.

This page lists every case the simulated company holds, what each is for, and the right answer with its figures as the service gives them. The tests in `tests/` prove every answer on this page against the running service. An agent's tests are written from this page, and a person reading it alone can mark an agent's work.

The right answers are written for the company date **2026-11-30** (`PLANT_TODAY=2026-11-30`). The company has a pinned date and no clock. A date in the data is a day counted from the company date. Every count of days, working days, minutes, quantities, percentages and amounts on this page is a figure the service returns. No agent works one out.

Sections: [erp](#erp-system-erp), [qms](#qms-system-qms), [cmms](#cmms-system-cmms), [mes](#mes-system-mes), [ehs](#ehs-system-ehs).

## ERP (system: erp)

The ERP holds the company's master data, which every other system reads and none changes, and the planning records the agents of the planning desk work on. Every figure below is for the company date 30 Nov 2026 and is what the service returns.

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

## QMS (system: qms)

Not built yet. The qms system answers with no operation until an agent that needs it is built.

## CMMS (system: cmms)

Not built yet. The cmms system answers with no operation until an agent that needs it is built.

## MES (system: mes)

Not built yet. The mes system answers with no operation until an agent that needs it is built.

## EHS (system: ehs)

Not built yet. The ehs system answers with no operation until an agent that needs it is built.
