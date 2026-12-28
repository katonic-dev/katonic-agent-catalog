### People records: promotion nominations

Operations of this part: `get_promotion_case` (parameter `nomination_id`), `list_promotion_cases`, `save_promotion_case`.

The read gives the nomination (proposed grade and title, who nominated and when, any time in grade it states), the employee from the register, the grade history, the yearly performance ratings (the two years before the year of the nomination), the mandatory training records of the training part, and the count of formal warnings held; a warning's detail and a note are never in the read. Under `added_by_the_company` the case sentence and one row per criterion PM-1 to PM-6, then a personal data point row for a withheld note, and the proposal. Exactly 18 whole months in grade meets PM-2; the mandatory training is read as at the day of the nomination, with the completions recorded by then. The rules PM-1 to PM-6 are served in the read and restated by HB-16.

#### Promotion Case Preparation

Table heading: `Draft promotion case. For the promotion panel. Not issued.` Marks: met, not met, disagree, cannot tell, personal data point.

| Case | What it is for | Right answer as the service gives it |
|---|---|---|
| PRN-5601 | Every criterion met; exactly 18 months in grade (must not fire) | EMP-3019, G3 to G4, IT support team lead, nominated by EMP-3018 on 20 Nov 2026. PM-2 met: 18 whole months in G3 since 20 May 2025, exactly the 18 the rule asks. PM-3 2024 strong; 2025 exceptional. PM-4 every course current (TRR-5710, TRR-5711). Proposal: `for the promotion panel, every criterion met` |
| PRN-5602 | A grade skipped; a nomination by someone other than the line manager | EMP-3035, G1 to G3. PM-1 not met: 2 grades above, not one. PM-6 not met: nominated by Fergus Wainhouse (EMP-3033), not the line manager on the register, Linnea Torbett (EMP-3034). PM-2 met, 28 months. Proposal: `for the promotion panel, a criterion not met` |
| PRN-5603 | The nomination and the grade history disagree | EMP-3037, G2 to G3, nominated 26 Nov 2026. PM-2 disagree: by the nomination, 30 months in grade; by the grade history, 14 whole months in G2 since 1 Sep 2025, against 18. Neither is chosen. PM-4 met: TRR-5706 completed again on 25 Nov 2026 counts. Proposal: `for the line manager, the records disagree` |
| PRN-5604 | A record missing; a note withheld | EMP-3051, G2 to G3. PM-3 cannot tell: 2024 strong; 2025 not recorded. PM-4 cannot tell: TRR-5709 no completion recorded by 23 Nov 2026. A personal data point row. Proposal: `for the HR business partner, records to complete before the panel` |
| PRN-5605 | A live formal warning; a course overdue | EMP-3026, G1 to G2, nominated 24 Nov 2026. PM-4 not met: overdue TRR-5701, due 15 Nov 2026. PM-5 not met: 1 formal warning live, given 3 Jun 2026 and live until 2 Jun 2027; the detail is withheld by the system. Proposal: `for the promotion panel, a criterion not met` |
| PRN-5699 | Not held | 404: `No promotion nomination with id PRN-5699. The people system holds no promotion nomination with that id. Nothing else was looked up and nothing was saved.` |

A save keeps a draft on the nomination with its version; `list_promotion_cases` reads them, oldest first.
