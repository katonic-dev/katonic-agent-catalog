### Repeat Failure Asset Review

Reliability review scopes RFR-8601 to RFR-8603, each a set of lines; RFR-8699 is not held. The history of corrective work orders MWH-8501 to MWH-8533 is added on the assets of the CMMS, each with its failure code, downtime and cost; MWH-8523 falls before the 12 months and MWH-8533 carries no failure code, on purpose. `get_repeat_failure_review` gives the whole case in one call; `get_repeat_failure_rules` gives RF-1 to RF-5 and `list_work_order_history` lists the history.

| Rule | What is worked out |
|---|---|
| RF-1 | The corrective work orders of the 12 months up to the company date, from the same day a year before. |
| RF-2 | By asset and failure code: three or more failures are a repeat. |
| RF-3 | Each group with its failures, the average days between them, the downtime and the cost. |
| RF-4 | A work order with no failure code cannot be grouped and cannot be told. |
| RF-5 | The proposal: repeat failures to review; otherwise cannot tell; otherwise no repeat failure. |

Table heading `Draft repeat failure review. For the maintenance planner. No fix proposed.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `repeat`, `below the count`, `cannot tell`, `none`. Proposals, the first that applies: `for the maintenance planner, assets with repeat failures to review`; `for the maintenance planner, cannot tell: records missing`; `for the maintenance planner, no repeat failure in the 12 months`. Saved with `save_repeat_failure_review` (draft); `list_repeat_failure_reviews` lists the drafts; `get_reliability_scope` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| RFR-8601 | a repeat failure with the time between failures and the cost | 3 rows. asset AST-5001 BELT-WORN (RF-2) repeat: AST-5001 CNC lathe, cell 1, BELT-WORN: 4 failures in the 12 months (MWH-8504 13 Mar 2026, MWH-8503 12 Jun 2026, MWH-8502 27 Aug 2026, MWH-8501 10 Nov 2026), on average 80.7 days apart; downtime 13.5 hours; cost GBP 1760.00. | for the maintenance planner, assets with repeat failures to review |
| RFR-8602 | a failure before the 12 months is not counted | 2 rows. Every row below the count | for the maintenance planner, no repeat failure in the 12 months |
| RFR-8603 | a work order with no failure code | 2 rows. asset AST-5009 uncoded (RF-4) cannot tell: AST-5009 Compound mixer drive: MWH-8533 16 Oct 2026 carries no failure code, so its repeats cannot be told from it. | for the maintenance planner, cannot tell: records missing |
| RFR-8699 | not held | `get_repeat_failure_review` answers 404: "No reliability review scope with id RFR-8699. The CMMS holds no reliability review scope with that id. Nothing else was looked up and nothing was saved." | nothing saved |
