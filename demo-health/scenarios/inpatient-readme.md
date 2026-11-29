## Table row

| inpatient | /inpatient | Encounters with their discharge plan and the records behind each of the discharge criteria DC-1 to DC-9; bed closures as each record gives them; the daily capacity snapshots with the escalation rules EL-1 to EL-6 | 12 |

## Things to know

- `get_discharge_readiness` gives one encounter whole with each criterion measured; `get_capacity_snapshot` gives one day whole with every ward measured; the day may be written as today, or left empty, for the organisation's day, and the answer names the day read. What the system worked out sits under `added_by_the_organisation`.
- A value exactly on a limit: a care start or a transport booking on the expected date of discharge meets the rule; an occupancy exactly on a threshold takes the higher level; zero beds free by evening is not below zero.
- Medically optimised counts only when recorded by the consultant responsible, for DC-1 and for the delayed patients of the huddle. A delay is named only with the record behind it.
- Where two records of a bed closure differ (the bed board and the infection prevention record on Curlew Ward on 30 Nov 2026), the snapshot gives the figures by each and chooses neither.
- Every save is a draft with earlier versions kept: nothing discharges, books, moves, opens a bed or sets a level.
- Arrival: `nearing-discharge` (ENC-7170 onwards) from three rotating templates, each with an expected date of discharge on the organisation date or the day after.

## Where the built service differs from healthcare/spec/01-patient-access-and-flow.md

- The arrival is named `nearing-discharge`, not `discharge-due`. Corrected sentence: "`nearing-discharge` (an encounter's expected date of discharge set to the organisation date or the day after: starts Discharge Readiness Review) adds one encounter from ENC-7170 upward."
- The ceiling repair on Kestrel Ward ran from 28 Nov 2026 at 06:00 to 28 Nov 2026 at 18:00 (day 2, not day 1, for the reopening): the area file's own figures for 29 Nov 2026 have none closed. Corrected sentence for 28 Nov: "Kestrel 28 beds, 3 closed (BED-3126 to BED-3128, a ceiling repair, closed day 2 at 06:00, reopened day 2 at 18:00)".
- The reads have more operations around them: `get_discharge_criteria`, `list_encounters`, `get_encounter` (the encounter as recorded), `get_escalation_rules`, `list_bed_closures`, `list_capacity_snapshots`; each save has a list of its drafts, `list_discharge_readiness_reviews` and `list_capacity_huddle_summaries`. The snapshot read also gives `proposal_the_rules_give`.
- A delay reason counts in a snapshot when its record is dated on or before the day of the snapshot, so ENC-7102's reason (ORG-516's record of 28 Nov 2026) shows from 28 Nov 2026.
- The expected admissions are split into planned admissions and the system's figure for emergency admissions; the totals are the area file's.
- ENC-7130's expected date of discharge is 28 Nov 2026 and ENC-7131's is 24 Nov 2026 (the area file gives none); the readiness read of ENC-7130 shows DC-4 not met, the care package starting after it. The reasons for admission of the cases without one are invented (ENC-7104 a chest infection, ENC-7105 rehabilitation after a fracture of the spine).
