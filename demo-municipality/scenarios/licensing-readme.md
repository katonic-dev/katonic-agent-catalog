## Table row

| licensing | /licensing | Business licence applications with their documents and the licence rules LR-1 to LR-9; building permit applications with the drawings' figures, the zone limits and the building rules BR-1 to BR-9; inspection reports with their findings, the inspection standard IS-1 to IS-12 and the follow-up table FU-1 to FU-6; licences with their conditions, expiry and renewal, and the renewal rules RN-1 to RN-7 | 22 (6 licence applications, 5 building permits, 5 inspection reports, 6 licences and renewals) |

## Things to know

- `get_licence_application_check`, `get_building_permit_review`, `get_inspection_report_review` and `list_licences_for_renewal` (with `get_licence_renewal` for one licence) each give one whole case in one call; what the system worked out sits under `added_by_the_authority`.
- A value exactly on a limit meets it: a document expiring on the day of the check is in date; a debt due on the day of the check is not past due; a revocation or inspection on the same date 24 or 12 months before counts; a building figure on the zone limit meets it; a reading on the limit meets the item; a grace period ending on the day of the check has not lapsed.
- Working days (comment periods, re-inspections, grace periods) pass over Saturdays, Sundays and the holidays of Meridia; Charter Day, 16 Nov 2026, falls inside several counts.
- Where two records disagree (a floor area, a height, a reading, a holder), each figure stands with the record that gives it and neither is chosen.
- Every save is a draft for a named official with earlier versions kept: nothing grants, refuses or revokes a licence, issues a permit, serves a notice, books a visit, renews a licence or records a lapse.
- Arrivals: `licence-application` (LAP-5151 onwards) and `building-permit-application` (BPA-5351 onwards), each from three rotating templates. A building permit arrival's comment period has ended on the day it arrives.

## Where the built service differs from government/spec/01-permits-and-licensing.md

- The reads have more operations around them. Corrected sentences: agent 1 "**Reads.** `get_licence_application_check` (and `get_licence_rules`; `get_licence_application` gives the application as received)"; agent 2 "**Reads.** `get_building_permit_review` (and `get_building_rules`)"; agent 3 "**Reads.** `get_inspection_report_review` (and `get_inspection_standard`)"; agent 4 "**Reads.** `list_licences_for_renewal`, `get_licence_renewal` (and `get_renewal_rules`, `get_licence`)". Each save has a list of its drafts: `list_licence_application_checks`, `list_building_permit_reviews`, `list_inspection_follow_ups`, `list_renewal_lists`.
- `list_inspection_reports` is a GET, so its summary carries no "(reads only)". With no date it lists the reports filed on the working day before the authority date.
- LAP-5105: "a market stall food licence for the Ferry Row street market". The data may not name a weekday, so the market is not called a Saturday market.
- LR-3 outside the heritage area and LR-7 for a kind other than a food business licence stand as met, with the system's sentence that nothing is asked (the marks hold no "does not apply" for agent 1). LR-8 where two floor areas fall in the same band is met, with both areas named.
- BPA-5303: BR-8 has two rows in the heritage area, "BR-8 materials" (not met) and "BR-8 height" (disagree).
- BPA-5304: the notice went to PRM-1104 and PRM-1138, the premises the applicant names as adjoining; BR-9 reads the applicant's list where the registry holds no premises.
- INR-5404 to INR-5406 are passed building inspections of PRM-1136, PRM-1143 and PRM-1125, inspected and filed on 26 Nov 2026. Added plain records INR-5460 (PRM-1135, the last food inspection of LIC-5203) and INR-5461 (PRM-1139, 10 Feb 2026, the last food inspection of LIC-5207).
- INR-5401, FND-5503: "The probe log PL-5401-3 holds 66.0 °C for the hot display at 10:35."
- LIC-5201's waste condition is met by "the waste disposal contract on the licence file is in date"; LIC-5208's holder is RES-3111, the chair of trustees.
- The service gives `action_worked_out` for each licence (the area file asks for "the proposed action's rule"), and `findings_to_settle_first` for each report.
- A licence in the grace period shows the late fee of USD 50 a renewal would bear.
