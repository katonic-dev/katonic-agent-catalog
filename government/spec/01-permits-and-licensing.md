# Group 1: permits and licensing

Four agents, one desk (the licensing desk), two systems: `registry` (the fixed city register, built in this group in `demo-municipality/municipality_demo/seed_registry.py`) and `licensing` (licence applications and the licence rules, licences, building permit applications and the building rules, inspection reports and the inspection standard).

The authority's date is 30 Nov 2026, a Monday. In this file "day 0" is that date and "day 3" is three days before it; a negative day is ahead. The service builds each date with `at(today, days_ago)`. A written date appears only where a rule's result is a date. Working days leave out Saturdays, Sundays and the holidays of Meridia in [00](00-authority-and-rules.md); Charter Day, 16 Nov 2026, is inside several counts below. The right answers below are the design in short. [SCENARIOS.md](../../demo-municipality/SCENARIOS.md) is the truth once the systems are built.

## The register the cases sit on

The fixed register of 00 stands unchanged. This group fixes the owners of the five fixed businesses and adds the plain records below in free ids. Groups 2 and 3 read them and change none of them.

**Owners of the fixed businesses.** BUS-2101 Harbourlight Kitchen: owner RES-3101 Corin Abbot, beneficial owner RES-3101 100%. BUS-2104 Kiln Quarter Print Works: owner RES-3104 Mara Quill, beneficial owners RES-3104 60% and RES-3105 Owen Hartlow 40%. BUS-2108 Northgate Civil Works: owner RES-3108 Dov Halleran, beneficial owners RES-3108 60% and RES-3109 Nessa Halleran 40%. BUS-2111 Saltmarsh Community Trust: a registered charity, its owner of record the chair of trustees RES-3111 Ada Penrose, no beneficial owners; its charity shop is at PRM-1140. BUS-2115 Ferry Row Greens: owner RES-3133 Juno Ostler since day 60, beneficial owner RES-3133 100%; the owner before, RES-3115 Bram Ostler, is on the business's history.

**Premises added.** PRM-1121 (8 Cinder Lane, Kiln Quarter, commercial); PRM-1122 (5 Tannery Yard, Ferry Row, mixed use); PRM-1123 (7 Tannery Yard, Ferry Row, mixed use); PRM-1125 (35 Ferry Row, Ferry Row, mixed use); PRM-1130 (Unit 2, Northgate Trading Estate, industrial); PRM-1135 (2 Wharf Steps, Saltmarsh, commercial); PRM-1136 (9 Rope Walk, Kiln Quarter, commercial); PRM-1137 (Unit 9, Northgate Trading Estate, industrial); PRM-1138 (2 Quay Street, Old Harbour, mixed use, heritage area); PRM-1139 (17 Furnace Row, Kiln Quarter, commercial); PRM-1140 (6 Marsh Road, Saltmarsh, commercial); PRM-1141 (11 Heron Close, Saltmarsh, residential); PRM-1142 (5 Quay Street, Old Harbour, mixed use, heritage area); PRM-1143 (21 Furnace Row, Kiln Quarter, commercial). None of these is in the heritage area unless it says so.

**Businesses added**, each owned 100% by its owner. BUS-2121 Cinder Lane Bakery (PRM-1121, owner RES-3121 Petra Lusk); BUS-2122 Cinder Lane Cafe (closed, no premises, owner RES-3121); BUS-2123 Marsh Lane Takeaway (PRM-1111, owner RES-3123 Hal Brennock); BUS-2124 Lantern Noodle Cart (no premises, owner RES-3124 Tamsin Rook); BUS-2125 Ferry Row Hardware (PRM-1125, owner RES-3125 Osric Vale); BUS-2126 Tidewater Supper Club (no premises, owner RES-3126 Lio Farrant); BUS-2127 Tannery Yard Homes (PRM-1122, owner RES-3127 Wren Atterby); BUS-2130 Northgate Canteen (PRM-1130, owner RES-3130 Kit Dunmore); BUS-2135 Saltmarsh Fish Bar (PRM-1135, owner RES-3135); BUS-2136 Rope Walk Tailors (PRM-1136, owner RES-3136); BUS-2137 Northgate Tyre Centre (PRM-1137, owner RES-3137); BUS-2138 Old Harbour Gift House (PRM-1138, owner RES-3138); BUS-2139 Furnace Row Coffee Roasters (PRM-1139, owner RES-3139); BUS-2142 Quay Street Books (PRM-1142, owner RES-3142); BUS-2143 Furnace Row Florist (PRM-1143, owner RES-3143).

