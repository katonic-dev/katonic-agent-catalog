### Pump Price Change Check

Price checks (PCK-) of an approved price file (APF-), each with the time it takes effect, its price for each grade, and the prices each station's pumps and price sign show with the time each was set. One read, `get_price_check_case`, gives the price check whole with every rule measured; `save_price_check` saves a draft and `list_price_checks` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| PPR-1 | the pumps | A grade whose pumps show a price other than the file's is marked differs; a station whose pumps and price sign all show it has one row, marked matches. |
| PPR-2 | the price sign | A grade whose price sign shows a price other than the file's is marked differs. |
| PPR-3 | since when | A price that differs is dated from when it was set at the station, or from when the file took effect if it was set before. |
| PPR-4 | the grades covered | A grade a station sells that the file does not price is marked rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `PCK-2501` | Every station on the file's prices | PPR-1 and PPR-2 matches; PPR-1 and PPR-2 matches | for the pricing analyst, every station on the file's prices |
| `PCK-2502` | Pumps and a price sign that differ from the file | PPR-1 and PPR-2 matches; PPR-2 differs; PPR-1 differs; PPR-1 differs | for the pricing analyst, station prices that differ from the file |
| `PCK-2503` | A grade the file does not price | PPR-1 and PPR-2 matches; PPR-4 rules silent | for the pricing analyst, the price rules are silent |
| `PCK-2599` | Not held | The read answers 404: "No price check with id PCK-2599. The retail system holds no price check with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/pump-price-change-check/tests.yaml) give the least a right reply holds.
