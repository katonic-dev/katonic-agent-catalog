### Production Deferment Report

Months of production loss records of the Tolland Deep field, each with the planned and actual oil production and the loss records (DFL-) with their cause codes. One read, `get_deferment_report_case`, gives the month whole with every rule measured; `save_deferment_report` saves a draft and `list_deferment_reports` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| PDR-1 | the losses by cause | Each cause code with losses in the month has one row, with its barrels and hours and each loss record named, marked planned loss or unplanned loss as the code library says. |
| PDR-2 | the reconciliation | One row sets the sum of the loss records against the planned production less the actual. Within 2% of the planned production is marked reconciled; more is marked unexplained gap. Exactly 2% is within the tolerance, and the row says so. |
| PDR-3 | the uptime | The facility uptime is given in the headline, from the hours of losses with no well named. |
| PDR-4 | the cause codes | A loss record with no cause code, or a code the library does not hold, has its own row, marked rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `2026-10` | Losses by cause that explain the month's deferment | PDR-1 planned loss; PDR-1 unplanned loss; PDR-1 unplanned loss; PDR-2 reconciled | for the production manager, figures ready to accept |
| `2026-09` | A difference of exactly 2% of the plan | PDR-1 planned loss; PDR-1 unplanned loss; PDR-2 reconciled | for the production manager, figures ready to accept |
| `2026-08` | A deferment the loss records do not explain | PDR-1 planned loss; PDR-1 unplanned loss; PDR-2 unexplained gap | for the production manager, deferment the loss records do not explain |
| `2026-07` | A loss record with no cause code | PDR-1 unplanned loss; PDR-4 rules silent; PDR-2 reconciled | for the production manager, the deferment rules are silent |
| `2026-11` | Not held | The read answers 404: "No production deferment records for the period 2026-11. The hydrocarbons system holds no month of production deferment records with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/production-deferment-report/tests.yaml) give the least a right reply holds.
