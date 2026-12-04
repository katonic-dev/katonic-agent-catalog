# Note for README.md: Issue Remediation Plan Draft

Things to know

- `get_plan_question` gives a request's notes N1 onwards and the past plans' actions and evidence P1 to P12 (each past plan gives two, in order). `get_plan_review` takes an answer with a pick for each of cause, action and evidence (or none) and measures each: proposed, check the words, not a choice, none found or check the source; for the action and evidence it checks the past plan's topic and whether its finding was raised again. `POST /admin/simulate/plan-request` adds a request from RXIR-9901.
