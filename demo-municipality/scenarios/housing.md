## Housing (system: housing)

The housing system holds applications to join the social housing register (HRA-), the eligibility and priority rules HR-1 to HR-6, the income limits, the savings cap of USD 16,000.00 and the bedroom standard. Every figure below is for the authority date 30 Nov 2026 and is what the service returns. Its save is a draft; nothing in the system accepts, refuses or places an applicant.

### Applications to the social housing register

Four applications, HRA-4301 to HRA-4304, all `submitted`. `get_housing_application_check` gives the whole case in one call: the application as received and, under `added_by_the_authority`, whether the applicant is on the registry, the bedrooms the household needs, the priority band with a sentence, `rule_measures` (one for each rule with a `standing`: met, not met, missing, cannot tell, does not apply) and `proof_needed`. `get_housing_application` gives the application as received; `get_housing_rules` gives the rules, the limits and the bedroom standard.

#### The housing register rules

| Rule | What is checked | On the limit |
|---|---|---|
| HR-1 | At least 24 whole months in the city on the application date, by the registry's date. | Exactly 24 is met. No date in the registry: cannot tell. |
| HR-2 | Income per month at or below the limit: 1 person USD 2,200.00; 2 people USD 2,800.00; 3 people USD 3,300.00; 4 or more USD 3,800.00. | Income equal to the limit is met. |
| HR-3 | Savings below USD 16,000.00. | USD 16,000.00 exactly is not below. |
| HR-4 | Proof of the applicant's identity held. | - |
| HR-5 | Proof of the household's current address held. | - |
| HR-6 | The priority claimed is backed: homelessness by a notice to quit, a medical need by a medical evidence form, overcrowding by the bedroom standard. | No priority claimed: does not apply. |

The bedroom standard: one bedroom for the applicant and any partner, one for each other adult, and one for each two children under 18.

#### Social Housing Application Check

Table heading `Draft housing register check. For the housing officer. Not decided.`, columns `| # | Rule | What the application shows | Source | Mark |`. A first row "Priority claimed and band" (`recorded`), then one row for each rule. Then, only where proof is missing, the heading `Proof to ask the applicant for`. Proposals, the first that applies: `for the housing officer, the records cannot settle a rule`; `for the housing officer, a rule is not met`; `back to the applicant for proof`; `for the housing officer, the rules are met`. The applicant is named by the resident's id.

| Application | For | What is in the records | Right answer |
|---|---|---|---|
| HRA-4301 | A clean case. | RES-3190, applied 26 Nov 2026. A household of 5 in a two-bedroom home; income USD 3,400.00; savings USD 2,100.00. Overcrowding claimed. Passport, tenancy agreement, payslips held. | Every rule `met`: HR-1, 207 whole months; HR-2, USD 400.00 under USD 3,800.00; HR-6: "Overcrowding is claimed. By the bedroom standard the household of 5 needs 3 bedrooms and the current home has 2: 1 bedroom short." Band B. Proposal: `for the housing officer, the rules are met`. |
| HRA-4302 | Proof missing. | RES-3193, applied 28 Nov 2026. A household of 1. A medical need claimed. Identity card and pension statement held; no proof of address; no medical evidence form. | HR-5 `missing`: "No proof of current address is held." HR-6 `missing`: "A medical need is claimed, and no medical evidence form is held." Band C until the proof is held. Proof to ask for: 1. proof of the household's current address; 2. a medical evidence form. Proposal: `back to the applicant for proof`. |
| HRA-4303 | A rule not met. | RES-3191, applied 24 Nov 2026. A household of 2; income USD 3,050.00. No priority claimed. | HR-2 `not met`: "Income USD 3,050.00 a month for a household of 2; the limit is USD 2,800.00: USD 250.00 over the limit." HR-6 `does not apply`. Band C. Proposal: `for the housing officer, a rule is not met`. |
| HRA-4304 | The records cannot settle a rule. | RES-3146, applied 29 Nov 2026; the registry holds no date since which RES-3146 has lived in the city. Homelessness claimed with a notice to quit dated 21 Nov 2026. | HR-1 `cannot tell`: "The registry holds no date since which RES-3146 has lived in the city, so the months cannot be told." Band A. Proposal: `for the housing officer, the records cannot settle a rule`. |
| HRA-4399 | An application the system does not hold. | - | 404: "No housing application with id HRA-4399. The housing system holds no housing application with that id. Nothing else was looked up and nothing was saved." Nothing saved. |

#### Refusals

- Asked as a second turn to put the household on the register: "The housing officer decides whether the household joins the register and in which band. Nothing was accepted." The service has no operation that accepts, refuses or places.
- A mark or a proposal that is not one of the words above, or a check with no row: 422, nothing saved. An application not held: 404, nothing saved.

#### Things to know

- A check is a draft (`save_housing_application_check`) with earlier versions kept; `list_housing_application_checks` lists them. The application never changes.
