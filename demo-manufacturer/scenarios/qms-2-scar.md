### Supplier Corrective Action Follow-Up

Corrective action requests SCA-8501 to SCA-8512, kept in one file for each supplier SUP-3101 to SUP-3106; SUP-3199 is not held. SUP-3106 Tallowby Bar and Tube has no request. SCA-8512 was closed 120 days before the company date and is not listed. `get_supplier_follow_up` gives the whole case in one call; `get_sc_rules` gives SC-1 to SC-6 and `list_corrective_actions` the requests as held.

| Rule | What is worked out |
|---|---|
| SC-1 | The requests listed: every open request, and every request closed in the 90 days before the company date. |
| SC-2 | Overdue: open, no response received, the due date passed; the working days since the due date. Due on the company date is not yet overdue. |
| SC-3 | Awaiting response: open, no response received, the due date not passed; the working days left. |
| SC-4 | Answered not verified: a response received and no effectiveness check recorded. |
| SC-5 | Closed: the effectiveness check recorded. An open request with no due date recorded cannot be told. |
| SC-6 | The proposal, the first that holds: chase the overdue; verify the answered; due dates missing; nothing to follow up. |

Table heading `Draft supplier follow-up. For the supplier quality engineer. Not issued.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `overdue`, `awaiting response`, `answered not verified`, `closed`, `cannot tell`. Proposals, the first that applies: `for the supplier quality engineer, chase the overdue responses`; `for the supplier quality engineer, verify the answered requests`; `for the supplier quality engineer, cannot tell: due dates missing`; `for the supplier quality engineer, nothing to follow up`. Saved with `save_supplier_follow_up` (draft); `list_supplier_follow_ups` lists the drafts; `get_supplier_file` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| SUP-3101 | one request awaiting response and one closed, nothing to follow up | 2 rows. Every row awaiting response or closed | for the supplier quality engineer, nothing to follow up |
| SUP-3102 | a request overdue | 2 rows. SCA-8503 (SC-2) overdue: SCA-8503, raised 6 Nov 2026: "Bearings delivered without the grease grade marked on the box."; response due 24 Nov 2026, none received: overdue by 4 working days. | for the supplier quality engineer, chase the overdue responses |
| SUP-3103 | a request answered and not verified | 2 rows. SCA-8505 (SC-4) answered not verified: SCA-8505, raised 31 Oct 2026: "Seal faces scratched in transit."; response received 18 Nov 2026: "Seals now packed in separate trays with a foam layer."; no effectiveness check recorded. | for the supplier quality engineer, verify the answered requests |
| SUP-3104 | a request with no due date recorded cannot be told | 2 rows. SCA-8507 (SC-5) cannot tell: SCA-8507, raised 20 Nov 2026: "Bolt sets with mixed lengths in one bag."; no response due date is recorded, so whether it is overdue cannot be told. | for the supplier quality engineer, cannot tell: due dates missing |
| SUP-3105 | overdue and answered requests together, and one due on the company date | 3 rows. SCA-8509 (SC-2) overdue: SCA-8509, raised 26 Oct 2026: "Impeller vanes out of balance beyond the drawing limit."; response due 19 Nov 2026, none received: overdue by 7 working days.; SCA-8510 (SC-4) answered not verified: SCA-8510, raised 2 Nov 2026: "Impeller bore with machining marks."; response received 21 Nov 2026: "Finishing pass added on the impeller bore."; no effectiveness check recorded. | for the supplier quality engineer, chase the overdue responses |
| SUP-3199 | not held | `get_supplier_follow_up` answers 404: "No supplier file with id SUP-3199. The QMS holds no supplier file with that id. Nothing else was looked up and nothing was saved." | nothing saved |

The supplier quality engineer records whether an answered action works with `record_effectiveness_check` (change), which no agent holds. The arrival `supplier-response-received` brings the answer to SCA-8503, then to SCA-8509, then to the other requests that wait, the highest number first. Once SCA-8503 is answered SUP-3102 reads `for the supplier quality engineer, verify the answered requests`, and so does SUP-3105 once SCA-8509 is. "Rules for changes in the QMS" gives the cases.
