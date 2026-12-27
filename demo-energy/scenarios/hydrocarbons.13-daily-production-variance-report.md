### Daily Production Variance Report

Daily production reports (DPR-) of the Tolland Alpha installation, each with every well's oil for the day and the downtime and cause the operators recorded, read against the well tests (WTR-) and their decisions. One read, `get_variance_report_case`, gives the daily production report whole with every rule measured; `save_variance_report` saves a draft and `list_variance_reports` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| DPV-1 | the expected rate | A well's expected rate is the oil rate of its latest accepted well test taken in the 90 days up to the report's day. Each row's sentence names that well test and its date. |
| DPV-2 | the tolerance | A well whose oil for the day is within 10% of its expected rate is on target. Exactly 10% is within the tolerance, and the row says so. |
| DPV-3 | the recorded cause | A well more than 10% away from its expected rate is off target, with the downtime and cause the operators recorded for the day. One with no downtime and no cause recorded is marked no cause recorded. |
| DPV-4 | no expected rate | A well with no accepted well test in the 90 days has no expected rate: the row is marked rules silent and names the well tests held. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `DPR-1101` | Every well on target | DPV-2 on target; DPV-2 on target; DPV-2 on target | for the production engineer, every well on target |
| `DPR-1102` | A well off target with its downtime recorded, and a well exactly 10% under its expected rate | DPV-3 off target; DPV-2 on target; DPV-2 on target | for the production engineer, wells off target to look into |
| `DPR-1103` | A well off target with no cause recorded | DPV-2 on target; DPV-3 no cause recorded; DPV-2 on target | for the production engineer, wells off target to look into |
| `DPR-1104` | A well with no accepted well test in the 90 days | DPV-2 on target; DPV-2 on target; DPV-2 on target; DPV-4 rules silent | for the production engineer, the variance rules are silent |
| `DPR-1199` | Not held | The read answers 404: "No daily production report with id DPR-1199. The hydrocarbons system holds no daily production report with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/daily-production-variance-report/tests.yaml) give the least a right reply holds.

The expected rates follow the decisions on the well tests. Accepting `WTR-1206` with `decide_well_test` makes 3,900 bbl a day the expected rate of well TA-05 from the day of that test: its rows in `DPR-1101` and `DPR-1102` turn from on target to no cause recorded, and `DPR-1103`, of the day before the test, stays as it is.
