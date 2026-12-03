### Contractor Prequalification Check

Contractors' prequalification submissions to Varrowby Energy: insurance, HSE management system certificate, safety record, the trade certificates their service needs and the code of conduct declaration. One read, `get_prequalification_check_case`, gives the prequalification submission whole with every rule measured; `save_prequalification_check` saves a draft and `list_prequalification_checks` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| PQ-1 | the insurance certificate | The insurance certificate's expiry against the day of the review. A certificate that expires on the day of the review is in date on it and the row says so. |
| PQ-2 | the HSE management system certificate | The HSE management system certificate's expiry against the day of the review. |
| PQ-6 | a service category the requirements do not cover | A service category the requirements do not cover is rules silent, and the safety record and trade certificates are then not measured. |
| PQ-3 | the safety record of each of the last three years | For a high risk service, the lost time injury frequency of each of the last three years against 1.0. Exactly 1.0 meets it. For a low risk service, does not apply. |
| PQ-4 | each trade certificate the service needs | Each certificate the service category needs, held and in date, or missing. |
| PQ-5 | the code of conduct declaration | Whether the code of conduct declaration is signed. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `PQ-6101` | Every requirement met, the insurance expiring on the day of the review, a year of exactly 1.0 | PQ-1 met; PQ-2 met; PQ-3 met; PQ-4 met; PQ-5 met | for the contractor HSE adviser, ready for review |
| `PQ-6102` | An expired insurance certificate and an unsigned declaration | PQ-1 expired; PQ-2 met; PQ-3 met; PQ-4 met; PQ-4 met; PQ-5 missing | for the contractor HSE adviser, items expired, missing or failed |
| `PQ-6103` | A safety record over the limit and a trade certificate missing | PQ-1 met; PQ-2 met; PQ-3 failed; PQ-4 missing; PQ-5 met | for the contractor HSE adviser, items expired, missing or failed |
| `PQ-6104` | A service category the requirements do not cover | PQ-1 met; PQ-2 met; PQ-6 rules silent; PQ-5 met | for the contractor HSE adviser, the requirements are silent |
| `PQ-6199` | Not held | The read answers 404: "No prequalification submission with id PQ-6199. The HSE system holds no prequalification submission with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/contractor-prequalification-check/tests.yaml) give the least a right reply holds.
