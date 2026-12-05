### Warranty Failure Trend Report

Warranty trend scopes WFT-8801 to WFT-8803, one for each finished item, each with its build lots and the units built in each and a component threshold of 3; WFT-8899 is not held. The history of warranty claims WCH-8901 to WCH-8923, each with the finished item, the failed component, the build lot, the day the unit was commissioned and the day it failed; WCH-8907 falls before the six months, WCH-8922 has no failed component recorded and WCH-8923 names a lot the scope does not hold, on purpose. `get_warranty_trend_report` gives the whole case in one call; `get_warranty_trend_rules` gives WT-1 to WT-5 and `list_warranty_history` lists the history.

| Rule | What is worked out |
|---|---|
| WT-1 | The claims of the six months up to the company date, from the same day six months before. |
| WT-2 | By failed component: claims at or over the scope's threshold are over threshold. |
| WT-3 | By build lot: a claim rate of 2 per cent or more of the units built is over threshold; a lot with no units built cannot be told. |
| WT-4 | Months in service from commissioning to failure; a claim with no failed component cannot be told. |
| WT-5 | The proposal: over threshold to review; otherwise cannot tell; otherwise nothing over threshold. |

Table heading `Draft warranty failure trend report. For the quality manager. No claim accepted or rejected.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `over threshold`, `under threshold`, `cannot tell`, `none`. Proposals, the first that applies: `for the quality manager, components or lots over threshold to review`; `for the quality manager, cannot tell: records missing`; `for the quality manager, nothing over threshold in the six months`. Saved with `save_warranty_trend_report` (draft); `list_warranty_trend_reports` lists the drafts; `get_warranty_scope` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| WFT-8801 | a component and a lot over threshold, with a claim before the six months | 6 rows. component ITM-2204 (WT-2) over threshold: ITM-2204 Mechanical seal, 32 mm: 4 claims in the six months (WCH-8904 31 Jul 2026, WCH-8903 1 Sep 2026, WCH-8902 16 Oct 2026, WCH-8901 10 Nov 2026), at 5 to 6 months in service; at or over the threshold of 3.; lot LOT-25401 (WT-3) over threshold: LOT-25401: 3 claims of 150 units built (WCH-8903, WCH-8902, WCH-8901), a claim rate of 2.0 per cent at 5 to 6 months in service; at or over 2 per cent. | for the quality manager, components or lots over threshold to review |
| WFT-8802 | every component and lot under threshold | 4 rows. Every row under threshold | for the quality manager, nothing over threshold in the six months |
| WFT-8803 | a claim with no failed component and a lot the scope does not hold | 4 rows. component not recorded (WT-4) cannot tell: WCH-8922 has no failed component recorded, so it cannot be counted by component.; lot LOT-25429 (WT-3) cannot tell: LOT-25429: 1 claim (WCH-8923), and the scope holds no units built for the lot, so its claim rate cannot be told. | for the quality manager, cannot tell: records missing |
| WFT-8899 | not held | `get_warranty_trend_report` answers 404: "No warranty trend scope with id WFT-8899. The QMS holds no warranty trend scope with that id. Nothing else was looked up and nothing was saved." | nothing saved |