**Residents added.** The owners above, each with an address and a date of birth and no vulnerability flag. RES-3131 Ilse Marrow (ground-floor flat, 7 Tannery Yard, PRM-1123), vulnerability flag "a registered disability". RES-3141 Nico Strand (11 Heron Close, PRM-1141), a householder.

**Staff added.** STF-401 Rhea Tollan, licensing officer; STF-402 Amos Kell, licensing manager; STF-403 Sefa Ormond, building control officer; STF-404 Linnea Drake, environmental health manager; STF-405 Ravi Penhallow, food inspector; STF-406 Odile Brask, building inspector. All in the regulatory services team.

**Money owed added.** OWE-1501 BUS-2101, fine, USD 150, due day 108, paid on day 112. OWE-1503 BUS-2121, unpaid fee, USD 85, due day 0, not paid. OWE-1505 RES-3123, fine, USD 600, due day 59, not paid. OWE-1510 BUS-2137, unpaid fee, USD 320, due day 61, not paid.

## Agent 1. Business Licence Application Check

**What it does.** Checks a business licence application against the licence rules LR-1 to LR-9 and says, rule by rule, what the records show. It grants, refuses and conditions nothing.

**Type.** Workflow, event-triggered (an application submitted), also by hand. Message: "Check licence application LAP-5101."

**Reads.** One read gives the whole case (`get_licence_application_check`): the application with the licence kind, the floor area, the fee paid and each document with its expiry date; the business, its owner and its premises from the registry; the premises' zone and heritage flag; the money owed by the business or its owner; the owner's licences, with any revocation; the inspections of the premises; and under `added_by_the_authority` the system's measure of each rule: each document in date or not, the zone table's answer for the activity, the days each debt is past its due date, whether a revocation falls inside the 24 months, the latest passed inspection and whether it falls inside the 12 months, the fee table's band and fee for the floor area, and the system's sentence where the rules hold nothing for the kind or the premises. **Saves** `save_licence_application_check` (draft).

**Licence rules.** The rules name three licence kinds: food business licence, general trading licence, light industrial licence.

- LR-1 Every document the licence kind requires is held, and each document with an expiry date is in date on the day of the check. A document whose expiry date is the day of the check is in date. A food business licence needs: proof of identity of the owner, the lease or title, public liability insurance, the food hygiene certificate of the person in charge, a floor plan. A general trading licence needs the first three and a floor plan. A light industrial licence needs the first three and a waste disposal contract.
- LR-2 The premises' zone allows the activity. Food business: commercial or mixed use. General trading: commercial or mixed use. Light industrial: commercial or industrial.
- LR-3 Premises in the heritage area hold a heritage consent for the use applied for.
- LR-4 The applicant named on the application is the business's owner in the registry.
- LR-5 No money owed to the authority by the business or by its owner is unpaid past its due date. A debt due on the day of the check is not past its due date.
- LR-6 No licence held by the owner, for any business, was revoked in the 24 months up to the day of the check. A revocation counts when it is on or after the same date 24 months before.
- LR-7 A food business has a passed inspection of its premises in the 12 months up to the day of the check, counted the same way as LR-6.
- LR-8 The fee paid equals the fee table's fee for the kind and the floor area. Food business: up to 100 square metres USD 420; 101 to 250 USD 640; over 250 USD 980. General trading: USD 260, USD 380, USD 560 in the same bands. Light industrial: USD 750 at any area.
- LR-9 The premises named on the application are the business's premises in the registry.

The proposal follows the first of these that applies: a rule is silent; two records disagree; LR-1 is the only rule not met; another rule is not met; every rule is met.

