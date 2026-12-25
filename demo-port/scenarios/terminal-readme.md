## Table row

| terminal | /terminal | Vessel calls with their pre-arrival notices, documents, dangerous goods manifests and stowage plans and the berth rules BR-1 to BR-9; the berth and yard plans with the plan rules PL-1 to PL-5; containers with their events and holds; dangerous goods declarations with the simulated class table and SG-1 to SG-9; contracts, closures, demurrage and detention disputes with DD-1 to DD-9 and the reply sent; release requests with their delivery orders, holds and charges and CR-1 to CR-7; the equipment groups with their machines, meters and service plans and EM-1 to EM-6; the decision rules and the staff who decide | 40 |

## Things to know

- Four reads give a whole case each: `get_vessel_call_readiness`, `get_berth_and_yard_plan` (by date: 2026-11-30, 30 Nov 2026 or PLAN-2026-11-30), `get_dangerous_goods_check` and `get_dispute_review`. Each gives `rule_measures` with a standing in the words of the area file's marks and `proposal_the_rules_give`.
- `get_container_release_check` gives a release request whole with CR-1 to CR-7 measured, and `save_container_release_check` saves its draft.
- `get_equipment_maintenance_check` gives an equipment group whole with EM-1 to EM-6 measured, and `save_equipment_maintenance_check` saves its draft.
- Six saves are drafts (`save_vessel_call_readiness`, `save_berth_and_yard_plan_review`, `save_dangerous_goods_check`, `save_dispute_review`, `save_container_release_check`, `save_equipment_maintenance_check`). The one change, `send_dispute_reply`, needs `sent_by` and a saved draft. It is refused with 422 with no name, and with 409 with no draft or on a case already answered.
- A plan is the snapshot built at 05:30 on its date; it assigns its own cranes, so the same call can carry different cranes in two plans. A dangerous goods pair takes a row of its own when it is short or exactly on the table's distance; a pair further apart is counted in a sentence.
- Distances are straight lines between positions in metres (east and north in a yard block, along and across on board), measured by the system to one decimal place; SG-4 measures against containers in the same block and in the yard now.
- A dispute read gives one reading per way the records can be read: each gate record where the two differ, and both ways on public holidays where the contract says nothing and a day would be taken out for a holiday alone. A figure above the invoice goes to the commercial manager as not covered by the rules.
- DND-5304, the dispute on a contract silent on public holidays, has one in its days on every operator date. Where none falls 7 to 16 days before the date, the container's stay lies up to five and a half months back, with the call VC-5148 and the closure TCL-10.
