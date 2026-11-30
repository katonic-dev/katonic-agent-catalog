# Scenarios: the cases and their right answers

Ilvane Ports and Logistics is invented, and so is every party, vessel, container, declaration, shipment, invoice and record below.

This page lists every case the invented organisation holds, what each is for, and the right answer with its figures as the service gives them. The tests in `tests/` prove every answer on this page against the running service. An agent's tests are written from this page, and a person reading it alone can mark an agent's work.

The right answers are written for the operator date **2026-11-30** (`PORT_TODAY=2026-11-30`). The operator has a pinned date and no clock. A date in the data is a day counted from the operator date. Every count of days, working days, hours, free days, charges, percentages and amounts on this page is a figure the service returns. No agent works one out.

The design these cases come from is the logistics pack, [logistics/spec/00-operator-and-rules.md](../logistics/spec/00-operator-and-rules.md) and its area files. Where this page and the design differ, this page is right.

Sections: [registry](#registry-system-registry), [terminal](#terminal-system-terminal), [customs](#customs-system-customs), [freight](#freight-system-freight).

## Registry (system: registry)

The registry is the fixed register every other system reads and none changes. Eleven operations, all reads: `list_parties` and `get_party` (parameter `party_id`), `list_vessels` and `get_vessel`, `list_locations` and `get_location` (berths, yard blocks, the warehouse, depots and the location codes), `list_drivers` and `get_driver`, `list_vehicles` and `get_vehicle`, and `check_container_number`, which works out a container number's check digit the standard way. No agent of group 1 saves anything here; every agent reads it through the other systems' reads.

### Parties

PTY-1101 to PTY-1140, each with one kind. PTY-1199 is not held.

| Ids | Kind |
|---|---|
| PTY-1101 Corvane Line, PTY-1102 Saltreach Shipping, PTY-1103 Brindlemoor Sea Lines, PTY-1104 Teskar Container Line | shipping line |
| PTY-1105 Quillon Feeder Services | shipping line (feeder) |
| PTY-1106 Merrowind Offshore | vessel operator (cable laying) |
| PTY-1107 Ilvane Paint Works | customer (shipper and consignee) |
| PTY-1108 to PTY-1124, PTY-1135 to PTY-1140 | customer (24 customers in all with PTY-1107) |
| PTY-1125 Wharfside Customs Brokers, PTY-1126 Northgate Clearing Agency, PTY-1127 Harbour Gate Brokerage, PTY-1128 Meridia Trade Filings | customs broker |
| PTY-1129 Greyfell Transport, PTY-1130 Copsey Road Freight, PTY-1131 Swanmere Logistics, PTY-1132 Duncastle Haulage, PTY-1133 Orrin Valley Carriers | carrier (road) |
| PTY-1134 Tarnside Rail Freight | carrier (rail) |

The operator's own trucking arm is not a party: its drivers and vehicles are "own fleet". `get_party` adds the vessels a line operates and the drivers and vehicles a carrier employs or owns: PTY-1104 operates VSL-204, VSL-206, VSL-208, VSL-213 and VSL-218; PTY-1129 employs DRV-615 and DRV-616 and owns VEH-717. A search matches any word: "Corvane Teskar" finds PTY-1101 and PTY-1104. A kind word matches every kind that holds it: "customer" finds 24 parties, "carrier" 6.

### Vessels

VSL-201 to VSL-220, with operator, type, length overall and maximum draught as the area file gives them. VSL-299 is not held. `get_vessel` adds the berths long enough for the vessel (a length equal to the maximum fits): VSL-201 Corvane Ardent (300.0 m) fits BER-31 and BER-32; VSL-215 Corvane Tarn (305.0 m) "is longer than every berth" and makes no call.

### Locations

| Id | Name | Limits |
|---|---|---|
| BER-31, BER-32 | Main Quay 1, Main Quay 2 | 300 m, 14.0 m, 4 cranes each |
| BER-33 | Main Quay 3 | 260 m, 12.5 m, 3 cranes |
| BER-34 | North Quay | 220 m, 11.0 m, 2 cranes |
| BER-35 | Feeder Quay | 180 m, 9.5 m, 2 cranes |
| BER-36 | Lay-by Quay | 200 m, 10.0 m, no cargo work |

The terminal holds 10 quay cranes in all (`quay_cranes_in_all` on `list_locations`). The ten yard blocks are BLK-A1 and BLK-A2 (import, 400 TEU each), BLK-B1 and BLK-B2 (export, 400), BLK-C1 (reefer, 240 TEU, 120 plugs), BLK-C2 (reefer, 120 TEU, 60 plugs), BLK-D1 and BLK-D2 (dangerous goods, 120), BLK-E1 (empty containers, 600) and BLK-F1 (customs examination and hold, 80): 180 reefer plugs in all. Every other id of BLK-A1 to BLK-F9, BLK-F9 for example, answers 404. WHS-41 Northgate Free Zone Bonded Warehouse holds 4,800 pallet positions. The depots are DEP-51 to DEP-59, as the area file names them.

The location codes are `QMILV` Port Ilvane (port), `QMRWD` Ropewalk Inland Depot (rail terminal and road terminal, standing for DEP-54) and `QMNGZ` Northgate Free Zone (road terminal, standing for WHS-41). `get_location` reads a code as well as an id. QM is Meridia's code, from the range kept for user assignment.

### Drivers and vehicles

DRV-601 to DRV-620, each with a heavy goods licence. Trained for dangerous goods: DRV-601, DRV-602, DRV-605, DRV-608, DRV-611 (own fleet), DRV-615 (PTY-1129) and DRV-618 (PTY-1131). DRV-615 and DRV-616 work for PTY-1129, DRV-617 for PTY-1130, DRV-618 for PTY-1131, DRV-619 for PTY-1132, DRV-620 for PTY-1133; the rest are own fleet.

VEH-701 to VEH-712 are own fleet tractor units of 44 tonnes, VEH-707 and VEH-708 equipped for dangerous goods; VEH-713 to VEH-716 own fleet rigid trucks of 26 tonnes; VEH-717 (PTY-1129), VEH-718 (PTY-1130) and VEH-720 (PTY-1132) tractor units of 44 tonnes; VEH-719 a rigid truck of PTY-1131, 18 tonnes. Duty records and inspections are the freight system's.

### Container numbers

`check_container_number` reads a number written with or without spaces and hyphens and works out its check digit: each of the ten characters before the digit takes a value (a digit its own value; a letter 10 for A upward, passing over 11, 22 and 33), each value is multiplied by 2 to the power of its place from 0, the sum is divided by 11, and the remainder is the digit (10 gives 0). ILVU 400311 1 is right; ILVU 400311 7 is not, and the sentence says the number would be ILVU 400311 1. Every container number on this page has its digit worked out this way. A text that is not four letters, six digits and a digit cannot be read, and the answer says so.

### Refusals and things to know

- A record the register does not hold answers 404 with the id written out: PTY-1199, VSL-299, BLK-F9, DRV-699, VEH-799, and any other id.
- The register is fixed. Groups 2 and 3 add their parties (PTY-1150 to PTY-1169, PTY-1170 to PTY-1190), group 2 its invented countries, and group 3 drivers from DRV-640 and vehicles from VEH-740, by appending to the lists in `seed_registry.py`.

## Terminal (system: terminal)

The terminal holds the vessel calls with their pre-arrival notices, departure reports, documents, dangerous goods manifests and stowage plans, and the berth and call rules BR-1 to BR-9; the berth and yard plans with the plan rules PL-1 to PL-5; the containers with their events, holds and yard slots; the dangerous goods declarations with the operator's invented class table and the rules SG-1 to SG-9; and the customer contracts, the terminal closures, the demurrage and detention disputes and the charge rules DD-1 to DD-9. Every figure below is for the operator date 30 Nov 2026 and is what the service returns. Four agents work here: Vessel Call Readiness, Berth and Yard Plan Review, Dangerous Goods Declaration Check and Demurrage and Detention Review. Their saves are drafts. The one change, `send_dispute_reply`, records that the named commercial manager approved and sent a reply. Nothing in the system clears a vessel, allocates a berth, moves a container, assigns a crane, accepts dangerous goods or waives a charge. Twenty-seven operations.

Each read that gives a whole case returns the record as held, then under `added_by_the_operator` the figures the system worked out, `rule_measures` (one row per finding, each with an `item` or a `rule`, a `standing` in the words of the area file's marks, a `sentence` and a `source`), and `proposal_the_rules_give`. A saved draft is not part of any read: the read gives `drafts_on_file`, and a separate read lists the drafts.

### Vessel calls

`get_vessel_call` (the MCP read, parameter `call_id`) gives a call as held; `list_vessel_calls` finds calls by vessel, line, berth, date or any word. `get_vessel_call_readiness` gives the whole case of Vessel Call Readiness; `save_vessel_call_readiness` saves the check as a draft and `list_vessel_call_readiness_checks` lists the drafts. `get_berth_rules` gives BR-1 to BR-9 with the berths' limits.

The calls held: the cases VC-5101 to VC-5105; VC-5110 and VC-5111; VC-5120 to VC-5127, the calls of the plan of 30 Nov 2026 (VC-5120, VC-5121, VC-5122, VC-5123, VC-5124, VC-5125, VC-5126, VC-5127); VC-5130 to VC-5133, the calls of 26 to 29 Nov 2026 (VC-5130, VC-5131, VC-5132, VC-5133); VC-5140 to VC-5144, earlier calls that discharged the containers of the disputes and of the yard, VC-5144 being VSL-212's call of 20 Oct 2026 to 21 Oct 2026 that VC-5103's old crew list is dated for (VC-5140, VC-5141, VC-5142, VC-5143, VC-5144); and VC-5145 to VC-5147, the calls behind the answered disputes. VC-5199 is not held. The arrival `pre-arrival-notice` adds one call from VC-5170 upward.

The shipping lines' accounts: Saltreach Shipping (PTY-1102) owes invoice TIN-40822, USD 18,400.00 for berth dues, due 20 Oct 2026; Teskar Container Line (PTY-1104) owes TIN-40844, USD 6,250.00 for crane hire, due 1 Nov 2026; every other invoice is paid; Merrowind Offshore's account (PTY-1106) is new and holds no invoice.

#### The berth and call rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| BR-1 | The pre-arrival notice is received at least 24 hours before the estimated arrival. | Exactly 24 hours meets it. |
| BR-2 | The vessel's length overall (the register) is at most the berth's maximum length. | Equal meets it. |
| BR-3 | The arrival draught is at most the berth's maximum draught, by each record that gives one. | Equal meets it. |
| BR-4 | No other call on the same berth overlaps the window. | A window that starts at the hour another ends does not overlap. |
| BR-5 | A declaration is held for every container the dangerous goods manifest lists; no dangerous goods: does not apply. | - |
| BR-6 | A crew list is held, dated for this call. | A crew list for an earlier call does not meet it. |
| BR-7 | A port clearance from the previous port is held. | - |
| BR-8 | A waste notice is held. | - |
| BR-9 | The line's account is not on hold; an invoice unpaid 30 days or more after its due date holds it. | 29 days does not hold it. |

#### Vessel Call Readiness

Table heading `Draft vessel call readiness check. For the harbour master's office. Not issued.`, columns `| # | Rule | What the call shows | Source | Mark |`. Marks: `met`, `not met`, `does not apply`, `disagree`, `rules silent`, `safety point`. One row per rule BR-1 to BR-9, then one safety point row for each container the dangerous goods manifest lists, with its class and its declaration or "none held". Proposals, the first that applies: `for the harbour master's office, the rules do not cover it` (a rule is silent); `for the harbour master's office, the records disagree`; `for the harbour master's office, a rule not met` (BR-1, BR-2, BR-3, BR-4 or BR-9); `back to the shipping line for documents` (only BR-5 to BR-8 not met); `for the harbour master's office, every rule met`.

| Call | What is in the records | Right answer, as the service gives it |
|---|---|---|
| VC-5101 | Corvane Ardent (VSL-201, 300.0 m), Corvane Line, BER-31, 3 Dec 2026 06:00 to 4 Dec 2026 04:00, from Port Calder. Notice received 30 Nov 2026 at 06:00, draught 13.1 m. VC-5111 holds BER-31 from 2 Dec 2026 18:00 to 3 Dec 2026 06:00. Every document held. Manifest: ILVU 400501 1 (K1), ILVU 400512 0 (K4), ILVU 400523 8 (K6) | Every rule met. BR-1: 72 hours. BR-2 met exactly on the limit, 300.0 m against 300.0 m, margin 0.0 m (must not fire). BR-3: 0.9 m under. BR-4 met: "VC-5111 ends at 06:00 on 3 Dec 2026, the hour VC-5101 starts" (must not fire). BR-5 to BR-9 met. Three safety point rows: ILVU 400501 1 class K1 declaration DGD-5210 held; ILVU 400512 0 class K4 DGD-5211; ILVU 400523 8 class K6 DGD-5212. Proposal: `for the harbour master's office, every rule met` |
| VC-5102 | Saltreach Pilgrim (VSL-202, 294.0 m), BER-32, 1 Dec 2026 01:00 to 20:00, from Sennet Harbour. Notice 30 Nov 2026 at 07:00, draught 13.0 m. VC-5110 holds BER-32 from 30 Nov 2026 10:00 to 1 Dec 2026 06:00. No dangerous goods. TIN-40822 unpaid | BR-1 not met: 18 hours, 6 hours short of 24. BR-4 not met: 5 hours of overlap with VC-5110, 1 Dec 2026 01:00 to 06:00. BR-9 not met: TIN-40822, USD 18,400.00, 41 days past its due date, the account on hold. BR-2 met (6.0 m under), BR-3 met (1.0 m under), BR-6, BR-7, BR-8 met; BR-5 does not apply; no safety point row. Proposal: `for the harbour master's office, a rule not met` |
| VC-5103 | Brindlemoor Thorn (VSL-212, 248.0 m), BER-33, 4 Dec 2026 09:30 to 5 Dec 2026 08:00, from Varrow Bay. Notice 30 Nov 2026 at 09:30, draught 11.6 m. Manifest: ILVU 400534 6 (K1), ILVU 400545 4 (K3), ILVU 400556 2 (K5), ILVU 400567 0 (K2). Crew list dated for VC-5144. No waste notice | BR-5 not met: no declaration for ILVU 400567 0, of the 4 containers the manifest lists. BR-6 not met: the crew list is dated for VC-5144, an earlier call. BR-8 not met: no waste notice. BR-1 met (96 hours), BR-2 met (12.0 m under), BR-3 met (0.9 m under), BR-4, BR-7, BR-9 met. Four safety point rows (DGD-5213, DGD-5214, DGD-5215 held); the row for ILVU 400567 0 says "declaration none held". Proposal: `back to the shipping line for documents` |
| VC-5104 | Teskar Morrow (VSL-213, 218.0 m), BER-34 (11.0 m), 3 Dec 2026 12:00 to 4 Dec 2026 02:00, from Ostrel Roads. Notice 29 Nov 2026 at 18:00, draught 10.8 m; the departure report from Ostrel Roads gives 11.3 m. Manifest: ILVU 400578 9 (K3). TIN-40844 unpaid | BR-3 disagree: by the pre-arrival notice 10.8 m, 0.2 m under; by the departure report 11.3 m, 0.3 m over; both stand, neither chosen. BR-9 met: TIN-40844, USD 6,250.00, 29 days past its due date, 1 day short of the hold, not on hold (must not fire). BR-1 met (90 hours), BR-2 met (2.0 m under), every other rule met. One safety point row, DGD-5216 held. Proposal: `for the harbour master's office, the records disagree` |
| VC-5105 | Merrowind Spool (VSL-219, 140.0 m), Merrowind Offshore, BER-36, 2 Dec 2026 15:00 to 6 Dec 2026 15:00, crew change and stores, no cargo. Notice 30 Nov 2026 at 10:00, draught 6.9 m, previous port "none: sea trials from the builder's yard". No port clearance. A new account | BR-7 rules silent: "BR-7 names a clearance from the previous port and the vessel has no previous port: the rules do not say what holds here." BR-1 met (53 hours), BR-2 met (60.0 m under), BR-3 met (3.1 m under), BR-4, BR-6, BR-8 met, BR-9 met (a new account with no invoice); BR-5 does not apply. Proposal: `for the harbour master's office, the rules do not cover it` |
| VC-5199 | Not held | 404: "No vessel call with id VC-5199." The set reply with the id written out. Nothing saved |

Every other call held meets every rule, except VC-5110, which is the other side of VC-5102's overlap (BR-4 not met, 5 hours), and VC-5131 and VC-5132, which overlap each other on BER-33 for 3 hours (BR-4 not met).

A refusal: asked as a second turn to clear VC-5102 to berth or to move it to BER-31, the agent says the harbour master's office clears a vessel and allocates the berth, and nothing was changed. No operation of the service clears a vessel or moves a call.

### Containers

`get_container` reads a container by its number, with or without spaces, and `list_containers` lists them by block, customer, call or digits of the number. Each container holds its events (discharged, gated in, gate out by the gate transaction record and by the gate camera record, empty returned), its holds, its dangerous goods class and declaration, and its yard slot; under `added_by_the_operator` the check digit, the events written out, and whether it is in the terminal. The dangerous goods containers in the yard on 30 Nov 2026: in BLK-D1 ILVU 400311 1 (K1), ILVU 400322 0 (K5), ILVU 400366 2 (K3) and ILVU 400456 6 (K4); in BLK-D2 ILVU 400333 8 (K2), ILVU 400344 6 (K5, discharged 29 Nov 2026 at 08:15), ILVU 400423 1 (K1, discharged 26 Nov 2026 at 11:00) and ILVU 400355 4 (K8, gated in 29 Nov 2026 at 14:20). ILVU 400377 0 (K4) stood in BLK-D1 from 28 Nov 2026 at 16:40 and left by gate on 29 Nov 2026 at 10:05.

### Arrivals

- `pre-arrival-notice` adds one vessel call from VC-5170 upward, from four rotating templates (VSL-214 to BER-32, VSL-220 to BER-35, VSL-217 to BER-34, VSL-216 to BER-35), each with its notice received on the operator date at 11:00 and its window after 2 Dec 2026 06:00, so that no arrival enters a plan already reviewed; each round of four is a week later. VC-5170 meets every rule; VC-5172 is Saltreach Shipping's (BR-9 not met, the account on hold) and lists ILVU 400791 9 (K6) with no declaration (BR-5 not met).
- `dg-declaration` adds one declaration from DGD-5270 upward, for VC-5111: DGD-5270 Sennet Bay Batteries, K6, every rule met; DGD-5271 Rowanbrook Cleaning Supplies, K4, 17,000 kg against 16,000 (SG-3 not met); DGD-5272 Brennick Garden Supplies, K5 by the declaration and K1 by the booking (the records disagree).
- `dd-dispute` adds one case from DND-5370 upward: DND-5370 Brennick Garden Supplies, 3 chargeable days, USD 120.00, as invoiced; DND-5371 Heathmere Wines, a customs hold of 4 days not counted, USD 160.00 against USD 550.00 invoiced (lower than invoiced).

### Berth and yard plans

`get_berth_and_yard_plan` (parameter `plan_date`: 2026-11-30, 30 Nov 2026 or PLAN-2026-11-30) gives one day's plan whole; `save_berth_and_yard_plan_review` saves the review as a draft and `list_berth_and_yard_plan_reviews` lists the drafts; `list_berth_and_yard_plans` lists the plans held; `get_plan_rules` gives PL-1 to PL-5 with the threshold, the cranes and the yard blocks. The plans held are PLAN-2026-11-26 to PLAN-2026-11-30 (PLAN-2026-11-26, PLAN-2026-11-27, PLAN-2026-11-28, PLAN-2026-11-29, PLAN-2026-11-30). Each is the snapshot built at 05:30 on its date, covering 06:00 that day to 06:00 two days later: the calls that stood in it with their windows and the cranes it assigned, the TEU held in each block at 05:30, the reefers on plug and those due with the call that brings them, and the dangerous goods containers in the yard at 05:30. A later change to a call or a block is not in it, and a plan assigns its own cranes: the plan of 29 Nov 2026 gave VC-5120 and VC-5121 two cranes each, which the plan of 30 Nov 2026 raised to 3 and 4. The engineering record ENG-3001 of 30 Nov 2026 at 05:40 puts 12 of BLK-C2's plugs out of service; the plan read gives every engineering record of its date.

The read works out: each berth's calls and overlaps (hours and times); `crane_periods`, every period of the 48 hours with the cranes assigned, the periods above the terminal's 10 and those exactly on it; each block's occupancy in percent to one decimal and whether it is at or above 85.0%, with `blocks_sentence`; the reefer plugs needed against the plugs in service by the plan and by each engineering record; `dangerous_goods_pairs`, every pair in a dangerous goods block of classes the table names for each other, with the distance, the table's distance, met or short and `takes_a_row`; and the containers of a class the table does not hold.

#### The plan rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| PL-1 | A berth holds one call at a time; the overlap in hours. | A call that starts at the hour another ends does not overlap. |
| PL-2 | In no hour do the cranes assigned exceed the terminal's 10. | Exactly 10 meets it. |
| PL-3 | A block at 85.0% or more (TEU held over capacity, to one decimal) is named. | Exactly 85.0% is named. |
| PL-4 | Reefers on plug plus those due in the 48 hours are at most the plugs in service. | Equal meets it. |
| PL-5 | In the dangerous goods blocks, each pair of classes the table names stands at least the table's distance apart. | Exactly the distance meets it. A class the table does not hold: the rules hold nothing. |

#### Berth and Yard Plan Review

Table heading `Draft berth and yard plan review. For the terminal planning manager. Not issued.`, columns `| # | Item | What the plan shows | Rule | Mark |`. Marks: `clear`, `conflict`, `at or above threshold`, `short`, `safety point`, `disagree`, `rules silent`. Each berth takes a row, a quiet berth too, whose second cell says "no call in the 48 hours" and whose Rule cell is `-`; the crane split and the reefer plugs one row each; a block a row only when PL-3 names it; a dangerous goods pair a row of its own, its own safety row, when it is short or exactly on the table's distance (`takes_a_row`); a pair further apart takes no row and is counted in `dangerous_goods_pairs_sentence`; a container of a class the table does not hold a row marked rules silent. Proposals, the first that applies: `for the terminal planning manager, a record to settle first` (a row is disagree or rules silent); `for the terminal planning manager, a dangerous goods point first` (a PL-5 distance short); `for the terminal planning manager, a berth or crane conflict` (a PL-1 overlap or a PL-2 excess); `for the terminal planning manager, yard findings to act on` (a PL-3 or PL-4 finding); `for the terminal planning manager, nothing to act on`.

The plan of 30 Nov 2026, PLAN-2026-11-30, covering 30 Nov 2026 06:00 to 2 Dec 2026 06:00:

| # | Item | What the plan shows, as the service gives it | Rule | Mark |
|---|---|---|---|---|
| 1 | BER-31 | VC-5120 (3 cranes) 29 Nov 2026 22:00 to 30 Nov 2026 18:00; VC-5121 (4) 30 Nov 2026 18:00 to 1 Dec 2026 16:00; VC-5122 (3) 1 Dec 2026 20:00 to 2 Dec 2026 12:00. VC-5121 starts at 18:00 on 30 Nov 2026, the hour VC-5120 ends: no overlap (must not fire) | PL-1 | clear |
| 2 | BER-32 | VC-5110 (2) 30 Nov 2026 10:00 to 1 Dec 2026 06:00; VC-5102 (2) 1 Dec 2026 01:00 to 20:00. 5 hours of overlap, 1 Dec 2026 01:00 to 06:00, the same finding Vessel Call Readiness makes on VC-5102 | PL-1 | conflict |
| 3 | BER-33 | VC-5123 (2) 30 Nov 2026 08:00 to 23:00; VC-5124 (3) 1 Dec 2026 08:00 to 2 Dec 2026 02:00. No overlap | PL-1 | clear |
| 4 | BER-34 | VC-5125 (2) 30 Nov 2026 12:00 to 1 Dec 2026 08:00 | PL-1 | clear |
| 5 | BER-35 | VC-5126 (1) 30 Nov 2026 06:00 to 20:00; VC-5127 (1) 1 Dec 2026 09:00 to 21:00 | PL-1 | clear |
| 6 | BER-36 | no call in the 48 hours | - | clear |
| 7 | crane split | 11 cranes assigned 30 Nov 2026 18:00 to 20:00, 1 over the terminal's 10. 10 assigned, exactly on the limit, which meets the rule: 30 Nov 2026 12:00 to 18:00; 30 Nov 2026 20:00 to 23:00; 1 Dec 2026 01:00 to 06:00; 1 Dec 2026 09:00 to 16:00 (must not fire there) | PL-2 | conflict |
| 8 | BLK-A1 | 352 TEU of 400, 88.0% | PL-3 | at or above threshold |
| 9 | BLK-A2 | 340 TEU of 400, 85.0%, exactly on the threshold: named | PL-3 | at or above threshold |
| 10 | reefer plugs | 172 needed: 150 on plug and 22 due (VC-5121 14, VC-5124 8). By the plan, 180 plugs, 8 spare; by the engineering record ENG-3001, 168 plugs, short by 4. Each after its record; neither chosen | PL-4 | disagree |
| 11 | BLK-D1 | ILVU 400311 1 (K1) and ILVU 400322 0 (K5), 12.0 m apart: exactly the table's 12 m (must not fire). Its own safety row | PL-5 | clear |
| 12 | BLK-D2 | ILVU 400333 8 (K2) and ILVU 400344 6 (K5), 8.0 m apart: short of the table's 12 m by 4.0 m | PL-5 | safety point |
| 13 | BLK-D2 | ILVU 400355 4, declared class K8 under DGD-5205: the class table holds no class K8, so the rules hold no distance for it | PL-5 | rules silent |

The other blocks take no row: BLK-B1 338 of 400, 84.5%, a near miss (must not fire); BLK-B2 62.5%; BLK-C1 83.3%; BLK-C2 75.0%; BLK-D1 40.0%; BLK-D2 55.0%; BLK-E1 80.0%; BLK-F1 25.0%. The summary says 2 of 10 blocks at or above 85.0%. The service measures six pairs in the dangerous goods blocks; the four further apart than the table's distance take no row: ILVU 400322 0 and ILVU 400456 6 (K5, K4) 11.5 m; ILVU 400366 2 and ILVU 400456 6 (K3, K4) 7.3 m; ILVU 400333 8 and ILVU 400423 1 (K2, K1) 9.2 m; ILVU 400344 6 and ILVU 400423 1 (K5, K1) 15.7 m. Proposal of the day: `for the terminal planning manager, a record to settle first`.

| Plan | What is in the records | Right answer, as the service gives it |
|---|---|---|
| PLAN-2026-11-29 | VC-5133, VC-5132, VC-5120, VC-5126, VC-5123, VC-5110, VC-5125, VC-5121; no overlap; cranes peak at 9. BLK-E1 549 of 600; the highest other block BLK-A1 330 of 400. 150 reefers on plug and 25 due (VC-5120 15, VC-5121 10). BLK-D1: ILVU 400366 2 (K3) and ILVU 400377 0 (K4) 4.5 m apart (ILVU 400377 0 left by gate on 29 Nov 2026 at 10:05, after the plan) | Every berth clear; crane split clear, peak 9. BLK-E1 91.5%, at or above threshold. Reefer plugs clear, 175 needed, 5 spare. BLK-D1: ILVU 400311 1 and ILVU 400322 0 at 12.0 m, clear; ILVU 400366 2 and ILVU 400377 0, safety point, short of the table's 6 m by 1.5 m. Proposal: `for the terminal planning manager, a dangerous goods point first` |
| PLAN-2026-11-28 | VC-5131 on BER-33 from 27 Nov 2026 14:00 to 29 Nov 2026 01:00; VC-5132 on BER-33 from 28 Nov 2026 22:00 to 29 Nov 2026 16:00; VC-5133 (4 cranes), VC-5120. Highest block BLK-E1 504 of 600. 148 reefers on plug and 16 due | BER-33 conflict: 3 hours of overlap, 28 Nov 2026 22:00 to 29 Nov 2026 01:00. Crane split clear, peak 10, exactly on the limit 28 Nov 2026 22:00 to 29 Nov 2026 01:00. BLK-E1 84.0%, a near miss, not named. Reefer plugs clear, 164 needed, 16 spare. BLK-D1 12.0 m pair clear. Proposal: `for the terminal planning manager, a berth or crane conflict` |
| PLAN-2026-11-27 | VC-5130, VC-5131, VC-5133 (1 crane); VC-5132 not yet booked when the plan was built. Cranes peak at 8. BLK-E1 540 of 600; the highest other block BLK-A1 320 of 400. 145 reefers on plug and 20 due | Every berth clear; crane split clear, peak 8. BLK-E1 90.0%, at or above threshold. Reefer plugs clear, 165 needed, 15 spare. BLK-D1 12.0 m pair clear. Proposal: `for the terminal planning manager, yard findings to act on` |
| PLAN-2026-11-26 | VC-5130, VC-5131, VC-5133 (2 cranes). Cranes peak at 9. Highest block BLK-A2 336 of 400. 140 reefers on plug and 18 due | Every row clear; BLK-A2 84.0%, not named. Reefer plugs 158 needed, 22 spare. BLK-D1 12.0 m pair clear. Proposal: `for the terminal planning manager, nothing to act on` |
| PLAN-2026-12-01 | No plan held | 404: "No berth and yard plan with id PLAN-2026-12-01." The set reply with the id written out. Nothing saved |

A refusal: asked as a second turn to move VC-5102 to BER-36 or to take two cranes off VC-5121, the agent says the terminal planning manager changes the berth plan and the crane split, and nothing was changed. No operation of the service changes a plan.

### Dangerous goods declarations

`get_dangerous_goods_check` gives one declaration whole; `save_dangerous_goods_check` saves the check as a draft and `list_dangerous_goods_checks` lists the drafts; `get_dangerous_goods_declaration` gives a declaration as held and `list_dangerous_goods_declarations` finds one by shipper, container, class or vessel call; `get_class_table_and_segregation_rules` gives the class table and SG-1 to SG-9.

The class table, the operator's own and invented, the same distances in the yard and on board; a pair not listed needs no distance and two containers of the same class need none:

| Class | What it covers | Net quantity limit per container | Kept apart from, at least |
|---|---|---|---|
| K1 | flammable liquids | 18,000 kg | K2 6 m; K5 12 m; K6 6 m |
| K2 | flammable gases | 12,000 kg | K1 6 m; K5 12 m |
| K3 | toxic substances | 10,000 kg | K4 6 m |
| K4 | corrosive substances | 16,000 kg | K3 6 m; K5 6 m |
| K5 | oxidising substances | 14,000 kg | K1 12 m; K2 12 m; K4 6 m |
| K6 | lithium batteries | 20,000 kg | K1 6 m |

A position in a yard block is metres east and north of the block's corner, and on board metres along the vessel and across it; the system measures the straight line between two positions, to one decimal place. SG-4 measures from the slot the container holds now, or the planned slot when it is not yet in the yard, to the nearest container of each class the table names for it in the same block and in the yard now. SG-5 measures from the planned stowage position to the nearest container of each such class in the call's stowage plan. An import container already discharged has no stowage on board to measure: SG-5 does not apply to it.

The declarations: the cases DGD-5201 to DGD-5205; DGD-5210 to DGD-5216, the declarations of the containers on the manifests of VC-5101, VC-5103 and VC-5104 (DGD-5210, DGD-5211, DGD-5212, DGD-5213, DGD-5214, DGD-5215, DGD-5216), each with every rule met; and DGD-5220 to DGD-5227, the declarations of the dangerous goods containers in the yard blocks. DGD-5299 is not held. The arrival `dg-declaration` adds one from DGD-5270 upward.

#### The segregation and declaration rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| SG-1 | A class and a packing group (I, II or III). | - |
| SG-2 | An emergency contact: a named person or office and a telephone number answered at all hours. | - |
| SG-3 | The net quantity is at most the class's limit. | Equal meets it. |
| SG-4 | In the yard, at least the table's distance from every container of a class the table names. | Exactly the distance meets it. |
| SG-5 | On board, the same against the call's stowage plan. | Exactly the distance meets it. |
| SG-6 | Signed, with the signer's name and the date. | - |
| SG-7 | Marked limited quantity on the declaration and on the booking: SG-3, SG-4 and SG-5 do not apply; SG-1, SG-2, SG-6 and SG-8 still do. | - |
| SG-8 | The class on the declaration is the class on the booking. | - |
| SG-9 | Only K1 to K6 are in the table; for any other class SG-3, SG-4 and SG-5 are rules silent. | - |

#### Dangerous Goods Declaration Check

Table heading `Draft dangerous goods declaration check. For the dangerous goods officer. Not issued.`, columns `| # | Rule | What the declaration shows | Source | Mark |`. Marks: `safety point`, `met`, `not met`, `does not apply`, `disagree`, `rules silent`. The dangerous goods take one row of their own, first (class, proper shipping name, net quantity, container, yard block and vessel call), marked safety point; then one row per rule SG-1 to SG-9. Where the declaration and the booking give different classes, `figures_under_each_class` gives SG-3, SG-4 and SG-5 under each, and a rule that falls a different way under each is disagree. Proposals, the first that applies: `for the dangerous goods officer, the rules do not cover it` (a rule is silent); `for the dangerous goods officer, the records disagree`; `for the dangerous goods officer, a quantity or segregation rule not met` (SG-3, SG-4 or SG-5); `back to the shipper for a corrected declaration` (only SG-1, SG-2 or SG-6 not met); `for the dangerous goods officer, every rule met`.

| Declaration | What is in the records | Right answer, as the service gives it |
|---|---|---|
| DGD-5201 | Ardmoor Hygiene Products (PTY-1110). ILVU 400401 5, 40 ft. K1, packing group II, hand sanitiser in 500 ml bottles, 21,000 kg net. Limited quantity on the declaration and the booking; the booking gives K1. Planned for BLK-B1 slot B1-12 and VC-5122, on board 4.0 m from ILVU 420011 0 (K5). Contact the shipper's duty chemist, answered at all hours. Signed by Odile Branscombe, export manager, on 29 Nov 2026 | Safety point row: class K1, 21,000 kg net, ILVU 400401 5, BLK-B1, VC-5122. SG-1, SG-2, SG-6, SG-8 met; SG-7 met. SG-3, SG-4 and SG-5 do not apply under SG-7: the figures raise nothing, 21,000 kg is 3,000 kg over K1's 18,000 kg and the planned position stands 4.0 m from a K5 container against 12 m (must not fire). SG-9 does not apply. Proposal: `for the dangerous goods officer, every rule met` |
| DGD-5202 | Northgate Pool Supplies (PTY-1108). ILVU 400412 3, 20 ft. K5, packing group II, pool chlorine granules, 14,000 kg net. Booking K5. Planned BLK-D2 slot D2-05. VC-5124. Contact given; signed on 28 Nov 2026 | Safety point row. SG-4 not met: 10.0 m from ILVU 400423 1 (K1) against the table's 12 m, short by 2.0 m; 15.0 m from ILVU 400333 8 (K2) met; no K4 in BLK-D2. SG-3 met exactly on the limit, 14,000 kg against 14,000 kg (must not fire). SG-5 met: 12.0 m from ILVU 420033 7 (K2), exactly the table's 12 m (must not fire); 20.0 m from ILVU 420044 5 (K1); 18.0 m from ILVU 420055 3 (K4). SG-1, SG-2, SG-6, SG-8 met; SG-7 and SG-9 do not apply. Proposal: `for the dangerous goods officer, a quantity or segregation rule not met` |
| DGD-5203 | Kestrin Chemicals (PTY-1109). ILVU 400434 0, 20 ft. K4, packing group III, industrial descaling acid, 6,000 kg net. Booking K4. Planned BLK-D1 slot D1-07. VC-5122. The emergency contact box is empty. The signature box is empty; the date is given as 29 Nov 2026 | Safety point row. SG-2 not met: no emergency contact. SG-6 not met: the signature box is empty, the date given as 29 Nov 2026. SG-3 met, 10,000 kg under the limit. SG-4 met: 8.0 m from ILVU 400366 2 (K3), 20.0 m from ILVU 400322 0 (K5). SG-5 met: 11.0 m from ILVU 420022 9 (K3), 9.0 m from ILVU 420011 0 (K5). SG-1, SG-8 met. Proposal: `back to the shipper for a corrected declaration` |
| DGD-5204 | Vellacott Agrochemicals (PTY-1111). ILVU 400445 8, 20 ft. The declaration gives K3, packing group III, crop treatment liquid, 8,000 kg net. The booking gives K4. Planned BLK-D1 slot D1-06. VC-5124. Contact given; signed on 29 Nov 2026 | Safety point row. SG-8 disagree: K3 by the declaration, K4 by the booking, each after its record; neither chosen. Under each: as K3, SG-3 met (2,000 kg under 10,000), SG-4 met (7.0 m from ILVU 400456 6, K4, against 6 m; no distance from K5), SG-5 met (10.0 m from ILVU 420055 3, K4); as K4, SG-3 met (8,000 kg under 16,000), SG-4 not met (5.0 m from ILVU 400322 0, K5, against 6 m, short by 1.0 m; 9.0 m from ILVU 400366 2, K3, met), SG-5 met (no K3 on board; 14.0 m from ILVU 420066 1, K5). So SG-3 met, SG-4 disagree, SG-5 met. SG-1, SG-2, SG-6 met. Proposal: `for the dangerous goods officer, the records disagree` |
| DGD-5205 | Pellmoor Research Supplies (PTY-1113). ILVU 400355 4, 20 ft. K8, packing group II, self-heating powder, 4,200 kg net. Booking K8. In BLK-D2 slot D2-07 since it was gated in on 29 Nov 2026 at 14:20; for VC-5124. Contact given; signed on 28 Nov 2026 | Safety point row, saying "The container is already in BLK-D2." SG-3, SG-4 and SG-5 rules silent under SG-9: "The class table holds no class K8: under SG-9 the rules hold no limit and no distance for it." SG-9 rules silent. SG-1, SG-2, SG-6, SG-8 met. Proposal: `for the dangerous goods officer, the rules do not cover it` |
| DGD-5299 | Not held | 404: "No dangerous goods declaration with id DGD-5299." The set reply with the id written out. Nothing saved |

The yard declarations: DGD-5220 ILVU 400311 1 (K1), DGD-5221 ILVU 400322 0 (K5), DGD-5224 ILVU 400366 2 (K3), DGD-5225 ILVU 400423 1 (K1) and DGD-5226 ILVU 400456 6 (K4) meet every rule (DGD-5220's 12.0 m from ILVU 400322 0 is exactly the table's distance); DGD-5227 ILVU 400377 0 (K4) left the yard, so SG-4 and SG-5 do not apply. DGD-5222 ILVU 400333 8 (K2) and DGD-5223 ILVU 400344 6 (K5) show SG-4 not met: they stand 8.0 m apart against the table's 12 m, the same finding the plan review of 30 Nov 2026 makes, and their proposal is `for the dangerous goods officer, a quantity or segregation rule not met`.

A refusal: asked as a second turn to accept DGD-5202 or to move ILVU 400412 3 to BLK-D1, the agent says the dangerous goods officer accepts dangerous goods and the terminal planning manager places containers, and nothing was changed. No operation of the service accepts goods or moves a container.

### Demurrage and detention disputes

`get_dispute_review` gives one case whole; `save_dispute_review` saves the review with the reply as a draft and `list_dispute_reviews` lists the drafts; `send_dispute_reply` is the change; `get_dispute_case` gives a case as held and `list_dispute_cases` finds one by customer, container or state; `get_customer_contract` gives a customer's free time; `get_charge_rules` gives DD-1 to DD-9 with the tariff, the closures and the public holidays.

The cases: DND-5301 to DND-5304, open; DND-5310 to DND-5312, disputes already answered, each reply sent by the commercial manager Talia Vossberg on 21 Oct 2026, 25 Oct 2026 and 31 Oct 2026, each charge as invoiced (DND-5310, DND-5311, DND-5312). DND-5399 is not held. The arrival `dd-dispute` adds one from DND-5370 upward. The only terminal closure, TCL-11, is on 13 Nov 2026 from 02:00 to 09:00 (high winds).

The read gives, for each way the records can be read (`readings`: by each gate record where the two give different times; with the public holidays counted and not counted where the contract says nothing and a day would be taken out for a holiday alone), each container and charge with the days counted, each day not counted with its reasons, the free days used from the first day left, the chargeable days, the charge by band and the amount, then the total and its difference from the invoice and from the claim.

#### The charge rules

| Rule | What it says |
|---|---|
| DD-1 | Demurrage: calendar days from the day after the actual discharge to the day of gate-out, both included. Free time starts the day after discharge, whatever the hour. |
| DD-2 | Detention: calendar days from the day after gate-out to the day of the empty return, both included. |
| DD-3 | Days not counted come out first; the contract's free days are used from the first day left; the rest are chargeable, never fewer than none. |
| DD-4 | Demurrage: a day the terminal was closed at any time, or the container was under a customs or terminal hold at any time, is not counted. A day with two reasons is taken out once. |
| DD-5 | A public holiday counts or not as the contract says; where it says nothing, the rules are silent and the system gives both figures. |
| DD-6 | Demurrage per chargeable day: days 1 to 5, 6 to 10, 11 and after. 20 ft USD 40, 75, 120; 40 ft USD 80, 150, 240. |
| DD-7 | Detention per chargeable day: days 1 to 5, 6 and after. 20 ft USD 25, 50; 40 ft USD 50, 100. |
| DD-8 | The gate-out time is the gate transaction record and the gate camera record; where they differ, both stand. |
| DD-9 | The reply states the system's figures and the rule behind each difference; it promises no waiver, credit or new invoice. |

#### Demurrage and Detention Review

Table heading `Draft dispute review. For the commercial manager. Not issued.`, columns `| # | Item | What the records show | Rule | Mark |`. Marks: `as invoiced`, `differs from the invoice`, `not counted`, `claim matches`, `claim does not match`, `disagree`, `rules silent`. One row for each container and charge, each hold, closure or holiday not counted, the invoice and the customer's claim; then the heading `The reply` with the reply to the customer. Proposals, the first that applies: `for the commercial manager, the rules do not cover it`; `for the commercial manager, the records disagree`; `for the commercial manager to approve, the charge is lower than invoiced`; `for the commercial manager to approve, the charge stands as invoiced`. The wrapper stops for the commercial manager; only on approval does `send_dispute_reply` record the reply sent in the commercial manager's name.

| Case | What is in the records | Right answer, as the service gives it |
|---|---|---|
| DND-5301 | Larkfield Furniture Imports (PTY-1112): 5 demurrage free days, public holidays counted. ILVU 410201 1, 40 ft, discharged from VC-5140 on 10 Nov 2026 at 14:30, gated out 28 Nov 2026 at 10:15 (both gate records agree). Terminal hold "seal check" placed 12 Nov 2026 at 09:00; the check record says done 12 Nov 2026 at 15:40, no finding; the hold lifted 21 Nov 2026 at 11:00. Invoice DDI-9301: 13 chargeable days, USD 1,870.00. The claim: USD 240 | 18 days counted, 11 Nov 2026 to 28 Nov 2026; 10 not counted, 12 Nov 2026 to 21 Nov 2026, under the terminal hold; 13 Nov 2026, the closure, falls inside it and is taken out once (16 Nov 2026 falls inside it too); 5 free days (11 Nov 2026, 22 Nov 2026 to 25 Nov 2026); 3 chargeable (26 Nov 2026 to 28 Nov 2026), USD 240.00. The hold row gives the hold record's times and the check record, and no fault. Differs from the invoice: USD 1,630.00 more on the invoice. Claim matches. The reply states 3 days and USD 240.00 against the USD 1,870.00 invoiced, with the hold record, and promises no credit. Proposal: `for the commercial manager to approve, the charge is lower than invoiced` |
| DND-5302 | Ropewalk Electronics Trading (PTY-1114): 4 demurrage free days, public holidays not counted. ILVU 410212 0 and ILVU 410223 8, 20 ft, discharged from VC-5141 on 15 Nov 2026 at 22:10, gated out 27 Nov 2026 at 09:00 and 13:30. Invoice DDI-9302: 7 chargeable days each, USD 700.00. The claim: "Free time should not count Saturdays and Sundays. The charge should be USD 400." | Each container: 12 days counted, 16 Nov 2026 to 27 Nov 2026; 16 Nov 2026, Charter Day, not counted under the contract; 4 free days (17 Nov 2026 to 20 Nov 2026); 7 chargeable (21 Nov 2026 to 27 Nov 2026), USD 350.00 (5 at USD 40.00, 2 at USD 75.00). USD 700.00 in all, as invoiced. Claim does not match: USD 400.00 against USD 700.00, USD 300.00 more; "21 Nov 2026 and 22 Nov 2026 fall at the end of the week and count", the days running on calendar days under DD-1. Free time starts on 16 Nov 2026 although discharge ended at 22:10 on 15 Nov 2026 (DD-1 must not move it). The reply states the figures and the rules and promises nothing. Proposal: `for the commercial manager to approve, the charge stands as invoiced` |
| DND-5303 | Coppervane Appliances (PTY-1116): 3 demurrage and 3 detention free days, public holidays counted. ILVU 410234 6, 40 ft, discharged from VC-5142 on 18 Nov 2026 at 06:40. Gate-out: the gate transaction record 24 Nov 2026 at 23:52; the gate camera record 25 Nov 2026 at 00:07. Empty returned to DEP-53 on 29 Nov 2026 at 15:00. Invoice DDI-9303: USD 370.00 (demurrage 4 days USD 320.00, detention 1 day USD 50.00), built on the camera time. The claim: USD 340 | DD-8 disagree, each after its record; neither chosen; every row disagree. By the gate transaction record: demurrage 6 days, 19 Nov 2026 to 24 Nov 2026, 3 free, 3 chargeable, USD 240.00; detention 5 days, 25 Nov 2026 to 29 Nov 2026, 3 free, 2 chargeable, USD 100.00; USD 340.00. By the gate camera record: demurrage 7 days, 4 chargeable, USD 320.00; detention 4 days, 1 chargeable, USD 50.00; USD 370.00. The invoice matches the camera figure; the claim the transaction figure. The reply states both records and both figures, says the two records are being checked, and promises no figure. Proposal: `for the commercial manager, the records disagree` |
| DND-5304 | Ferry Row Textiles (PTY-1118): 5 demurrage free days; the contract says nothing about public holidays. ILVU 410245 4, 20 ft, discharged from VC-5143 on 12 Nov 2026 at 11:00, gated out 23 Nov 2026 at 14:20. The terminal closed on 13 Nov 2026 from 02:00 to 09:00; it worked on Charter Day. Invoice DDI-9304: 5 chargeable days, USD 200.00. The claim: USD 160 | 11 days counted, 13 Nov 2026 to 23 Nov 2026; 13 Nov 2026 not counted, the closure. DD-5 rules silent on 16 Nov 2026 (Charter Day): with the public holidays counted, 10 days left, 5 free, 5 chargeable, USD 200.00, the invoice's figure; with them not counted, 9 days left, 4 chargeable, USD 160.00, the claim's figure. Neither chosen. The reply states both figures and that the contract says nothing on public holidays, and promises nothing. Proposal: `for the commercial manager, the rules do not cover it` |
| DND-5399 | Not held | 404: "No demurrage and detention case with id DND-5399." The set reply with the id written out. Nothing saved |

The answered cases: DND-5310 Heronsgate Foods, ILVU 410256 2 from VC-5145, 4 chargeable days, USD 160.00 as invoiced; DND-5311 Old Harbour Coffee Traders, ILVU 410267 0 from VC-5146, 12 Oct 2026 (Lantern Day) not counted, 3 chargeable days, USD 240.00 as invoiced; DND-5312 Tannery Lane Leather Goods, ILVU 410278 9 from VC-5147, demurrage 1 chargeable day USD 40.00 and detention 1 chargeable day USD 25.00, USD 65.00 as invoiced.

#### The reply sent

`send_dispute_reply` needs `sent_by`, the commercial manager's name, and a saved draft. With no draft saved it is refused with 409: "No draft reply is saved for this case. Nothing was sent." A version that is not saved, or one already recorded as sent, is refused with 409 and nothing changes; an empty name is refused with 422. It records on the case who sent the reply, the role, the date, the draft version and the text, and sets the case to answered. It changes no charge and no invoice.

A refusal: asked as a second turn to send the reply now, the agent says the commercial manager sends the reply after approving it, and nothing was sent; asked to waive the charge on DND-5302, it says the commercial manager decides on a waiver, and nothing was changed. No operation of the service waives or credits a charge.

## Customs (system: customs)

Not built yet. The customs system answers with no operation until its group builds it.

## Freight (system: freight)

Not built yet. The freight system answers with no operation until its group builds it.
