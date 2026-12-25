## Table row

| inpatient | /inpatient | Encounters with their discharge plan and the records behind each of the discharge criteria DC-1 to DC-9; bed closures as each record gives them; the daily capacity snapshots with the escalation rules EL-1 to EL-6; discharges approved, safeguarding plans signed off and unfilled shifts covered by named staff | 39 |

## Things to know

- `get_discharge_readiness` gives one encounter whole with each criterion measured; `get_capacity_snapshot` gives one day whole with every ward measured; the day may be written as today, or left empty, for the organisation's day, and the answer names the day read. What the system worked out sits under `added_by_the_organisation`.
- A value exactly on a limit: a care start or a transport booking on the expected date of discharge meets the rule; an occupancy exactly on a threshold takes the higher level; zero beds free by evening is not below zero.
- Medically optimised counts only when recorded by the consultant responsible, for DC-1 and for the delayed patients of the huddle. A delay is named only with the record behind it.
- Where two records of a bed closure differ (the bed board and the infection prevention record on Curlew Ward on 30 Nov 2026), the snapshot gives the figures by each and chooses neither.
- Every save is a draft with earlier versions kept: it approves no discharge, books and moves no one, opens no bed and sets no level.
- Three changes, each in the name of a member of staff given by id: `approve_discharge` (the consultant responsible), `sign_off_safeguarding_plan` (the safeguarding lead) and `cover_unfilled_shift` (the staffing manager). A refusal gives the rule and ends "Nothing was changed." An approved patient still occupies the bed.
- Arrival: `nearing-discharge` (ENC-7170 onwards) from three rotating templates, each with an expected date of discharge on the organisation date or the day after.
