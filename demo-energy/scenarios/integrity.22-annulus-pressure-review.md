### Annulus Pressure Review

Annulus pressure surveys (APS-) of the Tolland Alpha wells, each with every annulus's maximum allowable pressure, a reading for each of the last seven days and any bleed-down. One read, `get_annulus_review_case`, gives the annulus survey whole with every rule measured; `save_annulus_review` saves a draft and `list_annulus_reviews` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| ANP-1 | the allowable pressure | An annulus whose latest reading is over its maximum allowable pressure is marked over limit; one at or under it, with nothing else found, is marked within limit. Exactly the allowable pressure is within it, and the row says so. |
| ANP-2 | the build-up | An annulus bled down in the last 7 days whose latest reading is back to 80% or more of the pressure before the bleed is marked building up. |
| ANP-3 | the readings | An annulus with a day of the last 7 not read is marked readings missing, with the days. |
| ANP-4 | the allowable pressure recorded | An annulus with no maximum allowable pressure recorded is marked rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `APS-1901` | Every annulus within its limit, one exactly at it | ANP-1 within limit; ANP-1 within limit | for the well integrity engineer, every annulus within its limit |
| `APS-1902` | An annulus over its limit and one building up after a bleed | ANP-1 over limit; ANP-2 building up | for the well integrity engineer, annuli to act on |
| `APS-1903` | An annulus with days not read | ANP-3 readings missing; ANP-1 within limit | for the well integrity engineer, annuli to act on |
| `APS-1904` | An annulus with no allowable pressure | ANP-1 within limit; ANP-4 rules silent | for the well integrity engineer, the annulus rules are silent |
| `APS-1999` | Not held | The read answers 404: "No annulus survey with id APS-1999. The integrity system holds no annulus survey with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/annulus-pressure-review/tests.yaml) give the least a right reply holds.
