### Inspection Readiness Check

Inspection lots ILT-7601 to ILT-7606; ILT-7699 is not held. The plans IPL-7601 to IPL-7606 (IPL-7699 is not held, on purpose), the specifications SPC-8211 to SPC-8216 with their revisions, the gauges GAU-321 to GAU-326 and the authorisations IAU-7601 to IAU-7604 are added. The arrival `inspection-lot-created` adds one from ILT-7670 upward, from two templates in turn. `get_inspection_readiness` gives the whole case in one call; `get_inspection_readiness_rules` gives IK-1 to IK-5, `list_inspection_plans` and `list_inspector_authorisations` list the records.

| Rule | What is worked out |
|---|---|
| IK-1 | The plan is held, released and at the revision the lot names; a draft or another revision is not ready; not held, cannot tell. |
| IK-2 | Each characteristic's specification is held at the revision the plan was written to. |
| IK-3 | Each gauge's calibration is due on or after the day the lot is due; due before is not ready. |
| IK-4 | The inspector holds an authorisation valid on the day the lot is due for the plan's highest class; none assigned is not ready. |
| IK-5 | The proposal: not ready, items to clear; otherwise cannot tell, records missing; otherwise ready to inspect. |

Table heading `Draft inspection readiness check. For the quality engineer. Not started.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `ready`, `not ready`, `cannot tell`. Proposals, the first that applies: `for the quality engineer, not ready: items to clear before the inspection`; `for the quality engineer, cannot tell: records missing`; `for the quality engineer, ready to inspect`. Saved with `save_inspection_readiness` (draft); `list_inspection_readiness_checks` lists the drafts; `get_inspection_lot` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| ILT-7601 | a lot ready on every point | 6 rows. Every row ready | for the quality engineer, ready to inspect |
| ILT-7602 | a gauge due on the day of the lot is ready; one due the day before is not | 6 rows. gauge GAU-324 (IK-3) not ready: GAU-324 Depth micrometer, 0 to 50 mm, cell 4: calibration due 2 Dec 2026, before the lot is due on 3 Dec 2026. | for the quality engineer, not ready: items to clear before the inspection |
| ILT-7603 | a specification moved to a later revision than the plan was written to | 4 rows. specification SPC-8215 (IK-2) not ready: SPC-8215 bearing journal diameter, major: held at revision B; the plan was written to revision A. | for the quality engineer, not ready: items to clear before the inspection |
| ILT-7604 | a critical characteristic and an authorisation that lapses the day before the lot | 4 rows. inspector (IK-4) not ready: EMP-420 Jonah Pike is assigned; the plan needs critical on 2 Dec 2026 and no authorisation covers it (IAU-7603 covers major until 29 Apr 2027; IAU-7604 covers critical until 1 Dec 2026). | for the quality engineer, not ready: items to clear before the inspection |
| ILT-7605 | the inspection plan is not held | 2 rows. plan (IK-1) cannot tell: The QMS holds no inspection plan IPL-7699, so the characteristics and gauges cannot be told.; inspector (IK-4) cannot tell: EMP-422 Rafe Sotherby is assigned; without the plan's characteristics the authorisation needed cannot be told. | for the quality engineer, cannot tell: records missing |
| ILT-7606 | a draft plan and no inspector assigned | 4 rows. plan (IK-1) not ready: IPL-7606 revision D for ITM-2201 CP-40 pump housing: a draft.; inspector (IK-4) not ready: No inspector is assigned to the lot. | for the quality engineer, not ready: items to clear before the inspection |
| ILT-7699 | not held | `get_inspection_readiness` answers 404: "No inspection lot with id ILT-7699. The QMS holds no inspection lot with that id. Nothing else was looked up and nothing was saved." | nothing saved |
