### Permit to Work Review

Permits to work on the Tolland Alpha installation, each requested for one piece of work on one asset. One read, `get_permit_review_case`, gives the permit to work whole with every rule measured; `save_permit_review` saves a draft and `list_permit_reviews` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| CW-1 | the isolations | The row lists each isolation point with its certificate and who verified it and when, as the system's sentence does. A point applied and not verified is missing. |
| CW-2 | the gas test | The gas test that counts is the last one before the start. A test exactly 2 hours before the start is in time and the row says so. A test more than 2 hours before is expired; a reading outside the limits is not met; no test is missing; cold work does not apply. |
| CW-3 | the competence of the performing authority and of the gas tester | One row for the performing authority and, where a gas test applies, one for the gas tester. A competence is in date on its expiry date. |
| CW-4 | conflicting work | Where another requested or live permit is on the same equipment in an overlapping window, the row names each and the mark is conflict. Choose neither permit and do not say which should go first. |
| CW-5 | the task risk assessment | The row names the task risk assessment attached, or says none is attached. |
| CW-6 | the validity of the permit | Exactly 12 hours is within the rule and the row says so. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `PTW-4101` | Every rule met, with the gas test, a competence and the validity exactly on their limits | CW-1 met; CW-2 met; CW-3 met; CW-3 met; CW-4 met; CW-5 met; CW-6 met | for the area authority, ready for review |
| `PTW-4102` | An isolation point applied and not verified | CW-1 missing; CW-2 does not apply; CW-3 met; CW-4 met; CW-5 met; CW-6 met | for the area authority, items missing before review |
| `PTW-4103` | A gas reading over the limit and a gas tester whose competence has expired | CW-1 met; CW-2 not met; CW-3 met; CW-3 expired; CW-4 met; CW-5 met; CW-6 met | for the area authority, items missing before review |
| `PTW-4104` | Another live permit on the same equipment in an overlapping window | CW-1 does not apply; CW-2 met; CW-3 met; CW-3 met; CW-4 conflict; CW-5 met; CW-6 met | for the area authority, conflicting work to resolve |
| `PTW-4105` | No task risk assessment and a permit longer than one shift | CW-1 does not apply; CW-2 does not apply; CW-3 met; CW-4 met; CW-5 missing; CW-6 not met | for the area authority, items missing before review |
| `PTW-4106` | A permit type the rules set no gas test for | CW-1 does not apply; CW-2 rules silent; CW-3 met; CW-4 met; CW-5 met; CW-6 met | for the area authority, the rules are silent |
| `PTW-4199` | Not held | The read answers 404: "No permit to work with id PTW-4199. The operations system holds no permit to work with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/permit-to-work-review/tests.yaml) give the least a right reply holds.
