### Field Production Return Preparation

Monthly production returns of the Tolland Deep field, each drawn from the closed allocation and the flare meter's readings of the month, under the field licence TDL-0412. One read, `get_production_return_case`, gives the month whole with every rule measured; `save_production_return` saves a draft and `list_production_returns` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| FPR-1 | the well lines | Each well has one line, marked drafted, with its allocated oil and producing days from the closed allocation. |
| FPR-2 | the field total | The wells' total within 0.5% of the fiscal export meter is marked agrees; more is marked does not agree. |
| FPR-3 | the flared gas | The month's flared gas with every day read is marked drafted; with a day not read it is marked gap, with the days. |
| FPR-4 | the licence | A month before the licence was granted has one row, marked rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `2026-10` | A return ready to review | FPR-1 drafted; FPR-1 drafted; FPR-1 drafted; FPR-2 agrees; FPR-3 drafted | for the hydrocarbon accountant, return ready to review |
| `2026-09` | Flared gas with days not read | FPR-1 drafted; FPR-1 drafted; FPR-1 drafted; FPR-2 agrees; FPR-3 gap | for the hydrocarbon accountant, figures to settle before filing |
| `2026-08` | Well lines that do not agree with the meter | FPR-1 drafted; FPR-1 drafted; FPR-1 drafted; FPR-2 does not agree; FPR-3 drafted | for the hydrocarbon accountant, figures to settle before filing |
| `2026-07` | A month before the licence was granted | FPR-4 rules silent | for the hydrocarbon accountant, the return rules are silent |
| `2026-11` | Not held | The read answers 404: "No production return for the period 2026-11. The hydrocarbons system holds no month's production return with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/field-production-return-preparation/tests.yaml) give the least a right reply holds.

The filing is `file_production_return`, a change given to no agent. It records the return as filed on the company date with its well lines, field total and flared gas (AR-14). The figures filed are read again from the closed records: the saved version must give the proposal the rules give, and its rows are not compared with the figures. A return filed on its due day is in time. With a draft of each month saved:

| Case | Asked for by PER-3104 | Right answer |
|---|---|---|
| `2026-10` | file, with no reason | Refused, FPR-4 and AR-14: due on 15 Nov 2026, 15 days before 30 Nov 2026 |
| `2026-10` | file, with the reason it is late | Filed, 15 days late: 300,000 bbl and 1,500.0 ksm3 flared |
| `2026-09` | file | Refused, FPR-3: two days of the flare meter not read |
| `2026-08` | file | Refused, FPR-2: the well lines are 3.23% from the meter |
| `2026-07` | file | Refused, FPR-4: a month before the licence was granted |

Whether the last closed month is late goes with the company date: on the 1st to the 15th of a month it is in time and needs no reason.
