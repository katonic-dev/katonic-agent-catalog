### Well Test Validation

Well tests (WTR-) of the Tolland Alpha wells, each with its method, duration, stable period, separator readings and the production engineer's decision. One read, `get_test_validation_case`, gives the well test whole with every rule measured; `save_test_validation` saves a draft and `list_test_validations` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| WTV-1 | the duration | A test that ran for at least 12 hours is marked met; a shorter one not met. Exactly 12 hours meets the rule, and the row says so. |
| WTV-2 | the stable period | A test that ended with at least 6 hours of stable flow is marked met; less is not met. |
| WTV-3 | the separator readings | A test with the oil rate, the water cut and the gas rate recorded is marked met; one with any of them not recorded is marked missing. |
| WTV-4 | the earlier tests | A test whose oil rate is within 25% of the well's latest accepted test before it is marked met; a larger change is marked to query. A well with no earlier accepted test is marked no earlier test. |
| WTV-5 | the method | A test taken by a method other than the test separator has one row, marked rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `WTR-1203` | A valid test of exactly 12 hours | WTV-1 met; WTV-2 met; WTV-3 met; WTV-4 met | for the production engineer, valid for allocation |
| `WTR-1204` | A test too short and not stable long enough | WTV-1 not met; WTV-2 not met; WTV-3 met; WTV-4 no earlier test | for the production engineer, not valid for allocation |
| `WTR-1206` | A rate 30% over the earlier accepted test | WTV-1 met; WTV-2 met; WTV-3 met; WTV-4 to query | for the production engineer, a change to query before use |
| `WTR-1207` | A test by a multiphase meter | WTV-5 rules silent | for the production engineer, the test rules are silent |
| `WTR-1208` | A test with no gas rate recorded | WTV-1 met; WTV-2 met; WTV-3 missing; WTV-4 no earlier test | for the production engineer, not valid for allocation |
| `WTR-1299` | Not held | The read answers 404: "No well test with id WTR-1299. The hydrocarbons system holds no well test with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/well-test-validation/tests.yaml) give the least a right reply holds.
