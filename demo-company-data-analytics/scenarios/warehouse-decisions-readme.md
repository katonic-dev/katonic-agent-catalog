# Note for README.md: who decides in the data warehouse system

Things to know

- `get_warehouse_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each. A holder who depends on the record is named by the refusal of the change.
- Three operations of the data warehouse are changes, and no agent holds one: `decide_access_request`, `decide_recertified_grant` and `confirm_field_classification`. Each names the member of staff who decides and the saved draft the decision rests on, and is refused when a rule or a record forbids it. The access requests DTY-805 to DTY-809, the recertification DTRT-504 with the grants DTGR-10 to DTGR-14, and the field scan DTPF-404 are there to try them on.
- `confirm_field_classification` writes the classification register, which is the data catalogue's. A column confirmed as personal makes its table personal, and a request that waits on the table is judged by the policy for personal data.
