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
