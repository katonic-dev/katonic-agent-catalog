### Fiscal Meter Verification Review

Fiscal meter reviews (FMR-) of the export oil meters and the fuel gas meter, each with the meter's provings (MPV-) and the calibrations of its secondary instruments. One read, `get_meter_review_case`, gives the meter review whole with every rule measured; `save_meter_review` saves a draft and `list_meter_reviews` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| FMV-1 | the proving | A meter whose latest proving is within 30 days of the review is marked met; older is marked out of date. Exactly 30 days is in date, and the row says so. |
| FMV-2 | the meter factor | A latest meter factor between 0.9950 and 1.0050 is marked met; outside them is marked outside limits. |
| FMV-3 | the drift | A meter factor within 0.25% of the one before it is marked met; a larger change is marked drifting. |
| FMV-4 | the secondary instruments | Transmitters all calibrated within 90 days are marked met; any older is marked out of date. |
| FMV-5 | the meters covered | A meter that is not a fiscal oil meter has one row, marked rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `FMR-2101` | A meter in order, proved exactly 30 days before | FMV-1 met; FMV-2 met; FMV-3 met; FMV-4 met | for the measurement engineer, the meter in order |
| `FMR-2102` | A meter factor outside its limits and drifting | FMV-1 met; FMV-2 outside limits; FMV-3 drifting; FMV-4 met | for the measurement engineer, meters to correct or prove |
| `FMR-2103` | A proving and a calibration out of date | FMV-1 out of date; FMV-2 met; FMV-3 met; FMV-4 out of date | for the measurement engineer, meters to correct or prove |
| `FMR-2104` | A meter the rules do not cover | FMV-5 rules silent | for the measurement engineer, the meter rules are silent |
| `FMR-2199` | Not held | The read answers 404: "No meter review with id FMR-2199. The hydrocarbons system holds no meter review with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/fiscal-meter-verification-review/tests.yaml) give the least a right reply holds.
