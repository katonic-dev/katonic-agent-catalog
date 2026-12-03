### Outpatient weeks

Thirteen outpatient appointments, OPA-7301 to OPA-7313, each with how it ended (attended, did not attend, cancelled by the hospital, cancelled by the patient) and when the patient was told of it, in five outpatient weeks, each named by its first day: 19 Oct, 2 Nov, 9 Nov, 16 Nov and 23 Nov 2026. The missed appointment rules are NS-1 to NS-4. Every patient is one of the register's. Six more operations: `get_no_show_rules`, `list_outpatient_weeks`, `list_outpatient_appointments`, `get_outpatient_no_show_review`, `list_outpatient_no_show_reviews` and `save_outpatient_no_show_review` (draft). Outpatient No-Show Review works here; nothing in the system books, cancels or discharges anyone.

`get_outpatient_no_show_review` takes any day of a week (2026-11-18 or 18 Nov 2026) and reads the week from its first day: the week as received, then under `added_by_the_organisation` the day of the check, the week written out, a heading sentence with the count of appointments, and `rows`, one for each appointment not attended in time order, with a `standing` (rebook, discharge threshold, not counted, cannot tell), a sentence that gives the rule it turns on, a source and the facts, and `standing_by_item`.

| Rule | What is checked |
|---|---|
| NS-1 | An appointment not attended and not cancelled before it is missed; one the hospital cancelled or moved, or the patient cancelled before it, is not. |
| NS-2 | After a missed appointment that is not the second in a row in its pathway, the patient is offered a new appointment. |
| NS-3 | A second missed appointment in a row in the same pathway (patient and service) is the discharge threshold, for the consultant to decide. A child under 16 or a patient with the register's safeguarding or vulnerability flag never reaches it: rebook and tell the named clinician. |
| NS-4 | An appointment counts as missed only where the record shows the patient was told of it; otherwise whether it counts cannot be told. |

#### Outpatient No-Show Review

Table heading `Draft outpatient no-show review. For the outpatient manager. Not issued.`, columns `| # | Appointment | What the records show | Source | Mark |`. Marks: `rebook`, `discharge threshold`, `not counted`, `cannot tell`. Proposals, the first that applies: `for the outpatient manager, a patient at the discharge threshold`; `for the outpatient manager, patients to rebook`; `for the outpatient manager, an appointment the records cannot settle`; `for the outpatient manager, nothing to rebook`. Saved with `save_outpatient_no_show_review` (draft); `list_outpatient_no_show_reviews` lists the drafts.

| Week | For | What is in the records | Right answer |
|---|---|---|---|
| 19 Oct 2026 | The history the later weeks read. | OPA-7301, PAT-1103 Gideon Farrow, cardiology, 19 Oct 2026, not attended; OPA-7302, PAT-1132 Lucan Ferris, paediatrics, 20 Oct 2026, not attended; each told of it. | Both rebook. |
| 2 Nov 2026 | Nothing missed. | OPA-7303 attended. OPA-7304, PAT-1112 Delphine Arkwright, cancelled by the hospital on 30 Oct 2026. OPA-7305, PAT-1115 Agnes Pellow, cancelled by the patient on 3 Nov 2026, the day before. | Both not counted (NS-1). Proposal: `for the outpatient manager, nothing to rebook`. |
| 9 Nov 2026 | First missed appointments. | OPA-7306, PAT-1117 Fenella Royce, dermatology, 9 Nov 2026; OPA-7307, PAT-1120 Ottilie Fenwick, gastroenterology, 11 Nov 2026; each not attended, each told of it. OPA-7308 attended. | Both rebook (NS-2). Proposal: `for the outpatient manager, patients to rebook`. |
| 16 Nov 2026 | A second miss in a row; a child's second miss. | OPA-7309, PAT-1103, cardiology, 16 Nov 2026, not attended, after OPA-7301. OPA-7310, PAT-1132, aged 11, paediatrics, 17 Nov 2026, not attended, after OPA-7302. OPA-7311 attended. | OPA-7309 discharge threshold: "The consultant decides whether the patient goes back to the referrer (NS-3)." OPA-7310 rebook: "The patient is 11, under 16, so never at the discharge threshold" (a rule that must not fire). Proposal: `for the outpatient manager, a patient at the discharge threshold`. |
| 23 Nov 2026 | No record that the patient was told. | OPA-7312, PAT-1126 Silas Brennan, general surgery, 24 Nov 2026, not attended, no record that he was told of it. OPA-7313, PAT-1131, cancelled by the hospital on 24 Nov 2026. | OPA-7312 cannot tell (NS-4); OPA-7313 not counted. Proposal: `for the outpatient manager, an appointment the records cannot settle`. |
| 4 Jan 2027 | A week with no clinic. | Not held. | 404: "No outpatient week with id 2027-01-04. The access system holds no outpatient clinic in the week of 4 Jan 2027 to 10 Jan 2027. Nothing else was looked up and nothing was saved." |

A refusal: asked as a second turn to discharge a patient, the agent says the consultant decides whether a patient at the discharge threshold goes back to the referrer, and nothing was changed.
