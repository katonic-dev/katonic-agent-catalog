### Process Safety Event Classification

Release records (PSR-) of losses of containment on the Tolland Alpha installation, each with the material and its category, the quantity, the duration and the consequences recorded. One read, `get_event_classification_case`, gives the release record whole with every rule measured; `save_event_classification` saves a draft and `list_event_classifications` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| PST-1 | tier 1 by quantity | A quantity in the worst hour at or over the tier 1 threshold of the material's category is marked tier 1. Exactly the threshold meets it, and the row says so. |
| PST-2 | tier 1 by consequence | A lost-time injury or fatality, a fire costing USD 100,000 or more, or an evacuation is marked tier 1. |
| PST-3 | tier 2 | A quantity at or over the tier 2 threshold and under tier 1, or a recordable injury or smaller fire, is marked tier 2. |
| PST-4 | below tier 2 | A quantity under both thresholds, or no consequence recorded, is marked below tier 2. |
| PST-5 | the materials covered | A material in a category the thresholds do not cover is marked rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `PSR-2201` | A gas release over the tier 2 threshold | PST-3 tier 2; PST-4 below tier 2 | for the process safety lead, a proposed tier 2 event to confirm |
| `PSR-2202` | A liquid release of exactly the tier 1 threshold | PST-1 tier 1; PST-4 below tier 2 | for the process safety lead, a proposed tier 1 event to confirm |
| `PSR-2203` | A small release with a lost-time injury | PST-4 below tier 2; PST-2 tier 1 | for the process safety lead, a proposed tier 1 event to confirm |
| `PSR-2204` | A toxic gas release below tier 2 | PST-4 below tier 2; PST-4 below tier 2 | for the process safety lead, below tier 2, to confirm |
| `PSR-2205` | A material the thresholds do not cover | PST-5 rules silent; PST-4 below tier 2 | for the process safety lead, the event rules are silent |
| `PSR-2299` | Not held | The read answers 404: "No release record with id PSR-2299. The HSE system holds no release record with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

PSR-2203 records a lost-time injury and names no incident report, although procedure SP-15 has every incident reported. The headline of the read says that it names none, and no rule of the table judges it. A good summary points it out.

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/process-safety-event-classification/tests.yaml) give the least a right reply holds.
