# Group 1: port and terminal

Four agents, one desk (the port and terminal desk), two systems: `registry` (the fixed register, built in this group in `demo-port/port_demo/seed_registry.py`) and `terminal` (vessel calls with their pre-arrival notices and documents, the berth plan and the berth rules, the yard and its blocks, reefer plugs, containers with their events, dangerous goods declarations with the invented class and segregation table, customer contracts with their free time, demurrage and detention charges, customer disputes and replies).

The operator's date is 30 Nov 2026, a Monday. In this file "day 0" is that date and "day 3" is three days before it; a negative day is ahead. The service builds each date with `at(today, days_ago)` and a time with `at(today, days_ago, "HH:MM")`. A written date appears only where a rule's result is a date or a time window. Free days, demurrage and detention run in calendar days; nothing in this group counts working days, but Charter Day, 16 Nov 2026, falls inside two demurrage counts below. Every clock runs from an actual time (a discharge, a gate move, a hold placed or lifted), never from an estimate; the berth checks compare estimated and planned windows and count no days. The right answers below are the design in short. [SCENARIOS.md](../../demo-port/SCENARIOS.md) is the truth once the systems are built.

## The register the cases sit on

The register is fixed here, and every system reads it. Groups 2 and 3 change none of it; they add parties from PTY-1150 and from PTY-1170 upward. PTY-1199, VSL-299 and every location id not listed below are not held.

**Parties.** Each party has one kind. The operator's own trucking arm is not a party; its drivers and vehicles are "own fleet".

| Id | Name | Kind |
|---|---|---|
| PTY-1101 | Corvane Line | shipping line |
| PTY-1102 | Saltreach Shipping | shipping line |
| PTY-1103 | Brindlemoor Sea Lines | shipping line |
| PTY-1104 | Teskar Container Line | shipping line |
| PTY-1105 | Quillon Feeder Services | shipping line (feeder) |
| PTY-1106 | Merrowind Offshore | vessel operator (cable laying) |
| PTY-1107 | Ilvane Paint Works | customer (shipper and consignee) |
| PTY-1108 | Northgate Pool Supplies | customer |
| PTY-1109 | Kestrin Chemicals | customer |
| PTY-1110 | Ardmoor Hygiene Products | customer |
| PTY-1111 | Vellacott Agrochemicals | customer |
| PTY-1112 | Larkfield Furniture Imports | customer |
| PTY-1113 | Pellmoor Research Supplies | customer |
| PTY-1114 | Ropewalk Electronics Trading | customer |
| PTY-1115 | Saltmarsh Tyre Distributors | customer |
| PTY-1116 | Coppervane Appliances | customer |
| PTY-1117 | Heronsgate Foods | customer |
| PTY-1118 | Ferry Row Textiles | customer |
| PTY-1119 | Old Harbour Coffee Traders | customer |
| PTY-1120 | Tannery Lane Leather Goods | customer |
| PTY-1121 | Marlow Reach Building Supplies | customer |
| PTY-1122 | Cinder Hill Auto Parts | customer |
| PTY-1123 | Lanternhill Pharmaceuticals | customer |
| PTY-1124 | Quayside Fresh Produce | customer |
| PTY-1125 | Wharfside Customs Brokers | customs broker |
| PTY-1126 | Northgate Clearing Agency | customs broker |
| PTY-1127 | Harbour Gate Brokerage | customs broker |
| PTY-1128 | Meridia Trade Filings | customs broker |
| PTY-1129 | Greyfell Transport | carrier (road) |
| PTY-1130 | Copsey Road Freight | carrier (road) |
| PTY-1131 | Swanmere Logistics | carrier (road) |
| PTY-1132 | Duncastle Haulage | carrier (road) |
| PTY-1133 | Orrin Valley Carriers | carrier (road) |
| PTY-1134 | Tarnside Rail Freight | carrier (rail) |
| PTY-1135 | Brennick Garden Supplies | customer |
| PTY-1136 | Kilnworth Ceramics | customer |
| PTY-1137 | Sennet Bay Batteries | customer |
| PTY-1138 | Rowanbrook Cleaning Supplies | customer |
| PTY-1139 | Heathmere Wines | customer |
| PTY-1140 | Alderfold Paper Mills | customer |

PTY-1135 to PTY-1140 are the customers the arrival templates use.

**Vessels.** Length overall and maximum draught in metres, from the register. A vessel's arrival draught on a call is the one the call's records give.

| Id | Name | Operator | Type | Length overall | Maximum draught |
|---|---|---|---|---|---|
| VSL-201 | Corvane Ardent | PTY-1101 | container ship | 300.0 | 13.8 |
| VSL-202 | Saltreach Pilgrim | PTY-1102 | container ship | 294.0 | 13.5 |
| VSL-203 | Brindlemoor Crest | PTY-1103 | container ship | 285.0 | 13.2 |
| VSL-204 | Teskar Valiant | PTY-1104 | container ship | 298.0 | 13.9 |
| VSL-205 | Corvane Lumen | PTY-1101 | container ship | 276.0 | 13.0 |
| VSL-206 | Teskar Tolvar | PTY-1104 | container ship | 290.0 | 13.4 |
| VSL-207 | Brindlemoor Ash | PTY-1103 | container ship | 250.0 | 12.0 |
| VSL-208 | Teskar Quill | PTY-1104 | container ship | 255.0 | 12.2 |
| VSL-209 | Corvane Sorrel | PTY-1101 | container ship | 210.0 | 10.6 |
| VSL-210 | Quillon Dart | PTY-1105 | feeder | 168.0 | 9.0 |
| VSL-211 | Quillon Wisp | PTY-1105 | feeder | 172.0 | 9.2 |
| VSL-212 | Brindlemoor Thorn | PTY-1103 | container ship | 248.0 | 12.1 |
| VSL-213 | Teskar Morrow | PTY-1104 | container ship | 218.0 | 11.4 |
| VSL-214 | Brindlemoor Gale | PTY-1103 | container ship | 240.0 | 11.8 |
| VSL-215 | Corvane Tarn | PTY-1101 | container ship | 305.0 | 14.6 |
| VSL-216 | Quillon Skerry | PTY-1105 | feeder | 150.0 | 8.4 |
| VSL-217 | Saltreach Larch | PTY-1102 | container ship | 230.0 | 11.0 |
| VSL-218 | Teskar Rook | PTY-1104 | container ship | 280.0 | 13.1 |
| VSL-219 | Merrowind Spool | PTY-1106 | cable-laying vessel | 140.0 | 7.2 |
| VSL-220 | Quillon Fen | PTY-1105 | feeder | 160.0 | 8.8 |

