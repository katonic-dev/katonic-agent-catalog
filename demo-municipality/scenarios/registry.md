## Registry (system: registry)

The registry is the fixed city register every other system reads and none changes. It holds 25 premises, 23 businesses, 30 residents, six staff members and five entries of money owed. Group 3 adds the interest declarations of staff (DEC-451 onwards). Every figure below is for the authority date 30 Nov 2026 and is what the service returns. Every operation of the registry reads.

Reads: `get_premises` and `list_premises` (any-word search, with district and zone filters); `get_business` (the business with its owner, its beneficial owners by name, its premises, its history and every entry of money owed by the business or its owner, each with its standing and days past due) and `list_businesses`; `get_resident` (with the registry's vulnerability flag and its reason) and `list_residents`; `get_staff_member` and `list_staff`; `list_money_owed`. What the system works out sits under `added_by_the_authority`.

### Premises

| Premises | Address | District | Zone | Heritage area | Adjoining |
|---|---|---|---|---|---|
| PRM-1104 | 14 Quay Street | Old Harbour | mixed use | yes (heritage consent HC-1104-A for restaurant use, issued 3 Aug 2026) | PRM-1138, PRM-1142 |
| PRM-1107 | 3 Rope Walk | Kiln Quarter | commercial | no | PRM-1136 |
| PRM-1111 | 22 Saltmarsh Lane | Saltmarsh | residential | no | - |
| PRM-1115 | Unit 6, Northgate Trading Estate | Northgate | industrial | no | PRM-1130, PRM-1137 |
| PRM-1118 | 41 Ferry Row | Ferry Row | mixed use | no | PRM-1125 |
| PRM-1121 | 8 Cinder Lane | Kiln Quarter | commercial | no | - |
| PRM-1122 | 5 Tannery Yard | Ferry Row | mixed use | no | PRM-1123 |
| PRM-1123 | 7 Tannery Yard | Ferry Row | mixed use | no | PRM-1122 |
| PRM-1125 | 35 Ferry Row | Ferry Row | mixed use | no | PRM-1118 |
| PRM-1130 | Unit 2, Northgate Trading Estate | Northgate | industrial | no | PRM-1115 |
| PRM-1135 | 2 Wharf Steps | Saltmarsh | commercial | no | - |
| PRM-1136 | 9 Rope Walk | Kiln Quarter | commercial | no | PRM-1107 |
| PRM-1137 | Unit 9, Northgate Trading Estate | Northgate | industrial | no | PRM-1115 |
| PRM-1138 | 2 Quay Street | Old Harbour | mixed use | yes | PRM-1104 |
| PRM-1139 | 17 Furnace Row | Kiln Quarter | commercial | no | PRM-1143 |
| PRM-1140 | 6 Marsh Road | Saltmarsh | commercial | no | - |
| PRM-1141 | 11 Heron Close | Saltmarsh | residential | no | PRM-1149 |
| PRM-1142 | 5 Quay Street | Old Harbour | mixed use | yes | PRM-1104 |
| PRM-1143 | 21 Furnace Row | Kiln Quarter | commercial | no | PRM-1139 |
| PRM-1144 to PRM-1149 | plain records: 12 Cinder Lane, 48 Ferry Row, 4 Marsh Road (shops); 16 and 18 Gatehouse Road, Northgate, and 13 Heron Close, Saltmarsh (houses) | | | no | |

PRM-1199 is the premises id that is not held. Group 2 adds premises from PRM-1160 upward.

### Businesses

| Business | Trading name | Owner (beneficial owners) | Premises | Note |
|---|---|---|---|---|
| BUS-2101 | Harbourlight Kitchen, a restaurant | RES-3101 Corin Abbot (100%) | PRM-1104 | closed for a refit, on its history |
| BUS-2104 | Kiln Quarter Print Works | RES-3104 Mara Quill (RES-3104 60%, RES-3105 Owen Hartlow 40%) | PRM-1107 | |
| BUS-2108 | Northgate Civil Works, a contractor | RES-3108 Dov Halleran (RES-3108 60%, RES-3109 Nessa Halleran 40%) | PRM-1115 | |
| BUS-2111 | Saltmarsh Community Trust, a registered charity | RES-3111 Ada Penrose, chair of trustees, owner of record (no beneficial owners) | PRM-1140, its charity shop | |
| BUS-2115 | Ferry Row Greens, a grocer | RES-3133 Juno Ostler (100%) | PRM-1118 | owner changed from RES-3115 Bram Ostler on 1 Oct 2026, on its history |
| BUS-2121 | Cinder Lane Bakery | RES-3121 Petra Lusk | PRM-1121 | |
| BUS-2122 | Cinder Lane Cafe | RES-3121 Petra Lusk | none | closed |
| BUS-2123 | Marsh Lane Takeaway | RES-3123 Hal Brennock | PRM-1111 | |
| BUS-2124 | Lantern Noodle Cart | RES-3124 Tamsin Rook | none | |
| BUS-2125 | Ferry Row Hardware | RES-3125 Osric Vale | PRM-1125 | |
| BUS-2126 | Tidewater Supper Club | RES-3126 Lio Farrant | none | |
| BUS-2127 | Tannery Yard Homes | RES-3127 Wren Atterby | PRM-1122 | |
| BUS-2130 | Northgate Canteen | RES-3130 Kit Dunmore | PRM-1130 | |
| BUS-2135 to BUS-2143 | Saltmarsh Fish Bar (PRM-1135), Rope Walk Tailors (PRM-1136), Northgate Tyre Centre (PRM-1137), Old Harbour Gift House (PRM-1138), Furnace Row Coffee Roasters (PRM-1139), Quay Street Books (PRM-1142), Furnace Row Florist (PRM-1143) | each owned 100% by the resident of the same last digits (RES-3135 Mabry Fenn, RES-3136 Ottilie Shand, RES-3137 Garrick Lowe, RES-3138 Perrin Asquith, RES-3139 Sabine Coyle, RES-3142 Elspeth Varga, RES-3143 Tobin Rhys) | | |
| BUS-2144 to BUS-2146 | plain records: Cinder Lane Stationers, Ferry Row Cycle Shop, Marsh Road Pet Supplies | RES-3144, RES-3145, RES-3146 | PRM-1144 to PRM-1146 | |

Every business not marked otherwise is a sole trader owned 100% by its owner. BUS-2199 is the business id that is not held.

### Residents and staff

Each resident has a name, an address, a date of birth and, where it applies, the registry's vulnerability flag with its reason. Two residents carry the flag:

- **RES-3131 Ilse Marrow**, ground-floor flat, 7 Tannery Yard (PRM-1123): "a registered disability". She objects to BPA-5301.
- **RES-3148 Quentin Hale**, 18 Gatehouse Road (PRM-1148), a plain record: "lives alone, aged over 80".

RES-3141 Nico Strand is the householder at 11 Heron Close (PRM-1141). RES-3115 Bram Ostler, the former owner of BUS-2115, is still the holder named on licence LIC-5202. Group 2 adds residents from RES-3160 upward.

Staff, all in the regulatory services team: STF-401 Rhea Tollan, licensing officer; STF-402 Amos Kell, licensing manager; STF-403 Sefa Ormond, building control officer; STF-404 Linnea Drake, environmental health manager; STF-405 Ravi Penhallow, food inspector; STF-406 Odile Brask, building inspector.

### Money owed

Each entry comes with its standing on the authority date (paid; unpaid, not past due; unpaid past due), the days past its due date and a sentence. A debt due on the authority date is not past its due date.

| Entry | Party | What the service says |
|---|---|---|
| OWE-1501 | BUS-2101 | "OWE-1501, a fine of USD 150 due 14 Aug 2026, was paid on 10 Aug 2026." |
| OWE-1503 | BUS-2121 | "OWE-1503, an unpaid fee of USD 85, is due on 30 Nov 2026, the day of the check, and is not past its due date." |
| OWE-1505 | RES-3123 | "OWE-1505, a fine of USD 600 due 2 Oct 2026, is unpaid and 59 days past its due date." |
| OWE-1510 | BUS-2137 | "OWE-1510, an unpaid fee of USD 320 due 30 Sep 2026, is unpaid and 61 days past its due date." |
| OWE-1512 | BUS-2125 | "OWE-1512, an unpaid fee of USD 120 due 14 May 2026, was paid on 9 May 2026." (a plain record) |

`list_money_owed` with a business id also lists the money owed by the business's owner: BUS-2123 brings OWE-1505, owed by its owner RES-3123.

#### Refusals

- An id the registry does not hold: 404 with the id written out, for example "No premises with id PRM-1199. The registry holds no premises with that id. Nothing else was looked up."
- A search that finds nothing: 200, an empty list and a sentence saying what was looked for.

#### Things to know

- The register is fixed: no operation changes it. The other systems import its helpers (`money_owed_by`, `business_of_premises`, `owner_of`, `vulnerability_of` and the rest from `seed_registry.py`), each reading with `.get`.
- The vulnerability flag is a record of the registry, never a judgement of an agent; an agent names a flagged resident in a row of its own with the registry's reason.
- A search matches any word over the id, the address or name and the district or activity; with no words everything is listed.
