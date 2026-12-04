### Access requests

A request for read access names a table, the columns (or all of them), a purpose and a number of days. The access policy says, for each classification, which departments may be granted read access, for how long at most and who approves; for personal data it says which personal columns each purpose needs. The cases are the requests DTY-801 to DTY-804, against the policy rows DTZ-1 to DTZ-3. Data Set Access Request Check works here.

`get_access_request_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_access_check_rules` gives the rules, and `list_access_policy` the access policy by classification.

#### The rules of an access request check

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| DT-AR-1 | Policy: The access policy allows the request where the requester's department is one the policy lists for the table's classification. | None. |
| DT-AR-2 | Least access: The least access is the columns asked, all of the table's columns where all are asked, less every personal column the stated purpose does not need. Where it is less than was asked, it is narrower. | None. |
| DT-AR-3 | Duration: The access asked is within the policy where its days are no more than the most the policy allows for the classification. Exactly the most is within. | Days exactly at the most the policy allows are within it. |
| DT-AR-4 | Approvals: The approvals required are the data owner of the table and, for restricted data, the data governance lead, and for personal data, the privacy steward. | None. |

#### Data Set Access Request Check

Table heading `Draft access request check. For the data owner. Not issued.`, columns `| # | Rule | What the records show | Source | Mark |`, one row for each rule. Marks: `allowed`, `not allowed`, `as asked`, `narrower`, `within`, `too long`, `listed`. Proposals, the first that applies: `for the data owner, the policy does not allow this access: decline it or ask the data governance lead for an exception`; `for the data owner, if granted, grant no more than the least access set out`; `for the data owner, if granted, shorten the access to the most the policy allows`; otherwise `for the data owner, decide on the access as asked`. Saved with `save_access_check` (draft); `list_access_checks` lists the drafts. The agent's folder is [data-analytics/agents/data-set-access-request-check](../data-analytics/agents/data-set-access-request-check/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTY-801 | Least access narrower than asked; exactly the most days. | DTY-801 by EMP-3039 of Sales for all columns of DTT-13 sales.Customers, for reporting, 90 days; DTZ-3 allows Sales, at most 90 days. | DT-AR-2 narrower: "The request asks for all of the table's columns, for reporting. Name and Email are personal columns that reporting does not need, so the least access is CustomerId, Region and Segment." DT-AR-3 within: "The request asks for 90 days; the policy allows at most 90 days for personal data, exactly the most, which is within." Proposal: `for the data owner, if granted, grant no more than the least access set out`. |
| DTY-802 | Not allowed by the policy. | DTY-802 by EMP-3021 of Procurement for three columns of DTT-15 finance.LedgerEntries; DTZ-2 allows only DEP-11, DEP-13 and DEP-25. | DT-AR-1 not allowed: "DTT-15 finance.LedgerEntries is classified restricted, and the policy (DTZ-2) allows read access only to Finance (DEP-11), Information technology (DEP-13) and Executive office (DEP-25); the requester's department, Procurement (DEP-14), is not among them." Proposal: `for the data owner, the policy does not allow this access: decline it or ask the data governance lead for an exception`. |
| DTY-803 | Too long. | DTY-803 by EMP-3043 of Customer service for CustomerId, Name and Email of DTT-13, for customer contact, 120 days. | DT-AR-3 too long: "The request asks for 120 days; the policy allows at most 90 days for personal data." Proposal: `for the data owner, if granted, shorten the access to the most the policy allows`. |
| DTY-804 | Allowed as asked. | DTY-804 by EMP-3050 of Field maintenance for all columns of DTT-20, for reporting, 180 days; DTZ-1 allows every department, at most 365 days. | The policy allows the access as asked, for a duration within the policy. DT-AR-4 listed: "The approvals required are: the data owner, Severin Hallam (EMP-3054)." Proposal: `for the data owner, decide on the access as asked`. |

- `get_access_request_review` with `DTY-499` answers 404: "No access request with id DTY-499. The data warehouse holds no access request with that id. Nothing else was looked up and nothing was saved."
