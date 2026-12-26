### Who decides in the cloud system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_cloud_authority_rules` gives the rules of who decides, each with the person who holds it. IT-AU-1, nobody decides on their own request, stands for every change and is on the page of the identity system.

| Rule | What it says | Who holds it |
|---|---|---|
| IT-AU-51 | A commitment to the cloud provider: The IT finance manager approves or refuses a commitment. One of USD 10,000.00 or more is approved by the chief financial officer as well. (ITP-17, ITP-27) | IT finance manager: Ythan Carne (EMP-3614); chief financial officer: Corin Vasselby (EMP-3001), when the commitment costs USD 10,000.00 or more |
| IT-AU-52 | A showback run: The IT finance manager signs a showback run off. (ITP-26) | IT finance manager: Ythan Carne (EMP-3614) |

Two operations marked (change) make these decisions, and no agent is given one: a person calls it, or a workflow step after a person's approval. Each rests on a saved draft, named by its version. The save keeps a draft as it is sent, and the change is where a wrong one is caught: a row whose mark is not the present standing refuses the change with 409. Each case below starts from the draft a right agent saves on the record. CCP-8608 to CCP-8610, CSB-8806 and CSB-8807 are held for these changes and are in no agent's cases. What a change does stands until the system is reset with `POST /admin/reset/cloud`. Every case stands on every company date.

#### Decide on a commitment

`decide_commitment_proposal` buys the commitment of a proposal, or refuses it with a reason. The units and the cost are the system's own: the caller gives neither. Below USD 10,000.00 the approval of the IT finance manager buys. From USD 10,000.00 on, exactly that included, the chief financial officer approves as well, in either order, and the first approval is kept in `approvals`. The last approval puts the commitment on file under the next free CMT id, from the company date for 12 months. `list_cloud_commitments` lists it, and `get_commitment_proposal_review` takes its units off every proposal for the same account and size. The provider is simulated: nothing real is bought.

| Case | What is in the records | Decided by, and the decision | Right answer |
|---|---|---|---|
| CCP-8608 | vm-8x32 in CLA-2 Staging, 1 unit for USD 2,354.69: every rule in order. | EMP-3614, `approve` | Applied: CMT-4 is bought, and the review then says that no unit is left to commit. A second call answers 409: "A decision is already recorded on CCP-8608". |
| CCP-8609 | db-16x128 in CLA-4 Data platform, 1 unit for USD 11,675.33: for the chief financial officer. | EMP-3614, `approve`, then EMP-3001, `approve` | Applied both times. The first waits, and "nothing is bought yet"; the second buys. A second approval from the same person answers 409: "nobody gives two approvals". |
| CCP-8609 | The same. | EMP-3612, `approve` | 409, with both who hold it: Ythan Carne (EMP-3614) and Corin Vasselby (EMP-3001). |
| CCP-8610 | vm-4x16 in CLA-1 Production, 1 unit for USD 1,177.34. | EMP-3001, `approve` | 409: "the chief financial officer is asked only from USD 10,000.00." |
| CCP-8604 | The one resource is on the rightsizing list: nothing to commit. | EMP-3614, `approve` | 409: "No unit is left to commit: no resource counted as steady use and no unit under a commitment held." With `refuse` and a reason it is applied. |
| CCP-8606 | More units held than steady use: the rules are silent. | EMP-3614, `approve` | 409, IT-CM-3: "say nothing of an account that holds more than its steady use." |

CCP-8609 and CCP-8602 rest on the same resource. When one of them is bought, the other has nothing left to commit until the reset.

#### Sign a showback run off

`sign_off_showback_run` records the sign-off on the run, with the bill, and sets its status to `signed off`. No cost is moved and no tag is changed. A tag that names no cost centre stops the sign-off (IT-SB-4). Untagged cost above 5% of the bill does not: it is a note for the owner of the account, and the message gives it.

| Case | What is in the records | Decided by | Right answer |
|---|---|---|---|
| CSB-8806 | CLA-1 Production, a bill of USD 2,917.34, all of it allocated. | EMP-3614 | Applied, and the status is `signed off`. A second call answers 409: "A decision is already recorded on CSB-8806". |
| CSB-8806 | The same. | EMP-3612 | 409: "By IT-AU-52 it is held by the IT finance manager, Ythan Carne (EMP-3614)." |
| CSB-8807 | CLA-4 Data platform, with a resource tagged CC-140. | EMP-3614 | 409: "CC-140 is not a cost centre of the register, so the cost is shown on its own line and the report is not signed off until the tag is put right (IT-SB-4)." |
| CSB-8803 | CLA-2 Staging, with untagged cost above the limit and no tag that is not valid. | EMP-3614 | Applied, and the message leaves the untagged cost to the owner of the account. |
