### Pipeline Inspection Anomaly Review

Inline inspection runs (ILR-) of the pipelines between Tolland Alpha and the Brackwater terminal and the infield lines, each with the pipeline's design data and its anomalies (ANM-). One read, `get_anomaly_review_case`, gives the inspection run whole with every rule measured; `save_anomaly_review` saves a draft and `list_anomaly_reviews` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| PIA-1 | immediate response | Metal loss of 80% of the wall or more, or a dent with metal loss, is marked immediate, with its response due 5 days after the report was received. |
| PIA-2 | scheduled response | Metal loss of 50% to under 80% of the wall, or a dent of 6% of the diameter or more, is marked scheduled, with its response due 180 days after the report. Exactly 50%, or exactly 6%, is scheduled, and the row says so. |
| PIA-3 | monitoring | Any other metal loss or dent is marked monitor. |
| PIA-4 | the features covered | A feature other than metal loss or a dent is marked rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `ILR-2001` | Metal loss needing immediate response, and exactly 50% scheduled | PIA-1 immediate; PIA-2 scheduled; PIA-3 monitor | for the pipeline integrity engineer, anomalies needing immediate response |
| `ILR-2002` | A dent to schedule | PIA-2 scheduled; PIA-3 monitor | for the pipeline integrity engineer, anomalies to schedule |
| `ILR-2003` | A dent with metal loss | PIA-1 immediate; PIA-3 monitor | for the pipeline integrity engineer, anomalies needing immediate response |
| `ILR-2004` | A feature the rules do not cover | PIA-4 rules silent; PIA-3 monitor | for the pipeline integrity engineer, the anomaly rules are silent |
| `ILR-2099` | Not held | The read answers 404: "No inspection run with id ILR-2099. The integrity system holds no inspection run with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/pipeline-inspection-anomaly-review/tests.yaml) give the least a right reply holds.
