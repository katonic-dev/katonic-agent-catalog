### Production Allocation Reconciliation

The closed monthly allocations of the Tolland Deep field: the fiscal export meter's total, each well's test rate and producing days, and the allocation statement to the three wells and the three partners. One read, `get_allocation_reconciliation_case`, gives the closed allocation whole with every rule measured; `save_allocation_reconciliation` saves a draft and `list_allocation_reconciliations` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| HA-1 | the wells against the fiscal meter | The row gives the meter's total, the wells' sum, the difference in barrels and in percent of the meter's total, against 0.5%. |
| HA-2 | each well's allocation | One row for each well: its test rate, producing days, theoretical volume, its share of the meter, the statement's volume and the difference in barrels and percent, against 1.0%. Exactly 1.0% is within tolerance and the row says so. |
| HA-3 | each partner's allocation | One row for each partner: its equity share of the meter's total, the statement's volume and the difference, against 1 barrel. |
| HA-4 | a well with no valid well test | A well whose last well test is more than 90 days before the month ended is rules silent: the rules give no way to allocate it. The other wells share the meter's total less what the statement gives it. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `2026-10` | Every difference within tolerance, three wells exactly on 1.0% | HA-1 within tolerance; HA-2 within tolerance; HA-2 within tolerance; HA-2 within tolerance; HA-3 within tolerance; HA-3 within tolerance; HA-3 within tolerance | for the hydrocarbon accountant, within tolerance |
| `2026-09` | Two wells and two partners over tolerance | HA-1 within tolerance; HA-2 over tolerance; HA-2 within tolerance; HA-2 over tolerance; HA-3 within tolerance; HA-3 over tolerance; HA-3 over tolerance | for the hydrocarbon accountant, differences over tolerance to investigate |
| `2026-08` | The wells' sum short of the fiscal meter | HA-1 over tolerance; HA-2 over tolerance; HA-2 over tolerance; HA-2 over tolerance; HA-3 within tolerance; HA-3 within tolerance; HA-3 within tolerance | for the hydrocarbon accountant, differences over tolerance to investigate |
| `2026-07` | A well with no valid well test | HA-1 within tolerance; HA-2 within tolerance; HA-2 within tolerance; HA-4 rules silent; HA-3 within tolerance; HA-3 within tolerance; HA-3 within tolerance | for the hydrocarbon accountant, the allocation rules are silent |
| `2026-11` | Not held | The read answers 404: "No closed allocation for the period 2026-11. The hydrocarbons system holds no closed allocation with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/production-allocation-reconciliation/tests.yaml) give the least a right reply holds.
