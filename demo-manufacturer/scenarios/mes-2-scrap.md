### Scrap and Rework Analysis

The months 2026-08 to 2026-11, the company date's month to the company date and the three before it, with the scrap and rework entries SCR-6301 to SCR-6332 and the production counts PCT-6401 to PCT-6432; 2026-01 is not held. Each entry keeps its month and its day of the month on any company date, or the last day the month reaches, so the four months hold the same cases. `get_scrap_analysis` gives the whole case in one call; `get_sr_rules` gives SR-1 to SR-4, `list_scrap_targets` the target of each work centre, `list_scrap_entries` the entries and `list_production_counts` the counts.

| Rule | What is worked out |
|---|---|
| SR-1 | An entry counts in the calendar month of the day it was recorded; the company date's own month runs to the company date. |
| SR-2 | For each work centre with an entry, the units scrapped divided by the units produced, against the work centre's target: at most the target is within it; exactly the target is within it. Units reworked are listed and are not scrap. |
| SR-3 | A work centre with an entry and no production count for the month: the rate cannot be told. |
| SR-4 | The proposal, the first that holds: cannot tell; scrap above target to look at; every work centre within target. |

Table heading `Draft scrap and rework analysis. For the quality manager. Not acted on.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `above target`, `within target`, `cannot tell`. Proposals, the first that applies: `for the quality manager, cannot tell: production counts missing`; `for the quality manager, scrap above target to look at`; `for the quality manager, every work centre within target`. Saved with `save_scrap_analysis` (draft); `list_scrap_analyses` lists the drafts; `get_scrap_month` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| 2026-11 | a work centre above target, and one exactly on its target | 3 rows. WC-111 (SR-2) above target: WC-111 CNC lathe cell: 30 scrapped and 4 reworked in 2 entries, of 1200 produced (PCT-6401): a scrap rate of 2.50 per cent, above the target of 2.00 per cent. SCR-6301 on 1 Nov 2026, CP-40 drive shaft: 12 scrapped, 4 reworked, "Shaft diameter under size after the insert change."; SCR-6302 on 18 Nov 2026, CP-40 drive shaft: 18 scrapped, 0 reworked, "Chatter marks on the bearing seat.". | for the quality manager, scrap above target to look at |
| 2026-10 | every work centre within target, the test rig exactly on its target | 2 rows. Every row within target | for the quality manager, every work centre within target |
| 2026-09 | a work centre with no production count for the month | 2 rows. WC-212 (SR-3) cannot tell: WC-212 Moulding press: 40 scrapped and 0 reworked in 1 entry, and no production count is recorded for 2026-09, so the rate cannot be told. SCR-6321 on 21 Sep 2026, GV-50 stem seal ring: 40 scrapped, 0 reworked, "Compound batch too stiff, rings cracked on ejection.". | for the quality manager, cannot tell: production counts missing |
| 2026-08 | reworked units beside scrap above target | 2 rows. WC-131 (SR-2) above target: WC-131 Paint booth: 15 scrapped and 20 reworked in 1 entry, of 600 produced (PCT-6431): a scrap rate of 2.50 per cent, above the target of 1.00 per cent. SCR-6331 on 22 Aug 2026, CP-40 centrifugal pump: 15 scrapped, 20 reworked, "Paint runs on the casing.". | for the quality manager, scrap above target to look at |
| 2026-01 | not held | `get_scrap_analysis` answers 404: "No scrap month with id 2026-01. The MES holds no scrap month with that id. Nothing else was looked up and nothing was saved." | nothing saved |
