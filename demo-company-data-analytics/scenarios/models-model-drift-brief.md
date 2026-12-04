### Monitoring weeks

A monitoring week holds, for each input a deployed model monitors, the population stability index of the week's values against the training baseline, and the model's measure of performance for the week against its baseline, with the tolerance the model owner set. The brief gives the input drift, the performance and a retrain-or-hold note. The cases are the weeks DTO-101 to DTO-104 of the models DTM-1 to DTM-4. Model Drift Brief works here.

`get_monitoring_week_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_drift_rules` gives the rules.

#### The rules of a model drift brief

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| DT-DF-1 | Input drift: An input has drifted where the population stability index of the week's values against the training baseline is above 0.2. An index of exactly 0.2 has not drifted. | An index of exactly 0.2 has not drifted. |
| DT-DF-2 | Performance: Performance is degraded where the week's measure is worse than the training baseline by more than the tolerance the model owner set. Where the outcomes of the week are not yet on file, performance is not measured. | None. |
| DT-DF-3 | Retrain or hold: The note is retrain to consider where performance is degraded, or where an input has drifted and performance is not measured; it is hold otherwise. | Drift with performance held is a hold; drift with performance not measured is retrain to consider. |

#### Model Drift Brief

Table heading `Draft model drift brief. For the model owner. Not issued.`, columns `| # | Rule | What the monitoring shows | Source | Mark |`, one row for each rule. Marks: `stable`, `drifted`, `held`, `degraded`, `not measured`, `hold`, `retrain to consider`. Proposals, the first that applies: `for the model owner, weigh retraining the model: the brief shows drift or a drop in performance`; `for the model owner, hold, and read the performance when the outcomes of the week are on file`; otherwise `for the model owner, hold: no drop in performance`. Saved with `save_drift_brief` (draft); `list_drift_briefs` lists the drafts. The agent's folder is [data-analytics/agents/model-drift-brief](../data-analytics/agents/model-drift-brief/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTO-101 | Nothing to act on. | DTO-101 of DTM-1; every index below 0.2; the error 9.8 against 9.1, tolerance 5. | No input has drifted and performance held. DT-DF-2 held: "The mean absolute percentage error of the week was 9.80 over 1,240 rows scored, against 9.10 at training (lower is better): 0.70 worse, within the tolerance of 5.00." Proposal: `for the model owner, hold: no drop in performance`. |
| DTO-102 | Drift and a drop in performance. | DTO-102 of DTM-2; carrier 0.31, distance exactly 0.20; the area under the curve 0.71 against 0.80, tolerance 0.05. | DT-DF-1 drifted: "The population stability index of each input against the training baseline: carrier 0.31; distance 0.20; order size 0.09. The input carrier is above 0.20 and has drifted. The input distance, at exactly 0.20, has not drifted." DT-DF-2 degraded: "The area under the curve of the week was 0.71 over 3,820 rows scored, against 0.80 at training (higher is better): 0.09 worse, more than the tolerance of 0.05." DT-DF-3 retrain to consider: "Retrain to consider, as performance is degraded." Proposal: `for the model owner, weigh retraining the model: the brief shows drift or a drop in performance`. |
| DTO-103 | Performance not measured. | DTO-103 of DTM-3; every index below 0.2; no outcomes of the week on file. | DT-DF-2 not measured: "The outcomes of the week are not yet on file, so the mean absolute error in minutes of the week is not measured; the training baseline is 14.00." Proposal: `for the model owner, hold, and read the performance when the outcomes of the week are on file`. |
| DTO-104 | Drift without a drop in performance. | DTO-104 of DTM-4; days of cover 0.26; the area under the curve 0.83 against 0.84, tolerance 0.05. | DT-DF-1 drifted: "The population stability index of each input against the training baseline: days of cover 0.26; supplier lead time 0.08. The input days of cover is above 0.20 and has drifted." DT-DF-3 hold: "Hold, as performance held, although an input has drifted." Proposal: `for the model owner, hold: no drop in performance`. |

- `get_monitoring_week_review` with `DTO-499` answers 404: "No monitoring week with id DTO-499. The model operations system holds no monitoring week with that id. Nothing else was looked up and nothing was saved."
