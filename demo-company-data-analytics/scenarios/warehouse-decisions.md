### Who decides in the data warehouse system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_warehouse_authority_rules` gives the rules of who decides, each with the person who holds it. DT-AU-1 stands for every change of every data and analytics system.

| Rule | What it says | Who holds it |
|---|---|---|
| DT-AU-1 | Nobody decides on their own request: Nobody decides on their own request, their own proposal or their own access. Their line manager does, or the next manager up where the line manager already decides on it in another role. This stands for every change of every data and analytics system. | Nobody. |
| DT-AU-11 | Access to a table: The data owner of the table approves an access request or declines it. (DTPL-1, DT-AR-4) | data owner: as the record names |
| DT-AU-12 | Access to a restricted or personal table: Access to a restricted table is approved by the data governance lead as well as the data owner, and access to a personal table by the privacy steward as well. Each may decline it. (DT-AR-4, DTPL-6) | data governance lead: Sidony Polwhele (EMP-3723), when the table is restricted; privacy steward: Delen Trezise (EMP-3731), when the table is personal |
| DT-AU-13 | Access the policy does not allow: Access for a department the access policy does not list is an exception. The data governance lead approves it as well, and every approval of it gives a reason. (DT-AR-1) | data governance lead: Sidony Polwhele (EMP-3723) |
| DT-AU-14 | A grant under recertification: The data owner keeps or revokes each grant of a recertification. Keeping a grant that is unused, or whose holder's role has changed, needs a reason. A grant held by a person whose department the access policy does not list is revoked. (DT-RA-4) | data owner: as the record names |
| DT-AU-15 | Whether a column is personal data: The privacy steward of a field scan confirms whether a column that matches a pattern is personal data. (DT-PD-3) | privacy steward: as the record names |

Every change names the member of staff in `decided_by` and the saved draft it rests on in `draft_version`. The marks of the draft are compared with the records as they stand: a draft that no longer agrees with them carries no decision. A refusal of 409 or 404 gives the reason and changes nothing. In the tables below, each draft is one the agent of that work saves, with every mark as the review gives it. The right answers hold on every company date; a day written out is that of 30 Nov 2026.

#### Decide on an access request

`decide_access_request` (change) approves or declines one request. Each person named by the rules approves once, on the same draft version. With the last approval the access is granted: the least access of the review and never more, for the fewest days any approver gave. A grant on a restricted or personal table is added to the grants from DTGR-91. An internal table has no row there, and the request holds the columns and the end date. One decision to decline settles the request.

| Request | What is in the records | Call | Right answer |
|---|---|---|---|
| DTY-805 | EMP-3040 of Sales asks for CaseId, Name and Phone of DTT-24, for customer contact, for exactly the 90 days the policy allows. | EMP-3043 approves, then EMP-3731. | The first approval waits: "No access is granted yet: it still needs Delen Trezise (EMP-3731), on draft version 1." With the second the grant DTGR-91 is made, until 28 Feb 2027. |
| DTY-805 | The same. | EMP-3350 approves. | 409: "By DT-AU-11 and DT-AU-12 it is held by the data owner, Imogen Hartree (EMP-3043) and the privacy steward, Delen Trezise (EMP-3731). Nothing was granted." |
| DTY-806 | EMP-3055 of Service planning, which DTZ-3 does not list, asks for CaseId and Topic of DTT-24 for 60 days. | EMP-3043 approves with no reason; then EMP-3043, EMP-3731 and EMP-3723 approve, each with a reason. | 409: "An approval of access the policy does not allow is an exception and gives a reason (DT-AR-1, DT-AU-13). Nothing was granted." With the third approval the access is granted for 60 days. |
| DTY-807 | EMP-3041 asks for every column of DTT-24, for reporting, for 120 days. | EMP-3043 approves; then again with `days` 90, and EMP-3731 approves. | 409: "The request asks for 120 days; the policy allows at most 90 days for personal data. Give days, 90 at most, to approve it for fewer (DT-AR-3). Nothing was granted." Then CaseId and Topic are granted for 90 days, without Name and Phone. |
| DTY-808 | The privacy steward, EMP-3731, asks for CaseId and Topic of DTT-24 for 30 days. | EMP-3731 approves; then EMP-3723 and EMP-3043. | 409: "Delen Trezise (EMP-3731) would decide on their own request, and nobody does (DT-AU-1). It is decided by the line manager of the privacy steward, Sidony Polwhele (EMP-3723). Nothing was granted." Then the line manager stands in, and the access is granted. |
| DTY-809 | EMP-3050 of Field maintenance asks for CallbackId, ContactName and Region of DTT-25, an internal table, for exactly the 365 days the policy allows. | EMP-3043 approves. | Approved on the one approval, until 30 Nov 2027, with no row in the grants. |
| DTY-809 | The same, after `confirm_field_classification` has made DTT-25 personal. | EMP-3043 approves on the draft saved before. | 409: "Version 1 marks DT-AR-1 allowed, and the records now show not allowed". The review gives not allowed, narrower and too long. |

