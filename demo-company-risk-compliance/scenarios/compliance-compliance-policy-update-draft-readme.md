# Note for README.md: Compliance Policy Update Draft

Things to know

- `get_policy_update_question` gives a request's impact note lines N1 onwards, the clauses C1 onwards (the policy being updated first, then the policy beside it) and the rule text sections R1 onwards. `get_policy_update_review` takes an answer with a pick for each of change, clause and rule (or none) and measures each: proposed, check the words, not a choice, none found, new clause or check the source; for the clause it checks the policy. `POST /admin/simulate/policy-update` adds a request from RXPD-9901.
