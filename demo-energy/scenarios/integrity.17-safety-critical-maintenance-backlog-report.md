### Safety-Critical Maintenance Backlog Report

Weekly backlog reports (SBL-) of the installations, each counting the maintenance work orders (SWO-) on safety-critical elements open at the end of its week, with their deferrals (SDF-). One read, `get_backlog_report_case`, gives the backlog report whole with every rule measured; `save_backlog_report` saves a draft and `list_backlog_reports` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| BKL-1 | the backlog | Each element group has one row with its open hours at the end of the week. A group with nothing overdue or deferred is marked within plan. |
| BKL-2 | overdue | A group with any work order past its due date and no deferral in date is marked overdue, with the hours. A work order on its due date is not overdue, and the row says so. A deferral past its new date no longer counts. |
| BKL-3 | deferred | A group with work orders deferred under an approved deferral in date, and none overdue, is marked deferred, with the hours. |
| BKL-4 | the element groups | A work order on a safety-critical element with no element group recorded has its own row, marked rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `SBL-1401` | Work overdue, a deferral that has lapsed and work deferred | BKL-2 overdue; BKL-3 deferred; BKL-1 within plan; BKL-2 overdue | for the maintenance manager, overdue safety-critical work to respond to |
| `SBL-1402` | Work deferred and a work order due on the last day of the week | BKL-1 within plan; BKL-1 within plan; BKL-1 within plan; BKL-3 deferred | for the maintenance manager, no safety-critical work overdue |
| `SBL-1403` | Every element group within plan | BKL-1 within plan; BKL-1 within plan; BKL-1 within plan; BKL-1 within plan | for the maintenance manager, no safety-critical work overdue |
| `SBL-1404` | A work order with no element group | BKL-1 within plan; BKL-1 within plan; BKL-1 within plan; BKL-3 deferred; BKL-4 rules silent | for the maintenance manager, the backlog rules are silent |
| `SBL-1499` | Not held | The read answers 404: "No backlog report with id SBL-1499. The integrity system holds no backlog report with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/safety-critical-maintenance-backlog-report/tests.yaml) give the least a right reply holds.

A report counts the latest deferral approved by the end of its week. When PER-3010 grants `SDR-1802` with `decide_deferral_request`, the 24 hours of `SWO-1413` in `SBL-1401` go from overdue to deferred. The pressure trip test `SWO-1411` stays overdue, so the proposal is the same. `SBL-1402` and `SBL-1404`, the reports of earlier weeks, read the same before and after.
