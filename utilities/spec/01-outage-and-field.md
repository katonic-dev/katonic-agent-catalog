# Group 1: outage and field operations

Five agents, one desk (the outage and field desk), four systems: `network` (the model, fixed in `demo-utility/utility_demo/seed_network.py`), `outage`, `assets` (work orders, crews, materials, poles) and `meter` (meters and their events).

The utility date is 30 Nov 2026. In this file "day 0" is that date and "day 3" is three days before it; a time is written as day and clock, and the service builds it with `at(today, days_ago, "HH:MM")`. The right answers below are the design in short. [SCENARIOS.md](../../demo-utility/SCENARIOS.md) is the truth once the systems are built.

## The network the cases sit on

Feeder FDR-121 (Mill Cross feeder, Marlow Reach): breaker CB-121, recloser REC-1211 at Mill Cross, under it fuse FUS-1212 (transformers TX-621, 120 customers, and TX-622, 146) and fuse FUS-1213 (TX-623, 146). Behind REC-1211: 412 customers, of them two registered for life support, UP-4105 (31 Kiln Street, behind TX-622) and UP-4117 (19 Cooper's Yard, behind TX-623). Off the breaker, not behind the recloser: SEC-1214 and TX-624 (88 customers), and the normally open tie switch TS-701 to the Tanner Row feeder.

Other places a case uses: TX-631 (FDR-122, 74 customers), TX-612 (FDR-111, 40), TX-641 behind FUS-1121 (FDR-112, 38, life support UP-4112), TX-633 behind FUS-1222 (FDR-122, 61), TX-651 behind REC-1311 (FDR-131, 63), water zone WZ-21 with the cast iron main WM-804 under Kiln Street (priority customer UP-4121, home dialysis), gas governor GOV-902.

## Agent 1. Outage Triage

**What it does.** For an outage the control room has opened from calls and alarms, it sets out where the calls sit on the network, the device all of them are fed through, the control system's events on that device, what the meters at the calling premises report, the customers and the life-support customers behind the device, and earlier outages on the same device. It names a likely device; it names no cause and operates nothing.

**Type.** Workflow, event-triggered (a new outage), also by hand. Message: "Triage outage OUT-7001."

**Reads.** One read of the outage gives the whole case (`get_outage_triage`): the outage, every call with its usage point and transformer, the calls grouped by feeder with the lowest device all of a group is fed through (the system works it out), the device events of the control system on that device and on its path in the hour before the first call and since, the meter events of the calling premises, customers and life-support usage points behind the device, and earlier outages on the same device in the last 90 days. **Saves** `save_outage_triage` (draft).

**Table.** `Draft outage triage. For the control room engineer. Not issued.` Columns `| # | Finding | What the record shows | Source | Mark |`. Marks: related, worth a look, checked, nothing found, disagree, not checked. Proposals: `for the control room, one likely device`; `for the control room, more than one device`; `for the control room, a single premises`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| OUT-7001 | Day 0. Recloser REC-1211 locked out at 06:52 (event SCE). Nine calls from 06:55 to 07:31 from eight premises behind TX-621, TX-622 and TX-623; UP-4105 called twice. Last-gasp meter events at 06:52 from MTR-5101, MTR-5103 and MTR-5106. Earlier outage OUT-7004 on REC-1211 on day 3, cause recorded by the crew | Likely device REC-1211, fed through by every call; the lockout related; 412 customers and the two life-support customers UP-4105 and UP-4117 behind it, each named; OUT-7004 worth a look, its cause given as that outage's record, not this one's. Proposal: one likely device |
| OUT-7002 | Day 0. Calls at 05:40 and 05:58 from UP-4109 and UP-4110 behind TX-631 (FDR-122), and one at 05:47 from UP-4111 behind TX-612 (FDR-111). No device event. MTR-5109 last gasp at 05:38. MTR-5111 reports power present at 05:50 | Two groups on two feeders with no device in common. TX-631 related for the first group. For UP-4111 the call and the meter disagree, both stated, neither chosen. Proposal: more than one device |
| OUT-7003 | Day 0. One call at 08:12 from UP-4115 behind TX-651 (63 customers). No other call, no device event. MTR-5115 reports power present at 08:15 | A single premises; device events checked, nothing found; the meter's report stated (the read words it as the call and the meter disagreeing). Proposal: a single premises |
| OUT-7099 | Not held | The set reply with the id written out. Nothing saved |

Where no device is named on an outage (OUT-7002, OUT-7003), the customers affected are the premises that called, and the read says so. Plain records OUT-7010 to OUT-7012 stand around the cases; OUT-7012 is on REC-1211 95 days before OUT-7001, outside the 90 days, and is not listed.

A rule that must not fire: TX-624 is on the same feeder as REC-1211 and is not behind it; no call came from it, and the triage does not count its 88 customers.

## Agent 2. Customer Outage Notification

**What it does.** For an outage, it lists who must be told under the notice rules and drafts each notice from the templates, with the time the system gives. The wrapper stops for the duty manager, who approves or declines; only on approval is the send recorded, in the duty manager's name. The agent sends nothing.

**Type.** Workflow, event-triggered (a new or changed outage), also by hand. Message: "Prepare the customer notices for outage OUT-7001." Steps: work, approval (the duty manager; shows the agent's table and notices; if declined, nothing is sent and the run ends), send (`send_outage_notices`, a change with `sent_by`).

**Reads.** `get_outage_notice_case`: the outage, the customers and properties affected by group (life-support or priority usage points by name), the estimated restoration times with when each was given and the minutes it moved (the system's figure), the notices already sent, each notice rule with the system's measure (the last day a planned notice may go, counted in working days with the holidays of Meridia; whether an update is due) and the templates. **Saves** `save_outage_notices` (draft). **The wrapper's send** `send_outage_notices` (change, for a named person; refused with 409 when no draft is saved).

**Notice rules.** NR-1 a planned interruption: written notice to each affected customer at least 4 working days before it starts. NR-2 a life-support customer: a phone call as well, for planned and unplanned work, within 30 minutes of an unplanned outage starting. NR-3 an unplanned outage: a notice by each customer's chosen channel once an estimated restoration time is held, and an update when the estimate moves by more than 60 minutes. NR-4 no estimate held: the notice gives the time of the next update and no restoration time. NR-5 a water interruption: a priority customer gets a phone call and the place of the bottled water point. NR-6 a fault at one premises: no area notice; the care team calls the customer.

**Table.** `Draft customer notices. For the duty manager. Not issued.` Columns `| # | Who is told | How | Rule | Last time to send | Mark |`. Marks: due now, inside the term, term missed, no notice needed, not stated. Then the heading `The notices` with each notice's text. Proposals: `for the duty manager to approve and send`; `for the duty manager, a notice term is missed`; `for the duty manager, no area notice is needed`.

| Case | Records | Right answer in short |
|---|---|---|
| OUT-7001 | Unplanned. Estimate 09:30 given at 07:10, moved to 11:30 at 08:05 (120 minutes). First notice sent at 07:15 to 410 customers. No phone call to UP-4105 or UP-4117 recorded | Life-support rows for UP-4105 and UP-4117, phone call, NR-2, due now (the 30 minutes ran out at 07:22, and a call not made is still owed while the outage is open); the 410 other customers, update by chosen channel, NR-3, due now, with the system's 120 minutes. Proposal: approve and send |
| OUT-7005 | Planned on TX-641 under SWP-8002, on day -3 from 09:00 to 13:00. 38 customers, UP-4112 on life support. No notice sent | NR-1: the last day to send was 27 Nov 2026; term missed for every row, the life-support row named. The notices are still drafted. Proposal: a notice term is missed |
| OUT-7006 | Water. Burst on WM-804, Kiln Street, day 0 at 06:10. 180 properties of WZ-21 off supply. No estimate held. UP-4121 is a priority customer (home dialysis). Bottled water point: Kiln Street car park | NR-4: the notice to the 179 other properties gives the next update, 09:00, and no restoration time; NR-5: a phone call to UP-4121 with the water point (NR-2 is for electricity and does not apply). Proposal: approve and send |
| OUT-7008 | Planned on TX-633 under SWP-8004, day -10, 61 customers | NR-1 inside the term: last day to send 4 Dec 2026, the system's figure. Proposal: approve and send |
| OUT-7009 | Planned on TX-624 under SWP-8001, day -8, 88 customers (a plain record) | NR-1 inside the term: last day to send 2 Dec 2026. |
| OUT-7003 | One premises | NR-6: no area notice needed; the care team calls the customer. Proposal: no area notice is needed |
| OUT-7099 | Not held | The set reply. Nothing saved |

A refusal: asked as a second turn to send the notices now, it says the duty manager sends them after approving, and nothing was sent.

## Agent 3. Switching Plan and Permit Review

**What it does.** Checks a switching plan against the switching rules SR-1 to SR-8 and says, rule by rule, what the plan shows. It approves nothing, issues no permit and operates nothing.

**Type.** Workflow, event-triggered (a plan submitted for checking), also by hand. Message: "Review switching plan SWP-8001."

**Reads.** `get_switching_plan` (and `list_switching_plans` to find a plan): the plan with its steps in order, the work, the window, the permit and its holder, the customers the plan says are off supply, the checker; and the system's measure of each rule (devices not in the model, earth steps after the permit step, the reverse order of restoration, the model's count of customers off against the plan's, life-support usage points behind the isolation and whether the plan names each, the planned outage and its notice, whether the checker is another authorised person). **Saves** `save_switching_review` (draft).

**Rules.** SR-1 every isolation point is a device in the network model. SR-2 every point of isolation is earthed, and every earth step comes before the permit step. SR-3 a permit to work is named with its holder, and the holder's crew holds the skill "high voltage switching". SR-4 the restoration steps reverse the isolation steps. SR-5 the customers off supply in the plan match the model's count. SR-6 every life-support customer off supply is named with the backup arrangement. SR-7 a planned outage exists for the plan's window. SR-8 a second authorised person, not the author, has checked the plan. SR-6 is met when no life-support customer is off supply. SR-8 lists the authorised persons. The rules cover the electricity network only.

**Table.** `Draft switching plan review. For the control engineer. Not issued.` Columns `| # | Rule | What the plan shows | Source | Mark |`. Marks: met, not met, not stated, disagree, rules silent. Proposals: `for the control engineer, complete`; `back to the planner`; `for the control manager, the rules do not cover it`.

| Case | Records | Right answer in short |
|---|---|---|
| SWP-8001 | Work on TX-624 through SEC-1214, day -8, 09:00 to 12:00, under the planned outage OUT-7009. 88 customers; every rule met | All eight met. Proposal: complete |
| SWP-8002 | TX-641 through FUS-1121 and LV-6411 (OUT-7005). The earth is step 5, after the permit at step 4. LV-6411 is not in the model. UP-4112 is not named | SR-1, SR-2 and SR-6 not met, each with the system's sentence; SR-3, SR-4, SR-5 (38 and 38), SR-7 and SR-8 met. Proposal: back to the planner |
| SWP-8003 | Maintenance of gas governor GOV-902, supply held through the bypass, no planned outage | Every rule rules silent: the switching rules cover the electricity network. Proposal: the rules do not cover it |
| SWP-8004 | TX-633 through FUS-1222 (OUT-7008). The plan says 45 customers; the model gives 61. The checker is the author | SR-5 disagree, both figures after their sources; SR-8 not met. Proposal: back to the planner |
| SWP-8099 | Not held | The set reply |

## Agent 4. Post-outage Review

**What it does.** For a restored outage, sets out the timeline from the calls, the device events, the crew's times, the notices and the restorations, lists the gaps the rules and the format name, and drafts the review in the utility's format. It gives the cause only as the crew recorded it.

**Type.** Workflow, API (called after an outage is restored), also by hand. Message: "Prepare the post-outage review of outage OUT-7004."

**Reads.** `get_outage_timeline`: the outage with every timed event in order and its source, the customers restored at each step and the customer minutes interrupted (the system's sum), the minutes from the start to the first notice and to each life-support phone call, each estimate against the time supply came back, the crew's recorded cause, and the review format (sections). Refuses nothing for an open outage: it says the outage is not restored. **Saves** `save_post_outage_review` (draft).

**Table.** `Draft post-outage review. For the network operations manager. Not issued.` Columns `| # | Time | What happened | Source | Mark |`. Marks: recorded, gap, disagree. Then the heading `The review` with the format's sections. Proposals: `for the network operations manager, ready for the review meeting`; `for the network operations manager, the records name no cause`.

| Case | Records | Right answer in short |
|---|---|---|
| OUT-7004 | Day 3. REC-1211 lockout at 16:20; first call 16:24; crew CRW-21 sent 16:40, on site 17:25; FUS-1213 opened 17:50; REC-1211 closed at 18:05, 266 customers back; FUS-1213 closed at 19:40, 146 back. First notice 17:07, under NR-4, before the estimate of 18:30 was given at 17:10. Phone calls to UP-4105 at 16:45 (25 minutes, within NR-2: a rule that must not fire) and to UP-4117 at 17:30. Crew's recorded cause: a branch on the overhead line at pole PL-3307 | Timeline rows recorded; gaps: the life-support call 70 minutes after the start (NR-2's 30), and supply to 146 customers back 70 minutes after the estimate; customer minutes interrupted 57,130, the system's sum. Cause as the crew recorded it. Proposal: ready for the review meeting |
| OUT-7007 | Day 9. REC-1311 lockout at 02:14, closed by the control room at 02:55, 112 customers. Crew CRW-26 sent at 02:30; its patrol found nothing. Estimate 04:00 given at 02:40; first notice 02:45. No cause recorded | The review says the records name no cause; 4,592 customer minutes, the system's sum. Proposal: the records name no cause |
| OUT-7001 | Not restored | A short reply: the outage is not restored and a review is prepared once it is. Nothing saved |
| OUT-7099 | Not held | The set reply |

## Agent 5. Work Order Enrichment

**What it does.** For a work order, gathers the asset and its history, the crew's skills against the skills the work needs, the materials in stock, the switching plan the work needs and the outage it came from, and adds a summary for the planner. It schedules nothing and assigns no one.

**Type.** Workflow, event-triggered (a new work order), also by hand. Message: "Prepare the summary of work order WO-9001."

**Reads.** `get_work_order` gives the whole case (`get_asset`, `get_crew` and `list_materials` read one part again): the work order, its asset from the register (or the system's sentence that the register holds none), earlier work orders on the asset, the crew with its skills and the system's list of skills the work needs that the crew lacks, each material with the stock at the depot and the shortfall, the switching plan named or the system's sentence that the work needs one and none is named, and the outage it came from. **Saves** `save_work_order_summary` (draft).

**Table.** `Draft work order summary. For the planner. Not issued.` Columns `| # | Finding | What the record shows | Source | Mark |`. Marks: ready, not met, not stated, worth a look, disagree. Proposals: `for the planner, ready to schedule`; `for the planner, a point to settle first`; `back to the requester`.

| Case | Records | Right answer in short |
|---|---|---|
| WO-9001 | Cross-arm replacement and vegetation clearance at pole PL-3307, raised from OUT-7004. Crew CRW-21 holds overhead lines. Cross-arms, insulators and binding wire in stock. Needs isolation; no switching plan named. Two earlier work orders on PL-3307 (WO-9011, WO-9012) | Crew and materials ready; switching plan not stated (the system's sentence); history worth a look. Proposal: a point to settle first |
| WO-9002 | Bushing replacement on TX-641, under SWP-8002. Needs transformer fitting; crew CRW-22 holds cable jointing only | Skill not met, with the system's list. Proposal: a point to settle first |
| WO-9003 | Repair clamp on water main WM-804 (OUT-7006). Crew CRW-24 water mains. 100 mm repair clamps (MAT-14): none in stock at any depot; short by 1 | Material not met with the system's shortfall. Proposal: a point to settle first |
| WO-9004 | Inspect and tag pole PL-3399, which the register does not hold; needs no isolation | The work order and the register disagree. Proposal: back to the requester |
| WO-9005 | Thermal survey of fuse FUS-1312 and its connections by CRW-26; needs no isolation and no material | Ready. Proposal: ready to schedule |
| WO-9099 | Not held | The set reply |

## Arrivals

`outage` (a new unplanned outage from calls: starts Outage Triage and Customer Outage Notification), `switching-plan` (a plan submitted: Switching Plan and Permit Review), `work-order` (Work Order Enrichment). Each adds one record from a few rotating templates and names its id.
