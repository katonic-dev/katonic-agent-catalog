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

#### Steps and decisions on a change

Two operations are changes, each made in the name of a member of staff and given to no agent. `record_change_step` records one review, one approval or the pre-start-up review, and decides nothing. `decide_change` approves or rejects a change on a saved change review. They are held to MC-1 to MC-6 and to the decision rules AR-1 to AR-3, AR-8 and AR-9. An approved change is not put into use, and a rejected change takes no further step.

| Step | Signed by | Needs |
|---|---|---|
| discipline engineer, a review | the discipline engineer, PER-3011 | nothing more |
| process safety, a review | the process safety engineer, PER-3008 | nothing more |
| HAZOP, a review | the process safety engineer, PER-3008 | the reference of the study |
| area supervisor, an approval | the area supervisor, PER-3002 | every review of the class recorded |
| asset manager, an approval | the asset manager, PER-3009 | every review of the class recorded |
| technical authority, an approval | the technical authority, PER-3010 | every review of the class recorded |
| pre-start-up review | the area supervisor, PER-3002 | its reference, and a change that is approved or in use |

A low risk change is decided by the area supervisor, a medium risk change by the asset manager and a high risk change by the technical authority. A change with no risk class can only be rejected, by any of the three. A rejection gives its reason.

| Case | What is asked | Right answer |
|---|---|---|
| `MOC-3101` | PER-3009 approves it | Approved. The change runs exactly 90 days, which is within MC-4 |
| `MOC-3101` | PER-3010 approves it | Refused, AR-1: a medium risk change is decided by the asset manager |
| `MOC-3101` | A HAZOP is recorded | Refused, MC-2: a medium risk change needs none |
| `MOC-3102` | PER-3010 approves it as it stands | Refused, MC-2 and MC-3: the HAZOP and the technical authority's approval are missing |
| `MOC-3102` | The technical authority's approval is recorded before the HAZOP | Refused, MC-2 and AR-8 |
| `MOC-3102` | PER-3008 records the HAZOP with its reference, then PER-3010 the approval | Both recorded. The review gives "for the change authority, ready for decision", so a change review saved before them no longer agrees with the rules. With another saved, PER-3010 approves the change, and the shutdown `TAR-7103` is in line with the scope rules |
| `MOC-3103` | PER-3002 approves it | Refused, MC-4 and AR-9: it runs 120 days, and PER-3002 owns it |
| `MOC-3103` | PER-3002 rejects it with a reason | Rejected |
| `MOC-3104` | PER-3002 records the pre-start-up review with its reference | Recorded, and no item is missing |
| `MOC-3104` | It is approved | Refused, AR-2: it is in use |
| `MOC-3105` | A step is recorded, or it is approved | Refused, MC-1: it has no risk class |
| `MOC-3107` | It is approved | Refused, AR-2: it is approved already |

The arrival `change-raised` (MOC-3170 onward) raises, in turn, the clamp of `MOC-3101` and the injection point of `MOC-3102` a second time. A change that arrives is raised on the company date with no review and no approval recorded, so both read "for the change authority, items missing before decision". For the first, PER-3011 records the discipline engineer's review, PER-3008 the process safety review and PER-3009 the asset manager's approval, and PER-3009 then approves it on a saved review. The second also needs the HAZOP and the technical authority's approval, and PER-3010 decides it.

These answers stand on any company date.
