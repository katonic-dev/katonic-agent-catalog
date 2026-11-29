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
