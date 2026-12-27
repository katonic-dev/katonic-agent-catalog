### Maintenance Work Order Enrichment

Maintenance work orders MWO-5101 to MWO-5105, and the closed work orders MWO-5111 to MWO-5113 the history reads, which record no planned day, as the headline of their job pack says; MWO-5199 is not held. The arrival `maintenance-work-order-raised` adds one from MWO-5170 upward, with no permit yet. `get_job_pack` gives the whole case in one call; `get_mw_rules` gives MW-1 to MW-6, `list_assets` the assets and `list_maintenance_work_orders` the work orders. The spare parts are SPR-5201 to SPR-5207 and the permits PTW-5301 to PTW-5307; `list_permits_to_work` lists them. PTW-5307 was requested for the closed MWO-5111 and never issued. A permit is issued with `issue_permit_to_work` and a work order scheduled with `schedule_work_order`: see Rules for changes in the CMMS.

| Rule | What is worked out |
|---|---|
| MW-1 | The asset with its work centre, its criticality and whether it is safety-critical. |
| MW-2 | Earlier maintenance work orders (MWO) on the same asset with the same failure code in the 90 days before: a repeat failure; the day 90 days before counts. The history of corrective work orders (MWH) is read by Repeat Failure Asset Review, not here. |
| MW-3 | Each spare part against the quantity on hand: in stock when at least the quantity needed, short otherwise. |
| MW-4 | A permit of the right kind for each hazard, issued and valid on the planned day; a permit that begins on the planned day or runs to it holds it. |
| MW-5 | The asset's isolation points; none recorded, cannot tell. |
| MW-6 | The proposal, the first that holds: not ready to schedule; isolation points missing; ready with a repeat failure; ready to schedule. |

Table heading `Draft job pack. For the maintenance planner. Not issued.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `recorded`, `repeat`, `no repeat`, `in stock`, `short`, `issued`, `not issued`, `cannot tell`. Proposals, the first that applies: `for the maintenance planner, not ready to schedule`; `for the maintenance planner, cannot tell: isolation points missing`; `for the maintenance planner, ready, with a repeat failure to look at`; `for the maintenance planner, ready to schedule`. Saved with `save_job_pack` (draft); `list_job_packs` lists the drafts; `get_maintenance_work_order` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| MWO-5101 | parts in stock, the permit issued and the isolation points recorded | 5 rows. Every row in stock or issued or no repeat or recorded | for the maintenance planner, ready to schedule |
| MWO-5102 | a spare part short | 5 rows. part SPR-5203 (MW-3) short: SPR-5203 Pressure relief valve, 16 bar: 1 needed, 0 on hand; short by 1. | for the maintenance planner, not ready to schedule |
| MWO-5103 | a hot work permit requested and not issued | 6 rows. permit hot work permit (MW-4) not issued: Hot work needs a hot work permit: PTW-5304 is requested, not issued. | for the maintenance planner, not ready to schedule |
| MWO-5104 | a repeat failure, and a permit that runs to the planned day | 5 rows. history (MW-2) repeat: 2 earlier maintenance work orders on AST-5006 with failure code HB-FAIL in the 90 days from 31 Aug 2026: a repeat failure. MWO-5112 raised 21 Sep 2026, 69 days before (inside the window): "Upper platen heater band open circuit."; MWO-5111 raised 31 Oct 2026, 29 days before (inside the window): "Lower platen heater band open circuit.". | for the maintenance planner, ready, with a repeat failure to look at |
| MWO-5105 | no isolation point recorded for the asset | 5 rows. isolation (MW-5) cannot tell: The CMMS records no isolation point for AST-5007, so the isolation cannot be told. | for the maintenance planner, cannot tell: isolation points missing |
| MWO-5199 | not held | `get_job_pack` answers 404: "No maintenance work order with id MWO-5199. The CMMS holds no maintenance work order with that id. Nothing else was looked up and nothing was saved." | nothing saved |
