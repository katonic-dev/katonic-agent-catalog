### Well Intervention Candidate List

Monthly intervention candidate screens (WIS-) of the Tolland Deep field, each with every well's oil rate and expected decline, read with the well tests (WTR-) and the past interventions (WIN-). One read, `get_candidate_list_case`, gives the intervention screen whole with every rule measured; `save_candidate_list` saves a draft and `list_candidate_lists` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| WIR-1 | the decline | A well whose decline over six months exceeds its expected decline by 10 points or less is marked not a candidate. Exactly 10 points is not more, and the row says so. |
| WIR-2 | a recent intervention | A well over the decline line that was intervened on in the 180 days before the screen is marked intervened recently, with that intervention and its cost. |
| WIR-3 | the test | A well over the decline line with no accepted well test in the 90 days up to the screen is marked test needed. |
| WIR-4 | the rate history | A well with no oil rate six months before the screen is marked rules silent. |
| WIR-1 to WIR-3 | a candidate | A well over the decline line, not intervened on recently and with its rate confirmed by a test is marked candidate, with the test and its last intervention and cost. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `WIS-1601` | A candidate, a well intervened recently and a well that needs a test | WIR-1 not a candidate; WIR-1 to WIR-3 candidate; WIR-2 intervened recently; WIR-3 test needed | for the production engineer, candidate wells to choose from |
| `WIS-1602` | A decline exactly 10 points over the expected | WIR-1 not a candidate; WIR-1 not a candidate; WIR-1 not a candidate | for the production engineer, no candidate well this month |
| `WIS-1603` | A well with no rate history | WIR-1 not a candidate; WIR-4 rules silent | for the production engineer, the candidate rules are silent |
| `WIS-1604` | A candidate with an earlier intervention named | WIR-1 not a candidate; WIR-1 to WIR-3 candidate | for the production engineer, candidate wells to choose from |
| `WIS-1699` | Not held | The read answers 404: "No intervention screen with id WIS-1699. The hydrocarbons system holds no intervention screen with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/well-intervention-candidate-list/tests.yaml) give the least a right reply holds.

A well that needs a test becomes a candidate when a test of it is accepted with `decide_well_test`. The first arrival of `well-test-recorded`, a complete test of well TA-09, does this in `WIS-1601` once it is accepted; [Well Test Validation](#well-test-validation) has the case.
