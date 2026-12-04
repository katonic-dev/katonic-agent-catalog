### Produced Water Discharge Check

Produced water records of the Tolland Alpha installation by closed month, each with the discharge permit and, for each sampling week (PWS-), the volume discharged and the oil-in-water sample with its method. One read, `get_discharge_check_case`, gives the month whole with every rule measured; `save_discharge_check` saves a draft and `list_discharge_checks` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| PWD-1 | each sample | An oil-in-water sample over 100 mg/l is marked over limit; when none is, one row says the samples are within limit. |
| PWD-2 | the monthly average | The month's average, each sample weighted by its week's discharge volume, over 30 mg/l is marked over limit; at or under is within limit. Exactly 30 mg/l is within the limit, and the row says so. |
| PWD-3 | the sampling | A sampling week with water discharged and no sample is marked missing sample. |
| PWD-4 | the method | A sample analysed by a method other than the reference method is marked rules silent and left out of the average. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `2026-10` | A month within the permit | PWD-1 within limit; PWD-2 within limit | for the environmental adviser, the month within the permit |
| `2026-09` | A monthly average of exactly the limit | PWD-1 within limit; PWD-2 within limit | for the environmental adviser, the month within the permit |
| `2026-08` | A sample and the average over the limits | PWD-1 over limit; PWD-2 over limit | for the environmental adviser, limits exceeded or samples missing |
| `2026-07` | A missing sample and a sample by another method | PWD-3 missing sample; PWD-4 rules silent; PWD-1 within limit; PWD-2 within limit | for the environmental adviser, the produced water rules are silent |
| `2026-11` | Not held | The read answers 404: "No produced water records for the period 2026-11. The HSE system holds no month of produced water records with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/produced-water-discharge-check/tests.yaml) give the least a right reply holds.
