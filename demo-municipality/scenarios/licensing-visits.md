### Pre-inspection briefs

The sixth part of the licensing system holds the inspections booked at premises: the bookings INB-5701 to INB-5705, each with the premises, the business the booking officer names, the kind (food or building), the day booked for and the inspector. Premises Pre-Inspection Brief works here, and reads the licences, the inspection reports and the violation reports the other parts hold.

`get_pre_inspection_brief` gives one booking whole, in one call: the booking as made and, under `added_by_the_authority`, a line that names the visit, a sentence, for whom the brief is and six parts, each with a sentence, a source and a standing (on file, nothing held, records disagree, to check again). `save_pre_inspection_brief` saves a draft and `list_pre_inspection_briefs` lists the drafts.

#### Premises Pre-Inspection Brief

Table heading `Draft pre-inspection brief. For the inspector. Not a record of the inspection.` Columns `| # | Part of the brief | What the records show | Source | Standing |`. Proposals, the first that holds: `for the inspector, the records disagree: settle them before the visit`; `for the inspector, the brief is ready, with findings to check again`; `for the inspector, the brief is ready, with no earlier finding to check`.

| Case | What it is for | Right answer |
|---|---|---|
| INB-5701 | A food re-inspection of PRM-1118, BUS-2115 Ferry Row Greens, booked for 2 Dec 2026 with STF-405 Ravi Penhallow. | The last food inspection INR-5401 of 26 Nov 2026 left four findings to check again: FND-5501 (IS-3, major), a repeat of FND-5580 of INR-5470, which is inside the 24 months that start on 26 Nov 2024; FND-5502 (IS-7, minor); FND-5503 (IS-4, major); FND-5504 (no standard item). FND-5505 was put right during the inspection and is not listed. Licence LIC-5202 expires on 15 Dec 2026. ENF-5605 is open. Proposal: findings to check again. |
| INB-5702 | A routine food inspection of PRM-1135, BUS-2135 Saltmarsh Fish Bar, booked for 3 Dec 2026. | The last food inspection INR-5460 of 2 Dec 2025 passed, so no finding to check. Licence LIC-5203 expires on 9 Dec 2026. No violation report open. Proposal: no earlier finding to check. |
| INB-5703 | A fire safety re-inspection of PRM-1107, BUS-2104 Kiln Quarter Print Works, booked for 4 Dec 2026 with STF-406 Odile Brask. | INR-5402 of 27 Nov 2026 left FND-5511 (IS-9, major), FND-5512 (IS-11, minor), a repeat of FND-5591 of 14 Jan 2025, and FND-5513 (IS-12, minor), which is no repeat: FND-5592 of 26 Nov 2024 is one day before the window that starts on 27 Nov 2024. LIC-5201 has the escape-route condition outstanding (FND-5511 of INR-5402); LIC-5213 has none. ENF-5604 is open. Proposal: findings to check again. |
| INB-5704 | Records that disagree: the booking names BUS-2104 Kiln Quarter Print Works at PRM-1136, 9 Rope Walk. | The registry holds BUS-2136 Rope Walk Tailors at PRM-1136: records disagree, neither chosen. The last building inspection INR-5404 passed. Proposal: the records disagree, settle them before the visit. |
| INB-5705 | A first fire safety inspection of PRM-1145, BUS-2145 Ferry Row Cycle Shop, booked for 7 Dec 2026. | No licence and no building inspection held, so no finding to check. ENF-5601 is open. Proposal: no earlier finding to check. |
| INB-5799 | A booking the system does not hold. | 404 that names INB-5799 and says nothing was saved. |

Arrivals: `inspection-booked` adds INB-5751 onwards. Bookings arrive from three templates in turn, each booked on the authority date for three days later by STF-402: a routine food inspection of PRM-1118 (BUS-2115) with STF-405, a routine food inspection of PRM-1135 (BUS-2135) with STF-405 and a routine fire safety inspection of PRM-1107 (BUS-2104) with STF-406. Each brief reads the same records as the booking already held at those premises (INB-5701, INB-5702, INB-5703): findings to check again at PRM-1118 and PRM-1107, no earlier finding to check at PRM-1135.
