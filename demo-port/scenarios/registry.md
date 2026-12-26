## Registry (system: registry)

The registry is the fixed register every other system reads and none changes. Thirteen operations, all reads: `list_parties` and `get_party` (parameter `party_id`), `list_vessels` and `get_vessel`, `list_locations` and `get_location` (berths, yard blocks, the warehouse, depots and the location codes), `list_drivers` and `get_driver`, `list_vehicles` and `get_vehicle`, `list_staff` and `get_staff_member`, and `check_container_number`, which works out a container number's check digit the standard way. No agent of group 1 saves anything here; every agent reads it through the other systems' reads.

### Parties

PTY-1101 to PTY-1140 (group 1), PTY-1150 to PTY-1169 (group 2, with the simulated countries QO, QV and QW) and PTY-1170 to PTY-1185 (group 3, customers of the freight arm), each with one kind. PTY-1199 is not held.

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
| PTY-1170 Brackwater Home Stores to PTY-1185 Sallowmere Outdoor (group 3; the names are in the freight section) | customer |

The operator's own trucking arm is not a party: its drivers and vehicles are "own fleet". `get_party` adds the vessels a line operates and the drivers and vehicles a carrier employs or owns: PTY-1104 operates VSL-204, VSL-206, VSL-208, VSL-213 and VSL-218; PTY-1129 employs DRV-615 and DRV-616 and owns VEH-717. A search matches any word: "Corvane Teskar" finds PTY-1101 and PTY-1104. A kind word matches every kind that holds it: "customer" finds 53 parties (24 of group 1, 13 of group 2, 16 of group 3), "carrier" 6.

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

DRV-601 to DRV-620 and DRV-640 Ulla Brenner (group 3, own fleet, not trained for dangerous goods), each with a heavy goods licence; DRV-640's is issued in Calvaro. Trained for dangerous goods: DRV-601, DRV-602, DRV-605, DRV-608, DRV-611 (own fleet), DRV-615 (PTY-1129) and DRV-618 (PTY-1131). DRV-615 and DRV-616 work for PTY-1129, DRV-617 for PTY-1130, DRV-618 for PTY-1131, DRV-619 for PTY-1132, DRV-620 for PTY-1133; the rest are own fleet.

VEH-701 to VEH-712 are own fleet tractor units of 44 tonnes, VEH-707 and VEH-708 equipped for dangerous goods; VEH-713 to VEH-716 own fleet rigid trucks of 26 tonnes; VEH-717 (PTY-1129), VEH-718 (PTY-1130) and VEH-720 (PTY-1132) tractor units of 44 tonnes; VEH-719 a rigid truck of PTY-1131, 18 tonnes. Duty records and inspections are the freight system's.

### Staff and the decision rules

STF-901 to STF-917, one member of staff for each role. A person is named by the staff id. STF-999 is not held. `list_staff` takes a system and a role, or words of it: "harbour" finds STF-903 and STF-904.

| Id | Name | Role | System | Decides |
|---|---|---|---|---|
| STF-901 | Talia Vossberg | commercial manager | terminal | demurrage and detention disputes: the reply, and a credit of any amount |
| STF-902 | Rhea Tamsel | free zone compliance officer | customs | whether a recorded loss in the free zone is approved |
| STF-903 | Corin Ashlock | harbour duty officer | terminal | vessel calls, where the berth and call rules give an answer |
| STF-904 | Maeve Ostwin | harbour master | terminal | vessel calls, also where the berth and call rules are silent |
| STF-905 | Idris Fallowell | release desk officer | terminal | container releases, where the release rules give an answer, and the record that a hold is lifted |
| STF-906 | Sunniva Crale | terminal duty manager | terminal | container releases, also where the release rules are silent |
| STF-907 | Piers Womack | terminal cashier | terminal | the record of a payment on a container's charge |
| STF-908 | Leontine Harrop | dangerous goods officer | terminal | dangerous goods declarations |
| STF-909 | Hollis Wickery | commercial officer | terminal | the credit on a demurrage or detention invoice, up to USD 500.00 |
| STF-910 | Nadira Stowell | customs broker supervisor | customs | whether an import declaration is filed, and at which rate |
| STF-911 | Edmer Trask | freight payables officer | freight | carrier invoices, up to USD 1,000.00 |
| STF-912 | Yselle Norcott | freight finance manager | freight | carrier invoices of any amount |
| STF-913 | Barnaby Fisk | payments clerk | freight | the record that an approved carrier invoice is paid |
| STF-914 | Oona Pellister | customer service team leader | freight | delivery disputes, where the records answer every disputed fact |
| STF-915 | Caspian Rudd | customer service manager | freight | delivery disputes, also where the records or the rules give no answer |
| STF-916 | Greta Holmstrand | quality manager | freight | whether a reefer shipment's goods are released, held or rejected |
| STF-917 | Joss Merriden | fleet manager | freight | whether a driver and a vehicle are dispatched or stood down |

