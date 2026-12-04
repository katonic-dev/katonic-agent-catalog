### The week's operational metrics

Security monitoring keeps a case log with one line for each case: the day it was opened, the minutes from its alert to its triage, the day it was closed and the hours that took, and its disposition. A reporting period is a week. The targets are a median of 30 minutes to triage, a median of 24 hours to close, and no open case older than 7 days. The cases are SEMP-9951 to SEMP-9953. Security Operations Metrics Report works here.

`get_period_metrics` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_metric_rules` gives the metric rules and the targets.

#### Security Operations Metrics Report

Table heading `Draft metrics report. For the security operations lead. Not sent.`, columns `| # | Metric | What the records show | Source | Mark |`, one row for each rule. Marks: `target missed`, `target met`, `reported`. Proposals, the first that applies: `for the security operations lead, say what is done about each metric marked target missed before the report goes out`; otherwise `for the security operations lead, send the report: every target is met`. Saved with `save_metrics_report` (draft); `list_metrics_reports` lists the drafts. The agent's folder is [security/agents/security-operations-metrics-report](../security/agents/security-operations-metrics-report/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| SEMP-9951 | A median exactly at its target. | SEMP-9951 covers the cases SECA-5 to SECA-11. | Every target of the period is met. SE-OM-3 target met: "The median time from alert to triage is 30 minutes over 7 cases, exactly the target; the target is 30 minutes. The longest was 55 minutes." Proposal: `for the security operations lead, send the report: every target is met`. |
| SEMP-9952 | Missed targets, and a case exactly at the age limit. | SEMP-9952 covers the cases SECA-12 to SECA-19; SECA-6 and SECA-11 are still open from the week before. | SE-OM-3 target missed: "The median time from alert to triage is 34 minutes over 8 cases; the target is 30 minutes. The longest was 60 minutes." SE-OM-4 target met: "The median time from opening to closing is 21 hours over 6 closed cases; the target is 24 hours. The longest was 50 hours." SE-OM-5 target missed: "4 cases open at the end of the period: SECA-6 (opened 17 Nov 2026, 12 days before the end), SECA-11 (opened 22 Nov 2026, 7 days before the end), SECA-18 (opened 28 Nov 2026, 1 day before the end) and SECA-19 (opened 29 Nov 2026, the last day of the period). 1 case older than 7 days: SECA-6. SECA-11 was opened exactly 7 days before the end, which is not older." To settle first: SE-OM-3, SE-OM-5. Proposal: `for the security operations lead, say what is done about each metric marked target missed before the report goes out`. |
| SEMP-9953 | Every target met. | SEMP-9953 covers the cases SECA-1 to SECA-4. | Every target of the period is met. SE-OM-1 reported: "4 cases opened in the period, 4 of them closed and 0 still open at its end." SE-OM-5 target met: "No case is open at the end of the period." Proposal: `for the security operations lead, send the report: every target is met`. |

- `get_period_metrics` with `SEMP-9199` answers 404: "No reporting period with id SEMP-9199. Security monitoring holds no reporting period with that id. Nothing else was looked up and nothing was saved."
