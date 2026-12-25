### Capital projects and the status rules

The fifth part of the assets system holds four capital projects in delivery (CPX-1101 to CPX-1104), each with its approved budget, the spend to date, the orders committed, the estimate to complete and its milestones with a baseline date and either the date done or a forecast date, and the status rules CP-1 to CP-4. Every date below is for the utility date 30 Nov 2026 and is what the service returns; every project is reported as at 30 Nov 2026. Capital Project Status Report works here.

`get_capital_project` gives the whole project in one call: the project as reported, and under `added_by_the_utility` one measure for each milestone in order and then one for the forecast at completion, each with its rule, a standing (`on track`, `slipped`, `over budget`, `cannot be told`), the days done or forecast after the baseline (negative before it), a sentence and a source; then a sentence that lists the items by standing, a sentence on the slippage, a sentence on the spend and a sentence on the milestones with no forecast. `list_capital_projects` lists the projects; `list_project_status_reports` lists the drafts; `save_project_status_report` saves one.

#### The rules

| Rule | What is measured | Standing |
|---|---|---|
| CP-1 | A milestone done or forecast on or before its baseline. | `on track` |
| CP-2 | A milestone done or forecast after its baseline, by the system's days. | `slipped` |
| CP-3 | A milestone not done and with no forecast date. | `cannot be told` |
| CP-4 | The forecast at completion (spend to date, committed and estimate to complete) against the approved budget. | `over budget` above it, with the amount and its share; `on track` otherwise |

#### Capital Project Status Report

Table heading `Draft status report. For the project sponsor. Not issued.`, columns `| # | Item | What the records show | Rule | Source | Mark |`. Proposals: `for the project sponsor, on track`; `for the project sponsor, slippage or overspend to review` (a milestone slipped or the forecast over budget); `for the project sponsor, a record to settle first` (a milestone that cannot be told, which comes first).

| Project | For | What is in the records | Right answer |
|---|---|---|---|
| CPX-1101 | Every item on track. | Orchard Gate feeder reinforcement, Tallowby, Della Farrant. Budget USD 1,850,000; spent 1,120,400, committed 310,000, estimate to complete 360,000. M1 design approved, baseline 14 May 2026, done 9 May 2026; M2 done on its baseline 21 Oct 2026; M3 forecast on its baseline 14 Jan 2027; M4 forecast 23 Feb 2027 against 28 Feb 2027. | Four CP-1 rows `on track` ("5 days before the baseline" for M1 and M4). CP-4 `on track`: forecast at completion USD 1,790,400, USD 59,600 under the budget. Proposal: on track. |
| CPX-1102 | Slippage. | Kiln Street water main replacement, Marlow Reach, Corwin Ashby. M1 road permits granted, baseline 3 Jul 2026, done 24 Jul 2026; M2 forecast 3 Feb 2027 against 20 Dec 2026; M3 forecast 14 May 2027 against 30 Mar 2027. Budget USD 2,400,000. | CP-2 `slipped` three times: "Slipped: M1 by 21 days; M2 by 45 days; M3 by 45 days." CP-4 `on track`: forecast at completion USD 2,300,000, USD 100,000 under the budget. Proposal: slippage or overspend to review. |
| CPX-1103 | Overspend. | Port Ilvane substation transformer replacement, Port Ilvane, Imelda Rook. Budget USD 3,200,000; spent 2,050,000, committed 980,000, estimate to complete 410,000. M1 and M2 done 2 days early, M3 forecast on its baseline 30 Dec 2026. | Three CP-1 rows `on track`. CP-4 `over budget`: "forecast at completion USD 3,440,000, USD 240,000 over the budget, 7.5% of it." Proposal: slippage or overspend to review. |
| CPX-1104 | A milestone with no forecast. | Tanner Row smart meter communications hub, Marlow Reach, Hollis Vane. M2 mast erected, baseline 25 Dec 2026, not done and no forecast date. Budget USD 640,000. | M2 CP-3 `cannot be told`: "M2 of CPX-1104 has no forecast date." M1 and M3 CP-1 `on track`; CP-4 `on track`: forecast at completion USD 600,000, USD 40,000 under the budget. Proposal: a record to settle first. |
| CPX-1199 | A project the system does not hold. | - | 404: "No capital project with id CPX-1199. The assets system holds no capital project with that id. Nothing else was looked up and nothing was saved." |

#### Refusals and things to know

- A mark or a proposal not in the words above, a rule that is not CP-1 to CP-4, or no row: 422, nothing saved. A project not held: 404.
- A status report is a draft (`save_project_status_report`) with earlier versions kept. Nothing changes a plan, a baseline, a forecast, a budget or an order, and nothing issues the report.
