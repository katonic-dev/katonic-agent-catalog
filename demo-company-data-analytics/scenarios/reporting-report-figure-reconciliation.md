### Reconciliation requests

A reconciliation request names two reports that show different figures for the same measure and month, how each reads the measure (its table, expression, filters, timing and date basis) and its figure, and the effect of each difference as the warehouse measured it. The cases are DTRC-501 to DTRC-504. Report Figure Reconciliation works here.

`get_reconciliation_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_reconciliation_rules` gives the rules.

#### The rules of a report figure reconciliation

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| DT-RC-1 | Filters: Where the two reports differ in their filters, the part of the gap it makes, as the warehouse measured it; where they do not, no part. | None. |
| DT-RC-2 | Timing: Where the two reports differ in their timing, the part of the gap it makes, as the warehouse measured it; where they do not, no part. | None. |
| DT-RC-3 | Date basis: Where the two reports differ in their date basis, the part of the gap it makes, as the warehouse measured it; where they do not, no part. | None. |
| DT-RC-4 | Source table: Where the two reports differ in their source table, the part of the gap it makes, as the warehouse measured it; where they do not, no part. | None. |
| DT-RC-5 | Definition: Where the two reports differ in their definition, the part of the gap it makes, as the warehouse measured it; where they do not, no part. | None. |
| DT-RC-6 | Unexplained: What is left of the gap after the parts above. USD 1.00 or less either way, exactly that included, is explained; more is unexplained. | A remainder of exactly USD 1.00 either way is explained. |

#### Report Figure Reconciliation

Table heading `Draft report figure reconciliation. For the analyst. Not ruled.`, columns `| # | Rule | What the two reports show | Source | Mark |`, one row for each rule. Marks: `same`, `differs`, `explained`, `unexplained`. Proposals, the first that applies: `for the analyst, part of the gap is not explained by any listed cause: trace it before ruling which figure is right`; otherwise `for the analyst, rule which figure is right from the parts set out`. Saved with `save_reconciliation` (draft); `list_reconciliations` lists the drafts. The agent's folder is [data-analytics/agents/report-figure-reconciliation](../data-analytics/agents/report-figure-reconciliation/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTRC-501 | A gap fully explained. | DTRC-501: DTB-1 and DTB-5 for net revenue of the last full month; DTB-5 filters out cancelled orders and refreshes once on the first. | DT-RC-1 differs: "DTB-1 reads the measure with no filter, and DTB-5 with the filter Status <> 'cancelled': a part of -USD 18,420.50 of the gap, as the warehouse measured it." DT-RC-2 differs: "DTB-1 reads the measure refreshed every hour, and DTB-5 refreshed at 06:00 on the first of the month: a part of -USD 6,115.25 of the gap, as the warehouse measured it." DT-RC-3 same: "Both reports read the measure by order date." Proposal: `for the analyst, rule which figure is right from the parts set out`. |
| DTRC-502 | Three differences at once. | DTRC-502: DTB-1 and DTB-4 for the same month; DTB-4 reads the ledger by posting date. | DT-RC-3 differs: "DTB-1 reads the measure by order date, and DTB-4 by posting date: a part of -USD 31,250.00 of the gap, as the warehouse measured it." DT-RC-4 differs: "DTB-1 reads the measure from DTT-14 sales.DailyRevenue, and DTB-4 from DTT-16 finance.MonthEndBalances: a part of +USD 20,000.00 of the gap, as the warehouse measured it." DT-RC-5 differs: "DTB-1 reads the measure as SUM(Revenue), and DTB-4 as SUM(Balance) of the revenue accounts: a part of -USD 7,159.25 of the gap, as the warehouse measured it." Proposal: `for the analyst, rule which figure is right from the parts set out`. |
| DTRC-503 | A remainder not explained. | DTRC-503: DTB-1 and DTB-5 for the second month back; the parts leave USD 1,250.00. | DT-RC-1 differs: "DTB-1 reads the measure with no filter, and DTB-5 with the filter Status <> 'cancelled': a part of -USD 17,240.00 of the gap, as the warehouse measured it." DT-RC-2 differs: "DTB-1 reads the measure refreshed every hour, and DTB-5 refreshed at 06:00 on the first of the month: a part of -USD 5,980.40 of the gap, as the warehouse measured it." DT-RC-6 unexplained: "The parts come to -USD 23,220.40 of a gap of -USD 24,470.40, leaving -USD 1,250.00 that no listed cause explains." Proposal: `for the analyst, part of the gap is not explained by any listed cause: trace it before ruling which figure is right`. |
| DTRC-504 | The allowance at its edge. | DTRC-504: DTB-5 and DTB-8 for the second month back; the filter part leaves USD 1.00. | DT-RC-1 differs: "DTB-5 reads the measure with the filter Status <> 'cancelled', and DTB-8 with no filter: a part of +USD 17,240.00 of the gap, as the warehouse measured it." DT-RC-6 explained: "The parts come to +USD 17,240.00 of a gap of +USD 17,241.00, leaving +USD 1.00, exactly the USD 1.00 allowed, which is explained." Proposal: `for the analyst, rule which figure is right from the parts set out`. |

- `get_reconciliation_review` with `DTRC-499` answers 404: "No reconciliation request with id DTRC-499. The reporting and metrics system holds no reconciliation request with that id. Nothing else was looked up and nothing was saved."
