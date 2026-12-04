# Note for README.md: Internal Audit Plan Preparation

Things to know

- `get_plan_draft_review` gives one plan draft whole, one line for each area of its scope, in or out of the plan with the reason: an incident since the last audit, a finding still open, the cycle, or out of cycle with the year it falls due. The facts set the audit days against the days available. `POST /admin/simulate/plan-draft` adds a draft from RXIP-9901.
