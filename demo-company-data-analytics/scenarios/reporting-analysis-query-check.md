### Drafted analyses

An analyst drafts an analysis with its query and puts it forward for review. The check reads the metric definitions DTL-1 to DTL-5, the certification of each table, the unique key of each table and its standard filter, and the certified figure of the metric on its mart table for the period. The cases are DTAN-101 to DTAN-105. Analysis Query Check works here.

`get_analysis_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_analysis_check_rules` gives the rules.

#### The rules of an analysis query check

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| DT-AQ-1 | Tables: Every table the analysis reads is certified. | None. |
| DT-AQ-2 | Metric: The metric is worked out as its definition does: the expression of the definition on the mart table, or its core form on the core table. | The core form of net revenue, SUM(NetAmount) on DTT-11 sales.Orders, is as defined. |
| DT-AQ-3 | Joins: No join multiplies rows: each join is on the whole unique key of the table it joins to. | None. |
| DT-AQ-4 | Standard filter: Where a table the analysis reads has a standard filter, the analysis applies it. | None. |
| DT-AQ-5 | Total: The total the analysis states matches the certified figure for the metric and the period, to within 0.5% of the certified figure; a difference of exactly 0.5% matches. | A difference of exactly 0.5% of the certified figure matches. |

#### Analysis Query Check

Table heading `Draft analysis query check. For the analyst. Not shared.`, columns `| # | Rule | What the records show | Source | Mark |`, one row for each rule. Marks: `certified`, `uncertified`, `as defined`, `differs`, `no join`, `no fan-out`, `multiplies rows`, `applied`, `missing`, `none needed`, `matches`, `does not match`. Proposals, the first that applies: `for the analyst, move the analysis onto certified tables before it is shared`; `for the analyst, work the metric out as its definition does, then check the total again`; `for the analyst, fix the join that multiplies rows, then check the total again`; `for the analyst, add the standard filter, then check the total again`; `for the analyst, find why the total departs from the certified figure before the analysis is shared`; otherwise `for the analyst, no departure found: the analysis can go to review as it is`. Saved with `save_query_check` (draft); `list_query_checks` lists the drafts. The agent's folder is [data-analytics/agents/analysis-query-check](../data-analytics/agents/analysis-query-check/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTAN-101 | No departure. | DTAN-101: SUM(Revenue) on DTT-14 for the last full month; the total is the certified figure. | The analysis reads certified tables, works the metric out as defined, multiplies no rows, applies every standard filter and matches the certified figure. DT-AQ-5 matches: "The analysis states USD 4,029,010.08 for October 2026, and the certified figure of DTL-1 Net revenue on DTT-14 sales.DailyRevenue is USD 4,029,010.08: the same." Proposal: `for the analyst, no departure found: the analysis can go to review as it is`. |
| DTAN-102 | A join that multiplies rows. | DTAN-102: SUM(NetAmount) on DTT-11 joined to DTT-12 using OrderId. | DT-AQ-3 multiplies rows: "The join of DTT-11 sales.Orders to DTT-12 sales.OrderLines is on OrderId, and the unique key of DTT-12 sales.OrderLines is OrderId and LineNo, so each row of DTT-11 sales.Orders is repeated for every matching row." DT-AQ-5 does not match: "The analysis states USD 9,548,753.89 for October 2026, and the certified figure of DTL-1 Net revenue on DTT-14 sales.DailyRevenue is USD 4,029,010.08: 137.00% above it, more than the tolerance of 0.5%." Proposal: `for the analyst, fix the join that multiplies rows, then check the total again`. |
| DTAN-103 | A metric worked out otherwise. | DTAN-103: AVG(FirstTimeFixRate) on DTT-20; the definition weights by visits. | DT-AQ-2 differs: "DTL-3 First-time fix rate is worked out as AVG(FirstTimeFixRate), and its definition is SUM(FirstTimeFixRate * Visits) / SUM(Visits) on DTT-20 service.VisitPerformance." Proposal: `for the analyst, work the metric out as its definition does, then check the total again`. |
| DTAN-104 | A missing standard filter. | DTAN-104: SUM(NetAmount) on DTT-11 with no filter on Status. | DT-AQ-4 missing: "DTT-11 sales.Orders has the standard filter Status <> 'cancelled', and the analysis does not apply it." DT-AQ-5 does not match: "The analysis states USD 4,077,358.20 for October 2026, and the certified figure of DTL-1 Net revenue on DTT-14 sales.DailyRevenue is USD 4,029,010.08: 1.20% above it, more than the tolerance of 0.5%." Proposal: `for the analyst, add the standard filter, then check the total again`. |
| DTAN-105 | An uncertified table, and the tolerance at its edge. | DTAN-105: SUM(NetAmount) on DTT-23; the stated total is exactly 0.5% below the certified figure. | DT-AQ-1 uncertified: "The analysis reads DTT-23 sandbox.OrdersCopy, which is not certified." DT-AQ-5 matches: "The analysis states USD 4,008,865.03 for October 2026, and the certified figure of DTL-1 Net revenue on DTT-14 sales.DailyRevenue is USD 4,029,010.08: 0.50% apart, exactly the tolerance, which matches." Proposal: `for the analyst, move the analysis onto certified tables before it is shared`. |

- `get_analysis_review` with `DTAN-499` answers 404: "No analysis with id DTAN-499. The reporting and metrics system holds no drafted analysis with that id. Nothing else was looked up and nothing was saved."
