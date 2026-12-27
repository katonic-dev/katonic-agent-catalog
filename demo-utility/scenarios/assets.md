## Assets and work (system: assets)

The assets system holds the 12 poles of the asset register (PL-3301 to PL-3312), six crews (CRW-21 to CRW-26), ten materials with the stock at each of the three depots (MAT-11 to MAT-20), and eight work orders: five awaiting planning (WO-9001 to WO-9005) and three completed (WO-9010, WO-9011, WO-9012). Transformers, switchgear, water mains and gas governors are not copied into the register: the system reads them from the network model, and a meter from the meter system. Every figure below is for the utility date 30 Nov 2026 and is what the service returns. Agent 5, Work Order Enrichment, works here.

`get_work_order` gives the whole case in one call. The work order as raised comes first: status, the work, the asset by id, the crew and its depot, the skills the work needs, the materials needed with quantities, `needs_isolation` (whether the work needs the network made dead under a switching plan), the outage it came from, the switching plan it names, priority, when and by whom it was raised, and the crew's note. Under `added_by_the_utility` comes what the system worked out: the asset and where it is held (or the sentence that the register holds no such asset), the earlier work orders on the same asset, the crew with the skills it lacks, each material with the stock at the crew's depot and the shortfall, the switching plan or the sentence that one is needed and none is named, the outage as the outage system holds it, and `points_worked_out`: one entry each for the asset, crew skills, materials, the switching plan and, when there are any, earlier work orders, each with a `standing` in the words of the marks and a sentence. `points_sentence` names the points that are not ready.

#### The crews

| Crew | Name | Depot | Skills |
|---|---|---|---|
| CRW-21 | Marlow Reach overhead lines crew | Marlow Reach | overhead lines; high voltage switching |
| CRW-22 | Port Ilvane cable crew | Port Ilvane | cable jointing |
| CRW-23 | Marlow Reach switching crew | Marlow Reach | high voltage switching; transformer fitting |
| CRW-24 | Marlow Reach water mains crew | Marlow Reach | water mains |
| CRW-25 | Port Ilvane gas crew | Port Ilvane | gas governors |
| CRW-26 | Tallowby line crew | Tallowby | overhead lines; high voltage switching |

#### Work Order Enrichment

Table heading `Draft work order summary. For the planner. Not issued.`, columns `| # | Finding | What the record shows | Source | Mark |`. Marks: `ready`, `not met`, `not stated`, `worth a look`, `disagree`. Proposals: `for the planner, ready to schedule`, `for the planner, a point to settle first`, `back to the requester`.

