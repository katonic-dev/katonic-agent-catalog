# Note for README.md: Control Evidence Sufficiency Check

Things to know

- `get_sufficiency_question` gives a submission's files E1 onwards. `get_sufficiency_review` takes an answer with a pick for each of the four steps (or none) and measures each: placed, check the words, not a choice or no evidence; it checks each file's system against the control's, and the dates of the performance, review and follow-up files against the test period. `POST /admin/simulate/evidence-submitted` adds a submission from RXES-9901.
