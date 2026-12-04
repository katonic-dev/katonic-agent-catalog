### Safety System Override Review

Override and inhibit registers (SOR-) of the areas of the Tolland Alpha installation, each with the overrides, inhibits and bypasses (SOV-) in force on its safety systems. One read, `get_override_review_case`, gives the override register whole with every rule measured; `save_override_review` saves a draft and `list_override_reviews` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| SBR-1 | the authorisation | An override, inhibit or bypass must be authorised by an area authority whose competence is in date on the day it was applied. One with no authorisation, or authorised by someone without that competence in date, is marked unauthorised. |
| SBR-2 | the risk assessment | An override that names no risk assessment is marked no risk assessment. |
| SBR-3 | the compensating measures | An override with no compensating measure recorded is marked no measure. |
| SBR-4 | the expiry | An override still in the register after its expiry date is marked overdue. It is in date on its expiry date, and the row says so. |
| SBR-5 | the systems covered | An override on a system other than a safety instrumented function, a fire and gas detector or an emergency shutdown valve is marked rules silent. |
| SBR-1 to SBR-4 | an override in order | An override that keeps to all four has one row, marked in order, with who authorised it, its risk assessment, its measures and its expiry date. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `SOR-1201` | Every override in order, one expiring on the day of the check | SBR-1 to SBR-4 in order; SBR-1 to SBR-4 in order | for the area authority, every override in order |
| `SOR-1202` | An override past its expiry date and one authorised without the competence | SBR-4 overdue; SBR-1 unauthorised | for the area authority, overrides to act on |
| `SOR-1203` | An inhibit with no compensating measure and an override with no risk assessment | SBR-3 no measure; SBR-2 no risk assessment | for the area authority, overrides to act on |
| `SOR-1204` | An inhibit on a system the rules do not cover | SBR-1 to SBR-4 in order; SBR-5 rules silent | for the area authority, the override rules are silent |
| `SOR-1299` | Not held | The read answers 404: "No override register with id SOR-1299. The operations system holds no override register with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/safety-system-override-review/tests.yaml) give the least a right reply holds.
