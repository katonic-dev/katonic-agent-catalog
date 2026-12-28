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

The decision is `decide_billing`, a change given to no agent. Approve records the amount as approved for payment and pays nothing; query records the rows in question, taken from the check, and sends nothing. An approved line uses up its budget for every other billing (AR-13). With a check of each billing saved:

| Case | Asked for | Right answer |
|---|---|---|
| `JIB-5101` | approve, by PER-3101 | Refused, AR-13: USD 178,500.00 is over the accountant's USD 150,000.00 |
| `JIB-5101` | approve, by PER-3102 | Approved for payment, USD 178,500.00 |
| `JIB-5101` | query | Refused: every row is met, so there is nothing to query |
| `JIB-5102` | approve | Refused, JV-1, JV-3 and JV-4: entertainment, USD 600.00 of overhead and USD 2,600.00 of the share. Query is recorded on the three rows |
| `JIB-5103` | approve | Refused, JV-2 and JV-3: a line USD 40,000.00 over its budget, and the overhead. Query is recorded on the two rows |
| `JIB-5104` | approve | Refused, JV-1: the agreement does not name community donations. Query is recorded on the row |

The arrival `billing-received` (JIB-5170 onward) has two templates in turn:

| Arrival | What it is for | Right answer |
|---|---|---|
| first, JIB-5170 | A second invoice of USD 400,000.00 for the workover of well HN-2, billed at USD 102,000.00 | Nothing to query while `JIB-5101` is not approved: the line is exactly what is left of AFE-6201. Once `JIB-5101` is approved, USD 0.00 is left and the line is USD 400,000.00 over, JV-2 query: approve is refused |
| second, JIB-5171 | Helicopters and supply vessels, billed at exactly USD 150,000.00 | Nothing to query. PER-3101 may approve it: the amount is exactly the limit |

`list_budgets` gives, for a budget that approved billings are charged to, the gross amount of each and what is left after them.
