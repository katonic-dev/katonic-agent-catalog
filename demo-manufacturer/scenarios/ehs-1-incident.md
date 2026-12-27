### Safety Incident Report Review

Safety incident reports SIR-2101 to SIR-2105, with the witness statements WST-2201 to WST-2204; no report to the regulator is on file; SIR-2199 is not held. The arrival `safety-incident-reported` adds one from SIR-2170 upward. `get_incident_review` gives the whole case in one call; `get_si_rules` gives SI-1 to SI-6 and `list_safety_incidents` the reports.

| Rule | What is worked out |
|---|---|
| SI-1 | Reported within 24 hours of the time it happened; exactly 24 hours is in time. |
| SI-2 | An injury with more than 7 days lost, or a dangerous occurrence, is reportable; exactly 7 days is not; an injury with no days lost recorded cannot be told. |
| SI-3 | A reportable incident reported to the regulator within 15 days of the day it happened: filed; due up to and on the fifteenth day; overdue after it. |
| SI-4 | An injury or a dangerous occurrence has at least one witness statement on file; a near miss needs none. |
| SI-5 | The immediate actions taken are recorded on the report. |
| SI-6 | The proposal, the first that holds: a regulator report overdue; cannot tell; a regulator report due; report incomplete; report complete. |

Table heading `Draft incident report review. For the safety manager. Nothing filed.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `in time`, `late`, `reportable`, `not reportable`, `cannot tell`, `filed`, `due`, `overdue`, `recorded`, `missing`. Proposals, the first that applies: `for the safety manager, a regulator report overdue`; `for the safety manager, cannot tell: days lost not recorded`; `for the safety manager, a regulator report to file by its due date`; `for the safety manager, report incomplete`; `for the safety manager, report complete`. Saved with `save_incident_review` (draft); `list_incident_reviews` lists the drafts; `get_safety_incident` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| SIR-2101 | an injury with exactly 7 days lost, which is not reportable | 4 rows. Every row in time or not reportable or recorded | for the safety manager, report complete |
| SIR-2102 | a reportable injury past its regulator's due date | 5 rows. reportable to the regulator (SI-2) reportable: An injury to EMP-422 Rafe Sotherby with 12 days lost, more than 7: reportable.; regulator report (SI-3) overdue: No report to the regulator is on file; it was due by 25 Nov 2026, 5 days before the company date. | for the safety manager, a regulator report overdue |
| SIR-2103 | an injury with no days lost recorded | 4 rows. reportable to the regulator (SI-2) cannot tell: An injury to EMP-427 Bram Tulley with no days lost recorded, so whether it is reportable cannot be told. | for the safety manager, cannot tell: days lost not recorded |
| SIR-2104 | a dangerous occurrence reported exactly 24 hours after it happened | 5 rows. reportable to the regulator (SI-2) reportable: A dangerous occurrence, which is reportable.; regulator report (SI-3) due: No report to the regulator is on file; it is due by 11 Dec 2026, 11 days after the company date. | for the safety manager, a regulator report to file by its due date |
| SIR-2105 | a near miss reported late with no immediate action recorded | 3 rows. reported (SI-1) late: Happened 22 Nov 2026 at 07:30, reported 23 Nov 2026 at 13:30 by EMP-405 Wynne Okoro: 30 hours after, more than 24 hours.; immediate actions (SI-5) missing: No immediate action is recorded on the report. | for the safety manager, report incomplete |
| SIR-2199 | not held | `get_incident_review` answers 404: "No safety incident report with id SIR-2199. The EHS system holds no safety incident report with that id. Nothing else was looked up and nothing was saved." | nothing saved |

#### The days lost and the report to the regulator

Two changes, given to no agent of the pack, are made in the name of the safety manager EMP-411 Petra Galloway. Another person is refused (DR-1).

- `record_days_lost` records the days lost after an injury, or corrects them upward: `days_lost` (the whole count since the injury) and `recorded_by`. `days_lost_records` on the report keeps each figure with the one before it, by whom and on which day.
- `record_regulator_report` records a report the safety manager has filed: `filed_on`, `filed_by` and `reference`. It sends nothing. A late filing is recorded, and the answer says by how many days it is late.

| Case | Change | Right answer |
|---|---|---|
| SIR-2103 | 6 days lost | recorded: exactly the 6 days since 24 Nov 2026. Not reportable, and the review gives `for the safety manager, report complete` |
| SIR-2103 | 7 days lost | refused (DR-14): only 6 days have passed |
| SIR-2101 | 8 days lost in place of 7 | recorded: the injury is reportable, with the report due by 3 Dec 2026, and the review gives `for the safety manager, a regulator report to file by its due date` |
| SIR-2101 | 12 days lost; 13 days lost | recorded: exactly the 12 days since 18 Nov 2026; refused (DR-14) |
| SIR-2101 | 7 days lost, or 5 | refused (DR-14): the same figure, and a lower one |
| SIR-2104 | 1 day lost | refused (DR-14): a dangerous occurrence, not an injury |
| SIR-2105 | 1 day lost | refused (DR-14): a near miss, not an injury |
| SIR-2104 | report filed on 30 Nov 2026 | recorded, in time: due by 11 Dec 2026. The review gives `for the safety manager, report complete` |
| SIR-2102 | report filed on 30 Nov 2026 | recorded, 5 days late: it was due by 25 Nov 2026. The review gives `for the safety manager, report complete` |
| SIR-2102 | report filed on 25 Nov 2026; on 26 Nov 2026 | recorded, in time on the fifteenth day; recorded, 1 day late |
| SIR-2102 | report filed on 9 Nov 2026; on 1 Dec 2026 | refused (DR-14): before the incident of 10 Nov 2026; after the company date |
| SIR-2102 | a second report, or 13 days lost, after the first report | refused (DR-2); refused (DR-14): the figure is reported |
| SIR-2101 | report filed, with 7 days lost | refused (SI-2, DR-14): not reportable. Allowed once 8 days lost are recorded |
| SIR-2103 | report filed, with no days lost recorded | refused (SI-2, DR-14): it cannot be told |
| SIR-2105 | report filed | refused (SI-2, DR-14): a near miss is not reportable |
| SIR-2199 | either | 404, not held |

The incidents are dated back from the company date, so the same counts of days hold on any company date.