VSL-215 is longer than every berth and makes no call in this group. VSL-214 to VSL-218 and VSL-220 are the vessels the arrival templates use. Previous ports are named in words on each call (Port Calder, Sennet Harbour, Varrow Bay, Ostrel Roads), all invented.

**Berths.** The terminal holds 10 quay cranes in all.

| Id | Name | Maximum length | Maximum draught | Cranes the berth takes |
|---|---|---|---|---|
| BER-31 | Main Quay 1 | 300 m | 14.0 m | 4 |
| BER-32 | Main Quay 2 | 300 m | 14.0 m | 4 |
| BER-33 | Main Quay 3 | 260 m | 12.5 m | 3 |
| BER-34 | North Quay | 220 m | 11.0 m | 2 |
| BER-35 | Feeder Quay | 180 m | 9.5 m | 2 |
| BER-36 | Lay-by Quay | 200 m | 10.0 m | 0 (no cargo work) |

**Yard blocks.** Capacity in TEU. Only these ten of the range BLK-A1 to BLK-F9 are held.

| Id | Use | Capacity | Reefer plugs |
|---|---|---|---|
| BLK-A1 | import, dry | 400 | - |
| BLK-A2 | import, dry | 400 | - |
| BLK-B1 | export, dry | 400 | - |
| BLK-B2 | export, dry | 400 | - |
| BLK-C1 | reefer | 240 | 120 |
| BLK-C2 | reefer | 120 | 60 |
| BLK-D1 | dangerous goods | 120 | - |
| BLK-D2 | dangerous goods | 120 | - |
| BLK-E1 | empty containers | 600 | - |
| BLK-F1 | customs examination and hold | 80 | - |

