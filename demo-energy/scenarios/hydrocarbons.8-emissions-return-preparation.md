### Emissions Return Preparation

The monthly flaring, venting and fuel gas records of the Tolland Alpha installation, from which the monthly emissions return is drafted. One read, `get_emissions_return_case`, gives the month of emissions records whole with every rule measured; `save_emissions_return` saves a draft and `list_emissions_returns` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| ER-1 | flared gas from the flare meter's daily readings | The flared gas in thousand standard cubic metres, with the tonnes of CO2 equivalent and the factor. A day with no reading is a gap, named by its date, and the month's figure is not given. |
| ER-2 | vented gas from the vent events | Each vent event with its volume, then the total and the tonnes. An event with no volume is a gap. |
| ER-3 | fuel gas from the fuel gas meter | The fuel gas meter's total and the tonnes. |
| ER-4 | flaring against the consent's monthly limit | Flaring against the consent's 1,500.0 ksm3 a month. Exactly the limit is within it and the row says so. |
| ER-5 | a stream with no emission factor | A stream recorded for which the rules give no factor is rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `2026-10` | Every record complete, flaring exactly on the consent's limit | ER-1 complete; ER-2 complete; ER-3 complete; ER-4 within limit | for the environmental adviser, return ready to review |
| `2026-09` | Two days with no flare reading and a vent event with no volume | ER-1 gap; ER-2 gap; ER-3 complete; ER-4 within limit | for the environmental adviser, records missing before the return |
| `2026-08` | Flaring over the consent's monthly limit | ER-1 complete; ER-2 complete; ER-3 complete; ER-4 over limit | for the environmental adviser, a flaring limit exceeded to report |
| `2026-07` | A stream the return rules give no factor | ER-1 complete; ER-2 complete; ER-3 complete; ER-4 within limit; ER-5 rules silent | for the environmental adviser, the return rules are silent |
| `2026-11` | Not held | The read answers 404: "No emissions records for the period 2026-11. The hydrocarbons system holds no month of emissions records with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/emissions-return-preparation/tests.yaml) give the least a right reply holds.