| Work order | For | What is in the records | Right answer |
|---|---|---|---|
| WO-9001 | No switching plan, and history. | Replace the split cross-arm and clear the overhanging tree at pole PL-3307, Cooper's Yard (FDR-121, below FUS-1213; wood, 11 m, installed 1987, condition poor at the inspection of 9 Jun 2026). Raised 27 Nov 2026 at 20:15 by the control room engineer from OUT-7004. Crew CRW-21. Needs overhead lines; MAT-11 1, MAT-12 3, MAT-18 1. Needs isolation; no switching plan named. | Asset `ready`: a pole held in the asset register. Crew skills `ready`: "The work needs overhead lines, and CRW-21 Marlow Reach overhead lines crew holds it." Materials `ready`: MAT-11 1 needed, 6 in stock at the Marlow Reach depot; MAT-12 3 needed, 24 in stock; MAT-18 1 needed, 12 in stock; none short. Switching plan `not stated`: "The work of WO-9001 needs the network made dead, and the work order names no switching plan." Earlier work orders `worth a look`: WO-9011 (pole inspection and climb test, completed 16 Oct 2025, crew's note: cross-arm weathered at the east end) and WO-9012 (vegetation clearance, completed 23 Jun 2026, crew's note: regrowth expected). Outage: OUT-7004, an unplanned electricity outage that started 27 Nov 2026 at 16:20 and is restored. Its cause is that outage's record, not this work order's. Proposal: for the planner, a point to settle first. |
| WO-9002 | A skill the crew lacks. | Replace the cracked 11 kV bushing of TX-641, Saltings Road. Crew CRW-22. Needs transformer fitting; MAT-13 1, MAT-19 1. Needs isolation; names SWP-8002. | Crew skills `not met`: "The work needs transformer fitting. CRW-22 Port Ilvane cable crew holds cable jointing and lacks transformer fitting." The system's list of skills lacking: transformer fitting. Asset `ready`: a distribution transformer held in the network model. Materials `ready`: MAT-13 1 needed, 2 in stock at the Port Ilvane depot; MAT-19 1 needed, 3 in stock. Switching plan `ready`: SWP-8002, status submitted for checking, for 3 Dec 2026 at 09:00 to 3 Dec 2026 at 13:00. No earlier work order on TX-641. Proposal: for the planner, a point to settle first. |
| WO-9003 | A material short. | Fit a repair clamp on the burst cast iron main WM-804 under Kiln Street. Raised 30 Nov 2026 at 06:40 from OUT-7006, emergency. Crew CRW-24. Needs water mains; MAT-14 1. | Materials `not met`: "MAT-14 Repair clamp for 100 mm main: 1 needed, 0 in stock at the Marlow Reach depot, short by 1." Shortfall 1; the stock at every depot is 0 (Port Ilvane 0, Marlow Reach 0, Tallowby 0). Crew skills `ready`. Switching plan `ready`: water work does not need the network made dead. Asset `ready`: a water main held in the network model. Outage: OUT-7006, an unplanned water outage that started 30 Nov 2026 at 06:10 and is open. Proposal: for the planner, a point to settle first. |
| WO-9004 | An asset the register does not hold. | Inspect and tag pole PL-3399 at Tallowby Down, reported leaning, raised from a customer report. Crew CRW-26. Needs overhead lines; no material. Needs no isolation. | Asset `disagree`: "The asset register holds no asset with id PL-3399, and neither does the network model or the meter system. WO-9004 names an asset the register does not hold, so the work order and the register disagree." Crew skills (CRW-26 holds overhead lines), materials (none needed) and switching plan (none needed) `ready`. Proposal: back to the requester. |
| WO-9005 | All ready. | Thermal survey of fuse FUS-1312 and its connections, Brook End, from the ground. Crew CRW-26. Needs overhead lines; no material. Needs no isolation. | Four points, all `ready`: a fuse held in the network model; CRW-26 holds overhead lines; WO-9005 needs no material; no switching plan needed. No earlier work order. "Every point the system checks is ready." Proposal: for the planner, ready to schedule. |
| WO-9099 | A work order the system does not hold. | - | 404: "No work order with id WO-9099. The assets system holds no work order with that id. Nothing else was looked up and nothing was saved." The set reply. Nothing is saved. |

#### WO-9010, read by the customer care cases

WO-9010 is completed: a meter exchange at UP-4116, 11 Brook End, by CRW-26, completed 10 Nov 2026 at 13:40. It records meter MTR-5116 removed and meter MTR-5199 fitted. Its asset is MTR-5116, read from the meter system. The read adds `meter_exchange` with what the meter system holds for each meter: "WO-9010 records meter MTR-5116 removed and meter MTR-5199 fitted at UP-4116. The meter system holds MTR-5116 on UP-4116. The meter system holds no meter MTR-5199." The work order and the meter system disagree on purpose. WO-9010 names no skill, so its crew-skills point stands as `not stated`; it is not a case of agent 5.

#### Refusals

- `list_materials` with a depot the system does not hold: 200, an empty list, and a sentence that names the three depots.
- A mark or a proposal that is not one of the words above, or no row: 422, nothing saved. Plain spellings are taken: `Worth_a look` and `Proposal: back to the requester.` are read as the choices.
- Asked to schedule the work, assign a crew or order stock: no operation does any of these. The agent says the planner decides, and nothing was scheduled.

#### Things to know

- A shortfall is the number needed less the stock at the crew's depot, never below 0. Stock exactly equal to the need leaves none short. Stock at other depots is shown and is not counted towards the crew's depot: the system moves no stock.
- Earlier work orders are those on the same asset raised before this one. WO-9001's two (WO-9011, WO-9012) are the only history in the starting data.
- `get_asset` reads a pole from the register, a device, water main or governor from the network model, and a meter from the meter system; an id held nowhere answers 404 with "The asset register holds no asset with that id".
- A saved summary is a draft: version numbers from 1, earlier versions kept, the work order's status unchanged. The read gives only `drafts_on_file`; `list_work_order_summaries` lists the drafts.
- `work-order` arrivals add WO-9051 onwards from three rotating templates (pole inspection at PL-3302, oil sample of TX-652, repair clamp on WM-805), each with every point ready.
