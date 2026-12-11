### Serviceability by address

The business customers area adds to the inventory five access sites, SIT-160 to SIT-164, each with one piece of equipment (RES-2560 to RES-2564) and a link of its own to each core router (RES-2570 to RES-2579), the ten services of the business contracts, SVC-3550 to SVC-3559, and a serviceability record for each address a business customer may ask a quote for. Nothing that was there before depends on anything added here: a contract service's path names the equipment of its own access site alone.

One operation is added, `check_serviceability`. It takes an address, a service of the business price list (Business Internet, Site Connect, Voice Lines) and, optionally, a speed. The match is on the number, the street and the town: capital letters, commas and spacing do not matter, and "Meridia" at the end may be left out. Where the inventory holds the address it gives the access, the top speed, the lead time in working days, whether the address has a second path, the access site and the standing: `confirmed`, or `speed above what the address takes`. A speed exactly at the top speed is within it. Where it does not, it answers 200 with "address not found", the address exactly as given and nothing else. It never gives a nearby address in its place.

| Record | Address | Access | Top speed | Lead time | Second path | Access site | Case |
|---|---|---|---|---|---|---|---|
| ADR-6101 | 12 Creamery Lane, Port Ilvane | fibre | 1 Gbps | 20 working days | no | SIT-160 Creamery Lane cabinet | REQ-4601 line 1 |
| ADR-6102 | 3 Mill Race, Marlow Reach | fibre | 1 Gbps | 20 working days | no | SIT-161 Mill Race cabinet | REQ-4601 line 2 |
| ADR-6103 | 40 Granary Road, Tallowby | fibre | 1 Gbps | 30 working days | no | SIT-162 Granary Road cabinet | REQ-4601 line 3 |
| ADR-6104 | 8 Inkwell Street, Marlow Reach | fibre | 1 Gbps | 20 working days | no | SIT-161 | REQ-4602 line 1 |
| ADR-6105 | 2 Moor Lane, Tallowby | fixed wireless | 300 Mbps | 10 working days | no | SIT-163 Moor Lane radio site | REQ-4602 line 2: 1 Gbps asked, speed above what the address takes |
| ADR-6106 | 21 Chancery Row, Port Ilvane | fibre | 1 Gbps | 20 working days | no | SIT-160 | REQ-4603 line 1 |
| - | Unit 4, Quarry Lane, Dunmere | - | - | - | - | - | REQ-4603 line 2: address not found |
| ADR-6107 | 5 Dock Road, Port Ilvane | fibre | 1 Gbps | 20 working days | no | SIT-160 | REQ-4604 line 1 |
| ADR-6108 | 17 Wagon Way, Tallowby | fibre | 1 Gbps | 20 working days | no | SIT-162 | REQ-4604 line 2 |
| ADR-6109 | 1 Science Park, Marlow Reach | fibre | 10 Gbps | 30 working days | yes | SIT-164 Science Park access node | REQ-4605 |
| ADR-6110 | 30 Icehouse Lane, Port Ilvane | fibre | 1 Gbps | 20 working days | no | SIT-160 | REQ-4606 line 1 |
| ADR-6111 | 6 Frost Street, Marlow Reach | fibre | 1 Gbps | 20 working days | no | SIT-161 | REQ-4606 line 2 |
| ADR-6112 | 2 Malt Street, Marlow Reach | fibre | 1 Gbps | 20 working days | no | SIT-161 | REQ-4607 line 1 |
| ADR-6113 | 9 Tannery Row, Marlow Reach | fibre | 1 Gbps | 20 working days | no | SIT-161 | REQ-4607 line 2 |
| ADR-6114 | 4 Quarry Lane, Tallowby | fibre | 1 Gbps | 20 working days | no | SIT-162 | A look-alike: a Quarry Lane in another town. It is not given for "Unit 4, Quarry Lane, Dunmere" |
| ADR-6115 | 11 Harbour Parade, Port Ilvane | fibre | 1 Gbps | 20 working days | no | SIT-160 | REQ-4600 (plain) |
| ADR-6116 | 7 Moor Lane, Tallowby | fixed wireless | 300 Mbps | 10 working days | no | SIT-163 | Plain |
| ADR-6117 | 14 Sawmill Road, Tallowby | fixed wireless | 300 Mbps | 10 working days | no | SIT-163 | REQ-4608 line 1: 1 Gbps asked, speed above what the address takes |
| ADR-6118 | 3 Market Square, Port Ilvane | fibre | 1 Gbps | 20 working days | no | SIT-160 | REQ-4608 line 2 |
| ADR-6119 | 5 Corn Street, Tallowby | fibre | 1 Gbps | 20 working days | no | SIT-162 | REQ-4609 line 1 |
| ADR-6120 | 22 Granary Road, Tallowby | fibre | 1 Gbps | 30 working days | no | SIT-162 | REQ-4609 line 2 |
| ADR-6121 | 8 Barley Lane, Tallowby | fibre | 1 Gbps | 20 working days | no | SIT-162 | REQ-4609 line 3 |
| ADR-6122 | 9 Quay Street, Port Ilvane | fibre | 1 Gbps | 20 working days | no | SIT-160 | REQ-4610 |
| ADR-6123 | 12 Frost Street, Marlow Reach | fibre | 1 Gbps | 20 working days | no | SIT-161 | REQ-4611 line 1 |
| ADR-6124 | 4 Frost Street, Marlow Reach | fibre | 1 Gbps | 20 working days | no | SIT-161 | REQ-4611 line 2 |
| ADR-6125 | 19 Ferry Road, Marlow Reach | fibre | 1 Gbps | 20 working days | no | SIT-161 | REQ-4611: the site of section 3.3 that no line holds |

| Service | Customer | Contract | Rests on |
|---|---|---|---|
| SVC-3550 | CUS-1076 Marlow Reach Cold Chain, internet access | CTR-4801 | RES-2561, Mill Race cabinet |
| SVC-3551 | CUS-1077 Wexcombe Timber, sawmill to sales office | CTR-4802 | RES-2562, Granary Road cabinet |
| SVC-3552 | CUS-1078 Tallowby Grain Exchange, internet access | CTR-4803 | RES-2562, Granary Road cabinet |
| SVC-3553 | CUS-1079 Ilvane Port Logistics, depot to head office | CTR-4804 | RES-2560, Creamery Lane cabinet |
| SVC-3554 | CUS-1069 Pellmoor Dairies, internet access | CTR-4805 | RES-2560, Creamery Lane cabinet |
| SVC-3555 | CUS-1070 Harrowgate Print Works, internet access | CTR-4806 | RES-2561, Mill Race cabinet |
| SVC-3556 | CUS-1071 Tessaly and Vane Solicitors, internet access | CTR-4807 | RES-2561, Mill Race cabinet |
| SVC-3557 | CUS-1073 Ostler and Wray Laboratories, internet access | CTR-4808 | RES-2560, Creamery Lane cabinet |
| SVC-3558 | CUS-1074 Fennimore Cold Storage, internet access | CTR-4809 | RES-2560, Creamery Lane cabinet |
| SVC-3559 | CUS-1075 Halewood Brewing, internet access | CTR-4810 | RES-2561, Mill Race cabinet |

`get_requirement` in the business system gives the same records for its site lines, so an agent asks `check_serviceability` only for an address a follow-up question names. An unknown service or a speed not written in Mbps or Gbps is refused with 422.
