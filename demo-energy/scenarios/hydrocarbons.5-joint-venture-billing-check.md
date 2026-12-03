### Joint Venture Billing Check

Joint interest billings received from Corrow Petroleum, the operator of the Harl North joint venture, in which Varrowby Energy holds 25%; each line is charged against an approved budget (AFE). One read, `get_billing_check_case`, gives the joint interest billing whole with every rule measured; `save_billing_check` saves a draft and `list_billing_checks` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| JV-1 | a cost's category against the operating agreement | A line in a category the agreement makes not chargeable is query; a category the agreement does not name is rules silent. |
| JV-2 | a cost against what is left of its approved budget | A line more than what is left of its budget, after what was billed before and the lines above it, is query, with the amount over. A line exactly equal to what is left fits and the row says so. |
| JV-1, JV-2 | a cost that keeps to both | A line that keeps to both has one row, marked met, with its budget and what was left. |
| JV-3 | the overhead at the agreed rate | The overhead charged against 2% of the chargeable direct costs, with the difference where they differ. |
| JV-4 | Varrowby Energy's share | The amount billed to Varrowby Energy against 25% of the gross charges and overhead, to the cent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `JIB-5101` | Every charge in line, one line exactly what is left of its budget | JV-1, JV-2 met; JV-1, JV-2 met; JV-3 met; JV-4 met | for the joint venture accountant, nothing to query |
| `JIB-5102` | A charge that is not chargeable, an overhead at another rate and a share that differs | JV-1, JV-2 met; JV-1 query; JV-3 not met; JV-4 not met | for the joint venture accountant, charges to query with the operator |
| `JIB-5103` | A line over what is left of its budget and an overhead at another rate | JV-2 query; JV-1, JV-2 met; JV-3 not met; JV-4 met | for the joint venture accountant, charges to query with the operator |
| `JIB-5104` | A category the operating agreement does not name | JV-1, JV-2 met; JV-1 rules silent; JV-3 met; JV-4 met | for the joint venture accountant, the operating agreement is silent |
| `JIB-5199` | Not held | The read answers 404: "No joint interest billing with id JIB-5199. The hydrocarbons system holds no joint interest billing with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/joint-venture-billing-check/tests.yaml) give the least a right reply holds.
