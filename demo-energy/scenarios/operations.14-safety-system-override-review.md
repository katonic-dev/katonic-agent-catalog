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

One operation is a change: `decide_override` removes or renews one override, inhibit or bypass. It is made in the name of an area authority (AR-1), and no agent holds it. A refusal answers 409, gives the reason and the rule, and changes nothing.

- Removed: the override leaves the overrides of its register and is kept under `removed_overrides`, with a note of how the system was put back in service. Without the note it is refused (AR-7).
- Renewed: the override stays in the register with a `renewal` beside it, and the review reads the renewal: who renewed it, the risk assessment, the measures and the expiry date. All three are sent with the renewal, also where the override holds them already. It ends after the expiry date the override has and no more than 7 days from the company date (AR-7). An override is renewed once, and can be removed after it (AR-2).

| Case | The decision | The right answer |
|---|---|---|
| `SOV-1221` | PER-3002 renews it | Refused: it expired on 27 Nov 2026 (SBR-4, AR-7) |
| `SOV-1221` | PER-3002 removes it, with a note | Removed |
| `SOV-1222` | PER-3005 renews it | Refused: no area authority competence (AR-1) |
| `SOV-1222` | PER-3002 renews it | Renewed. With SOV-1221 removed as well, SOR-1202 reads "for the area authority, every override in order" |
| `SOV-1222` | PER-3002 renews it to 5 Dec 2026 | Refused: 5 Dec 2026 is the expiry date it has (AR-7) |
| `SOV-1212` | PER-3002 renews it to 7 Dec 2026 | Renewed: exactly 7 days is within the rule |
| `SOV-1212` | PER-3002 renews it to 8 Dec 2026 | Refused: 8 days (AR-7) |
| `SOV-1231` | PER-3002 renews it with no measure | Refused (SBR-3, AR-7). With a measure, renewed |
| `SOV-1232` | PER-3002 renews it with no risk assessment | Refused (SBR-2, AR-7). With one, renewed; with SOV-1231 renewed as well, SOR-1203 reads "for the area authority, every override in order" |
| `SOV-1242` | PER-3002 renews it | Refused: the rules do not cover a process alarm (SBR-5, AR-7) |
| `SOV-1242` | PER-3002 removes it, with a note | Removed. SOR-1204 then reads "for the area authority, every override in order" |
