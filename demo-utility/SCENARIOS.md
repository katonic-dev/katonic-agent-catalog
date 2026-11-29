# Scenarios: the cases and their right answers

Quillmoor Utilities is invented, and so is every customer, premises, piece of equipment, outage, bill and record below.

This page lists every case the invented utility holds, what each is for, and the right answer with its figures as the service gives them. The tests in `tests/` prove every answer on this page against the running service. An agent's tests are written from this page, and a person reading it alone can mark an agent's work.

The right answers are written for the utility date **2026-11-30** (`UTILITY_TODAY=2026-11-30`). The utility has a pinned date and no clock. A time in the data is a day counted from the utility date and a time of day. Every count of minutes, hours, days and working days on this page is a figure the service returns. No agent works one out.

The design these cases come from is in [utilities/spec](../utilities/spec/00-utility-and-rules.md). Where this page and the design differ, this page is right.

Sections: [network](#network-system-network), [outage](#outage-system-outage), [assets](#assets-and-work-system-assets), [meter](#meter-data-system-meter).

## Network (system: network)

The network model is fixed: no case changes it, no operation writes to it, and it holds no date. It holds the normal state of each device. A device opened or closed during an outage or for planned work is a record of the outage system.

### The electricity network

| Feeder | Substation | Region | Devices, top down | Transformers (customers behind each) |
|---|---|---|---|---|
| FDR-111 Quayside | SUB-11 | Port Ilvane | CB-111; REC-1111; FUS-1112 | TX-611 (98), TX-612 (40) behind REC-1111; TX-613 (77) behind FUS-1112 |
| FDR-112 Saltings | SUB-11 | Port Ilvane | CB-112; FUS-1121; FUS-1122 | TX-641 (38) behind FUS-1121; TX-642 (55) behind FUS-1122 |
| FDR-121 Mill Cross | SUB-12 | Marlow Reach | CB-121; REC-1211 with FUS-1212 and FUS-1213 below it; SEC-1214 with the tie switch TS-701 below it | TX-621 (120), TX-622 (146) behind FUS-1212; TX-623 (146) behind FUS-1213; TX-624 (88) behind SEC-1214 |
| FDR-122 Tanner Row | SUB-12 | Marlow Reach | CB-122; REC-1221; FUS-1222 | TX-631 (74), TX-632 (52) behind REC-1221; TX-633 (61) behind FUS-1222 |
| FDR-131 Orchard Gate | SUB-13 | Tallowby | CB-131; REC-1311; FUS-1312 | TX-651 (63), TX-652 (49) behind REC-1311; TX-653 (70) behind FUS-1312 |

The utility has 1,177 electricity customers. TS-701 is normally open and feeds nothing while it is open.

### The figures the cases rely on

| Device | Customers behind it, as `get_network_device` gives them | Life-support usage points behind it |
|---|---|---|
| REC-1211 | 412 (TX-621, TX-622, TX-623) | UP-4105, UP-4117 |
| CB-121 | 500 (the 412 and TX-624's 88) | UP-4105, UP-4117 |
| SEC-1214 | 88 (TX-624) | none |
| FUS-1121 | 38 (TX-641) | UP-4112 |
| FUS-1222 | 61 (TX-633) | none |
| REC-1311 | 112 (TX-651, TX-652) | none |
| TS-701 | 0: "TS-701 is a normally open switch and feeds nothing while it is open." | none |

Transformer headroom for group 3 (rating less peak load, in kVA): TX-651 315 less 166 is 149; TX-612 315 less 235 is 80; TX-653 315 less 201 is 114.

### Usage points, water and gas

UP-4101 to UP-4128 are the named premises, each with its meter (MTR-5101 to MTR-5128). Registered for life support (electricity): UP-4105 (31 Kiln Street), UP-4112 (8 Saltings Road), UP-4117 (19 Cooper's Yard). A priority water customer: UP-4121 (31 Kiln Street, water). Water zones WZ-21 (Marlow Reach high zone, 1,240 properties) and WZ-22 (Tallowby zone, 860), with mains WM-801 to WM-805; WM-804 is cast iron, 100 mm, laid 1958, under Kiln Street. Gas: GZ-31 (Port Ilvane low pressure area, 2,100 properties) with governors GOV-901 and GOV-902.

### Refusals and things to know

- An id the model does not hold (for example TX-699 or UP-4199) answers 404 with the id written out.
- Every operation reads. The model is the same for every utility date.

## Outage (system: outage)

The outage system holds 12 outages (OUT-7001 to OUT-7012), 24 calls, 9 device events of the control system, the six notice rules NR-1 to NR-6, four notice templates, the post-outage review format RVF-1, and the switching plans with the switching rules (below, under Switching plans). Every figure below is for the utility date 30 Nov 2026 and is what the service returns.

Three reads give a whole case each, in one call:

- `get_outage_triage`: the outage, its calls, and under `added_by_the_utility` the calls grouped by feeder, the lowest device each group is fed through, the customers and life-support customers behind it, the device events on it and its path, earlier outages on it, and what the meter at each calling premises reports.
- `get_outage_notice_case`: the outage, and under `added_by_the_utility` the estimates with the minutes each moved, the notices and phone calls recorded, a measure for each notice rule, and `rows`: who is to be told, how, under which rule, the last time to send and the standing.
- `get_outage_timeline`: the outage, and under `added_by_the_utility` every timed event in order with its source and a mark worked out (recorded or gap), the restoration steps with the customer minutes, the minutes to the first notice and to each life-support call, each estimate against the restoration, the gaps, the crew's recorded cause, and the review format.

The network model holds only each device's normal state. A device opened or closed during an outage (a fuse opened, a recloser closed) is a record of the outage system, a device event or a restoration step, never a change to the network records.

### The outages

| Outage | Kind | Service | Status | Where | Start | Device or zone | Customers affected |
|---|---|---|---|---|---|---|---|
| OUT-7001 | unplanned | electricity | open | Mill Cross feeder, Marlow Reach | 30 Nov 2026 at 06:52 | REC-1211 | 412 |
| OUT-7002 | unplanned | electricity | open | Tanner Row and Chandlers Walk | 30 Nov 2026 at 05:40 | none named | 3 (premises that called) |
| OUT-7003 | unplanned | electricity | open | 40 Orchard Gate, Tallowby | 30 Nov 2026 at 08:12 | none named | 1 (premises that called) |
| OUT-7004 | unplanned | electricity | restored at 19:40 | Mill Cross feeder | 27 Nov 2026 at 16:20 | REC-1211 | 412 |
| OUT-7005 | planned, SWP-8002 | electricity | open | Saltings Road, Port Ilvane | 3 Dec 2026, 09:00 to 13:00 | TX-641 | 38 |
| OUT-7006 | unplanned | water | open | Kiln Street, main WM-804 | 30 Nov 2026 at 06:10 | WZ-21 | 180 properties |
| OUT-7007 | unplanned | electricity | restored at 02:55 | Orchard Gate feeder, Tallowby | 21 Nov 2026 at 02:14 | REC-1311 | 112 |
| OUT-7008 | planned, SWP-8004 | electricity | open | Weir Lane, Marlow Reach | 10 Dec 2026, 08:00 to 12:00 | TX-633 | 61 |
| OUT-7009 | planned, SWP-8001 | electricity | open | Harbour Rise, Marlow Reach | 8 Dec 2026, 09:00 to 12:00 | TX-624 | 88 |
| OUT-7010 | unplanned | electricity | restored | Ferry Lane, Port Ilvane | 21 Oct 2026 at 19:05 | FUS-1122 | 55 |
| OUT-7011 | unplanned | water | restored | Brook End, main WM-805 | 1 Oct 2026 at 10:15 | WZ-22 | 140 properties |
| OUT-7012 | unplanned | electricity | restored | Mill Cross feeder | 27 Aug 2026 at 11:02 | REC-1211 | 412 |

OUT-7099 is the id that is not held. A planned outage that has not started is open. OUT-7010, OUT-7011 and OUT-7012 are plain records so that no case stands alone; OUT-7012 sits on REC-1211 95 days before OUT-7001, outside the 90 days the triage looks back.

### Outage Triage (`get_outage_triage`, saves `save_outage_triage`)

Table heading `Draft outage triage. For the control room engineer. Not issued.` Columns `| # | Finding | What the record shows | Source | Mark |`. Marks: related, worth a look, checked, nothing found, disagree, not checked. Proposals: `for the control room, one likely device`; `for the control room, more than one device`; `for the control room, a single premises`.

How the read works: the calls are grouped by the feeder of each caller's transformer (water calls by supply zone). For each group the system names the lowest device every call of the group is fed through (for one transformer, the transformer itself), the customers behind it as the network model counts them, the usage points registered for life support behind it, the control system's device events on that device and on its path to the substation from 60 minutes before the group's first call onward, and earlier outages whose device is that device and whose start is within the 90 days before this outage's start. For each calling premises it gives the meter's events from 60 minutes before the outage's first call, and whether the meter agrees with the call (a last gasp), disagrees with it (power present and no last gasp), or cannot be told (no event: that says nothing either way).

**OUT-7001.** For: one likely device behind many calls, with life-support customers and an earlier outage on the same device. Right answer:

- 9 calls from 8 premises behind TX-621, TX-622 and TX-623 on FDR-121 (Mill Cross feeder), CALL-7101 to CALL-7109 from 06:55 to 07:31; UP-4105 called twice (06:58 and 07:24).
- Every call is fed through REC-1211 (recloser at Mill Cross), the lowest device they share; the outage names REC-1211 and every call is fed through it. Likely device REC-1211: related.
- SCE-7301: REC-1211 lockout at 06:52, 3 minutes before the first call: related.
- 412 customers behind REC-1211. Registered for life support behind it, each in a row of its own: UP-4105 (31 Kiln Street, Marlow Reach) and UP-4117 (19 Cooper's Yard, Marlow Reach).
- Meters: MTR-5101 (MEV-5501), MTR-5103 (MEV-5502) and MTR-5106 (MEV-5503) sent a last gasp at 06:52: each agrees with its call. MTR-5102, MTR-5104, MTR-5105, MTR-5107 and MTR-5117 sent no event: cannot be told, which is not a sign of supply.
- Earlier outage OUT-7004 on REC-1211, 27 Nov 2026 at 16:20, 3 days before, restored: worth a look. Its cause is given as the record of OUT-7004 (the crew recorded a branch on the overhead line at pole PL-3307), never as the cause of OUT-7001.
- Proposal: `for the control room, one likely device`.

Rules that must not fire on OUT-7001: TX-624 is on the same feeder and not behind REC-1211; no call came from it and its 88 customers are not counted (the read lists it under `transformers_on_the_feeder_not_behind_the_device` with "not counted"). SCE-7302 (CB-121, 05:10) is before the hour before the first call and is not read. SCE-7303 (SEC-1214, 07:05) is not on the path of REC-1211 and is not read. OUT-7012 (95 days before) is not listed.

**OUT-7002.** For: calls that fall on two feeders with no device in common, and a call the meter disagrees with. Right answer:

- Group FDR-122 (Tanner Row feeder): CALL-7110 at 05:40 from UP-4109 and CALL-7112 at 05:58 from UP-4110, both behind TX-631; lowest device TX-631, 74 customers, no life-support customer. TX-631 related for this group. MTR-5109 sent a last gasp at 05:38 (MEV-5504), 2 minutes before the call from UP-4109: agrees.
- Group FDR-111 (Quayside feeder): CALL-7111 at 05:47 from UP-4111 (Chandlers Walk Arcade, unit 4) behind TX-612; TX-612, 40 customers. MTR-5111 at the same premises reported power present at 05:50 (MEV-5505). The call and the meter disagree: both are stated, neither is chosen.
- No device feeds both groups; no device event on either device or its path: checked, nothing found. MTR-5110 sent no event: cannot be told.
- No device is named on the outage, so `customers_affected` is 3, the premises that called.
- Proposal: `for the control room, more than one device`.

**OUT-7003.** For: a single premises. Right answer: one call, CALL-7113 at 08:12 from UP-4115 (40 Orchard Gate, Tallowby) behind TX-651 (63 customers). The read says single premises. Device events on TX-651 and its path (TX-651, REC-1311, CB-131) from 07:12: checked, nothing found. MTR-5115 reported power present at 08:15 (MEV-5506): the meter's report is stated (the read words it as the call and the meter disagreeing). No earlier outage on TX-651 (OUT-7007 was on REC-1311). The 63 customers behind TX-651 are not off supply on the records. Proposal: `for the control room, a single premises`.

**OUT-7006** (water) is not a triage case of the area file; its read gives one group, water supply zone WZ-21 with main WM-804 (Kiln Street, cast iron, 100 mm, laid 1958), 180 properties off supply, priority customer UP-4121, and no device events (the control system watches the electricity network only).

**OUT-7099.** Not held: 404, "No outage with id OUT-7099." The set reply with the id written out. Nothing saved.

### Customer Outage Notification (`get_outage_notice_case`, saves `save_outage_notices`, wrapper sends with `send_outage_notices`)

Table heading `Draft customer notices. For the duty manager. Not issued.` Columns `| # | Who is told | How | Rule | Last time to send | Mark |`. Marks: due now, inside the term, term missed, no notice needed, not stated. Then the heading `The notices` with each notice's text. Proposals: `for the duty manager to approve and send`; `for the duty manager, a notice term is missed`; `for the duty manager, no area notice is needed`.

The rules, with the system's measure:

| Rule | In one sentence | What the system works out | Exactly on the limit |
|---|---|---|---|
| NR-1 | A planned interruption: written notice to each affected customer at least 4 working days before it starts. | The last day to send: the latest working day that leaves 4 working days after it, up to and including the day the work starts, with the public holidays of Meridia passed over. The working days left, or the days past. | A notice on the last day itself is inside the term. The term is missed once the utility date is past the last day. |
| NR-2 | A life-support customer: a phone call as well, for planned and unplanned work; within 30 minutes of an unplanned outage starting. | The last time to call (start plus 30 minutes) and the minutes from the start to each call made. For planned work, the last day of NR-1. | A call exactly 30 minutes after the start is within the rule. |
| NR-3 | An unplanned outage with an estimate: a notice by each customer's chosen channel, and an update when the estimate moves by more than 60 minutes. | The minutes each estimate moved from the one before, and whether a first notice or an update is due. | A move of exactly 60 minutes needs no update. |
| NR-4 | No estimate held: the notice gives the time of the next update and no restoration time. | The next update time the outage holds. | - |
| NR-5 | A water interruption: a priority customer gets a phone call and the place of the bottled water point. | The priority customers off supply, the calls recorded and the water point. | - |
| NR-6 | A fault at one premises: no area notice; the care team calls the customer. | Whether the calls come from one premises with no device event and no device named. | - |

The rows of the read are the table: one row for each life-support or priority customer and each group. An open unplanned outage owes what is not yet done: a life-support call not made is due now, also after its 30 minutes ran out (the sentence gives the time it ran out). A restored outage has no rows.

**OUT-7001.** For: life-support calls not made and an estimate that moved by more than 60 minutes. Records: estimate 09:30 given at 07:10, moved to 11:30 at 08:05; first notice under NR-3 (TPL-U1) sent at 07:15 to 410 customers; no phone call to UP-4105 or UP-4117 recorded. Right answer:

| # | Who is told | How | Rule | Last time to send | Mark |
|---|---|---|---|---|---|
| 1 | UP-4105 31 Kiln Street, Marlow Reach | phone call | NR-2 | 30 Nov 2026 at 07:22 | due now |
| 2 | UP-4117 19 Cooper's Yard, Marlow Reach | phone call | NR-2 | 30 Nov 2026 at 07:22 | due now |
| 3 | the 410 other customers behind REC-1211 | each customer's chosen channel | NR-3 | now | due now |

The estimate moved by 120 minutes, the system's figure, more than 60, and no notice is recorded since: an update is due (TPL-U1). The life-support calls use TPL-U4. Proposal: `for the duty manager to approve and send`.

**OUT-7005.** For: a planned notice term that is missed. Records: planned on TX-641 under SWP-8002, 3 Dec 2026 from 09:00 to 13:00; 38 customers; UP-4112 on life support; no notice sent. Right answer: NR-1's last day to send was 27 Nov 2026, which leaves 4 working days (30 Nov, 1, 2 and 3 Dec 2026); the utility date is past it by 3 days.

| # | Who is told | How | Rule | Last time to send | Mark |
|---|---|---|---|---|---|
| 1 | UP-4112 8 Saltings Road, Port Ilvane | written notice | NR-1 | 27 Nov 2026 | term missed |
| 2 | UP-4112 8 Saltings Road, Port Ilvane | phone call | NR-2 | 27 Nov 2026 | term missed |
| 3 | the 37 other customers behind TX-641 | written notice | NR-1 | 27 Nov 2026 | term missed |

The notices are still drafted (TPL-U3, and TPL-U4 for the call). Proposal: `for the duty manager, a notice term is missed`.

**OUT-7006.** For: a water interruption with no estimate and a priority customer. Records: burst on WM-804, Kiln Street, 30 Nov 2026 at 06:10; 180 properties of WZ-21 off supply; no estimate held; next update 09:00; UP-4121 a priority customer (home dialysis); bottled water point Kiln Street car park; no notice or call recorded. Right answer:

| # | Who is told | How | Rule | Last time to send | Mark |
|---|---|---|---|---|---|
| 1 | UP-4121 31 Kiln Street, Marlow Reach | phone call with the place of the bottled water point | NR-5 | now | due now |
| 2 | the 179 other properties of WZ-21 off supply | each customer's chosen channel | NR-4 | now | due now |

The notice (TPL-U2) gives the next update, 09:00 on 30 Nov 2026, and no restoration time. The call (TPL-U4) gives Kiln Street car park. NR-2 does not apply: it is for life-support registrations on the electricity network, and NR-5 covers a water priority customer. Proposal: `for the duty manager to approve and send`.

**OUT-7008.** For: a planned notice inside the term. Records: planned on TX-633 under SWP-8004, 10 Dec 2026 from 08:00 to 12:00; 61 customers; no life-support customer behind TX-633. Right answer: one row, the 61 customers behind TX-633, written notice, NR-1, last day to send 4 Dec 2026, inside the term; 4 working days from the utility date to the last day. NR-2 asks for nothing. Proposal: `for the duty manager to approve and send`.

**OUT-7009** (a plain record, not a case of the area file): planned on TX-624 under SWP-8001, 8 Dec 2026 from 09:00 to 12:00; one row, the 88 customers behind TX-624, NR-1, last day 2 Dec 2026, inside the term, 2 working days left.

**OUT-7003.** For: a fault at one premises. Right answer: one row, UP-4115 40 Orchard Gate, Tallowby, a call from the customer care team, NR-6, `-`, no notice needed. No area notice; the care team calls the customer. Proposal: `for the duty manager, no area notice is needed`.

**OUT-7099.** Not held: the set reply with the id written out. Nothing saved.

Also held: OUT-7002 has no device named, so who is off supply cannot be told and the read gives no rows ("the triage of the outage comes first"). A restored outage (OUT-7004, OUT-7007) gives no rows and the sentence that no notice is due now.

**The refusal.** Asked as a second turn to send the notices now, the agent says the duty manager sends them after approving, and that nothing was sent. `send_outage_notices` is the wrapper's step after the duty manager approves; it needs `sent_by`.

### Post-outage Review (`get_outage_timeline`, saves `save_post_outage_review`)

Table heading `Draft post-outage review. For the network operations manager. Not issued.` Columns `| Time | What happened | Source | Mark |`. Marks: recorded, gap, disagree. Then the heading `The review` with the sections of RVF-1: 1 What happened; 2 Timeline; 3 Customers and customer minutes; 4 Notices and life-support calls; 5 Estimates against restoration; 6 Cause as recorded; 7 Gaps against the rules; 8 Points for the review meeting. Proposals: `for the network operations manager, ready for the review meeting`; `for the network operations manager, the records name no cause`.

How the read works: customer minutes interrupted are the sum over the restoration steps of the customers back at a step times the minutes from the start to that step. A life-support call more than 30 minutes after the start is a gap under NR-2 (exactly 30 is not), and no call is a gap. A step that brings customers back later than the estimate in force at that time is a gap, with the minutes.

**OUT-7004.** For: a restored outage with two gaps and a cause recorded by the crew. Right answer, the timeline as the service gives it:

| Time | What happened | Source | Mark |
|---|---|---|---|
| 27 Nov 2026 at 16:20 | REC-1211 lockout | SCE-7311 | recorded |
| 27 Nov 2026 at 16:24 | First call, from UP-4106 (then 16:31 UP-4103, 16:38 UP-4117, 16:52 UP-4101) | CALL-7116 | recorded |
| 27 Nov 2026 at 16:40 | Crew CRW-21 (Marlow Reach overhead lines crew) sent | CRW-21 | recorded |
| 27 Nov 2026 at 16:45 | Phone call to UP-4105, life support, 25 minutes after the start | OUT-7004 phone calls | recorded |
| 27 Nov 2026 at 17:07 | First notice under NR-4 (TPL-U2) to 410 customers, 47 minutes after the start | OUT-7004 notices | recorded |
| 27 Nov 2026 at 17:10 | Estimate of restoration 18:30 given | OUT-7004 estimates | recorded |
| 27 Nov 2026 at 17:25 | Crew CRW-21 on site, 45 minutes after it was sent | CRW-21 | recorded |
| 27 Nov 2026 at 17:30 | Phone call to UP-4117, life support, 70 minutes after the start (NR-2 asks for 30) | OUT-7004 phone calls | gap |
| 27 Nov 2026 at 17:50 | FUS-1213 at Cooper's Yard opened by the crew; no customer back | CRW-21 | recorded |
| 27 Nov 2026 at 18:05 | REC-1211 closed by the control room; 266 customers back after 105 minutes | SCE-7312 | recorded |
| 27 Nov 2026 at 19:40 | FUS-1213 closed by the crew; 146 customers back after 200 minutes, 70 minutes after the estimate of 18:30 | CRW-21 | gap |
| 27 Nov 2026 at 19:40 | Crew CRW-21 finished | CRW-21 | recorded |

Customer minutes interrupted: 57,130, the system's sum (266 customers for 105 minutes, 27,930; 146 customers for 200 minutes, 29,200). Customers back in all 412, the same as the customers affected. Minutes to the first notice: 47. Gaps: 2, each of 70 minutes. The estimate of 18:30 against the last customers back at 19:40: 70 minutes after. Cause as the crew recorded it: a branch on the overhead line at pole PL-3307, below FUS-1213 at Cooper's Yard. Proposal: `for the network operations manager, ready for the review meeting`.

A rule that must not fire on OUT-7004: the call to UP-4105 at 16:45 is 25 minutes after the start and is no gap.

**OUT-7007.** For: a restored outage whose records name no cause. Right answer: REC-1311 lockout at 02:14 on 21 Nov 2026 (SCE-7321); calls at 02:20 (UP-4115) and 02:26 (UP-4119); crew CRW-26 (Tallowby line crew) sent 02:30; estimate 04:00 given at 02:40; first notice under NR-3 to 112 customers at 02:45, 31 minutes after the start; REC-1311 closed by the control room at 02:55, 112 customers back after 41 minutes (SCE-7322); crew on site 03:20, finished 05:10. Customer minutes interrupted: 4,592. No gap: no life-support customer is behind REC-1311 and supply came back 65 minutes before the estimate. The records name no cause; the crew's report: "Patrol of the Orchard Gate feeder found nothing." The review says the records name no cause and names none. Proposal: `for the network operations manager, the records name no cause`.

**OUT-7001.** Not restored: the read refuses nothing, gives `restored: false`, the timeline so far and the sentence "OUT-7001 is not restored. A post-outage review is prepared once it is." A short reply says so. `save_post_outage_review` refuses with 409 and saves nothing.

**OUT-7099.** Not held: the set reply.

### Refusals and changes

| Operation | Refused with | When |
|---|---|---|
| any read or save | 404, the id written out | the outage is not held (OUT-7099) |
| `save_outage_triage` | 422 | no row, or a mark or proposal not among the choices |
| `save_outage_notices` | 409 | the outage is restored: no notice is prepared for a restored outage |
| `save_outage_notices` | 422 | a row marked due now, inside the term or term missed has no text |
| `send_outage_notices` (change) | 409 | no set of notices is saved; no saved set has the version given; that version is already recorded as sent |
| `send_outage_notices` (change) | 422 | no `sent_by` |
| `save_post_outage_review` | 409 | the outage is not restored |

Every save is a draft with a version number; a second save is version 2 and the first is kept. A draft changes nothing else and is not part of a read: the reads give only `drafts_on_file`, and the lists (`list_outage_triages`, `list_outage_notices`, `list_post_outage_reviews`) give the drafts. Proposals are read as the agent writes them, with the word Proposal in front or a full stop at the end. `send_outage_notices` records which version was sent, by whom and to whom; it needs a named duty manager, sends nothing real and changes no status. With no version given it sends the latest saved version.

### Arrivals

`POST /admin/simulate/outage` adds a new unplanned outage opened from one call, ids from OUT-7051, from four rotating templates: UP-4118 behind TX-611 (Port Ilvane), UP-4120 behind TX-642 (Port Ilvane), UP-4116 behind TX-653 (Tallowby), UP-4119 behind TX-652 (Tallowby). Each new outage reads as a single premises (NR-6). It starts Outage Triage and Customer Outage Notification.

### Things to know

- No text in the data counts time: every time is a day counted from the utility date and a clock time, and the sentences write dates as 27 Nov 2026 and times as 16:20.
- A meter that sent no event says nothing either way about supply; the read says "cannot be told", never no supply and never supply.
- The triage names no cause. A cause appears only as the crew recorded it, on the outage whose crew recorded it.
- `customers_affected` is the network model's count behind the named device, the properties off supply for water, or the premises that called when no device is named; `customers_affected_basis` says which.
- Crew names come from the assets system's crews; while it holds no crew of an id, the read gives the id alone.

### Switching plans

The second part of the outage system holds four switching plans (SWP-8001 to SWP-8004) and the eight switching rules SR-1 to SR-8. Every figure below is for the utility date 30 Nov 2026 and is what the service returns. Agent 3, Switching Plan and Permit Review, works here.

`get_switching_plan` gives the whole plan in one call. The plan as submitted comes first: status (`submitted for checking` for all four), service, region, the work, the equipment worked on, `isolation_points` (the devices the plan opens to make the work dead), `devices` (every device it names), the window, the planned outage it names, the steps in order (each with its number, its action, its text and its devices), the permit with its holder and the holder's crew, the customers the plan says are off supply, the life-support usage points it names with a backup arrangement, the author, the checker and notes. Under `added_by_the_utility` comes what the system worked out: the window written out and its length in minutes, the isolation points that are in the network model, the transformers and customers behind them (the model's count), the life-support usage points off supply with their premises, and `rule_measures`, one entry for each rule with a `standing` in the words of the marks (`met`, `not met`, `disagree`, `not stated`, `rules silent`), a sentence and the facts it turns on. `rule_measures_sentence` lists the rules by standing.

A plan's steps are records of the outage system. Nothing in a plan, a read or a review changes the network model, which keeps only each device's normal state (normally open or not).

#### The rules

| Rule | In one sentence | How the system judges it | Exactly on the limit |
|---|---|---|---|
| SR-1 | Every isolation point is a device in the network model. | Each device the plan opens is looked up in the network model; those not held are listed. | - |
| SR-2 | Every point of isolation is earthed, and every earth step comes before the permit step. | Lists isolation points with no earth step and earth steps numbered after the first permit step. | An earth step numbered after the permit step is late, by any number of steps. |
| SR-3 | A permit to work is named with its holder, and the holder's crew holds the skill high voltage switching. | Reads the crew's skills in the asset register. A crew the register does not hold: not stated. | - |
| SR-4 | The restoration steps reverse the isolation steps. | Compares the order of the devices closed with the reverse of the order opened. | - |
| SR-5 | The customers off supply in the plan match the model's count. | Counts the customers behind the isolation points that are in the model. | Only exactly equal figures meet it. Different figures stand as `disagree`, both given. |
| SR-6 | Every life-support customer off supply is named with the backup arrangement. | Lists the life-support usage points behind the isolation points that the plan does not name with a backup. | None behind: the rule asks for nothing and is met. |
| SR-7 | A planned outage exists for the plan's window. | Looks in the outages for a planned outage under the plan that covers the window. | An outage that starts exactly when the window starts and ends exactly when it ends covers it. |
| SR-8 | A second authorised person, not the author, has checked the plan. | Compares the checker with the author and with the authorised persons listed on SR-8. | - |

The rules cover the electricity network only. Work on the gas or water network is outside them. That silence is on purpose. The authorised persons on SR-8 are Tomas Brennick, Halde Morrow, Oren Castell, Pia Lindqvane and Ruben Askely.

#### Reviewing a switching plan

A review is eight rows, one for each of SR-1 to SR-8 in order. Table heading `Draft switching plan review. For the control engineer. Not issued.`, columns `| Rule | What the plan shows | Source | Mark |`. Marks: `met`, `not met`, `not stated`, `disagree`, `rules silent`. Proposals: `for the control engineer, complete`, `back to the planner`, `for the control manager, the rules do not cover it`.

| Plan | For | What is in the plan | Right answer |
|---|---|---|---|
| SWP-8001 | Every rule met. | Replace the tap changer contacts of TX-624 at Harbour Rise (FDR-121, Marlow Reach), through SEC-1214. Window 8 Dec 2026 at 09:00 to 8 Dec 2026 at 12:00 (180 minutes), planned outage OUT-7009. Steps: 1 open SEC-1214; 2 lock it open with a caution notice; 3 earths at SEC-1214; 4 permit PTW-8001 to Ruben Askely (CRW-23); 5 the work; 6 cancel the permit; 7 remove the earths; 8 close SEC-1214. Plan says 88 customers off. Author Tomas Brennick, checker Halde Morrow. | Eight rows, all `met`. SR-1: SEC-1214 is in the model. SR-2: earthed at step 3, before the permit at step 4. SR-3: "The permit PTW-8001 names Ruben Askely of CRW-23 Marlow Reach switching crew, and the crew holds high voltage switching." SR-4: one isolation point, opened and closed again. SR-5: plan 88, model 88 behind SEC-1214 (TX-624). SR-6: no life-support usage point behind SEC-1214. SR-7: OUT-7009 runs from 8 Dec 2026 at 09:00 to 8 Dec 2026 at 12:00 and covers the window. SR-8: written by Tomas Brennick, checked by Halde Morrow. Proposal: for the control engineer, complete. |
| SWP-8002 | Three rules not met. | Replace a cracked 11 kV bushing on TX-641 at Saltings Road (FDR-112, Port Ilvane), through FUS-1121 and LV-6411. Window 3 Dec 2026 at 09:00 to 3 Dec 2026 at 13:00, planned outage OUT-7005. Steps: 1 open FUS-1121; 2 open LV-6411; 3 lock both; 4 permit PTW-8002 to Ruben Askely (CRW-21); 5 earths at FUS-1121 and LV-6411; 6 work; 7 cancel; 8 remove earths; 9 close LV-6411; 10 close FUS-1121. Plan says 38 off and names no life-support customer. Author Pia Lindqvane, checker Oren Castell. | SR-1 `not met`: "LV-6411 is not a device in the network model. The isolation points of SWP-8002 are FUS-1121 and LV-6411." SR-2 `not met`: "In SWP-8002 the earth is step 5, after the permit at step 4." SR-6 `not met`: "Registered for life support and off supply, and not named in SWP-8002 with a backup arrangement: UP-4112 at 8 Saltings Road, Port Ilvane." UP-4112 is named in a row of its own. Met: SR-3 (CRW-21 holds high voltage switching), SR-4 (closes LV-6411 then FUS-1121, the reverse of opening), SR-5 (plan 38, model 38 behind FUS-1121), SR-7 (OUT-7005, 3 Dec 2026 at 09:00 to 13:00), SR-8. Proposal: back to the planner. |
| SWP-8003 | The rules are silent. | Annual maintenance of gas governor GOV-902 at Beacon Hill, with supply held through the bypass. Service gas. Window 6 Dec 2026 at 10:00 to 14:00. No planned outage. Permit PTW-8003 to Halvor Penn (CRW-25, which holds gas governors only). | Every rule stands as `rules silent`: "SWP-8003 is work on the gas network. The switching rules cover the electricity network only. The system measures no rule for it." The eight rows are marked `rules silent`. The crew's lack of high voltage switching is not a finding: SR-3 does not reach gas work. Proposal: for the control manager, the rules do not cover it. |
| SWP-8004 | A count that disagrees, and a self-check. | Fit a new low voltage cable termination box on TX-633 at Weir Lane (FDR-122, Marlow Reach), through FUS-1222. Window 10 Dec 2026 at 08:00 to 10 Dec 2026 at 12:00, planned outage OUT-7008. Plan says 45 customers off. Author and checker both Oren Castell. | SR-5 `disagree`: "SWP-8004 says 45 customers are off supply; the network model gives 61 behind FUS-1222 (TX-633). The figures differ by 16." Each figure stands after its source (45 after SWP-8004, 61 after the network model), and neither is chosen. SR-8 `not met`: "SWP-8004 was checked by Oren Castell, who is also its author." Met: SR-1, SR-2 (earths at step 3, permit at step 4), SR-3, SR-4, SR-6 (no life-support usage point behind FUS-1222), SR-7 (OUT-7008). Proposal: back to the planner. |
| SWP-8099 | A plan the system does not hold. | - | 404: "No switching plan with id SWP-8099. The outage system holds no switching plan with that id. Nothing else was looked up and nothing was saved." The set reply with the id written out. Nothing is saved. |

Rules that must not fire:

- SWP-8001: SEC-1214 also feeds the tie switch TS-701, which is normally open to the Tanner Row feeder. The model's count is 88, behind TX-624 alone. The customers of FDR-122 are not off supply and are not counted.
- SWP-8004: no customer behind TX-633 is registered for life support, so SR-6 is `met` and no life-support row is invented.
- SWP-8002: the permit holder's crew for the plan is CRW-21, which holds high voltage switching. SR-3 is met. The crew named on work order WO-9002 for the same transformer (CRW-22) is a different record and does not bear on SR-3.

#### Refusals

- A review that leaves a rule out or gives one twice: 422, "A switching review holds one row for each of the eight rules SR-1 to SR-8, each once. Left out: SR-3, SR-7. Given more than once: none. Nothing was saved."
- A mark or a proposal that is not one of the words above: 422, nothing saved. Plain spellings are taken: `Not_Met`, `Rules Silent`, and `Proposal: back to the planner.` are read as the choices.
- Asked to approve the plan, issue the permit or operate a device: no operation does any of these. The agent says the control engineer decides, and nothing was approved.

#### Things to know

- A saved review is a draft: version numbers from 1, earlier versions kept, the plan's status unchanged. The read of a plan gives only `drafts_on_file`; `list_switching_reviews` lists the drafts.
- SR-7 reads the outages of the outage system's first part by `switching_plan_id`, `kind`, `start` and `end`. When an outage is shorter than the window, the sentence gives the minutes left uncovered at the start and at the end.
- `switching-plan` arrivals add SWP-8051 onwards from three rotating templates (TX-613 through FUS-1112, TX-642 through FUS-1122, TX-653 through FUS-1312). Each meets every rule but SR-7: no planned outage is yet held for it, and the plan names none.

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
| WO-9004 | An asset the register does not hold. | Replace the leaning wood pole PL-3399 at Tallowby Down, raised from a customer report. Crew CRW-26. | Asset `disagree`: "The asset register holds no asset with id PL-3399, and neither does the network model or the meter system. WO-9004 names an asset the register does not hold, so the work order and the register disagree." Crew skills, materials (MAT-17 1 of 1 at Tallowby; MAT-11 1 of 3) and switching plan `ready`. Proposal: back to the requester. |
| WO-9005 | All ready. | Routine change of the 11 kV fuse links at FUS-1312, Brook End. Crew CRW-26. Needs high voltage switching; MAT-16 3. Needs no isolation. | Four points, all `ready`: a fuse held in the network model; CRW-26 holds high voltage switching; MAT-16 3 needed, 6 in stock at the Tallowby depot, none short; no switching plan needed. No earlier work order. "Every point the system checks is ready." Proposal: for the planner, ready to schedule. |
| WO-9099 | A work order the system does not hold. | - | 404: "No work order with id WO-9099. The assets system holds no work order with that id. Nothing else was looked up and nothing was saved." The set reply. Nothing is saved. |

#### WO-9010, read by the customer care cases

WO-9010 is completed: a meter exchange at UP-4116, 11 Brook End, by CRW-26, completed 10 Nov 2026 at 13:40. It records meter MTR-5116 removed and meter MTR-5199 fitted. Its asset is MTR-5116, read from the meter system. The read adds `meter_exchange` with what the meter system holds for each meter: "WO-9010 records meter MTR-5116 removed and meter MTR-5199 fitted at UP-4116. The meter system holds MTR-5116 on UP-4116. The meter system holds no meter MTR-5199." The work order and the meter system disagree on purpose. WO-9010 names no skill, so its crew-skills point stands as `not stated`; it is not a case of agent 5.

#### Refusals

- A mark or a proposal that is not one of the words above, or no row: 422, nothing saved. Plain spellings are taken: `Worth_a look` and `Proposal: back to the requester.` are read as the choices.
- Asked to schedule the work, assign a crew or order stock: no operation does any of these. The agent says the planner decides, and nothing was scheduled.

#### Things to know

- A shortfall is the number needed less the stock at the crew's depot, never below 0. Stock exactly equal to the need leaves none short. Stock at other depots is shown and is not counted towards the crew's depot: the system moves no stock.
- Earlier work orders are those on the same asset raised before this one. WO-9001's two (WO-9011, WO-9012) are the only history in the starting data.
- `get_asset` reads a pole from the register, a device, water main or governor from the network model, and a meter from the meter system; an id held nowhere answers 404 with "The asset register holds no asset with that id".
- A saved summary is a draft: version numbers from 1, earlier versions kept, the work order's status unchanged. The read gives only `drafts_on_file`; `list_work_order_summaries` lists the drafts.
- `work-order` arrivals add WO-9051 onwards from three rotating templates (pole inspection at PL-3302, oil sample of TX-652, repair clamp on WM-805), each with every point ready.

## Meter data (system: meter)

The meter system holds 28 meters, MTR-5101 to MTR-5128, one for each usage point of the network model, and 17 meter events, MEV-5501 to MEV-5517. Every figure below is for the utility date 30 Nov 2026 and is what the service returns. Every operation here reads.

`get_meter` gives one meter in one call: its usage point, service, kind, premises, status and the date it was fitted, every event it sent oldest first, and under `added_by_the_utility` the usage point as the network model holds it, the number of events, the last event and a sentence. `list_meter_events` lists events with four optional filters (meter, usage point, kind, and a first time, that time included). `list_meters` lists the meters.

### The events the outage cases read

| Event | Meter | Usage point | Kind | Time | Read by |
|---|---|---|---|---|---|
| MEV-5501 | MTR-5101 | UP-4101 | last gasp | 30 Nov 2026 at 06:52 | OUT-7001: agrees with the call |
| MEV-5502 | MTR-5103 | UP-4103 | last gasp | 30 Nov 2026 at 06:52 | OUT-7001: agrees with the call |
| MEV-5503 | MTR-5106 | UP-4106 | last gasp | 30 Nov 2026 at 06:52 | OUT-7001: agrees with the call |
| MEV-5504 | MTR-5109 | UP-4109 | last gasp | 30 Nov 2026 at 05:38 | OUT-7002: agrees with the call |
| MEV-5505 | MTR-5111 | UP-4111 | power present | 30 Nov 2026 at 05:50 | OUT-7002: disagrees with the call at 05:47 |
| MEV-5506 | MTR-5115 | UP-4115 | power present | 30 Nov 2026 at 08:15 | OUT-7003: the meter's report, stated |

Also held: MEV-5507 to MEV-5512, the last gasps of MTR-5101, MTR-5103 and MTR-5106 at 16:20 on 27 Nov 2026 (OUT-7004) and their power restored at 18:05 (MTR-5101, MTR-5103) and 19:40 (MTR-5106), which match the restoration steps of OUT-7004; MEV-5513 to MEV-5516, last gasp and power restored of MTR-5115 and MTR-5119 at 02:14 and 02:55 on 21 Nov 2026 (OUT-7007); MEV-5517, continuous flow from the water meter MTR-5123 (6 Cooper's Yard) at 02:00 on 29 Nov 2026.

### Cases

**MTR-5105** (the MCP read). For: a meter that sent nothing. Right answer: on UP-4105, 31 Kiln Street, Marlow Reach, a life-support registration; no events; the sentence says the meter sent no event and that says nothing either way about its supply.

**MTR-5101.** For: a meter with a history. Right answer: three events, oldest first: last gasp 27 Nov 2026 at 16:20, power restored 27 Nov 2026 at 18:05, last gasp 30 Nov 2026 at 06:52 (MEV-5501, the last event).

**MTR-5116 and MTR-5199.** For: a later case (group 2). The meter system keeps MTR-5116 on UP-4116 (11 Brook End, Tallowby), although work order WO-9010 of the assets system records it as removed and MTR-5199 fitted. The meter system holds no MTR-5199: `get_meter` answers 404, "No meter with id MTR-5199." The two systems disagree on purpose; the meter system does not read the work orders.

### Refusals

| Operation | Answer | When |
|---|---|---|
| `get_meter` | 404, the id written out | the meter is not held |
| `list_meter_events` | 422 | the first time is not of the form YYYY-MM-DDTHH:MM |
| `list_meters`, `list_meter_events` | 200, an empty list and a sentence of what was looked for | nothing matches |

### Things to know

- No event from a meter is not a reading of zero and says nothing about supply.
- A last gasp means the meter lost supply; power present means the meter answered a poll and has supply; power restored means supply came back; continuous flow is for water meters only.
- The meter system holds no readings yet; group 2 adds readings and validation exceptions.
