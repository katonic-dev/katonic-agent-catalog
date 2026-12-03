### Fuel Retail Site Reconciliation

The weekly wet stock reconciliations of Varrowby Energy's service stations: each tank's opening and closing dips and pump sales, and each delivery from the Brackwater depot with the dispatch note it names. One read, `get_site_reconciliation_case`, gives the site reconciliation whole with every rule measured; `save_site_reconciliation` saves a draft and `list_site_reconciliations` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| WS-4 | a product the tolerance does not cover | A tank of a product the tolerance does not cover is rules silent, and its dips are not measured. |
| WS-1 | a tank's opening and closing dips | A tank with no opening or no closing dip is missing, and its book stock is not compared. |
| WS-3 | a tank's closing dip against its book stock | The book stock (opening dip, plus deliveries, less pump sales) against the closing dip, within 0.5% of the week's pump sales. Exactly 0.5% is within it and the row says so. |
| WS-2 | a delivery against the depot's dispatch note | Each delivery against the depot's dispatch note it names: the same site, product and litres is matched; no note, a note the depot does not hold, or one that differs is query. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `FRS-8101` | Every tank within tolerance, one exactly on it, and every delivery matched | WS-3 within tolerance; WS-3 within tolerance; WS-2 matched; WS-2 matched | for the area manager, ready to review |
| `FRS-8102` | A closing dip missing | WS-3 within tolerance; WS-1 missing; WS-2 matched | for the area manager, points to look into |
| `FRS-8103` | A tank outside tolerance and a delivery the depot has no dispatch note for | WS-3 outside tolerance; WS-3 within tolerance; WS-2 matched; WS-2 query | for the area manager, points to look into |
| `FRS-8104` | A product the tolerance does not cover | WS-3 within tolerance; WS-4 rules silent; WS-2 matched | for the area manager, the wet stock rules are silent |
| `FRS-8199` | Not held | The read answers 404: "No site reconciliation with id FRS-8199. The retail system holds no site reconciliation with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/fuel-retail-site-reconciliation/tests.yaml) give the least a right reply holds.
