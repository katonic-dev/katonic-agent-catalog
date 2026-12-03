### Well and Equipment Integrity Check

The wells and equipment of the Tolland Alpha installation, each checked against the tasks of its integrity programme. One read, `get_integrity_check_case`, gives the asset whole with every rule measured; `save_integrity_check` saves a draft and `list_integrity_checks` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| IP-1 | each task against its interval | One row for each task of the programme, in the programme's order. The task is due its interval after its last record; a task due on the day of the check is in date on it and the row says so. A task past its due date is overdue, with the days; a task with no record is missing. |
| IP-2 | a failed result | Where the last record of a task failed and no later record passes, the row is failed, with the last pass before it. |
| IP-3 | an approved deferral | Where a task is past its due date and an approved deferral runs, the row is deferred, with who approved it, its end date and its reason in quotation marks. |
| IP-4 | a task with no interval | Where the programme gives a task no interval, the row is rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `AST-2201` | Every task in date, one due on the day of the check | IP-1 met; IP-1 met; IP-1 met | for the integrity engineer, nothing overdue or failed |
| `AST-2202` | An overdue annulus survey and a leak-off test with no record | IP-1 missing; IP-1 overdue; IP-1 met | for the integrity engineer, overdue or missing items to schedule |
| `AST-2204` | A failed valve test that stands | IP-2 failed; IP-1 met | for the integrity engineer, failed items to assess |
| `AST-2207` | An internal inspection past its due date under an approved deferral | IP-3 deferred; IP-1 met | for the integrity engineer, nothing overdue or failed |
| `AST-2206` | A task the programme gives no interval | IP-4 rules silent; IP-1 met | for the integrity engineer, the programme is silent |
| `AST-2299` | Not held | The read answers 404: "No asset with id AST-2299. The integrity system holds no asset with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/well-and-equipment-integrity-check/tests.yaml) give the least a right reply holds.
