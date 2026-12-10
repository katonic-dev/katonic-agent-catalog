## Table row

| licensing | /licensing | Business licence applications with their documents and the licence rules LR-1 to LR-9; building permit applications with the drawings' figures, the words of their sheets, documents and objections, the zone limits and the building rules BR-1 to BR-9; inspection reports with their findings, the inspection standard IS-1 to IS-12 and the follow-up table FU-1 to FU-6; licences with their conditions, expiry and renewal, and the renewal rules RN-1 to RN-7 | 34 (10 licence applications, 13 building permits, 5 inspection reports, 6 licences and renewals) |

## Things to know

- `get_licence_application_check`, `get_building_permit_review`, `get_inspection_report_review` and `list_licences_for_renewal` (with `get_licence_renewal` for one licence) each give one whole case in one call; what the system worked out sits under `added_by_the_authority`.
- A licence application's documents are held as text (`get_licence_application_file`, `get_application_document`, ids `LAD-`), with raw reads of the business, money owed, licences and inspections beside them; `work_out_licence_figures` is a POST that only works out dates, days, months and fees, and saves nothing.
- A value exactly on a limit meets it: a document expiring on the day of the check is in date; a debt due on the day of the check is not past due; a revocation or inspection on the same date 24 or 12 months before counts; a building figure on the zone limit meets it; a reading on the limit meets the item; a grace period ending on the day of the check has not lapsed.
- Working days (comment periods, re-inspections, grace periods) pass over Saturdays, Sundays and the holidays of Meridia; Charter Day, 16 Nov 2026, falls inside several counts.
- Where two records disagree (a floor area, a height, a reading, a holder), each figure stands with the record that gives it and neither is chosen.
- Every save is a draft for a named official with earlier versions kept: nothing grants, refuses or revokes a licence, issues a permit, serves a notice, books a visit, renews a licence or records a lapse.
- Arrivals: `licence-application` (LAP-5151 onwards), `building-permit-application` (BPA-5351 onwards), `violation-report` (ENF-5651 onwards) and `inspection-booked` (INB-5751 onwards), each from three rotating templates. A building permit arrival's comment period has ended on the day it arrives.