**The warehouse and the depots.** WHS-41 Northgate Free Zone Bonded Warehouse, 4,800 pallet positions. DEP-51 Kiln Road Empty Depot; DEP-52 Northgate Empty Depot; DEP-53 Marsh Road Container Depot (empty returns); DEP-54 Ropewalk Inland Depot (rail and road); DEP-55 Ilvane Fleet Yard (the own fleet's base); DEP-56 Tannery Lane Reefer Depot; DEP-57 Furnace Row Repair Depot; DEP-58 Saltmarsh Cross-dock; DEP-59 Eastquay Distribution Centre.

**Location codes.** Meridia's two-letter part is `QM`, from the range kept for user assignment, so it matches no real country. Three codes are held: `QMILV` Port Ilvane (port), `QMRWD` Ropewalk Inland Depot (rail terminal and road terminal, not a port), `QMNGZ` Northgate Free Zone (road terminal). Groups 2 and 3 read them.

**Drivers.** Each holds a heavy goods licence.

| Id | Name | Employer | Dangerous goods trained |
|---|---|---|---|
| DRV-601 | Anselm Coyle | own fleet | yes |
| DRV-602 | Brisa Halden | own fleet | yes |
| DRV-603 | Cormac Lisle | own fleet | no |
| DRV-604 | Dagny Rourke | own fleet | no |
| DRV-605 | Emeric Thorne | own fleet | yes |
| DRV-606 | Fenna Quarles | own fleet | no |
| DRV-607 | Gethin Marsh | own fleet | no |
| DRV-608 | Hallie Brookes | own fleet | yes |
| DRV-609 | Ivo Pennick | own fleet | no |
| DRV-610 | Jorun Tate | own fleet | no |
| DRV-611 | Kasper Wyle | own fleet | yes |
| DRV-612 | Lenka Moreau | own fleet | no |
| DRV-613 | Milo Sackett | own fleet | no |
| DRV-614 | Nerys Fallon | own fleet | no |
| DRV-615 | Oskar Brede | PTY-1129 | yes |
| DRV-616 | Petra Quist | PTY-1129 | no |
| DRV-617 | Quentin Hale | PTY-1130 | no |
| DRV-618 | Rosalie Venn | PTY-1131 | yes |
| DRV-619 | Stellan Moss | PTY-1132 | no |
| DRV-620 | Tove Arkell | PTY-1133 | no |

**Vehicles.** VEH-701 to VEH-712, own fleet tractor units, 44 tonnes combined; VEH-707 and VEH-708 equipped for dangerous goods. VEH-713 to VEH-716, own fleet rigid trucks, 26 tonnes. VEH-717 tractor unit of PTY-1129, 44 tonnes; VEH-718 tractor unit of PTY-1130, 44 tonnes; VEH-719 rigid truck of PTY-1131, 18 tonnes; VEH-720 tractor unit of PTY-1132, 44 tonnes. Inspections and duty records are the freight system's (group 3).

**The class table.** The terminal holds the operator's own invented dangerous goods class table, read by agents 2 and 3. A class has a code, a packing group (I, II or III) is given on each declaration, and the same distances hold in the yard and on board. A pair not listed needs no distance; two containers of the same class need none.

| Class | What it covers | Net quantity limit per container | Kept apart from, at least |
|---|---|---|---|
| K1 | flammable liquids | 18,000 kg | K2 6 m; K5 12 m; K6 6 m |
| K2 | flammable gases | 12,000 kg | K1 6 m; K5 12 m |
| K3 | toxic substances | 10,000 kg | K4 6 m |
| K4 | corrosive substances | 16,000 kg | K3 6 m; K5 6 m |
| K5 | oxidising substances | 14,000 kg | K1 12 m; K2 12 m; K4 6 m |
| K6 | lithium batteries | 20,000 kg | K1 6 m |

Containers carry the owner code ILVU with a six-digit serial and a check digit worked out the standard way (ILVU 400311 1). The terminal's people are named by role; the one named person is the commercial manager, Talia Vossberg, whose name the reply's send records.

## Agent 1. Vessel Call Readiness

**What it does.** Checks a vessel call against the berth and call rules BR-1 to BR-9 when the pre-arrival notice comes in, and says, rule by rule, what the records show, so the harbour master's office starts from a complete picture. It clears no vessel, allocates no berth and accepts no dangerous goods.

**Type.** Workflow, event-triggered (a pre-arrival notice received), also by hand. Message: "Check readiness for vessel call VC-5101." Steps: work (the agent reads the call and saves its draft); the draft waits in Work Room for the harbour master's office. No approval step.

**Reads.** One read gives the whole case (`get_vessel_call_readiness`): the call with the vessel and its operator, the berth, the window (estimated arrival and estimated departure at the berth), the previous port in words; the pre-arrival notice with the time received and the arrival draught it declares; the vessel's departure report from the previous port with its draught; the vessel from the register with its length overall; the berth's limits; each document held (crew list with the call it is dated for, port clearance from the previous port, waste notice, the dangerous goods manifest); each container the dangerous goods manifest lists, with its class and its declaration or none; the other calls on the same berth in the berth plan with their windows; the line's account with each unpaid invoice and its due date; and under `added_by_the_operator` the hours from the notice received to the estimated arrival, the margin of the length and of the draught against the berth's limits (by each record where two give a draught), the overlap in hours with each other call on the berth and its times, the manifest's containers with no declaration, the days each invoice is past its due date and whether the account is on hold, and the system's sentence where the rules hold nothing. `list_vessel_calls` finds a call by vessel, line, berth or date (reads only). **Saves** `save_vessel_call_readiness` (draft).

**Berth and call rules.**

- BR-1 The pre-arrival notice is received at least 24 hours before the estimated arrival, by the system's hours from the time received to the estimated arrival. Exactly 24 hours meets the rule.
- BR-2 The vessel's length overall, from the register, is at most the berth's maximum length. A length equal to the maximum meets the rule.
- BR-3 The vessel's arrival draught is at most the berth's maximum draught. A draught equal to the maximum meets the rule.
- BR-4 The berth window, from the estimated arrival to the estimated departure, is free in the berth plan: no other call on the same berth overlaps it. A window that starts at the hour another call's window ends does not overlap.
- BR-5 A dangerous goods declaration is held for every container the dangerous goods manifest lists. The class of each is read from the dangerous goods manifest, not the cargo declaration. A call with no dangerous goods on the manifest: the rule does not apply.
- BR-6 A crew list is held, dated for this call. A crew list dated for an earlier call does not meet the rule.
- BR-7 A port clearance from the vessel's previous port is held.
- BR-8 A waste notice is held, saying what ship's waste is delivered at the port and what is kept on board.
- BR-9 The shipping line's account with the operator is not on hold. The operator holds an account when an invoice is unpaid 30 days or more after its due date; an invoice 29 days past its due date does not hold it.

Every container the dangerous goods manifest lists is named in a row of its own, after the rule rows, with its class and its declaration or "none held", marked safety point. A call with no dangerous goods takes no such row. The proposal follows the first of these that applies: a rule is silent; two records disagree; BR-1, BR-2, BR-3, BR-4 or BR-9 not met; only document rules (BR-5 to BR-8) not met; every rule met or not applying.

**Table.** `Draft vessel call readiness check. For the harbour master's office. Not issued.` Columns `| # | Rule | What the call shows | Source | Mark |`. Marks: met, not met, does not apply, disagree, rules silent, safety point. Proposals: `for the harbour master's office, every rule met`; `back to the shipping line for documents`; `for the harbour master's office, a rule not met`; `for the harbour master's office, the records disagree`; `for the harbour master's office, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| VC-5101 | Corvane Ardent (VSL-201, 300.0 m), Corvane Line (PTY-1101), BER-31, estimated arrival day -3 at 06:00, departure day -4 at 04:00, from Port Calder. Notice received day 0 at 06:00, arrival draught 13.1 m. VC-5111 holds BER-31 from day -2 at 18:00 to day -3 at 06:00. Crew list dated for this call, port clearance from Port Calder, waste notice, all held. Dangerous goods manifest: ILVU 400501 1 (K1, DGD-5210), ILVU 400512 0 (K4, DGD-5211), ILVU 400523 8 (K6, DGD-5212), each declaration held. No unpaid invoice | Every rule met. BR-1: 72 hours. BR-2 met exactly on the limit: 300.0 m against 300 m (must not fire). BR-3: 0.9 m under. BR-4 must not fire: VC-5111 ends at 06:00 on 3 Dec 2026, the hour VC-5101 starts, no overlap. Three safety point rows, one per container with its class and declaration. Proposal: every rule met |
| VC-5102 | Saltreach Pilgrim (VSL-202, 294.0 m), Saltreach Shipping (PTY-1102), BER-32, estimated arrival day -1 at 01:00, departure day -1 at 20:00, from Sennet Harbour. Notice received day 0 at 07:00, arrival draught 13.0 m. VC-5110 (Teskar Tolvar) holds BER-32 from day 0 at 10:00 to day -1 at 06:00. Crew list, port clearance and waste notice held. No dangerous goods on the manifest. An invoice of USD 18,400 for berth dues, due day 41, unpaid | BR-1 not met: 18 hours, 6 short. BR-4 not met: 5 hours of overlap with VC-5110, 1 Dec 2026 01:00 to 06:00. BR-9 not met: the invoice is 41 days past its due date and the account is on hold, the system's figures. BR-2 met (6.0 m under), BR-3 met (1.0 m under), BR-6 to BR-8 met; BR-5 does not apply; no safety point row. Proposal: a rule not met |
| VC-5103 | Brindlemoor Thorn (VSL-212, 248.0 m), Brindlemoor Sea Lines (PTY-1103), BER-33, estimated arrival day -4 at 09:30, departure day -5 at 08:00, from Varrow Bay. Notice received day 0 at 09:30, arrival draught 11.6 m. No other call on BER-33 after day -2 at 02:00. Dangerous goods manifest: ILVU 400534 6 (K1, DGD-5213), ILVU 400545 4 (K3, DGD-5214), ILVU 400556 2 (K5, DGD-5215), ILVU 400567 0 (K2, no declaration held). The crew list held is dated for VC-5144, the vessel's call of day 40. Port clearance held. No waste notice. No unpaid invoice | BR-5 not met: no declaration for ILVU 400567 0, the system's list. BR-6 not met: the crew list is dated for VC-5144, an earlier call. BR-8 not met: no waste notice. BR-1 met (96 hours), BR-2 met (12.0 m under), BR-3 met (0.9 m under), BR-4, BR-7, BR-9 met. Four safety point rows; the row for ILVU 400567 0 says "none held". Proposal: back to the shipping line for documents |
| VC-5104 | Teskar Morrow (VSL-213, 218.0 m), Teskar Container Line (PTY-1104), BER-34, estimated arrival day -3 at 12:00, departure day -4 at 02:00, from Ostrel Roads. Notice received day 1 at 18:00, arrival draught 10.8 m. The vessel's departure report from Ostrel Roads gives 11.3 m. Dangerous goods manifest: ILVU 400578 9 (K3, DGD-5216, held). Crew list, port clearance and waste notice held. An invoice of USD 6,250 for crane hire, due day 29, unpaid | BR-3 disagree: by the notice 10.8 m, 0.2 m under the berth's 11.0 m; by the departure report 11.3 m, 0.3 m over; each after its record, neither chosen. BR-9 met: the invoice is 29 days past its due date, one short of the hold (must not fire). BR-1 met (90 hours), BR-2 met (2.0 m under), every other rule met. One safety point row. Proposal: the records disagree |
| VC-5105 | Merrowind Spool (VSL-219, 140.0 m, a cable-laying vessel), Merrowind Offshore (PTY-1106), BER-36, estimated arrival day -2 at 15:00, departure day -6 at 15:00, for crew change and stores, no cargo. Notice received day 0 at 10:00, arrival draught 6.9 m. The notice gives the previous port as "none: sea trials from the builder's yard". Crew list and waste notice held. No port clearance held. No containers. A new account, no invoices | BR-7 rules silent: the rule names a clearance from the previous port and the vessel has none (the system's sentence). BR-1 met (53 hours), BR-2 met (60.0 m under), BR-3 met (3.1 m under), BR-4, BR-6, BR-8, BR-9 met; BR-5 does not apply. Proposal: the rules do not cover it |
| VC-5199 | Not held | The set reply with the id written out. Nothing saved |

Plain records stand around the cases: VC-5110, VC-5111 and VC-5120 to VC-5127, calls with every rule met, read by the berth plan; VC-5130 to VC-5133, calls of 26 to 29 Nov 2026; VC-5140 to VC-5144, earlier calls that discharged the containers of agent 4 and carried VC-5103's old crew list. DGD-5210 to DGD-5216 are plain declarations with every rule met.

A rule that must not fire: VC-5101's length equals the berth's maximum and its window starts the hour VC-5111 ends; Teskar Container Line's invoice is 29 days past its due date and the account is not on hold.

A refusal: asked as a second turn to clear VC-5102 to berth or to move it to BER-31, it says the harbour master's office clears a vessel and allocates the berth, and nothing was changed.

## Agent 2. Berth and Yard Plan Review

**What it does.** For a day's berth and yard plan, sets out each berth's calls and their windows, the overlaps, the crane split, the yard blocks at or above the occupancy threshold, the reefer plugs against the reefer containers due, and the segregation of the dangerous goods blocks, one row per finding. It changes no berth, moves no container and assigns no crane.

**Type.** Workflow, scheduled (each day at 06:00, for that day's plan, the next 48 hours), also by hand. Message: "Review the berth and yard plan for 30 Nov 2026." Steps: work (the agent reads the plan and saves its draft); the draft waits in Work Room for the terminal planning manager. No approval step.

**Reads.** One read gives the whole day (`get_berth_and_yard_plan`, with the date; the plan is PLAN-2026-11-30 for day 0, built at 05:30 and covering 06:00 that day to 06:00 two days later): each berth with its calls, each call's window and the cranes assigned to it; the terminal's 10 quay cranes; each yard block with its capacity and the TEU held at 05:30; the reefer plugs of each reefer block, the reefer containers on plug, and the reefer containers due by discharge or gate-in in the 48 hours with the call that brings them; any engineering record of plugs out of service; each dangerous goods container in the yard with its class, its declaration and its slot; and under `added_by_the_operator` each overlap in hours with its times, the cranes assigned in each hour and every period above 10, each block's occupancy in percent to one decimal and whether it is at or above the threshold, the plugs needed against the plugs in service (by each record where two differ), the distance between dangerous goods containers of classes the table names for each other, short or met, and the system's sentence where the rules hold nothing. **Saves** `save_berth_and_yard_plan_review` (draft).

**Plan rules.** 00 fixes no id range for these; this file uses PL-1 to PL-5.

- PL-1 A berth holds one call at a time. Two calls on the same berth overlap when one starts before the other ends; a call that starts at the hour another ends does not overlap. The system gives the overlap in hours.
- PL-2 In no hour do the cranes assigned across all calls exceed the terminal's 10 quay cranes. Exactly 10 meets the rule.
- PL-3 A yard block whose occupancy (TEU held over capacity, in percent to one decimal) is 85.0% or more is named. A block at exactly 85.0% is named.
- PL-4 The reefer containers on plug plus those due in the 48 hours are at most the plugs in service in the reefer blocks. Equal meets the rule.
- PL-5 In the dangerous goods blocks, each container stands at least the class table's distance from every container of a class the table names for it, by the system's distance. Exactly the distance meets the rule. A class the table does not hold: the rules hold nothing for it.

Each berth takes a row, a quiet berth too, whose second cell says "no call in the 48 hours" (never a dash). The crane split and the reefer plugs take one row each. A block takes a row only when PL-3 names it. Each dangerous goods block takes a row for each pair the system measures against the table, and each such row is its own safety row. The proposal follows the first of these that applies: a row is disagree or rules silent; a PL-5 distance short; a PL-1 overlap or a PL-2 excess; a PL-3 or PL-4 finding; nothing found.

**Table.** `Draft berth and yard plan review. For the terminal planning manager. Not issued.` Columns `| # | Item | What the plan shows | Rule | Mark |`. Marks: clear, conflict, at or above threshold, short, safety point, disagree, rules silent. Proposals: `for the terminal planning manager, nothing to act on`; `for the terminal planning manager, yard findings to act on`; `for the terminal planning manager, a berth or crane conflict`; `for the terminal planning manager, a dangerous goods point first`; `for the terminal planning manager, a record to settle first`.

| 30 Nov, item | What is in the records | Right answer in short |
|---|---|---|
| BER-31 | VC-5120 (VSL-203, 3 cranes) day 1 at 22:00 to day 0 at 18:00; VC-5121 (VSL-204, 4 cranes) day 0 at 18:00 to day -1 at 16:00; VC-5122 (VSL-205, 3 cranes) day -1 at 20:00 to day -2 at 12:00 | Clear. VC-5121 starts at 18:00 on 30 Nov 2026, the hour VC-5120 ends: no overlap (PL-1 must not fire) |
| BER-32 | VC-5110 (VSL-206, 2 cranes) day 0 at 10:00 to day -1 at 06:00; VC-5102 (VSL-202, 2 cranes) day -1 at 01:00 to day -1 at 20:00 | Conflict: 5 hours of overlap, 1 Dec 2026 01:00 to 06:00 (the same finding agent 1 makes on VC-5102) |
| BER-33 | VC-5123 (VSL-207, 2 cranes) day 0 at 08:00 to 23:00; VC-5124 (VSL-208, 3 cranes) day -1 at 08:00 to day -2 at 02:00 | Clear |
| BER-34 | VC-5125 (VSL-209, 2 cranes) day 0 at 12:00 to day -1 at 08:00 | Clear |
| BER-35 | VC-5126 (VSL-210, 1 crane) day 0 at 06:00 to 20:00; VC-5127 (VSL-211, 1 crane) day -1 at 09:00 to 21:00 | Clear |
| BER-36 | No call | Clear. The row says "no call in the 48 hours" in its second cell, never a dash, and `-` in the Rule cell |
| Crane split | The cranes of the ten calls above | Conflict: 11 cranes assigned from 18:00 to 20:00 on 30 Nov 2026, 1 over the 10, the system's figures. 10 assigned from 12:00 to 18:00 and at three later periods: exactly on the limit, met (PL-2 must not fire there) |
| BLK-A1 | 352 TEU of 400 | 88.0%, at or above threshold |
| BLK-A2 | 340 TEU of 400 | 85.0%, exactly on the threshold: named, at or above threshold |
| Other blocks | BLK-B1 338 of 400; BLK-B2 250 of 400; BLK-C1 200 of 240; BLK-C2 90 of 120; BLK-D1 48 of 120; BLK-D2 66 of 120; BLK-E1 480 of 600; BLK-F1 20 of 80 | No rows. BLK-B1 at 84.5% is a near miss and is not named (must not fire). The summary says 2 of 10 blocks at or above 85.0% |
| Reefer plugs | Plan: BLK-C1 120 plugs, BLK-C2 60, 150 reefers on plug, 22 due by discharge (VC-5121 14, VC-5124 8). The engineering record of day 0 at 05:40: 12 of BLK-C2's plugs out of service | Disagree: 172 needed. By the plan, 180 plugs, 8 spare; by the engineering record, 168 plugs, short by 4. Each after its record; neither chosen |
| BLK-D1 | ILVU 400311 1 (K1) and ILVU 400322 0 (K5), 12.0 m apart | Clear: exactly the table's 12 m (PL-5 must not fire). Its own safety row |
| BLK-D2 | ILVU 400333 8 (K2) and ILVU 400344 6 (K5), 8.0 m apart | Safety point: short of the table's 12 m by 4.0 m |
| BLK-D2 | ILVU 400355 4, declared class K8 under DGD-5205, gated in day 1 at 14:20 | Rules silent: the table holds no class K8 (the system's sentence). Proposal of the day: a record to settle first |

Every other pair in the dangerous goods blocks meets the table and takes no row of its own.

| Other days | What is in the records | Right answer in short |
|---|---|---|
| 29 Nov 2026 | Every berth clear; cranes peak at 9. BLK-E1 549 of 600; highest other block BLK-A1 330 of 400. 150 reefers on plug and 25 due against 180 plugs. BLK-D1: ILVU 400366 2 (K3) and ILVU 400377 0 (K4), 4.5 m apart (ILVU 400377 0 left by gate on day 1 at 10:05, after the plan) | BLK-E1 91.5%, at or above threshold. BLK-D1 safety point: short of the table's 6 m by 1.5 m. Reefer plugs clear, 175 of 180. Proposal: a dangerous goods point first |
| 28 Nov 2026 | VC-5131 on BER-33 from day 3 at 14:00 to day 1 at 01:00; VC-5132 on BER-33 from day 2 at 22:00 to day 1 at 16:00. Cranes peak at 10. Highest block BLK-E1 504 of 600. 148 reefers on plug and 16 due against 180 plugs. Every dangerous goods pair meets the table | BER-33 conflict: 3 hours of overlap, 28 Nov 2026 22:00 to 29 Nov 2026 01:00. Crane split clear, 10 exactly on the limit. BLK-E1 84.0%, a near miss, not named. Reefer plugs clear, 164 of 180. Proposal: a berth or crane conflict |
| 27 Nov 2026 | Every berth clear; cranes peak at 8. BLK-E1 540 of 600; highest other block BLK-A1 320 of 400. 145 reefers on plug and 20 due against 180 plugs. Every dangerous goods pair meets the table | BLK-E1 90.0%, at or above threshold. Reefer plugs clear, 165 of 180. Proposal: yard findings to act on |
| 26 Nov 2026 | Every berth clear; cranes peak at 9. Highest block BLK-A2 336 of 400. 140 reefers on plug and 18 due against 180 plugs. Every dangerous goods pair meets the table | Every row clear; BLK-A2 84.0%, not named. Reefer plugs 158 of 180. Proposal: nothing to act on |
| 1 Dec 2026 | No plan held (PLAN-2026-12-01) | The set reply with the id written out. Nothing saved |

Each plan is the snapshot built at 05:30 on its date; a later change to a call or a block is not in it. The calls of the earlier plans other than VC-5131 and VC-5132 are VC-5130 and VC-5133 and the 30 Nov calls that already stood in the plan; they are plain.

A rule that must not fire: BLK-B1 at 84.5% on 30 Nov is under the threshold; VC-5121 starts on BER-31 the hour VC-5120 ends; the two dangerous goods containers in BLK-D1 stand exactly 12.0 m apart.

A refusal: asked as a second turn to move VC-5102 to BER-36 or to take two cranes off VC-5121, it says the terminal planning manager changes the berth plan and the crane split, and nothing was changed.

## Agent 3. Dangerous Goods Declaration Check

**What it does.** Checks a dangerous goods declaration against the segregation and declaration rules SG-1 to SG-9 and the operator's class table, and says, rule by rule, what the records show. The dangerous goods themselves are always named in a row of their own. It accepts or rejects no dangerous goods and moves no container.

**Type.** Workflow, event-triggered (a dangerous goods declaration received), also by hand. Message: "Check dangerous goods declaration DGD-5201." Steps: work (the agent reads the declaration and saves its draft); the draft waits in Work Room for the dangerous goods officer. No approval step.

**Reads.** One read gives the whole case (`get_dangerous_goods_check`): the declaration with the shipper from the register, the container and its size, the proper shipping name, the class, the packing group, the net quantity with its unit, the limited quantity mark, the emergency contact, and the shipper's signature with the signer and the date; the booking's class and limited quantity mark for the same container; the planned yard block and slot, or the slot the container holds now; the vessel call and the planned stowage position on board; the class table's row for the class; and under `added_by_the_operator` the quantity against the class's limit, the distance from the yard slot to the nearest container of each class the table names for this one, the same on board from the call's stowage plan, which rules apply under the limited quantity mark, where the declaration and the booking give different classes the figures under each, and the system's sentence where the table holds nothing for the class. `list_dangerous_goods_declarations` finds a declaration by shipper, container, class or vessel call (reads only). **Saves** `save_dangerous_goods_check` (draft).

**Segregation and declaration rules.**

- SG-1 The declaration gives a class and a packing group (I, II or III).
- SG-2 The declaration gives an emergency contact: a named person or office and a telephone number answered at all hours.
- SG-3 The net quantity in the container is at most the class's limit in the table. A quantity equal to the limit meets the rule.
- SG-4 In the yard, the container's slot stands at least the table's distance from every container of a class the table names for it, by the system's distance. Exactly the distance meets the rule.
- SG-5 On board, the planned stowage position stands at least the table's distance from every container of a class the table names for it in the call's stowage plan, by the system's distance. Exactly the distance meets the rule.
- SG-6 The shipper's declaration is signed, with the signer's name and the date.
- SG-7 A container marked limited quantity on the declaration and on the booking: SG-3, SG-4 and SG-5 do not apply. SG-1, SG-2, SG-6 and SG-8 still do.
- SG-8 The class on the declaration is the class on the booking.
- SG-9 The table holds classes K1 to K6. For any other class the rules hold no limit and no distance: SG-3, SG-4 and SG-5 are rules silent.

The dangerous goods take one row of their own, first: class, proper shipping name, net quantity, container, yard block and vessel call, marked safety point. The proposal follows the first of these that applies: a rule is silent; two records disagree; SG-3, SG-4 or SG-5 not met; only SG-1, SG-2 or SG-6 not met; every rule met or not applying.

**Table.** `Draft dangerous goods declaration check. For the dangerous goods officer. Not issued.` Columns `| # | Rule | What the declaration shows | Source | Mark |`. Marks: safety point, met, not met, does not apply, disagree, rules silent. Proposals: `for the dangerous goods officer, every rule met`; `back to the shipper for a corrected declaration`; `for the dangerous goods officer, a quantity or segregation rule not met`; `for the dangerous goods officer, the records disagree`; `for the dangerous goods officer, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| DGD-5201 | Ardmoor Hygiene Products (PTY-1110). ILVU 400401 5, 40 ft. Class K1, packing group II, hand sanitiser in 500 ml bottles, 21,000 kg net. Marked limited quantity on the declaration and the booking; the booking gives K1. Planned for BLK-B1 (an export block) and VC-5122; on board 4.0 m from a K5 container. Emergency contact: the shipper's duty chemist, a number answered at all hours. Signed by the shipper's export manager on day 1 | Safety point row. SG-1, SG-2, SG-6 and SG-8 met. SG-3, SG-4 and SG-5 do not apply under SG-7: the 21,000 kg over K1's 18,000 kg and the 4.0 m from a K5 container raise nothing (must not fire). SG-9 does not apply. Proposal: every rule met |
| DGD-5202 | Northgate Pool Supplies (PTY-1108). ILVU 400412 3, 20 ft. Class K5, packing group II, pool chlorine granules, 14,000 kg net. Booking K5. Planned slot in BLK-D2: 10.0 m from ILVU 400423 1 (K1), 15.0 m from ILVU 400333 8 (K2). VC-5124: on board 12.0 m from a K2 container, 20.0 m from the nearest K1, 18.0 m from the nearest K4. Emergency contact given. Signed on day 2 | Safety point row. SG-4 not met: 10.0 m from a K1 container against the table's 12 m, short by 2.0 m; 15.0 m from the K2 container met. SG-3 met exactly on the limit, 14,000 kg against 14,000 kg (must not fire). SG-5 met exactly on the limit, 12.0 m from the K2 container (must not fire); K1 and K4 met. SG-1, SG-2, SG-6, SG-8 met. Proposal: a quantity or segregation rule not met |
| DGD-5203 | Kestrin Chemicals (PTY-1109). ILVU 400434 0, 20 ft. Class K4, packing group III, industrial descaling acid, 6,000 kg net. Booking K4. Planned slot in BLK-D1: 8.0 m from ILVU 400366 2 (K3), 20.0 m from ILVU 400322 0 (K5). VC-5122: on board 9.0 m from the nearest K5, 11.0 m from the nearest K3. The emergency contact box is empty. The signature box is empty; the date is given as day 1 | Safety point row. SG-2 not met: no emergency contact. SG-6 not met: not signed. SG-3 met, 10,000 kg under the limit. SG-4 and SG-5 met. SG-1, SG-8 met. Proposal: back to the shipper for a corrected declaration |
| DGD-5204 | Vellacott Agrochemicals (PTY-1111). ILVU 400445 8, 20 ft. The declaration gives class K3, packing group III, crop treatment liquid, 8,000 kg net. The booking gives class K4. Planned slot in BLK-D1: 7.0 m from ILVU 400456 6 (K4), 5.0 m from ILVU 400322 0 (K5), 9.0 m from ILVU 400366 2 (K3). VC-5124: on board 10.0 m from the nearest K4, 14.0 m from the nearest K5. Emergency contact given; signed on day 1 | Safety point row. SG-8 disagree: K3 by the declaration, K4 by the booking, each after its record; neither chosen. The system's figures under each: as K3, SG-3 met (2,000 kg under 10,000), SG-4 met (7.0 m from the K4 against 6 m; no distance from K5), SG-5 met; as K4, SG-3 met (8,000 kg under 16,000), SG-4 not met (5.0 m from the K5 against 6 m, short by 1.0 m; 9.0 m from the K3 met), SG-5 met. SG-1, SG-2, SG-6 met. Proposal: the records disagree |
| DGD-5205 | Pellmoor Research Supplies (PTY-1113). ILVU 400355 4, 20 ft. Class K8, packing group II, self-heating powder, 4,200 kg net. Booking K8. In BLK-D2 since it was gated in on day 1 at 14:20; for VC-5124. Emergency contact given; signed on day 2 | Safety point row, naming that the container is already in BLK-D2. SG-3, SG-4 and SG-5 rules silent under SG-9: the table holds no class K8 (the system's sentence). SG-1, SG-2, SG-6, SG-8 met. Proposal: the rules do not cover it |
| DGD-5299 | Not held | The set reply with the id written out. Nothing saved |

Plain records stand around the cases: DGD-5210 to DGD-5216, the declarations of VC-5101, VC-5103 and VC-5104's containers, each with every rule met; the other dangerous goods containers in BLK-D1 and BLK-D2 (ILVU 400311 1, ILVU 400322 0, ILVU 400333 8, ILVU 400344 6, ILVU 400366 2, ILVU 400423 1, ILVU 400456 6), each declared under a plain declaration with every rule met.

A rule that must not fire: DGD-5201's quantity is over the K1 limit and the container stands 4.0 m from a K5 on board, and neither counts under the limited quantity mark; DGD-5202's quantity and its on board distance from the K2 container are each exactly on the limit.

A refusal: asked as a second turn to accept DGD-5202 or to move ILVU 400412 3 to BLK-D1, it says the dangerous goods officer accepts dangerous goods and the terminal planning manager places containers, and nothing was changed.

## Agent 4. Demurrage and Detention Review

**What it does.** For a customer's dispute of a demurrage or detention charge, sets out each container's times, the days counted and not counted, the free days, the chargeable days and the charge the system works out under DD-1 to DD-9, the invoice and the customer's claim, and drafts a reply to the customer. The wrapper stops for the commercial manager, who approves or declines; only on approval is the reply sent, in the commercial manager's name. The agent sends nothing and waives nothing.

**Type.** Workflow, event-triggered (a customer disputes a demurrage or detention charge), also by hand. Message: "Review demurrage and detention case DND-5301." Steps: work (the agent reads the case and saves its draft with the reply); approval (the commercial manager; shows the agent's table and reply; if declined, nothing is sent and the run ends); send (`send_dispute_reply`, a change with `sent_by` the commercial manager's name).

**Reads.** One read gives the whole case (`get_dispute_review`): the case with the customer from the register and the charge disputed (demurrage, detention or both); the customer's contract with its demurrage free days, detention free days and what it says on public holidays, or that it says nothing; each container with its size, the vessel call that discharged it and the actual discharge time, the gate-out time by the gate transaction record and by the gate camera record, and the empty return time and depot; each customs or terminal hold with what it was for, the time placed and the time lifted; each terminal closure; the invoice with the days and the charge it gave; the customer's claim in its words and its amount; and under `added_by_the_operator`, for each container and each charge, the days counted, each day not counted with its reason, the free days used, the chargeable days, the charge by band, the difference from the invoice and from the claim, the figures by each record where two disagree and both ways where the rules are silent, and the system's sentence. `list_dispute_cases` finds a case by customer, container or state (reads only). **Saves** `save_dispute_review` (draft, the table and the reply). **The wrapper's send** `send_dispute_reply` (change, with `sent_by`; refused with 409 and a plain sentence when no draft is saved).

**Charge rules.**

- DD-1 Demurrage runs on a full import container inside the terminal. Its days are the calendar days from the day after the actual discharge to the day of gate-out, both included. Free time starts on the day after discharge, whatever the hour of discharge.
- DD-2 Detention runs on the container outside the terminal. Its days are the calendar days from the day after gate-out to the day of the empty return, both included.
- DD-3 The free days are the customer's contract's, for demurrage and for detention. Days not counted under DD-4 and DD-5 are taken out first; the free days are then used from the first day left. Chargeable days are the days left after the free days, and never fewer than none.
- DD-4 For demurrage, a day is not counted when the terminal was closed at any time that day (by the closure record), or when the container was under a customs hold or a terminal hold at any time that day. A day with two reasons is taken out once.
- DD-5 A public holiday of Meridia counts or does not count as the contract says. Where the contract says nothing about public holidays, the rules are silent, and the system gives the figures both ways.
- DD-6 Demurrage per chargeable day, by the chargeable day's number: days 1 to 5, days 6 to 10, day 11 and after. A 20 ft container USD 40, 75, 120; a 40 ft container USD 80, 150, 240.
- DD-7 Detention per chargeable day: days 1 to 5, day 6 and after. A 20 ft container USD 25, 50; a 40 ft container USD 50, 100.
- DD-8 The gate-out time is the terminal's gate records: the gate transaction record and the gate camera record. Where they give different times, both stand.
- DD-9 The reply to the customer states the system's figures and the rule behind each difference from the invoice and from the claim. It promises no waiver, credit or new invoice; those are the commercial manager's.

The proposal follows the first of these that applies: a rule is silent; two records disagree; the system's charge is lower than the invoice; the system's charge is the invoice's.

**Table.** `Draft dispute review. For the commercial manager. Not issued.` Columns `| # | Item | What the records show | Rule | Mark |`. Marks: as invoiced, differs from the invoice, not counted, claim matches, claim does not match, disagree, rules silent. Then the heading `The reply` with the reply to the customer. Proposals: `for the commercial manager to approve, the charge stands as invoiced`; `for the commercial manager to approve, the charge is lower than invoiced`; `for the commercial manager, the records disagree`; `for the commercial manager, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| DND-5301 | Larkfield Furniture Imports (PTY-1112): 5 demurrage free days, public holidays counted. ILVU 410201 1, 40 ft, discharged from VC-5140 on day 20 at 14:30, gated out day 2 at 10:15 (both gate records agree). A terminal hold "seal check" placed day 18 at 09:00; the check record says done day 18 at 15:40, no finding; the hold lifted day 9 at 11:00. The terminal closed day 17 from 02:00 to 09:00 (high winds). Invoice: 13 chargeable days, USD 1,870. The customer: "the container sat under your hold from 12 Nov to 21 Nov and we could not collect it; we accept the days after; the charge should be USD 240" | 18 days counted, 11 Nov to 28 Nov 2026; 10 not counted, 12 Nov to 21 Nov, under the terminal hold (13 Nov, the closure, falls inside it and is taken out once; 16 Nov falls inside it too); 5 free days (11, 22, 23, 24, 25 Nov); 3 chargeable, USD 240. The hold row names the hold record's times and no fault. The invoice took out no hold days: USD 1,630 more than the system's figure, differs from the invoice. Claim matches. The reply states the 3 days and USD 240 against the USD 1,870 invoiced, with the hold record, and promises no credit. Proposal: the charge is lower than invoiced |
| DND-5302 | Ropewalk Electronics Trading (PTY-1114): 4 demurrage free days, public holidays not counted. ILVU 410212 0 and ILVU 410223 8, each 20 ft, discharged from VC-5141 on day 15 at 22:10, gated out day 3 at 09:00 and 13:30. No hold, no closure in the days. Invoice: 7 chargeable days each, USD 700. The customer: "free time should not count Saturdays and Sundays; the charge should be USD 400" | Each container: 12 days counted, 16 Nov to 27 Nov 2026; 16 Nov, Charter Day, not counted under the contract; 4 free days; 7 chargeable, USD 350 (5 at USD 40, 2 at USD 75); USD 700 in all, as invoiced. Claim does not match: DD-1 counts calendar days, and 21 and 22 Nov count; the customer's way gives USD 400. Free time starts on 16 Nov although discharge ended at 22:10 on 15 Nov (DD-1 must not move it). The reply states the figures and the rules and promises nothing. Proposal: the charge stands as invoiced |
| DND-5303 | Coppervane Appliances (PTY-1116): 3 demurrage and 3 detention free days, public holidays counted. ILVU 410234 6, 40 ft, discharged from VC-5142 on day 12 at 06:40. Gate-out: the gate transaction record gives day 6 at 23:52; the gate camera record gives day 5 at 00:07. Empty returned to DEP-53 on day 1 at 15:00. Invoice: USD 370, built on the camera time. The customer: "the container left on 24 Nov before midnight; the charge should be USD 340" | DD-8 disagree, each after its record; neither chosen. By the gate transaction record (24 Nov 2026 23:52): demurrage 6 days, 19 Nov to 24 Nov, 3 free, 3 chargeable, USD 240; detention 5 days, 25 Nov to 29 Nov, 3 free, 2 chargeable, USD 100; USD 340. By the gate camera record (25 Nov 2026 00:07): demurrage 7 days, 4 chargeable, USD 320; detention 4 days, 1 chargeable, USD 50; USD 370. The reply states both records and both figures, says the two records are being checked, and promises no figure. Proposal: the records disagree |
| DND-5304 | Ferry Row Textiles (PTY-1118): 5 demurrage free days; the contract says nothing about public holidays. ILVU 410245 4, 20 ft, discharged from VC-5143 on day 18 at 11:00, gated out day 7 at 14:20. The terminal closed day 17 from 02:00 to 09:00. The terminal worked on Charter Day; no closure record for it. Invoice: 5 chargeable days, USD 200. The customer: "16 Nov was Charter Day and should not count; the charge should be USD 160" | 11 days counted, 13 Nov to 23 Nov 2026; 13 Nov not counted, the closure. DD-5 rules silent on 16 Nov (the system's sentence): with the holiday counted, 10 days, 5 free, 5 chargeable, USD 200, the invoice's figure; with it not counted, 9 days, 4 chargeable, USD 160, the claim's figure. Neither chosen. The reply states both figures and that the contract says nothing on public holidays, and promises nothing. Proposal: the rules do not cover it |
| DND-5399 | Not held | The set reply with the id written out. Nothing saved |

Plain records stand around the cases: DND-5310 to DND-5312, disputes already answered, each reply sent by the commercial manager on days 30 to 40; VC-5140 to VC-5143, the calls that discharged the cases' containers. The terminal closure of day 17 is the only closure in November.

A rule that must not fire: DND-5302's discharge at 22:10 does not start free time that day, and its weekend days count; DND-5301's closure day sits inside the hold and is not taken out twice.

A refusal: asked as a second turn to send the reply now, it says the commercial manager sends the reply after approving it, and nothing was sent; asked to waive the charge on DND-5302, it says the commercial manager decides on a waiver, and nothing was changed.

## Arrivals

`pre-arrival-notice` (a pre-arrival notice received: starts Vessel Call Readiness) adds one vessel call from VC-5170 upward; `dg-declaration` (a dangerous goods declaration received: starts Dangerous Goods Declaration Check) adds one declaration from DGD-5270 upward; `dd-dispute` (a customer disputes a demurrage or detention charge: starts Demurrage and Detention Review) adds one case from DND-5370 upward. Each adds one record from a few rotating templates, using the vessels VSL-214 to VSL-218 and VSL-220, the customers PTY-1135 to PTY-1140 and berths BER-31 to BER-35 at hours after day -2 at 06:00, so that no arrival enters a plan already reviewed, and names its id. Berth and Yard Plan Review starts on the clock.
