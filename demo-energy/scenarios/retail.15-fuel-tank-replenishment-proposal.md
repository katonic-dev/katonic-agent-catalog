### Fuel Tank Replenishment Proposal

Tank stock positions (TSP-) of the service stations on the day of the check, each with its tanks and the deliveries already booked (BKD-). One read, `get_replenishment_proposal_case`, gives the stock position whole with every rule measured; `save_replenishment_proposal` saves a draft and `list_replenishment_proposals` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| FRP-1 | the days of cover | A tank's days of cover are its dip less its safety stock, divided by its average daily sales over the last 7 days, in whole days. A tank with more than 3 days of cover is marked no order needed, with its run-out date. |
| FRP-2 | the order | A tank with 3 days of cover or fewer, and no booked delivery that takes it past 3 days, is marked order proposed, with the litres that fill it to 95% of its capacity, in whole 1,000 litres, for delivery the next day. Exactly 3 days of cover is within the window, and the row says so. |
| FRP-3 | the booked deliveries | A tank whose booked delivery takes it past 3 days of cover is marked covered by booking. A booked delivery that would take the tank over 95% of its capacity on its due day is marked booking over capacity. |
| FRP-4 | the sales history | A tank with fewer than 7 days of sales recorded is marked rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `TSP-8501` | Every tank beyond the window | FRP-1 no order needed; FRP-1 no order needed | for the supply planner, no order needed |
| `TSP-8502` | A tank at exactly 3 days of cover and a tank a booking covers | FRP-2 order proposed; FRP-3 covered by booking | for the supply planner, orders to place |
| `TSP-8503` | A booked delivery that would overfill a tank | FRP-3 booking over capacity; FRP-1 no order needed | for the supply planner, a booked delivery to check |
| `TSP-8504` | A tank with too few days of sales | FRP-1 no order needed; FRP-4 rules silent | for the supply planner, the replenishment rules are silent |
| `TSP-8599` | Not held | The read answers 404: "No stock position with id TSP-8599. The retail system holds no stock position with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/fuel-tank-replenishment-proposal/tests.yaml) give the least a right reply holds.
