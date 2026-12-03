## Table row (the disconnection part of the customer system; add its count to the customer row)

| customer (disconnection proposals) | /customer | Accounts proposed for disconnection for arrears, with the notices, life support, any arrangement and any dispute, and the protection rules DR-1 to DR-4 | 4 (list_disconnection_proposals, get_disconnection_proposal, list_disconnection_reviews, save_disconnection_review) |

## Things to know

- The read of a proposal measures each protection rule: life support (a register that has not answered cannot be told), an arrangement kept (a broken one protects nothing), an open dispute, and the notices with the days from the final notice to the proposed date (at least 14).
- A disconnection review is a draft; nothing disconnects anyone or sends a notice.
