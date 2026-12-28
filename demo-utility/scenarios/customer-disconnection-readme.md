## Table row (the disconnection part of the customer system; add its count to the customer row)

| customer (disconnection proposals) | /customer | Accounts proposed for disconnection for arrears, with the notices, life support, any arrangement and any dispute, and the protection rules DR-1 to DR-4 | 5 (list_disconnection_proposals, get_disconnection_proposal, list_disconnection_reviews, save_disconnection_review, decide_disconnection_proposal) |

## Things to know

- The read of a proposal measures each protection rule: life support (a register that has not answered cannot be told), an arrangement kept (a broken one protects nothing), an open dispute, and the notices with the days from the final notice to the proposed date (at least 14).
- A disconnection review is a draft; no operation disconnects anyone or sends a notice.
- `decide_disconnection_proposal` is a change in the name of the credit manager: approve, give a later date or withdraw. It is refused while a rule protects the household, cannot be told or finds the notice short, and a proposal is decided once.
- Arrivals: `register-answer` brings the life support register's answer for DCN-4105: not registered, so every rule is clear.
