### Remediation plans for issues

When an issue is raised against a control, its owner writes a remediation plan: why the issue arose, what will fix it, and the evidence that will show it done. Past plans for similar findings help, unless their finding came back. An audit finding with its management response on file has its action agreed, so no plan is asked for its matter, under the finding's id or an issue's: the tracker's issue RXJ-2 is the matter of the finding RXF-7101. The cases are RXIR-9501 to RXIR-9505, with the past plans RXPP-1 to RXPP-6. Issue Remediation Plan Draft works here: a model picks the passage for each step, and the system measures the picks.

`get_plan_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_plan_question` gives a request's notes and the past plans by label; `get_plan_review` takes the model's answer as JSON text and measures it. `get_remediation_plan_rules` gives the rules and `list_past_plans` the past plans. The right answers below are the picks a right model gives.

#### The remediation plan rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| RX-IR-1 | Cause: The plan starts from a note of the issue that says why it arose. | None. |
| RX-IR-2 | Action: The action is taken from a past plan for the same control or a control on the same topic. | None. |
| RX-IR-3 | Evidence of done: The evidence that would show the action done is taken from a past plan for the same control or a control on the same topic. | None. |

#### Issue Remediation Plan Draft

Table heading `Draft remediation plan. For the issue owner. No date set.`, columns `| # | Step | What the records show | Source | Mark |`, one row for each rule. Marks: `proposed`, `check the words`, `not a choice`, `none found`, `check the source`, `not similar`, `did not hold`. Proposals, the first that applies: `for the issue owner, a pick is missing or not one of the passages: write the plan by hand`; `for the issue owner, check the words a pick rests on, then the plan`; `for the issue owner, a pick is not the kind of passage the step needs: write that step by hand`; `for the issue owner, a past plan picked is for a control on another topic: write that step by hand`; `for the issue owner, a past plan picked did not hold: choose a stronger action`; `for the issue owner, no past plan fits a step: write it, then set the dates and commit`; otherwise `for the issue owner, every step has a source: set the dates and commit to the plan`. Saved with `save_remediation_plan` (draft); `list_remediation_plans` lists the drafts. The agent's folder is [risk-compliance/agents/issue-remediation-plan-draft](../risk-compliance/agents/issue-remediation-plan-draft/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| RXIR-9501 | A plan from a past plan that held. | RXIR-9501 on RXC-2: N1 gives the cause; RXPP-1 for RXC-2 stayed closed. | Every step has a source, each past plan is for a similar control and its finding stayed closed. RX-IR-2 proposed: "P1, the action of RXPP-1, for RXC-2, stayed closed: "Show the number held in the vendor master"." Proposal: `for the issue owner, every step has a source: set the dates and commit to the plan`. |
| RXIR-9502 | Maintenance missed. | RXIR-9502 for RXJ-1 on RXC-14: RXPP-3 for RXC-14 stayed closed. | Every step has a source, each past plan is for a similar control and its finding stayed closed. Proposal: `for the issue owner, every step has a source: set the dates and commit to the plan`. |
| RXIR-9503 | Licences lapsed. | RXIR-9503 on RXC-8: RXPP-4 for RXC-8 stayed closed. | Every step has a source, each past plan is for a similar control and its finding stayed closed. RX-IR-1 proposed: "N1, a note of the issue: "kept in a spreadsheet that nobody checked"." Proposal: `for the issue owner, every step has a source: set the dates and commit to the plan`. |
| RXIR-9504 | Both roles held by one person. | RXIR-9504 on RXC-12: RXPP-5 for RXC-12 stayed closed. | Every step has a source, each past plan is for a similar control and its finding stayed closed. RX-IR-3 proposed: "P10, the evidence of RXPP-5, for RXC-12, stayed closed: "The role listing showing no person holds both roles"." Proposal: `for the issue owner, every step has a source: set the dates and commit to the plan`. |
| RXIR-9505 | No past plan fits. | RXIR-9505 on RXC-10, topic pricing: no past plan is on that topic. | RX-IR-1 proposed: "N1, a note of the issue: "before the approver sees it"." RX-IR-2 none found: "The answer says no passage fits the action: the owner writes it." RX-IR-3 none found: "The answer says no passage fits the evidence of done: the owner writes it." To settle first: RX-IR-2, RX-IR-3. Proposal: `for the issue owner, no past plan fits a step: write it, then set the dates and commit`. |

- `get_plan_review` with `RXIR-9199` answers 404: "No plan request with id RXIR-9199. The control testing system holds no plan request with that id. Nothing else was looked up and nothing was saved."
