# Note for README.md: who decides in the security assurance system

Things to know

- `get_assurance_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each.
- `release_questionnaire_answers` (change) records the approved answers of a questionnaire as released, on a saved answer set and the picks it rests on. It is refused when an area has no approved answer with a current source. No message is sent.
- `sign_off_supplier_evidence` (change) accepts a supplier's evidence or sends it back with the follow-up questions. Evidence with something out of date, a gap, an exclusion or an exception is accepted only with a reason.
