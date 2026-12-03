### Customer Refund Review

`get_refund_review` (path `request_id`, RFR-6701) gives one customer refund request whole with the receipt and credit note it names; `save_refund_review` saves the review as a draft and `list_refund_reviews` lists the drafts. A refund request holds the customer, the entity, the amount, the day asked, the last four digits of the account to be paid, the receipt CRC-67xx and the credit note CRN-67xx it names (either may be none) and the approval recorded. A receipt holds the amount received, the account it came from by its last four digits and the amount already refunded; a credit note holds its customer, day issued and amount.

#### The refund rules

| Rule | What it says |
|---|---|
| RV-1 | A refund is paid only against a credit note issued to the same customer, for the credit note's amount. |
| RV-2 | A refund is never more than the cash received on the receipt it names, less any amount already refunded on it. |
| RV-3 | A refund is paid to the account the receipt came from. |
| RV-4 | The credit controller approves up to and including USD 5,000.00, the finance controller any refund; with no approval, or above the approver's limit, an approval within the limit is missing. |
| RV-5 | The receipt and the credit note are the same customer's as the request. |
| RV-6 | A request that names no receipt or no credit note cannot be checked against it. |

FP-27 of the finance policy restates RV-1 to RV-6 word for word after DN-2 and DN-8. Rows: credit note, receipt, bank account, approval. Marks: `matched`, `mismatch`, `missing approval`, `cannot tell`. Proposal, the first that holds: any `cannot tell`, "for the credit controller, the missing record first"; any `mismatch`, "for the credit controller, a mismatch first"; any `missing approval`, "for the credit controller, an approval within the limit first"; otherwise "for the credit controller, matched and approved".

| Request | Right answer |
|---|---|
| RFR-6701, Fallowfield Mechanical (CUS-605), USD 5,000.00 to the account ending 4418 | CRN-6701 USD 5,000.00 matched; CRC-6701 USD 7,500.00, nothing refunded, matched; the account ending 4418 the money came from, matched; approved by Halla Prothero (EMP-3012), credit controller, exactly at the limit, which is within it (the rule that must not fire). Proposal: matched and approved |
| RFR-6702, Corrin Building Supplies (CUS-602), USD 2,180.00 to the account ending 9031 | CRN-6702 USD 1,980.00: mismatch, USD 200.00 more than the credit note; CRC-6702 USD 4,200.00 matched; CRC-6702 came from the account ending 2257: mismatch; approval matched. Proposal: a mismatch first |
| RFR-6703, Jessop and Wray Builders (CUS-609), USD 3,150.00 | Credit note, receipt and account matched; no approval recorded: missing approval. Proposal: an approval within the limit first |
| RFR-6704, Millbeck Retail Parks (CUS-612), USD 6,400.00 | Credit note, receipt and account matched; approved by the credit controller, whose limit is USD 5,000.00: missing approval by the finance controller. Proposal: an approval within the limit first |
| RFR-6706, Pickering Vale Contractors (CUS-615), USD 1,150.00 | No credit note named: cannot tell (RV-6); CRC-6706, the account and the approval matched. Proposal: the missing record first |
| RFR-6799 | 404: "No refund request with id RFR-6799." Nothing is saved |

A saved review is a draft on the request with its version; the read only counts the drafts on file. Nothing is paid or approved.