To decline with no reason answers 422. `get_access_request_review` shows the approvals and the decision, and `list_grants` the grant.

#### Decide on a grant under recertification

`decide_recertified_grant` (change) keeps or revokes one grant of a recertification. Every grant has its own decision, and the recertification is decided once all of them have one. A revoked grant stays on file with the day it was revoked, and every other recertification that has not decided on it leaves it out. Where it was the last open grant of another recertification, that one is decided too. A grant made by an access request is in the recertifications opened after the day it was made. DTRT-504 is the recertification of the customer service data owner, EMP-3043, with the grants DTGR-10 to DTGR-14 on DTT-24.

| Grant of DTRT-504 | What is in the records | Call | Right answer |
|---|---|---|---|
| DTGR-10 | In use. | EMP-3043 keeps it. | Kept. |
| DTGR-11 | Unused: last used exactly 90 days before. | EMP-3043 keeps it with no reason; then with one. | 409, with the sentence of the review, then "To keep an unused grant needs a reason (DT-AU-14). Nothing was changed." Then kept. |
| DTGR-12 | Role changed: EMP-3034 is in DEP-18 Warehouse, which DTZ-3 does not list for personal data. | EMP-3043 keeps it with a reason; then revokes it. | 409: "Such a grant is revoked and not kept (DT-AU-14). Nothing was changed." Then revoked. |
| DTGR-13 | Role changed: EMP-3016 is in DEP-12 Human resources, which DTZ-3 lists for personal data. | EMP-3043 keeps it with no reason; then with one. | 409: "To keep a grant whose holder's role has changed needs a reason (DT-AU-14). Nothing was changed." Then kept. |
| DTGR-14 | In use, and held by the data owner herself. | EMP-3043 keeps it; then EMP-3032. | 409: "It is decided by the line manager of the data owner, Clemence Ardley (EMP-3032). Nothing was changed." Then kept by her line manager. |
| DTGR-1 | It belongs to DTRT-501. | EMP-3043 keeps it in DTRT-504. | 404: "No grant with id DTGR-1. DTRT-504 covers no grant with that id. Nothing was changed." |

`get_recertification_review` shows the decisions in `grant_decisions`, and `list_grants` a grant's `revoked_on`.

#### Confirm whether a scanned column is personal data

`confirm_field_classification` (change) writes the privacy steward's answer on one scanned column in the classification register, which is the data catalogue's. A column the register does not hold is added, as text. A table that holds a personal column is classified personal (DTPL-3). DTPF-404 is a scan of DTT-25 support.CallbackRequests, with the columns CallbackId, ContactName, ContactPhone, ServicePhone and Region.

| Column of DTPF-404 | What is in the records | Call | Right answer |
|---|---|---|---|
| ContactName | It matches the pattern of a person's name; the register holds it, but not as personal. | EMP-3723 says personal. | 409: "By DT-AU-15 it is held by the privacy steward, Delen Trezise (EMP-3731). Nothing was changed." |
| ContactName | The same. | EMP-3731 says personal. | The register holds it as personal, and DTT-25 is classified personal. |
| ServicePhone | It matches the pattern of a phone number, but every sampled value is the company's own support line; the register does not hold it. | EMP-3731 says not personal with no reason; then with one. | 422: "to say not personal needs a reason. Nothing was changed." Then the column is added to the register, not personal. |
| Region | It matches no pattern. | EMP-3731 says personal. | 409: "Region matches no personal data pattern. There is nothing to confirm (DT-PD-4). Nothing was changed." |

`get_field_scan_review` shows the answers in `column_decisions`, and `get_table` the register.

#### What a decision moves

- A decision on a record the agents' cases use changes that record for every reader. A column of DTPF-401 confirmed as personal makes DTT-19 service.Visits personal, which every system reads. Put the data back before a case is marked.
- `POST /admin/reset/warehouse` puts back all that the warehouse's changes wrote, the tables of the catalogue among them. Where the data catalogue has written on the tables too, use `POST /admin/reset`.
