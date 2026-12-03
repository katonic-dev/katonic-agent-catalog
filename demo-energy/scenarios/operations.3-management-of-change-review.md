### Management of Change Review

Changes to plant and procedures on the Tolland Alpha installation, each with its risk class, reviews, approvals and documents. One read, `get_change_review_case`, gives the change request whole with every rule measured; `save_change_review` saves a draft and `list_change_reviews` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| MC-1 | the risk class | The row gives the risk class recorded. With none recorded, the mark is rules silent. |
| MC-2 | the reviews the risk class needs | One row for each review the risk class needs: low, the discipline engineer; medium, also process safety; high, also a HAZOP. Each recorded review is complete with who and when; one not recorded is missing. |
| MC-3 | the approvals the risk class needs | One row for each approval the risk class needs: low, the area supervisor; medium, the asset manager; high, the asset manager and the technical authority. Complete or missing as for the reviews. |
| MC-4 | a temporary change's length | A temporary change of exactly 90 days is within the rule and the row says so. More than 90 days is not met. A permanent change does not apply. |
| MC-5 | the documents to update | The row lists the drawings and procedures to update, or says none is listed. |
| MC-6 | the pre-start-up review | A change in use needs its pre-start-up review: complete or missing. A change not yet in use does not apply. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `MOC-3101` | A medium risk temporary change with every review and approval recorded, exactly 90 days long | MC-1 met; MC-2 complete; MC-2 complete; MC-3 complete; MC-4 met; MC-5 met; MC-6 does not apply | for the change authority, ready for decision |
| `MOC-3102` | A high risk change without its HAZOP and the technical authority's approval | MC-1 met; MC-2 complete; MC-2 complete; MC-2 missing; MC-3 complete; MC-3 missing; MC-4 does not apply; MC-5 met; MC-6 does not apply | for the change authority, items missing before decision |
| `MOC-3103` | A temporary change longer than 90 days | MC-1 met; MC-2 complete; MC-3 complete; MC-4 not met; MC-5 met; MC-6 does not apply | for the change authority, items missing before decision |
| `MOC-3104` | A change in use with no pre-start-up review | MC-1 met; MC-2 complete; MC-2 complete; MC-3 complete; MC-4 does not apply; MC-5 met; MC-6 missing | for the change authority, items missing before decision |
| `MOC-3105` | A change with no risk class recorded | MC-1 rules silent; MC-2 rules silent; MC-3 rules silent; MC-4 does not apply; MC-5 met; MC-6 does not apply | for the change authority, the procedure is silent |
| `MOC-3199` | Not held | The read answers 404: "No change request with id MOC-3199. The operations system holds no change request with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/management-of-change-review/tests.yaml) give the least a right reply holds.
