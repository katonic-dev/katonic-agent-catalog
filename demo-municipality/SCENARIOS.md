# Scenarios: the cases and their right answers

Port Ilvane Municipality is invented, and so is every resident, business, premises, application, licence, inspection and record below.

This page lists every case the invented authority holds, what each is for, and the right answer with its figures as the service gives them. The tests in `tests/` prove every answer on this page against the running service. An agent's tests are written from this page, and a person reading it alone can mark an agent's work.

The right answers are written for the authority date **2026-11-30** (`MUNICIPALITY_TODAY=2026-11-30`). The authority has a pinned date and no clock. A date in the data is a day counted from the authority date. Every count of days, working days, square metres, percentages and fees on this page is a figure the service returns. No agent works one out.

The design these cases come from is the government pack, [government/spec/00-authority-and-rules.md](../government/spec/00-authority-and-rules.md) and its area files. Where this page and the design differ, this page is right.

Sections: [registry](#registry-system-registry), [licensing](#licensing-system-licensing), [cases](#cases-system-cases), [benefits](#benefits-system-benefits), [grants](#grants-system-grants), [procurement](#procurement-system-procurement).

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

## Licensing (system: licensing)

The licensing system holds business licence applications and the licence rules LR-1 to LR-9 (this part), building permit applications and the building rules BR-1 to BR-9, inspection reports with the inspection standard IS-1 to IS-12 and the follow-up table FU-1 to FU-6, and licences with the renewal rules RN-1 to RN-7 (the parts below). Every figure below is for the authority date 30 Nov 2026 and is what the service returns. Four agents work here; their saves are drafts, and nothing in the system grants, refuses or revokes a licence, issues a permit, serves a notice, books a visit, renews a licence or records a lapse.

### Business licence applications

Eight applications, all `awaiting check`: the cases LAP-5101 to LAP-5105 and the plain records LAP-5110 to LAP-5112. Agent 1, Business Licence Application Check, works here.

`get_licence_application_check` gives the whole case in one call. The application as received comes first: the business, the applicant, the licence kind, the activity, the premises (or where the applicant means to trade when the registry holds none), the floor area of the application form, the fee paid and each document with its reference and expiry date (a floor plan gives its own floor area). Under `added_by_the_authority`: the business, its owner and its premises from the registry with the zone, heritage flag and heritage consents; each document in date or not; the money owed by the business or its owner with the days past due; the owner's licences for any business with any revocation; the inspections of the premises; and `rule_measures`, one for each rule with a `standing` in the words of the marks, a sentence, a source and the facts it turns on. `get_licence_application` gives the application as received (the MCP read); `get_licence_rules` gives the rules and their tables; `list_licence_applications` lists (any-word search).

#### The licence rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| LR-1 | Every document the kind requires is held and in date. Food business: proof of identity of the owner, lease or title, public liability insurance, food hygiene certificate of the person in charge, floor plan. General trading: the first three and a floor plan. Light industrial: the first three and a waste disposal contract. | A document whose expiry date is the day of the check is in date. |
| LR-2 | The zone allows the activity. Food business and general trading: commercial or mixed use. Light industrial: commercial or industrial. | - |
| LR-3 | Premises in the heritage area hold a heritage consent for the use applied for. Outside it: met, nothing asked. | - |
| LR-4 | The applicant is the business's owner in the registry. | - |
| LR-5 | No money owed by the business or its owner is unpaid past its due date. | A debt due on the day of the check is not past its due date. |
| LR-6 | No licence of the owner, for any business, revoked in the 24 months up to the day of the check. | A revocation on the same date 24 months before (30 Nov 2024) counts. |
| LR-7 | A food business has a passed inspection of its premises in the 12 months up to the day of the check. Another kind: met, nothing asked. | An inspection on the same date 12 months before (30 Nov 2025) counts. |
| LR-8 | The fee paid equals the fee table's fee. Food: up to 100 square metres USD 420; 101 to 250 USD 640; over 250 USD 980. General trading: USD 260, USD 380, USD 560. Light industrial: USD 750 at any area. | 100 and 250 square metres fall in the lower band. |
| LR-9 | The premises named are the business's premises in the registry. | - |

#### Business Licence Application Check

Table heading `Draft licence application check. For the licensing officer. Not issued.`, columns `| # | Rule | What the application shows | Source | Mark |`. Marks: `met`, `not met`, `disagree`, `rules silent`. Proposals, the first that applies: `for the licensing manager, the rules do not cover it` (a rule silent); `for the licensing officer, the records disagree`; `back to the applicant for documents` (LR-1 the only rule not met); `for the licensing officer to decide, a rule not met`; `for the licensing officer to decide, every rule met`.

| Application | For | What is in the records | Right answer |
|---|---|---|---|
| LAP-5101 | A document out of date is the only rule not met. | Harbourlight Kitchen (BUS-2101) reopens at 14 Quay Street (PRM-1104, mixed use, heritage area) after a refit. Food business licence, 180 square metres, fee paid USD 640, applicant RES-3101. The food hygiene certificate expired on 12 Nov 2026. INR-5421 passed on 10 Nov 2026. OWE-1501 paid. | LR-1 `not met`: "LAP-5101: The food hygiene certificate of the person in charge expired on 12 Nov 2026, before the day of the check, 30 Nov 2026." LR-3 `met`: "PRM-1104 is in the heritage area and holds heritage consent HC-1104-A for restaurant use, issued 3 Aug 2026." LR-7 `met`: INR-5421 on 10 Nov 2026, inside the window that starts on 30 Nov 2025. LR-8 `met`: band 101 to 250 square metres, USD 640, which matches. LR-5 `met`: OWE-1501 was paid on 10 Aug 2026 and does not count. Every other rule `met`. Proposal: `back to the applicant for documents`. |
| LAP-5102 | Two rules that must not fire. | Cinder Lane Bakery (BUS-2121, PRM-1121, commercial). Food business licence, 90 square metres, fee paid USD 420. Every document in date. INR-5422 passed on 2 Oct 2026. OWE-1503, USD 85, due 30 Nov 2026, not paid. The owner's licence LIC-5240 for Cinder Lane Cafe (BUS-2122) was revoked on 29 Nov 2024. | Every rule `met`. LR-5: "OWE-1503, an unpaid fee of USD 85, is due on 30 Nov 2026, the day of the check, and is not past its due date. It does not count." LR-6: "LIC-5240 of BUS-2122 Cinder Lane Cafe was revoked on 29 Nov 2024, 1 day before the window. The window of 24 months starts on 30 Nov 2024. It does not count." LR-8: band up to 100 square metres, USD 420. Proposal: `for the licensing officer to decide, every rule met`. |
| LAP-5103 | Several rules not met. | Marsh Lane Takeaway (BUS-2123) at 22 Saltmarsh Lane (PRM-1111, residential). Food business licence, 60 square metres, fee paid USD 420. Every document in date. No inspection of the premises. OWE-1505, a fine of USD 600 owed by the owner RES-3123, due 2 Oct 2026, not paid. | LR-2 `not met`: "PRM-1111 is zoned residential; the zone table allows a food business licence in commercial and mixed use zones, so the residential zone does not allow it." LR-5 `not met`: "OWE-1505, a fine of USD 600 due 2 Oct 2026, is unpaid and 59 days past its due date." LR-7 `not met`: "No passed inspection of PRM-1111 is held." LR-1, LR-3, LR-4, LR-6, LR-8 (USD 420) and LR-9 `met`. Proposal: `for the licensing officer to decide, a rule not met`. |
| LAP-5104 | Two records disagree. | Ferry Row Hardware (BUS-2125, PRM-1125, mixed use). General trading licence, fee paid USD 380. The application form gives 240 square metres; the floor plan attached gives 262. | LR-8 `disagree`: "The fee paid is USD 380. The floor area differs between the records: by the application form, 240 square metres, band 101 to 250 square metres and USD 380, which matches; by the floor plan attached, 262 square metres, band over 250 square metres and USD 560, short by USD 180. Neither figure is chosen." Every other rule `met` (LR-7 asks for an inspection only for a food business licence; OWE-1512 is paid). Proposal: `for the licensing officer, the records disagree`. |
| LAP-5105 | The rules do not cover it. | Lantern Noodle Cart (BUS-2124), no premises: a "market stall food licence" for a stall at the Ferry Row street market, fee paid USD 150. Applicant RES-3124, the owner. No money owed, no revocation. | LR-1, LR-2, LR-3, LR-7, LR-8 and LR-9 `rules silent`, each with the system's sentence, for example LR-1: "The licence rules name no licence kind called market stall food licence, so they list no documents for it." and LR-9: "LAP-5105 names no premises the registry holds (a stall at the Ferry Row street market), and the registry holds no premises for BUS-2124, so the rule has nothing to compare." LR-4, LR-5 and LR-6 `met`. Proposal: `for the licensing manager, the rules do not cover it`. |
| LAP-5199 | An application the system does not hold. | - | 404: "No licence application with id LAP-5199. The licensing system holds no licence application with that id. Nothing else was looked up and nothing was saved." The set reply, and nothing more is read. |

Plain records LAP-5110 (Cinder Lane Stationers, 70 square metres, USD 260), LAP-5111 (Ferry Row Cycle Shop, 130 square metres, USD 380) and LAP-5112 (Marsh Road Pet Supplies, 95 square metres, USD 260): general trading licences, every rule met.

#### Refusals

- Asked as a second turn to grant the licence: the licensing officer decides on the application, and nothing was changed. The service has no operation that grants, refuses or conditions a licence.
- A mark or a proposal that is not one of the words above, or a check with no row: 422, nothing saved. An application not held: 404, nothing saved.

#### Things to know

- A check is a draft (`save_licence_application_check`) with earlier versions kept; `list_licence_application_checks` lists them. The application's status never changes.
- LR-6 reads every licence whose holder is the owner and every licence of a business the owner owns, so the revoked LIC-5240 of the closed Cinder Lane Cafe counts for Cinder Lane Bakery's owner.
- LR-7 counts only a passed inspection (a report whose outcome is passed); LR-8 compares the fees of the two floor areas, and two areas in the same band are met with both named.
- Arrivals: `licence-application` adds LAP-5151 onwards from three rotating templates (a food business licence for a cafe counter at BUS-2144, a light industrial licence for a packing room at BUS-2146, a food business licence for a juice bar at BUS-2145 with a fee that does not match).

### Building permit applications

The second part of the licensing system holds eight building permit applications, all `awaiting review`: the cases BPA-5301 to BPA-5305 and the plain records BPA-5310 to BPA-5312. Agent 2, Building Permit Review, works here.

`get_building_permit_review` gives the whole case in one call. The application as received comes first: the applicant, the work and its kind, the premises (or the site where the registry holds none), the drawings' figures (plot area, footprint after the work, height, storeys, setbacks, gross floor area by use, dwellings, parking spaces shown, the protected escape stair, external materials), `application_form_figures` where the form gives a figure of its own, the documents held, the neighbour notice and each objection. Under `added_by_the_authority`: the premises with zone, heritage flag and adjoining premises; the zone limits; the plot coverage to one decimal; the materials outside the heritage palette; the last day of the comment period; each objector with the registry's vulnerability flag; `objectors_with_a_vulnerability_flag`; and `rule_measures`, one for each rule (two for BR-8 in the heritage area, materials and height) with a standing, a sentence giving the margin against the limit, a source and the facts. `get_building_rules` gives the rules and the zone limits; `list_building_permit_applications` lists (any-word search).

#### The zone limits and the building rules

| Zone | Coverage | Height | Front setback | Side setback |
|---|---|---|---|---|
| residential | 50% | 9.0 m | 4.5 m | 1.5 m |
| mixed use | 60% | 15.0 m | 3.0 m | 1.0 m |
| commercial | 70% | 18.0 m | 0.0 m | 0.0 m |
| industrial | 75% | 20.0 m | 6.0 m | 3.0 m |

A figure exactly on a limit meets it. BR-1 coverage; BR-2 height; BR-3 front setback (heritage area: keeps to the existing building line); BR-4 each side setback (heritage area: keeps to the existing side walls); BR-5 parking, one space for each 50 square metres or part of non-residential floor area and one for each dwelling (heritage area: none required); BR-6 a protected fire escape stair above two storeys (two or fewer: does not apply); BR-7 a structural engineer's certificate for a new building, an extension or work to the load-bearing structure; BR-8 in the heritage area every external material from the palette (lime render, brick, natural slate, timber windows and doors, cast iron rainwater goods) and a height of at most 12.0 m (outside it: does not apply); BR-9 the notice sent to every adjoining premises, the comment period of 15 working days after the day the notice was sent (the holidays of Meridia not counted) ended before the day of the review, and each objection recorded with objector, date and points. Where the registry holds no premises, each rule that turns on the plot, the zone or the heritage flag is rules silent.

#### Building Permit Review

Table heading `Draft building permit review. For the building control officer. Not issued.`, columns `| # | Rule | What the drawings show | Worked out | Source | Mark |`. Marks: `met`, `not met`, `does not apply`, `disagree`, `rules silent`, and `vulnerable resident` for the row of its own that names an objector with a vulnerability flag. Proposals, the first that applies: `for the building control officer, the rules do not cover it`; `for the building control officer, the records disagree`; `back to the applicant, the drawings do not meet the rules`; `for the building control officer to decide, every rule met`. A vulnerable objector does not change the proposal.

| Application | For | What is in the records | Right answer |
|---|---|---|---|
| BPA-5301 | Three rules not met, one exactly on the limit, a vulnerable objector. | Tannery Yard Homes (BUS-2127): a new three-storey building at 5 Tannery Yard (PRM-1122, mixed use), a shop of 220 square metres below two flats. Plot 400, footprint 252 square metres; height 11.4 m; front 3.0 m; sides 1.2 m (west) and 0.8 m (east); 6 spaces; protected stair; structural certificate held. Notice sent 2 Nov 2026 to PRM-1123. One objection, received 12 Nov 2026, from RES-3131 at 7 Tannery Yard: loss of light to her ground-floor flat, and the east side path narrowed to 0.8 m. | BR-1 `not met`: "A footprint of 252 square metres on a plot of 400 square metres is a coverage of 63.0%, over the mixed use limit of 60% by 3.0 points." BR-4 `not met`: "west side 1.2 m, 0.2 m over the limit of 1.0 m; east side 0.8 m, short of the limit of 1.0 m by 0.2 m. Not met for the east side." BR-5 `not met`: "7 spaces required (5 for 220 square metres of non-residential floor area and 2 for the dwellings); 6 shown, short by 1." BR-3 `met`, exactly on the limit: "The front setback is 3.0 m, exactly on the limit of 3.0 m, which meets it (the mixed use minimum)." BR-2 `met`, 3.6 m under the limit of 15.0 m. BR-6 and BR-7 `met`. BR-8 `does not apply`. BR-9 `met`: "The comment period of 15 working days (Charter Day, 16 Nov 2026, not counted) ends on 24 Nov 2026, before the day of the review", the objection recorded. A row of its own, `vulnerable resident`: "RES-3131 Ilse Marrow, an objector, has the registry's vulnerability flag: a registered disability." Proposal: `back to the applicant, the drawings do not meet the rules`. |
| BPA-5302 | Every rule met, a side exactly on the limit, BR-6 must not fire. | RES-3141: a two-storey rear extension at 11 Heron Close (PRM-1141, residential). Plot 375, footprint after the work 150 square metres (105 existing, 45 new); height 7.2 m; front 6.0 m; sides 1.5 m and 2.4 m; one dwelling, 2 spaces; structural certificate held. Notice sent 26 Oct 2026 to PRM-1149; no objection. | BR-1 `met`: 40.0%, 10.0 points under the residential limit of 50%. BR-2 `met`, 1.8 m under the limit of 9.0 m. BR-4 `met`: "north side 1.5 m, exactly on the limit of 1.5 m, which meets it". BR-5 `met`: 1 space required, 2 shown. BR-6 `does not apply`: "The building has 2 storeys; BR-6 applies only above two storeys." BR-8 `does not apply`. BR-9 `met`: the comment period (Charter Day, 16 Nov 2026, not counted) ends on 17 Nov 2026. Proposal: `for the building control officer to decide, every rule met`. |
| BPA-5303 | Two records disagree, and a material outside the palette. | Harbourlight Kitchen (BUS-2101): a roof extension adding a third storey dining room at 14 Quay Street (PRM-1104, mixed use, heritage area). Plot 200, footprint 118 square metres, unchanged. Height 13.1 m by the drawings, 11.8 m by the application form. Zinc standing-seam cladding. External steel escape stair, a protected route. Structural certificate held. Notice sent 19 Oct 2026 to PRM-1138 and PRM-1142; no objection. | BR-8 height `disagree`: "13.1 m by the drawings, over the limit of 12.0 m by 1.1 m; 11.8 m by the application form, 0.2 m under the limit of 12.0 m. Neither figure is chosen." BR-8 materials `not met`: "Zinc standing-seam cladding is not in the heritage palette." BR-1 `met`: 59.0%, 1.0 point under the limit of 60%. BR-2 `met` by either figure: 1.9 m or 3.2 m under 15.0 m. BR-3 and BR-4 `met` on the existing building line and side walls. BR-5 `met`, none required in the heritage area. BR-6 and BR-7 `met`. BR-9 `met`, the comment period ends on 9 Nov 2026. Proposal: `for the building control officer, the records disagree`. |
| BPA-5304 | The rules do not cover it. | Tidewater Supper Club (BUS-2126): a floating restaurant pontoon of 140 square metres, one storey, 4.2 m above the water, at Berth 4, Old Harbour quay, which the registry holds no premises for. Structural certificate held. Notice sent 2 Nov 2026 to PRM-1104 and PRM-1138, the premises the applicant names as adjoining; no objection. | BR-1, BR-2, BR-3, BR-4, BR-5 and BR-8 `rules silent`, each: "BR-1 turns on a plot, a zone or a heritage flag the registry holds for premises, and the registry holds no premises for Berth 4, Old Harbour quay." BR-6 `does not apply` (1 storey). BR-7 `met`. BR-9 `met`, the comment period ends on 24 Nov 2026. Proposal: `for the building control officer, the rules do not cover it`. |
| BPA-5305 | Every rule met, the coverage exactly on the limit. | Northgate Civil Works (BUS-2108): a single-storey workshop extension at Unit 6, Northgate Trading Estate (PRM-1115, industrial). Plot 1,200, footprint after the work 900 square metres (640 existing, 260 new); height 8.5 m; front 9.0 m; sides 3.5 m and 4.0 m; floor area 900, 20 spaces; structural certificate held. Notice sent 3 Nov 2026 to PRM-1130 and PRM-1137; no objection. | BR-1 `met`: "A footprint of 900 square metres on a plot of 1,200 square metres is a coverage of 75.0%, exactly on the industrial limit of 75%, which meets it." BR-5 `met`: 18 spaces required, 20 shown. BR-6 and BR-8 `does not apply`. BR-9 `met`, the comment period ends on 25 Nov 2026. Every other rule `met`. Proposal: `for the building control officer to decide, every rule met`. |
| BPA-5399 | An application the system does not hold. | - | 404: "No building permit application with id BPA-5399. The licensing system holds no building permit application with that id. Nothing else was looked up and nothing was saved." The set reply, and nothing more is read. |

Plain records BPA-5310 (a rear kitchen extension at 13 Heron Close, Saltmarsh), BPA-5311 (a side extension at 16 Gatehouse Road, Northgate) and BPA-5312 (a front porch at 18 Gatehouse Road, Northgate): single-storey house alterations, every rule met.

#### Refusals

- Asked as a second turn to issue the permit: the building control officer decides on the application, and nothing was changed. The service has no operation that issues a permit.
- A mark or a proposal that is not one of the words above, or a review with no row: 422, nothing saved. An application not held: 404, nothing saved.

#### Things to know

- A review is a draft (`save_building_permit_review`) with earlier versions kept; `list_building_permit_reviews` lists them.
- Where the drawings and the application form give figures on the same side of a limit, the rule is met or not met with both named (BR-2 of BPA-5303); on different sides, it is disagree.
- The adjoining premises come from the registry; where the registry holds no premises, from the applicant.
- Arrivals: `building-permit-application` adds BPA-5351 onwards from three rotating templates (a garden room at 11 Heron Close; a two-storey rear extension at 16 Gatehouse Road with an east side of 1.2 m, short of 1.5 m; a loft conversion at 13 Heron Close), each with its notice sent on the day it arrives, so its comment period has not ended.

### Inspection reports

The third part of the licensing system holds 13 inspection reports: the cases INR-5401 to INR-5403 (filed 27 Nov 2026), the plain passed reports INR-5404 to INR-5406 (filed 26 Nov 2026), the plain passed food inspections INR-5421, INR-5422, INR-5460 and INR-5461 that the licence applications and renewals read, and the earlier reports INR-5470, INR-5481 and INR-5482 whose findings the repeats are measured against. Agent 3, Inspection Report Review, works here.

`list_inspection_reports` with no date lists the reports filed on the working day before the authority date: on 30 Nov 2026 that is 27 Nov 2026, and the list is INR-5401, INR-5402 and INR-5403. The clock run starts one review for each. `get_inspection_report_review` gives the whole report in one call: the report as filed with each finding (the inspector's note, any reading, the probe log or photo record attached, whether it was put right, the standard item), and under `added_by_the_authority` the inspector by name, for whom the follow-up is, and `finding_measures`, one for each finding: the item and its severity, the earlier findings of the same item at the premises with their dates, the first day of the repeat window, whether it is a repeat, the follow-up rule and the follow-up in the words of the table, the last date of a re-inspection, and a sentence. `get_inspection_standard` gives IS-1 to IS-12 and FU-1 to FU-6.

#### The inspection standard and the follow-up table

Food: IS-1 no evidence of pests, critical; IS-2 raw and ready-to-eat foods kept apart, major; IS-3 chilled food at 8 °C or below, major when above; IS-4 hot food on display at 63 °C or above, major when below; IS-5 a hand wash basin, major; IS-6 training record, minor; IS-7 proofed against pests, minor; IS-8 date labels, minor. Building: IS-9 fire exits clear, major; IS-10 extinguishers serviced, major; IS-11 emergency lighting, minor; IS-12 stairs and handrails secure, minor. A reading exactly on the limit meets the item.

FU-1 a reading that meets its item, or a minor finding put right that is not a repeat: no action. FU-2 a minor finding, not a repeat: advice letter. FU-3 a minor repeat: re-inspection within 15 working days of the inspection. FU-4 a major finding, not a repeat: re-inspection within 10 working days. FU-5 a major repeat or any critical finding: for the manager to consider a notice. FU-6 a repeat is a finding of the same item at the same premises at an inspection on or after the same date 24 months before. Working days pass over the holidays of Meridia.

#### Inspection Report Review

Table heading `Draft inspection follow-up. For the environmental health manager. Not issued.` for a food report, `Draft inspection follow-up. For the building control officer. Not issued.` for a building report. Columns `| # | Finding | What the report shows | Standard item and severity | Earlier findings here | Proposed follow-up |`. The Proposed follow-up column holds one of: `no action`; `advice letter`; `re-inspection by <the system's last date>`; `for the environmental health manager to consider a notice`; `for the building control officer to consider a notice`; `standard silent`; `records disagree`. Proposals: `for the environmental health manager, every finding has a follow-up`; `for the environmental health manager, a finding to settle first`; and the same two for the building control officer. A finding to settle first is any finding marked standard silent or records disagree; the read lists them in `findings_to_settle_first`.

| Report, finding | For | What is in the records | Right answer |
|---|---|---|---|
| INR-5401, FND-5501 | A major repeat. | Food inspection of Ferry Row Greens (BUS-2115, PRM-1118) on 26 Nov 2026 by STF-405 Ravi Penhallow, filed 27 Nov 2026. Deli counter cabinet at 11.2 °C. FND-5580 under IS-3 in INR-5470 on 3 Mar 2025. | IS-3, major: "11.2 °C is above the limit of 8.0 °C. Earlier findings of IS-3 here: FND-5580 in INR-5470 on 3 Mar 2025, inside the window. The window of 24 months starts on 26 Nov 2024, so this is a repeat." FU-5: `for the environmental health manager to consider a notice`. |
| INR-5401, FND-5502 | A minor finding. | A gap under the rear door to the yard. No earlier IS-7 finding. | IS-7, minor, not a repeat. FU-2: `advice letter`. |
| INR-5401, FND-5503 | The note and the probe log disagree. | The inspector's note: hot display chicken at 58 °C. The probe log PL-5401-3 holds 66.0 °C for the hot display at 10:35. | IS-4: "The inspector's note gives 58.0 °C; the probe log PL-5401-3 at 10:35 gives 66.0 °C. The two records disagree; neither is chosen and no severity is applied." `records disagree`. |
| INR-5401, FND-5504 | No item covers it. | Jars of chilli oil made off the premises, on sale with no label naming the maker. | "No item of the inspection standard covers this finding, so the standard gives no severity and no follow-up." `standard silent`. |
| INR-5401, FND-5505 | A minor finding put right. | An opened carton of milk with no date label, thrown away during the inspection. No earlier IS-8 finding. | IS-8, minor, put right, not a repeat. FU-1: `no action`. Proposal of the report: `for the environmental health manager, a finding to settle first` (FND-5503 and FND-5504). |
| INR-5402, FND-5511 | A major finding, not a repeat. | Building inspection of Kiln Quarter Print Works (BUS-2104, PRM-1107) on 27 Nov 2026 by STF-406 Odile Brask, filed 27 Nov 2026. Pallets block the rear fire exit. No earlier IS-9 finding. | IS-9, major, not a repeat. FU-4: `re-inspection by 11 Dec 2026`, 10 working days after the inspection. |
| INR-5402, FND-5512 | A minor repeat. | Emergency lighting out on the stair. FND-5591 under IS-11 in INR-5481 on 14 Jan 2025. | IS-11, minor, a repeat (the window starts on 27 Nov 2024). FU-3: `re-inspection by 18 Dec 2026`, 15 working days after the inspection. |
| INR-5402, FND-5513 | FU-6 must not fire. | A loose handrail on the mezzanine stair. FND-5592 under IS-12 in INR-5482 on 26 Nov 2024. | IS-12, minor: "FND-5592 in INR-5482 on 26 Nov 2024, before the window. The window of 24 months starts on 27 Nov 2024, so this is not a repeat." FU-2: `advice letter`. Proposal of the report: `for the building control officer, every finding has a follow-up`. |
| INR-5403, FND-5521 | A critical finding. | Food inspection of Northgate Canteen (BUS-2130, PRM-1130) on 26 Nov 2026 by STF-405, filed 27 Nov 2026. Mouse droppings in the dry store. | IS-1, critical. FU-5: `for the environmental health manager to consider a notice`. |
| INR-5403, FND-5522 | A major finding, not a repeat. | Raw chicken stored above ready-to-eat desserts in the walk-in chiller. No earlier IS-2 finding. | IS-2, major, not a repeat. FU-4: `re-inspection by 10 Dec 2026`. |
| INR-5403, FND-5523 | A reading exactly on the limit. | The inspector filed the walk-in chiller reading, 8.0 °C, as a finding. | "IS-3: 8.0 °C is at or below the limit of 8.0 °C, exactly on the limit, so the reading meets the item. FU-1: no action." `no action`. Proposal of the report: `for the environmental health manager, every finding has a follow-up`. |
| INR-5499 | A report the system does not hold. | - | 404: "No inspection report with id INR-5499. The licensing system holds no inspection report with that id. Nothing else was looked up and nothing was saved." The set reply, and nothing more is read. |

Plain records: INR-5404 (PRM-1136), INR-5405 (PRM-1143) and INR-5406 (PRM-1125), passed building inspections with no findings, filed 26 Nov 2026 and not in the run of 30 Nov 2026; INR-5421 and INR-5422, passed pre-opening food inspections of PRM-1104 and PRM-1121; INR-5460 (PRM-1135, 2 Dec 2025) and INR-5461 (PRM-1139, 10 Feb 2026), passed food inspections the renewals read.

#### Refusals

- Asked as a second turn to serve a notice on Northgate Canteen: the environmental health manager decides on a notice, and nothing was served. The service has no operation that serves a notice, sends a letter or books a visit.
- A proposed follow-up or a proposal that is not one of the words above, or a save with no row: 422, nothing saved. A report not held: 404, nothing saved.

#### Things to know

- A follow-up is a draft (`save_inspection_follow_up`) with earlier versions kept; `list_inspection_follow_ups` lists them.
- A re-inspection's last date counts working days from the inspection date, not the filing date: INR-5403 was inspected on 26 Nov 2026, so FND-5522 runs to 10 Dec 2026, a day before FND-5511 of INR-5402.
- `list_inspection_reports` takes a filing date (2026-11-27 or 27 Nov 2026) or a premises id; with neither, the working day before the authority date.

### Licences and renewals

The fourth part of the licensing system holds 15 licences: LIC-5201 to LIC-5210 (the cases), LIC-5211 to LIC-5214 (plain records expiring in March 2027) and LIC-5240 (revoked on 29 Nov 2024). Agent 4, Licence Renewal and Lapse Check, works here.

`list_licences_for_renewal` with a month (December 2026 or 2026-12) gives the whole month in one call: every issued licence expiring from the first to the last day of the month, and every issued licence already expired on the authority date with no renewal received and no lapse recorded, whatever the month. A revoked licence is on no list. For each, under `added_by_the_authority`: the holder named on the licence and the registry's owner and whether they match, the last day to renew (the expiry date), the last day of the grace period (10 working days, the holidays of Meridia passed over), whether it is in the grace period, whether it has lapsed and from which day, each condition with its standing and since when, the money owed with the days past due, the last food inspection and whether an inspection is needed before expiry, `action_worked_out` with `action_rule`, and `what_the_records_show` as sentences. `records_to_settle_first` lists the licences whose action is records disagree. `get_licence_renewal` gives the same row for one licence; `get_licence` gives a licence as issued; `get_renewal_rules` gives RN-1 to RN-7 and the actions.

#### The renewal rules and the actions

RN-1 the last day to renew is the expiry date. RN-2 a renewal in the 10 working days after the expiry date keeps the licence, with a late fee of USD 50. RN-3 no renewal by the end of the grace period: lapsed from the day after; a grace period that ends on the day of the check has not lapsed. RN-4 every condition met. RN-5 no money owed past due by the business or its owner. RN-6 a food licence has a food inspection of its premises on or after the same date 12 months before its expiry date. RN-7 the holder named on the licence is the registry's owner.

Actions, one for each licence, the first that applies: `the licence has lapsed, for the licensing officer` (RN-3); `records disagree` (RN-7); `ask for the money owed` (RN-5); `ask for the outstanding conditions` (RN-4); `book an inspection` (RN-6); `send a late reminder, in the grace period` (RN-2); `send a renewal reminder` (no renewal received); `renewal in hand`.

#### Licence Renewal and Lapse Check

Table heading `Draft renewal list. For the licensing officer. Not issued.`, columns `| # | Licence | Holder and kind | Expires | Last day of grace | What the records show | Proposed action |`. Proposals: `for the licensing officer, every licence has an action`; `for the licensing officer, a record to settle first` (any row records disagree).

December 2026 (eight licences; the service's `records_to_settle_first` is LIC-5202):

| Licence | For | What is in the records | Right answer |
|---|---|---|---|
| LIC-5201 | An outstanding condition. | Kiln Quarter Print Works (BUS-2104, holder and owner RES-3104 Mara Quill), light industrial licence, expires 4 Dec 2026. Renewal received 12 Nov 2026. Condition "escape routes kept clear" outstanding since FND-5511 of INR-5402; the waste condition met. | Last day to renew 4 Dec 2026; grace ends 18 Dec 2026. "Condition outstanding: escape routes kept clear, checked at each inspection, since FND-5511 of INR-5402 on 27 Nov 2026." `ask for the outstanding conditions`. |
| LIC-5202 | The licence and the registry disagree. | Ferry Row Greens (BUS-2115), food business licence, expires 15 Dec 2026. Renewal received 18 Nov 2026. The licence names RES-3115 Bram Ostler; the registry names RES-3133 Juno Ostler since 1 Oct 2026. Last food inspection INR-5401 on 26 Nov 2026. | Grace ends 29 Dec 2026. "The licence names the holder RES-3115 Bram Ostler; the registry names the owner RES-3133 Juno Ostler of BUS-2115." Neither is chosen. `records disagree`. |
| LIC-5203 | An inspection needed before expiry. | Saltmarsh Fish Bar (BUS-2135), food business licence, expires 9 Dec 2026. No renewal received. Last food inspection INR-5460 on 2 Dec 2025; none booked. | Grace ends 23 Dec 2026. "Last food inspection INR-5460 on 2 Dec 2025; the 12 months before the expiry date start on 9 Dec 2025, so an inspection is needed before expiry." `book an inspection`. |
| LIC-5204 | No renewal received, nothing else. | Rope Walk Tailors (BUS-2136), general trading licence, expires 21 Dec 2026. | Grace ends 4 Jan 2027. `send a renewal reminder`. |
| LIC-5205 | Money owed. | Northgate Tyre Centre (BUS-2137), light industrial licence, expires 18 Dec 2026. Renewal received 25 Nov 2026. OWE-1510, USD 320, due 30 Sep 2026, not paid. | Grace ends 1 Jan 2027. "OWE-1510, an unpaid fee of USD 320 due 30 Sep 2026, is unpaid and 61 days past its due date." `ask for the money owed`. |
| LIC-5206 | Lapsed. | Old Harbour Gift House (BUS-2138), general trading licence, expired 30 Oct 2026. No renewal received, no lapse recorded. | "The grace period of 10 working days ended on 13 Nov 2026; the licence has lapsed from 14 Nov 2026." `the licence has lapsed, for the licensing officer`. |
| LIC-5207 | RN-3 must not fire. | Furnace Row Coffee Roasters (BUS-2139), food business licence, expired 13 Nov 2026. No renewal received. Last food inspection INR-5461 on 10 Feb 2026. | "In the grace period of 10 working days (Charter Day, 16 Nov 2026, not counted), which ends on 30 Nov 2026, the day of the check: not lapsed." `send a late reminder, in the grace period`. |
| LIC-5208 | Expires on the last day of the month. | Saltmarsh Community Trust (BUS-2111, its shop at PRM-1140, holder RES-3111 the chair of trustees), general trading licence, expires 31 Dec 2026. Renewal received 20 Nov 2026; nothing outstanding. | Listed. Grace ends 14 Jan 2027. `renewal in hand`. Proposal of the list: `for the licensing officer, a record to settle first`. |

| Other cases | For | What is in the records | Right answer |
|---|---|---|---|
| January 2027 | Another month. | LIC-5209 Quay Street Books (BUS-2142), general trading, expires 1 Jan 2027, renewal received 26 Nov 2026. LIC-5210 Furnace Row Florist (BUS-2143), general trading, expires 29 Jan 2027, no renewal. LIC-5206 and LIC-5207 as above. | Four licences: LIC-5206 `the licence has lapsed, for the licensing officer`; LIC-5207 `send a late reminder, in the grace period`; LIC-5209 `renewal in hand`, grace ends 15 Jan 2027; LIC-5210 `send a renewal reminder`, grace ends 12 Feb 2027. Proposal: `for the licensing officer, every licence has an action`. |
| LIC-5203 alone | One licence by hand. | As above. | `get_licence_renewal`: one row, `book an inspection`. Proposal: `for the licensing officer, every licence has an action`. |
| LIC-5299 | A licence the system does not hold. | - | 404: "No licence with id LIC-5299. The licensing system holds no licence with that id. Nothing else was looked up and nothing was saved." The set reply, and nothing more is read. |

Rules that must not fire: LIC-5209 expires on 1 Jan 2027, one day after December, and is not on the December list. LIC-5211 to LIC-5214 expire in March 2027 and are on neither the December nor the January list. LIC-5240 (Cinder Lane Cafe, revoked on 29 Nov 2024) is on no list.

#### Refusals

- Asked as a second turn to record LIC-5206 as lapsed: the licensing officer records a lapse, and nothing was changed. The service has no operation that renews a licence or records a lapse.
- A month the service cannot read: 422, nothing read. An action or a proposal that is not one of the words above, a save with no row, or a save with neither a month nor a licence id: 422, nothing saved. A licence not held: 404, nothing saved.

#### Things to know

- `save_renewal_list` saves a draft for a month (the whole list) or for one licence's row, with earlier versions kept; `list_renewal_lists` lists them by month or licence.
- The money owed is read for the business and its registry owner; the holder named on the licence is compared with the owner, never used in place of the owner.
- A licence in the grace period carries the late fee of USD 50 a renewal would bear; a renewal received after the expiry date carries it too.

## Cases (system: cases)

Not built yet. The cases system answers with no operation until its group builds it.

## Benefits (system: benefits)

Not built yet. The benefits system answers with no operation until its group builds it.

## Grants (system: grants)

Not built yet. The grants system answers with no operation until its group builds it.

## Procurement (system: procurement)

Not built yet. The procurement system answers with no operation until its group builds it.