The decision rules DA-1 to DA-14 say who may decide and on what a decision rests. The rules of each check (CR, BR, SG, DD, CU, FZ, AU, PD, FL, CC) say what the records must show. Each system gives the decision rules that hold in it, with its staff: `get_terminal_decision_rules`, `get_customs_decision_rules` and `get_freight_decision_rules`.

| Rule | System | Text |
|---|---|---|
| DA-1 | all three | A decision or a payment is recorded in the name of one member of staff, given by staff id, who holds the role it belongs to. |
| DA-2 | all three | A decision is made once. Only a hold may be followed by another decision, the one it waits for. |
| DA-3 | all three | A decision on a check rests on a saved draft of that check whose proposal is the one the rules give when the decision is made. Where the records have moved since the draft, a new draft is saved first. |
| DA-4 | terminal | A container is released when nothing blocks release. Where the release rules are silent, the terminal duty manager decides and gives grounds. A charge with no amount recorded is never passed over. |
| DA-5 | terminal | A hold is lifted on the reference of whoever placed it: customs, the line, port health, or the terminal's own check record. The lift is not before the hold was placed and not after the operator date. |
| DA-6 | terminal | A payment on a container's charge is at most what is outstanding on that charge. One payment reference is recorded once. The payment is not before the first day the request's records give and not after the operator date. |
| DA-7 | freight | A carrier is paid the lines the audit supports. A line as expected, within the tolerance or undercharged is paid at the amount invoiced; a line overcharged is paid at the amount expected; every other line is withheld. A charge of a shipment that is approved on another invoice is not paid again: it is withheld. A duplicate is withheld until the invoice it repeats is decided; where that decision does not approve the charge, the line is paid by its own standing. |
| DA-8 | freight | The freight payables officer approves a carrier invoice up to USD 1,000.00, exactly that included; the freight finance manager approves any amount. Only an approved invoice is paid, at the amount approved. Whoever approved an invoice does not pay it. |
| DA-9 | customs | An import declaration is filed with no error, no disagreement between the records and its duty worked out. With a warning, the customs broker supervisor gives grounds and, where the duty is worked out at two rates, names the rate. |
| DA-10 | terminal | Dangerous goods are accepted only when every rule is met or does not apply. A class the table does not hold is not accepted: it is held for a ruling. A declaration with every rule met is neither returned nor held. |
| DA-11 | terminal | A vessel is cleared before it arrives, with every rule met or not applying. Where the rules are silent, the harbour master decides and gives grounds. A call with every rule met is not returned. |
| DA-12 | freight | A delivery dispute is settled as the records answer it. Where a disputed fact is unknown, the records disagree or the rules are silent, the customer service manager settles it and gives grounds. |
| DA-13 | freight | Goods with an excursion beyond the allowance, or with a gap in the temperature log, are not released. Where the product sheet holds no limit, the quality manager gives grounds. |
| DA-14 | terminal | A demurrage or detention invoice is corrected to the system's figure when the records give one figure, below the invoice. The commercial officer credits up to USD 500.00, exactly that included, on the commercial manager's behalf; the commercial manager credits any amount. |

### Container numbers

`check_container_number` reads a number written with or without spaces and hyphens and works out its check digit: each of the ten characters before the digit takes a value (a digit its own value; a letter 10 for A upward, passing over 11, 22 and 33), each value is multiplied by 2 to the power of its place from 0, the sum is divided by 11, and the remainder is the digit (10 gives 0). ILVU 400311 1 is right; ILVU 400311 7 is not, and the sentence says the number would be ILVU 400311 1. Every container number on this page has its digit worked out this way. A text that is not four letters, six digits and a digit cannot be read, and the answer says so.

### Refusals and things to know

- A record the register does not hold answers 404 with the id written out: PTY-1199, VSL-299, BLK-F9, DRV-699, VEH-799, STF-999, and any other id.
- The register is fixed. Groups 2 and 3 add their parties (PTY-1150 to PTY-1169; PTY-1170 to PTY-1185, with PTY-1186 to PTY-1190 free), group 2 its simulated countries, and group 3 the driver DRV-640 (no vehicle; VEH-740 upward stays free), by appending to the lists in `seed_registry.py`.
