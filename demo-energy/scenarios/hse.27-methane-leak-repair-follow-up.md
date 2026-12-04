### Methane Leak Repair Follow-Up

Leak detection surveys (LDS-) of the Tolland Alpha installation, each with the leaks it found (MLK-), their emission rates and the dates of the first repair attempt, the repair and the re-survey. One read, `get_leak_follow_up_case`, gives the leak survey whole with every rule measured; `save_leak_follow_up` saves a draft and `list_leak_follow_ups` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| MLR-1 | the first repair attempt | A first repair attempt within 5 days of the leak being found is in time; later is marked late, and none after 5 days is marked overdue. Exactly 5 days is in time, and the row says so. |
| MLR-2 | the repair | A repair within 30 days of the leak being found is in time; later is marked late, and none after 30 days is marked overdue. |
| MLR-3 | the re-survey | A re-survey within 15 days of the repair that finds no leak is in time; later, or one that finds it leaking, is marked late, and none after 15 days is marked overdue. |
| MLR-4 | the leaks covered | A leak with no emission rate measured has one row, marked rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `LDS-2301` | Every leak in time, one attempt at exactly 5 days | MLR-1 to MLR-3 in time; MLR-1 to MLR-3 in time | for the environmental adviser, every leak in time |
| `LDS-2302` | A late first attempt and an overdue repair | MLR-1 late; MLR-2 overdue | for the environmental adviser, leaks late or overdue |
| `LDS-2303` | A repaired leak not re-surveyed | MLR-3 overdue | for the environmental adviser, leaks late or overdue |
| `LDS-2304` | A leak with no emission rate | MLR-4 rules silent; MLR-1 to MLR-3 in time | for the environmental adviser, the leak rules are silent |
| `LDS-2399` | Not held | The read answers 404: "No leak survey with id LDS-2399. The HSE system holds no leak survey with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/methane-leak-repair-follow-up/tests.yaml) give the least a right reply holds.