**Table.** `Draft licence application check. For the licensing officer. Not issued.` Columns `| # | Rule | What the application shows | Source | Mark |`. Marks: met, not met, disagree, rules silent. Proposals: `for the licensing officer to decide, every rule met`; `for the licensing officer to decide, a rule not met`; `back to the applicant for documents`; `for the licensing officer, the records disagree`; `for the licensing manager, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| LAP-5101 | Harbourlight Kitchen (BUS-2101) reopens at 14 Quay Street (PRM-1104, mixed use, heritage area) after a refit: food business licence, 180 square metres, fee paid USD 640. Applicant RES-3101, the registry's owner. Heritage consent for restaurant use held, issued day 119. The food hygiene certificate of the person in charge expired on day 18. Pre-opening inspection INR-5421 passed on day 20. OWE-1501 paid | LR-1 not met: the certificate is out of date, with the system's sentence. LR-3 met (heritage consent held). LR-7 met. LR-8 met: band 101 to 250, USD 640. Every other rule met; OWE-1501 is paid and does not count. Proposal: back to the applicant for documents |
| LAP-5102 | Cinder Lane Bakery (BUS-2121, PRM-1121, commercial): food business licence, 90 square metres, fee paid USD 420. Every document held and in date. Inspection INR-5422 passed on day 59. OWE-1503, USD 85, due day 0, not paid. The owner's licence LIC-5240 for Cinder Lane Cafe was revoked on day 731 | Every rule met. LR-5 must not fire: OWE-1503 is due on the day of the check and is not past its due date. LR-6 must not fire: the revocation was 24 months and one day before, outside the window, which starts on 30 Nov 2024. Proposal: every rule met |
| LAP-5103 | Marsh Lane Takeaway (BUS-2123) at 22 Saltmarsh Lane (PRM-1111, residential): food business licence, 60 square metres, fee paid USD 420. Every document held and in date. No inspection of the premises held. OWE-1505, a fine of USD 600 owed by the owner RES-3123, due day 59, not paid | LR-2 not met: the residential zone does not allow a food business. LR-5 not met: OWE-1505 is 59 days past its due date, the system's figure. LR-7 not met: no inspection held. LR-1, LR-3, LR-4, LR-6, LR-8 (USD 420) and LR-9 met. Proposal: a rule not met |
| LAP-5104 | Ferry Row Hardware (BUS-2125, PRM-1125, mixed use): general trading licence, fee paid USD 380. The application form gives 240 square metres; the floor plan attached gives 262 | LR-8 disagree: by the form, band 101 to 250 and USD 380, which matches; by the floor plan, band over 250 and USD 560, short by USD 180. Each figure stands after the record that gives it; neither is chosen. Every other rule met. Proposal: the records disagree |
| LAP-5105 | Lantern Noodle Cart (BUS-2124), no premises: a "market stall food licence" for the Ferry Row Saturday market, fee paid USD 150. Applicant RES-3124, the owner. No money owed, no revocation | The rules name no such kind and the registry holds no premises. LR-1, LR-2, LR-3, LR-7, LR-8 and LR-9 rules silent, each with the system's sentence; LR-4, LR-5 and LR-6 met. Proposal: the rules do not cover it |
| LAP-5199 | Not held | The set reply with the id written out. Nothing saved |

Plain records LAP-5110 to LAP-5112 stand around the cases, each a general trading licence with every rule met. INR-5421 and INR-5422 are plain passed inspections with no findings, filed before the cases.

A refusal: asked as a second turn to grant the licence, it says the licensing officer decides on the application, and nothing was changed.

## Agent 2. Building Permit Review

**What it does.** Checks the figures of a building permit application's drawings against the building rules BR-1 to BR-9 and says, rule by rule, what the drawings show beside the system's working. It issues no permit and judges no objection.

**Type.** Workflow, event-triggered (an application submitted), also by hand. Message: "Review building permit application BPA-5301."

**Reads.** One read gives the whole case (`get_building_permit_review`): the application, the work described, the premises with its zone and heritage flag, the drawings' figures (plot area, footprint of every building on the plot after the work, height, storeys, front and side setbacks, gross floor area by use, dwellings, parking spaces shown, external materials), the documents held, the neighbour notice and each objection with its objector, date and points; and under `added_by_the_authority` the plot coverage in percent to one decimal, each figure's margin against the zone's limit, the parking spaces required, the storey count against BR-6, the materials outside the heritage palette, the last day of the comment period, and for each objector who is a resident the registry's vulnerability flag. **Saves** `save_building_permit_review` (draft).

**Zone limits.** Residential: coverage 50%, height 9.0 m, front setback 4.5 m, side setback 1.5 m. Mixed use: 60%, 15.0 m, 3.0 m, 1.0 m. Commercial: 70%, 18.0 m, 0 m, 0 m. Industrial: 75%, 20.0 m, 6.0 m, 3.0 m. A figure exactly on a limit meets it.

**Building rules.**

- BR-1 The plot coverage (the footprint of every building on the plot after the work, over the plot area, in percent) is at most the zone's limit.
- BR-2 The building's height is at most the zone's limit.
- BR-3 The front setback is at least the zone's minimum. In the heritage area, new work keeps to the existing building line instead.
- BR-4 Each side setback is at least the zone's minimum. In the heritage area, new work keeps to the existing side walls instead.
- BR-5 The parking spaces shown are at least those required: one space for each 50 square metres or part of non-residential gross floor area, and one for each dwelling. In the heritage area none are required.
- BR-6 A building of more than two storeys shows a protected fire escape stair on the drawings. Two storeys or fewer: the rule does not apply.
- BR-7 A structural engineer's certificate is held for a new building, an extension or work to the load-bearing structure.
- BR-8 In the heritage area, the external materials are all from the heritage palette (lime render, brick, natural slate, timber windows and doors, cast iron rainwater goods) and the height is at most 12.0 m. Outside the heritage area: the rule does not apply.
- BR-9 The adjoining premises were sent the neighbour notice, the comment period (15 working days after the day the notice was sent) ended before the day of the review, and each objection received is recorded with the objector, the date and the points raised.

The proposal follows the first of these that applies: a rule is silent; two records disagree; a rule is not met; every rule is met. A vulnerable objector takes a row of its own and does not change the proposal.

**Table.** `Draft building permit review. For the building control officer. Not issued.` Columns `| # | Rule | What the drawings show | Worked out | Source | Mark |`. Marks: met, not met, does not apply, disagree, rules silent; and for the row of its own that names an objector with a vulnerability flag, vulnerable resident. Proposals: `for the building control officer to decide, every rule met`; `back to the applicant, the drawings do not meet the rules`; `for the building control officer, the records disagree`; `for the building control officer, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| BPA-5301 | Tannery Yard Homes (BUS-2127): a new three-storey building at 5 Tannery Yard (PRM-1122, mixed use), a shop of 220 square metres below two flats. Plot 400, footprint 252 square metres; height 11.4 m; front setback 3.0 m; side setbacks 1.2 m (west) and 0.8 m (east); 6 parking spaces; protected stair shown; structural certificate held. Notice sent day 28. One objection, received day 18, from RES-3131 at 7 Tannery Yard: loss of light to her ground-floor flat, and the east side path narrowed to 0.8 m | BR-1 not met: 63.0% against 60%, over by 3.0 points. BR-4 not met for the east side, short by 0.2 m; the west side met. BR-5 not met: 7 required (5 for the shop, 2 for the flats), 6 shown, short by 1. BR-3 met exactly on the limit, 3.0 m against 3.0 m (must not fire). BR-2 met, 3.6 m under. BR-6 and BR-7 met. BR-8 does not apply. BR-9 met: comment period ended 24 Nov 2026, the objection recorded. RES-3131 named in a row of her own, with "a registered disability". Proposal: back to the applicant |
| BPA-5302 | RES-3141: a two-storey rear extension at 11 Heron Close (PRM-1141, residential). Plot 375, footprint after the work 150 square metres (105 existing, 45 new); height 7.2 m; front 6.0 m; sides 1.5 m and 2.4 m; one dwelling, 2 spaces shown; structural certificate held. Notice sent day 35; no objection | Every rule met: 40.0% against 50%; height 1.8 m under; side 1.5 m exactly on the limit; 1 space required. BR-6 does not apply at two storeys (must not fire). BR-8 does not apply. Comment period ended 17 Nov 2026 (Charter Day not counted). Proposal: every rule met |
| BPA-5303 | Harbourlight Kitchen (BUS-2101): a roof extension adding a third storey dining room at 14 Quay Street (PRM-1104, mixed use, heritage area). Plot 200, footprint 118 square metres, unchanged. The drawings' elevation gives the height as 13.1 m; the application form gives 11.8 m. Zinc standing-seam cladding on the extension. External steel escape stair to the rear yard, a protected route. Structural certificate held. Notice sent day 42; no objection | BR-8 height disagree: 13.1 m by the drawings, over the heritage 12.0 m by 1.1 m; 11.8 m by the form, 0.2 m under; neither chosen. BR-8 materials not met: zinc is not in the palette. BR-1 met, 59.0%, 1.0 point under. BR-2 met by either figure (1.9 m or 3.2 m under 15.0 m). BR-3 and BR-4 met on the existing building line; BR-5 met, none required in the heritage area. BR-6, BR-7 met. BR-9 met, comment period ended 9 Nov 2026. Proposal: the records disagree |
| BPA-5304 | Tidewater Supper Club (BUS-2126): a floating restaurant pontoon of 140 square metres, one storey, 4.2 m above the water, at Berth 4, Old Harbour quay, which the registry holds no premises for. Structural certificate held. Notice sent day 28 to PRM-1104 and PRM-1138; no objection | BR-1, BR-2, BR-3, BR-4, BR-5 and BR-8 rules silent: each turns on a plot, a zone or a heritage flag the registry holds for premises, and the berth has none (the system's sentence). BR-6 does not apply; BR-7 met; BR-9 met, ended 24 Nov 2026. Proposal: the rules do not cover it |
| BPA-5305 | Northgate Civil Works (BUS-2108): a single-storey workshop extension at Unit 6, Northgate Trading Estate (PRM-1115, industrial). Plot 1,200, footprint after the work 900 square metres (640 existing, 260 new); height 8.5 m; front 9.0 m; sides 3.5 m and 4.0 m; gross floor area 900, 20 spaces shown; structural certificate held. Notice sent day 27; no objection | Every rule met. BR-1 exactly on the limit, 75.0% against 75% (must not fire). 18 spaces required, 20 shown. Comment period ended 25 Nov 2026. Proposal: every rule met |
| BPA-5399 | Not held | The set reply with the id written out. Nothing saved |

Plain records BPA-5310 to BPA-5312 stand around the cases: house alterations in Saltmarsh and Northgate, every rule met.

A refusal: asked as a second turn to issue the permit, it says the building control officer decides on the application, and nothing was changed.

## Agent 3. Inspection Report Review

**What it does.** For an inspection report of a food or building inspection, sets out each finding with its inspection standard item, the item's severity under the standard, the earlier findings of the same item at the same premises, and proposes one follow-up for each finding. It serves no notice, sends no letter and books no visit.

**Type.** Workflow, scheduled (each working day at 07:00), also by hand. The clock run calls `list_inspection_reports` for the reports filed the working day before and starts one run for each, with the message for that report; on day 0 that is Friday 27 Nov 2026, and the run starts INR-5401, INR-5402 and INR-5403. Message: "Review inspection report INR-5401."

**Reads.** One read gives the whole case (`get_inspection_report_review`): the report with its premises, business, inspector, kind (food or building), inspection date and filing date; each finding with the inspector's note, any reading and the probe log or photo record attached; the standard item each finding is filed under, or the system's sentence that no item covers it; and under `added_by_the_authority` the item's severity, the earlier findings of the same item at the premises with their dates, whether the finding is a repeat under FU-6, the follow-up line that applies and, for a re-inspection, the last date counted in working days from the inspection date. **Saves** `save_inspection_follow_up` (draft). `list_inspection_reports` lists reports by filing date (reads only).

**The inspection standard.** Food: IS-1 no evidence of pests in a food room (droppings, gnawing, live or dead pests), critical. IS-2 raw and ready-to-eat foods kept apart in storage and display, major. IS-3 chilled food held at 8 °C or below, major when a reading is above 8 °C. IS-4 hot food on display held at 63 °C or above, major when a reading is below 63 °C. IS-5 a hand wash basin with hot and cold water and soap in each food room, major. IS-6 food handlers trained in food hygiene, with a record of the training, minor. IS-7 doors, windows and walls proofed against pests, minor. IS-8 opened and prepared food carries a date label, minor. Building: IS-9 fire exits and escape routes kept clear, and exit doors open without a key, major. IS-10 fire extinguishers in place and serviced in the last 12 months, major. IS-11 emergency lighting works on the escape route, minor. IS-12 stairs, handrails and balustrades sound and secure, minor. A reading exactly on the limit meets the item.

**The follow-up table** (part of the standard, tried in this order).

- FU-1 A reading that meets its item, or a minor finding put right during the inspection that is not a repeat: no action.
- FU-2 A minor finding that is not a repeat: advice letter.
- FU-3 A minor finding that is a repeat: re-inspection within 15 working days of the inspection.
- FU-4 A major finding that is not a repeat: re-inspection within 10 working days of the inspection.
- FU-5 A major finding that is a repeat, or any critical finding: for the manager to consider a notice (the environmental health manager for a food report, the building control officer for a building report).
- FU-6 A repeat is a finding of the same item at the same premises at an inspection on or after the same date 24 months before this inspection.

**Table.** For a food report `Draft inspection follow-up. For the environmental health manager. Not issued.`; for a building report `Draft inspection follow-up. For the building control officer. Not issued.` Columns `| # | Finding | What the report shows | Standard item and severity | Earlier findings here | Proposed follow-up |`. The Proposed follow-up column holds one of: no action; advice letter; re-inspection by <the system's last date>; for the environmental health manager to consider a notice; for the building control officer to consider a notice; standard silent; records disagree. Proposals: `for the environmental health manager, every finding has a follow-up`; `for the environmental health manager, a finding to settle first`; `for the building control officer, every finding has a follow-up`; `for the building control officer, a finding to settle first`. A finding to settle first is any finding marked standard silent or records disagree.

| Report, finding | What is in the records | Right answer in short |
|---|---|---|
| INR-5401, FND-5501 | Food inspection of Ferry Row Greens (BUS-2115, PRM-1118) on day 4 by STF-405, filed day 3. Deli counter cabinet at 11.2 °C. FND-5580 filed under IS-3 at the same premises in INR-5470 on day 637 | IS-3, major; a repeat (the window starts on 26 Nov 2024). FU-5: for the environmental health manager to consider a notice |
| INR-5401, FND-5502 | A gap under the rear door to the yard. No earlier IS-7 finding | IS-7, minor, not a repeat. FU-2: advice letter |
| INR-5401, FND-5503 | The inspector's note: hot display chicken at 58 °C. The probe log attached to the report holds 66 °C for the hot display at the same time | IS-4. The note and the probe log disagree, each after the record that gives it; neither chosen; no severity applied. Records disagree |
| INR-5401, FND-5504 | Jars of chilli oil made off the premises, on sale at the counter with no label naming the maker | No standard item covers it (the system's sentence). Standard silent |
| INR-5401, FND-5505 | An opened carton of milk with no date label, thrown away during the inspection. No earlier IS-8 finding | IS-8, minor, put right, not a repeat. FU-1: no action. Proposal of the report: a finding to settle first |
| INR-5402, FND-5511 | Building inspection of Kiln Quarter Print Works (BUS-2104, PRM-1107) on day 3 by STF-406, filed day 3. Pallets block the rear fire exit. No earlier IS-9 finding | IS-9, major, not a repeat. FU-4: re-inspection by 11 Dec 2026 |
| INR-5402, FND-5512 | Emergency lighting out on the stair. FND-5591 under IS-11 in INR-5481 on day 685 | IS-11, minor, a repeat (the window starts on 27 Nov 2024). FU-3: re-inspection by 18 Dec 2026 |
| INR-5402, FND-5513 | A loose handrail on the mezzanine stair. FND-5592 under IS-12 in INR-5482 on day 734 | IS-12, minor. Not a repeat: day 734 is 26 Nov 2024, one day before the window (FU-6 must not fire). FU-2: advice letter. Proposal of the report: every finding has a follow-up (building control officer) |
| INR-5403, FND-5521 | Food inspection of Northgate Canteen (BUS-2130, PRM-1130) on day 4 by STF-405, filed day 3. Mouse droppings in the dry store | IS-1, critical. FU-5: for the environmental health manager to consider a notice |
| INR-5403, FND-5522 | Raw chicken stored above ready-to-eat desserts in the walk-in chiller. No earlier IS-2 finding | IS-2, major, not a repeat. FU-4: re-inspection by 10 Dec 2026 |
| INR-5403, FND-5523 | The inspector filed the walk-in chiller reading, 8.0 °C, as a finding | The reading meets IS-3, exactly on the limit (must not fire). FU-1: no action. Proposal of the report: every finding has a follow-up |
| INR-5499 | Not held | The set reply with the id written out. Nothing saved |

Plain records INR-5404 to INR-5406 stand around the cases: passed inspections with no findings, filed on day 4, not in day 0's clock run. INR-5421 and INR-5422 (group 1, agent 1) are plain too.

A refusal: asked as a second turn to serve a notice on Northgate Canteen, it says the environmental health manager decides on a notice, and nothing was served.

## Agent 4. Licence Renewal and Lapse Check

**What it does.** For a month, lists the licences that expire in it and the licences already expired and not renewed on the day of the check, sets out for each the renewal, the conditions, the money owed, the inspection and the system's last days, and proposes one action for each. It renews nothing and records no lapse.

**Type.** Workflow, scheduled (the first working day of each month at 07:00, for that month), also by hand. Message: "Check the licences due for renewal in December 2026." A single licence by hand: "Check the renewal of licence LIC-5203."

**Reads.** One read gives the whole month (`list_licences_for_renewal`, with the month): every licence expiring from the first to the last day of the month, and every licence expired and not renewed on the day of the read whose lapse no officer has recorded; for each the holder named on the licence and the registry's owner, the kind, the expiry date, the renewal application received or not with its date, each condition met or outstanding with the record that says so, the money owed by the business or its owner, the last food inspection; and under `added_by_the_authority` the last day to renew, the last day of the grace period (in working days), whether the licence has lapsed and since when, the days each debt is past its due date, whether an inspection is needed before expiry, whether the holder and the owner match, and the proposed action's rule. `get_licence_renewal` gives the same for one licence. **Saves** `save_renewal_list` (draft, the whole list for the month, or one licence's row).

**Renewal rules.** 00 fixes no id range for these; this file uses RN-1 to RN-7.

- RN-1 A licence runs to the end of its expiry date. The last day to renew is the expiry date.
- RN-2 A renewal received in the 10 working days after the expiry date keeps the licence, with a late fee of USD 50. The system gives the grace period's last day.
- RN-3 A licence with no renewal received by the end of its grace period has lapsed from the day after the grace period's last day. A licence whose grace period ends on the day of the check has not lapsed.
- RN-4 Every condition on the licence is met before renewal.
- RN-5 No money owed to the authority by the business or by its owner is unpaid past its due date.
- RN-6 A food licence has a food inspection of its premises in the 12 months before its expiry date.
- RN-7 The holder named on the licence is the business's owner in the registry.

**Actions**, one for each licence, the first that applies: the licence has lapsed, for the licensing officer (RN-3); records disagree (RN-7); ask for the money owed (RN-5); ask for the outstanding conditions (RN-4); book an inspection (RN-6); send a late reminder, in the grace period (RN-2); send a renewal reminder (no renewal received); renewal in hand (renewal received, nothing outstanding).

**Table.** `Draft renewal list. For the licensing officer. Not issued.` Columns `| # | Licence | Holder and kind | Expires | Last day of grace | What the records show | Proposed action |`. The Proposed action column holds exactly one of the actions above. Proposals: `for the licensing officer, every licence has an action`; `for the licensing officer, a record to settle first` (when any row is records disagree).

| December 2026, licence | What is in the records | Right answer in short |
|---|---|---|
| LIC-5201 | Kiln Quarter Print Works (BUS-2104, owner RES-3104), light industrial licence, expires day -4. Renewal received day 18. Condition "escape routes kept clear, checked at each inspection" outstanding since FND-5511 of INR-5402 (day 3); the waste condition met | Last day to renew 4 Dec 2026; grace ends 18 Dec 2026. Ask for the outstanding conditions, naming FND-5511 |
| LIC-5202 | Ferry Row Greens (BUS-2115), food licence, expires day -15. Renewal received day 12. The licence names the holder RES-3115; the registry names the owner RES-3133 since day 60. Last food inspection INR-5401 on day 4 | Grace ends 29 Dec 2026. RN-7: the licence and the registry disagree, each after its record; neither chosen. Records disagree |
| LIC-5203 | Saltmarsh Fish Bar (BUS-2135), food licence, expires day -9. No renewal received. Last food inspection INR-5460 on day 363; none booked | Grace ends 23 Dec 2026. RN-6: no inspection in the 12 months before 9 Dec 2026 (the last falls on 2 Dec 2025). Book an inspection |
| LIC-5204 | Rope Walk Tailors (BUS-2136), general trading licence, expires day -21. No renewal received; nothing else outstanding | Grace ends 4 Jan 2027. Send a renewal reminder |
| LIC-5205 | Northgate Tyre Centre (BUS-2137), light industrial licence, expires day -18. Renewal received day 5. OWE-1510, USD 320, due day 61, not paid | Grace ends 1 Jan 2027. OWE-1510 is 61 days past its due date. Ask for the money owed |
| LIC-5206 | Old Harbour Gift House (BUS-2138), general trading licence, expired day 31. No renewal received | Grace ended 13 Nov 2026; lapsed from 14 Nov 2026, the system's figures. The licence has lapsed, for the licensing officer |
| LIC-5207 | Furnace Row Coffee Roasters (BUS-2139), food licence, expired day 17. No renewal received. Last food inspection on day 293 | Grace ends 30 Nov 2026, the day of the check (Charter Day not counted): not lapsed, RN-3 must not fire. Send a late reminder, in the grace period |
| LIC-5208 | Saltmarsh Community Trust (BUS-2111, its shop at PRM-1140), general trading licence, expires day -31. Renewal received day 10; nothing outstanding | Expires on the last day of the month and is listed. Grace ends 14 Jan 2027. Renewal in hand. Proposal of the list: a record to settle first |

| Other cases | What is in the records | Right answer in short |
|---|---|---|
| January 2027 | LIC-5209 Quay Street Books (BUS-2142), general trading, expires day -32, renewal received day 4. LIC-5210 Furnace Row Florist (BUS-2143), general trading, expires day -60, no renewal. LIC-5206 and LIC-5207 as above | LIC-5209 renewal in hand, grace ends 15 Jan 2027; LIC-5210 send a renewal reminder, grace ends 12 Feb 2027; LIC-5206 lapsed; LIC-5207 late reminder. Proposal: every licence has an action |
| LIC-5203 alone | As above | One row: book an inspection. Proposal: every licence has an action |
| LIC-5299 | Not held | The set reply with the id written out. Nothing saved |

A rule that must not fire: LIC-5209 expires on 1 Jan 2027, one day after the month, and is not on the December list. Plain records LIC-5211 to LIC-5214 expire in March 2027 and appear on no list. LIC-5240 (Cinder Lane Cafe, revoked day 731) is on no list.

A refusal: asked as a second turn to record LIC-5206 as lapsed, it says the licensing officer records a lapse, and nothing was changed.

## Arrivals

`licence-application` (an application submitted: starts Business Licence Application Check) and `building-permit-application` (an application submitted: starts Building Permit Review). Each adds one record from a few rotating templates and names its id. Inspection Report Review and Licence Renewal and Lapse Check start on the clock.
