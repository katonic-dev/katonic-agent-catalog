### Published editions of operational dashboards

An edition of an operational dashboard is published with its cells, each a figure for the period against the period before and tied to a metric where one is defined, and the notes its operators wrote. The cases are the editions DTPB-701 to DTPB-703, of DTB-2, DTB-3 and DTB-1. Dashboard Summary Draft works here: a model picks the headline and the note, and the system measures the picks, checks the note's figures and ties every figure to its cell.

`get_summary_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_summary_question` gives the cells, the notes and the two closed lists, and names no person; `get_summary_review` takes the model's answer as JSON text and measures it. `get_summary_rules` gives the rules and the rule on the words a pick rests on.

#### The summary rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| DT-DS-1 | Headline: The cell the summary leads with, picked with the words of the edition it rests on, with its figure against the period before. | None. |
| DT-DS-2 | Explanation: The note of the edition that explains the headline, picked with its words, or none. | None. |
| DT-DS-3 | Figures checked: Every number of the note picked is a figure of a cell of the edition. A number no cell holds is named. | A number of the note no cell holds is named, never kept quiet. |
| DT-DS-4 | Other movements: Every other cell, with its figure against the period before. | None. |
| DT-DS-5 | Definitions: The metric definition of each cell, where one is defined. | None. |

#### Dashboard Summary Draft

Table heading `Draft dashboard summary. For the report owner. Not sent.`, columns `| # | Rule | What the edition shows | Source | Mark |`, one row for each rule. Marks: `proposed`, `check the words`, `not a choice`, `none fits`, `no note`, `all in the report`, `figure not in the report`, `nothing to check`, `on file`. Proposals, the first that applies: `for the report owner, a pick is missing or not on its list: write the summary by hand`; `for the report owner, no cell fits as the headline: write the summary by hand`; `for the report owner, a note holds a figure the edition does not: check it before the summary is sent`; `for the report owner, check the words a pick rests on, then edit and send the summary`; otherwise `for the report owner, edit the summary and send it`. Saved with `save_dashboard_summary` (draft); `list_dashboard_summaries` lists the drafts. The agent's folder is [data-analytics/agents/dashboard-summary-draft](../data-analytics/agents/dashboard-summary-draft/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTPB-701 | A figure not in the edition. | DTPB-701 of DTB-2; the note N1 says 1,240 units were written off. | DT-DS-1 proposed: "Days of cover, Northgate (C1): 9.8 days against 12.1 days, down 2.3 days; from the words "Days of cover, Northgate"." DT-DS-3 figure not in the report: "The note N1 holds 1,240, which no cell of the edition holds." To settle first: DT-DS-3. Proposal: `for the report owner, a note holds a figure the edition does not: check it before the summary is sent`. |
| DTPB-702 | Every figure in the edition. | DTPB-702 of DTB-3; its cells are the rows of DTT-20 service.VisitPerformance for the last whole week and for the week before it, so its rates are the ones an answer to a business question gives; the note N1 gives 412 visits, the figure of C3. | The headline and the note are proposed from the edition's own words, and every figure of the note is in the edition. DT-DS-3 all in the report: "Every figure of the note N1, 412, is a figure of a cell of the edition." DT-DS-5 on file: "DTL-3 First-time fix rate is SUM(FirstTimeFixRate * Visits) / SUM(Visits) over DTT-20. No metric is defined for C3." Proposal: `for the report owner, edit the summary and send it`. |
| DTPB-703 | A quiet edition. | DTPB-703 of DTB-1; orders and net revenue nearly unchanged. | The headline and the note are proposed from the edition's own words, and every figure of the note is in the edition. DT-DS-4 on file: "Net revenue (C2): USD 919,424 against USD 908,976, up USD 10,448." Proposal: `for the report owner, edit the summary and send it`. |

- `get_summary_review` with `DTPB-499` answers 404: "No edition with id DTPB-499. The reporting and metrics system holds no published edition with that id. Nothing else was looked up and nothing was saved."
