# Note for README.md: who decides in the identity system

Things to know

- `get_identity_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each. A holder who depends on the record, such as the line manager, is named by the refusal of the change.
- `record_access_approval`, `grant_access_request` and `decide_access_holding` are changes made by a member of staff, and are given to no agent. The first adds one approval to an access request or refuses it. The second adds the group membership once every access rule is met. The third keeps or removes one holding of an access review. An approval is held at 18:00 on the company date, as the company has no clock.
- A decision is held on its record: `approvals`, or `decision` with the status, on an access request, and `holding_decisions` on an access review. The reads show them. A record with no decision holds neither `decision` nor `holding_decisions`.
