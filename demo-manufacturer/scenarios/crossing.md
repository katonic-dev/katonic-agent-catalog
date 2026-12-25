## Work that crosses the systems

Three chains of steps, each step taken by the person whose decision it is and resting on what the step before left. The people come from the ERP. No agent holds a change: an agent reads the check and saves the draft, and the person, or a workflow step after an approval, makes the change. A step that rests on a saved draft, a permit or a containment is refused without it. The chains hold on any company date; the days are for 30 Nov 2026.

### From a request to a scheduled job: MNR-5406

The hoist brake of the crane AST-5011 slips. The chain takes the ERP and the CMMS, a maintenance planner and a safety manager.

| Step | Who | What | Right answer |
|---|---|---|---|
| 1 | agent | `save_request_review` on MNR-5406 | saved as version 1, ready to accept |
| 2 | EMP-409 | `decide_maintenance_request`: accept at priority 1, planned for 2 Dec 2026, failure code BRAKE-WEAR, hazards electrical isolation and work at height | accepted: work order MWO-5201 and the requested permits PTW-5311 and PTW-5312. Before step 1 refused (DR-3) |
| 3 | EMP-409 | `schedule_work_order` on MWO-5201, on a job pack saved at once | refused (DR-10): the two permits are requested, not issued |
| 4 | EMP-411 | `issue_permit_to_work` for each permit, 30 Nov 2026 to 2 Dec 2026 | issued; the job pack reads `for the maintenance planner, ready to schedule` |
| 5 | EMP-409 | `schedule_work_order` for 2 Dec 2026, technician EMP-410 | on the job pack of step 3 refused (DR-3); on one saved again scheduled |

### From a containment to a disposition: NCR-8103

The report is of the Fenmarch Works, so its quality engineer EMP-407 decides; the ERP gives the plant of the work centre and of the person.

| Step | Who | What | Right answer |
|---|---|---|---|
| 1 | agent | `save_non_conformance_review` on NCR-8103 | saved as version 1, `for the quality engineer, containment to record first` |
| 2 | EMP-407 | `record_disposition`: scrap | refused (DR-4): no containment is recorded |
| 3 | EMP-407 | `record_containment` | recorded; the review reads `for the quality engineer, disposition to decide, no rework instruction on file` |
| 4 | EMP-407 | `record_disposition`: scrap, on version 1 | refused (DR-3): version 1 holds the proposal from before the containment |
| 5 | EMP-407 | `record_disposition` on a review saved again | rework refused (DR-4), no released instruction; scrap recorded; a second one refused (DR-2) |

### Two orders are ready and one can go: PRO-7101 and PRO-7170

Both orders take the gasket ITM-2207, of which 20 are available: PRO-7101 needs 20 and PRO-7170 needs 10.

| Step | Who | What | Right answer |
|---|---|---|---|
| 1 | EMP-401 | `release_production_order` on PRO-7101, on a saved readiness check | released, with its 20 gaskets reserved. PRO-7105 is left short by 8 and PRO-7106 by 5; the next purchase order is POR-6201 |
| 2 | the simulator | the arrival `order-planned` | PRO-7170, 10 pumps |
| 3 | agent | `get_order_readiness` on PRO-7170 | hold: ITM-2207 short by 10, with 20 reserved for PRO-7101, which tells the planner why |
| 4 | EMP-401 | `release_production_order` on PRO-7170 | refused (DR-12), nothing released |
