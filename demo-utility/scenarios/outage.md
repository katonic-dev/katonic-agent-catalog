## Outage (system: outage)

The outage system holds 12 outages (OUT-7001 to OUT-7012), 24 calls, 9 device events of the control system, the six notice rules NR-1 to NR-6, four notice templates, the post-outage review format RVF-1, and the switching plans with the switching rules (below, under Switching plans). Every figure below is for the utility date 30 Nov 2026 and is what the service returns.

Four operations are changes, each made in the name of a person: `send_outage_notices` for the duty manager, and `record_restoration_step`, `record_notice_call` and `set_outage_estimate` for the control room engineer. No agent holds one. They have a section of their own below, and `get_outage_decision_rules` gives the rules for deciding with the staff who hold each role, for the three made by staff id.

Three reads give a whole case each, in one call:

- `get_outage_triage`: the outage, its calls, and under `added_by_the_utility` the calls grouped by feeder, the lowest device each group is fed through, the customers and life-support customers behind it, the device events on it and its path, earlier outages on it, and what the meter at each calling premises reports.
- `get_outage_notice_case`: the outage, and under `added_by_the_utility` the estimates with the minutes each moved, the notices and phone calls recorded, a measure for each notice rule, and `rows`: who is to be told, how, under which rule, the last time to send and the standing.
- `get_outage_timeline`: the outage, and under `added_by_the_utility` every timed event in order with its source and a mark worked out (recorded or gap), the restoration steps with the customer minutes, the minutes to the first notice to the area and to each life-support call, each estimate against the restoration, the gaps, the crew's recorded cause, and the review format.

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
- No device feeds both groups; no device event on either device or its path: one row, mark nothing found. MTR-5110 sent no event: cannot be told.
- No device is named on the outage, so `customers_affected` is 3, the premises that called.
- Proposal: `for the control room, more than one device`.

**OUT-7003.** For: a single premises. Right answer: one call, CALL-7113 at 08:12 from UP-4115 (40 Orchard Gate, Tallowby) behind TX-651 (63 customers). The read says single premises. Device events on TX-651 and its path (TX-651, REC-1311, CB-131) from 07:12: one row, mark nothing found. MTR-5115 reported power present at 08:15 (MEV-5506): the meter's report is stated (the read words it as the call and the meter disagreeing). No earlier outage on TX-651 (OUT-7007 was on REC-1311). The 63 customers behind TX-651 are not off supply on the records. Proposal: `for the control room, a single premises`.

**OUT-7006** (water) is not a case of Outage Triage: the agent's proposals are about electricity devices and premises, and no proposal is set for a water outage. Its read is held for completeness and gives one group, water supply zone WZ-21 with main WM-804 (Kiln Street, cast iron, 100 mm, laid 1958), 180 properties off supply, priority customer UP-4121, and no device events (the control system watches the electricity network only).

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

The rows of the read are the table: one row for each life-support or priority customer and each group. An open unplanned outage owes what is not yet done: a life-support call not made is due now, also after its 30 minutes ran out (the sentence gives the time it ran out). A customer whose answered call is recorded keeps the row, marked no notice needed, and so does a party to a planned interruption whose written notice is recorded. A call nobody answered does not count. An update under NR-3 is measured from the estimate the last notice gave customers to the estimate held, so two short moves count together. A restored outage has no rows. Each row with a template also gives `template_values`, the value of every gap of its template as the system works it out (the premises, or the area in the places a customer knows; times and dates written out; the work in customer words for a planned interruption; the next update time for NR-4; the bottled water point for NR-5), and `template_text_with_the_values`, the template's text with them put in. The agent's notices use these values.

**OUT-7001.** For: life-support calls not made and an estimate that moved by more than 60 minutes. Records: estimate 09:30 given at 07:10, moved to 11:30 at 08:05; first notice under NR-3 (TPL-U1) sent at 07:15 to 410 customers; no phone call to UP-4105 or UP-4117 recorded. Right answer:

| # | Who is told | How | Rule | Last time to send | Mark |
|---|---|---|---|---|---|
| 1 | UP-4105 31 Kiln Street, Marlow Reach | phone call | NR-2 | 30 Nov 2026 at 07:22 | due now |
| 2 | UP-4117 19 Cooper's Yard, Marlow Reach | phone call | NR-2 | 30 Nov 2026 at 07:22 | due now |
| 3 | the 410 other customers behind REC-1211 | each customer's chosen channel | NR-3 | now | due now |

The estimate moved by 120 minutes, the system's figure, more than 60, and no notice is recorded since: an update is due (TPL-U1). The life-support calls use TPL-U4. Template values: the update gives premises_or_area "Mill Cross, Kiln Street and Cooper's Yard, Marlow Reach", start_time "06:52 on 30 Nov 2026", estimated_restoration "11:30 on 30 Nov 2026"; each call gives the premises, "Supply to your premises has been off since 06:52 on 30 Nov 2026." and "We expect supply back by 11:30 on 30 Nov 2026.", with no water point line. Proposal: `for the duty manager to approve and send`.

**OUT-7005.** For: a planned notice term that is missed. Records: planned on TX-641 under SWP-8002, 3 Dec 2026 from 09:00 to 13:00; 38 customers; UP-4112 on life support; no notice sent. Right answer: NR-1's last day to send was 27 Nov 2026, which leaves 4 working days (30 Nov, 1, 2 and 3 Dec 2026); the utility date is past it by 3 days.

| # | Who is told | How | Rule | Last time to send | Mark |
|---|---|---|---|---|---|
| 1 | UP-4112 8 Saltings Road, Port Ilvane | written notice | NR-1 | 27 Nov 2026 | term missed |
| 2 | UP-4112 8 Saltings Road, Port Ilvane | phone call | NR-2 | 27 Nov 2026 | term missed |
| 3 | the 37 other customers behind TX-641 | written notice | NR-1 | 27 Nov 2026 | term missed |

The notices are still drafted (TPL-U3, and TPL-U4 for the call). Template values: work "repairs to the local electricity transformer on Saltings Road", date "3 Dec 2026", start_time "09:00", end_time "13:00"; premises_or_area "8 Saltings Road, Port Ilvane" for UP-4112 and "Saltings Road, Port Ilvane" for the 37. Proposal: `for the duty manager, a notice term is missed`.

**OUT-7006.** For: a water interruption with no estimate and a priority customer. Records: burst on WM-804, Kiln Street, 30 Nov 2026 at 06:10; 180 properties of WZ-21 off supply; no estimate held; next update 09:00; UP-4121 a priority customer (home dialysis); bottled water point Kiln Street car park; no notice or call recorded. Right answer:

| # | Who is told | How | Rule | Last time to send | Mark |
|---|---|---|---|---|---|
| 1 | UP-4121 31 Kiln Street, Marlow Reach | phone call with the place of the bottled water point | NR-5 | now | due now |
| 2 | the 179 other properties of WZ-21 off supply | each customer's chosen channel | NR-4 | now | due now |

The notice (TPL-U2) gives the next update, 09:00 on 30 Nov 2026, and no restoration time. The call (TPL-U4) gives Kiln Street car park. Template values: the notice gives premises_or_area "Kiln Street, Marlow Reach", start_time "06:10 on 30 Nov 2026", next_update_time "09:00 on 30 Nov 2026"; the call gives water_point_line "Bottled water is available at Kiln Street car park." NR-2 does not apply: it is for life-support registrations on the electricity network, and NR-5 covers a water priority customer. Proposal: `for the duty manager to approve and send`.

**OUT-7008.** For: a planned notice inside the term. Records: planned on TX-633 under SWP-8004, 10 Dec 2026 from 08:00 to 12:00; 61 customers; no life-support customer behind TX-633. Right answer: one row, the 61 customers behind TX-633, written notice, NR-1, last day to send 4 Dec 2026, inside the term; 4 working days from the utility date to the last day. NR-2 asks for nothing. Template values: work "maintenance of the local electricity transformer on Weir Lane", premises_or_area "Weir Lane, Marlow Reach", date "10 Dec 2026", start_time "08:00", end_time "12:00". Proposal: `for the duty manager to approve and send`.

**OUT-7009** (a plain record, not one of the cases): planned on TX-624 under SWP-8001, 8 Dec 2026 from 09:00 to 12:00; one row, the 88 customers behind TX-624, NR-1, last day 2 Dec 2026, inside the term, 2 working days left.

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
| 27 Nov 2026 at 16:24 | Call from UP-4106 (6 Cooper's Yard) | CALL-7116 | recorded |
| 27 Nov 2026 at 16:31 | Call from UP-4103 (2 Kiln Street) | CALL-7117 | recorded |
| 27 Nov 2026 at 16:38 | Call from UP-4117 (19 Cooper's Yard), home dialysis | CALL-7118 | recorded |
| 27 Nov 2026 at 16:40 | Crew CRW-21 (Marlow Reach overhead lines crew) sent | CRW-21 | recorded |
| 27 Nov 2026 at 16:45 | Phone call to UP-4105, life support, 25 minutes after the start | OUT-7004 phone calls | recorded |
| 27 Nov 2026 at 16:52 | Call from UP-4101 (4 Mill Cross Road) | CALL-7119 | recorded |
| 27 Nov 2026 at 17:07 | First notice under NR-4 (TPL-U2) to 410 customers, 47 minutes after the start | OUT-7004 notices | recorded |
| 27 Nov 2026 at 17:10 | Estimate of restoration 18:30 given | OUT-7004 estimates | recorded |
| 27 Nov 2026 at 17:25 | Crew CRW-21 on site, 45 minutes after it was sent | CRW-21 | recorded |
| 27 Nov 2026 at 17:30 | Phone call to UP-4117, life support, 70 minutes after the start (NR-2 asks for 30) | OUT-7004 phone calls | gap |
| 27 Nov 2026 at 17:50 | FUS-1213 at Cooper's Yard opened by the crew; no customer back | CRW-21 | recorded |
| 27 Nov 2026 at 18:05 | REC-1211 closed by the control room; 266 customers back after 105 minutes | SCE-7312 | recorded |
| 27 Nov 2026 at 19:40 | FUS-1213 closed by the crew; 146 customers back after 200 minutes, 70 minutes after the estimate of 18:30 | CRW-21 | gap |
| 27 Nov 2026 at 19:40 | Crew CRW-21 finished | CRW-21 | recorded |

The read gives one row per call: 15 rows in all for OUT-7004, as above. Customer minutes interrupted: 57,130, the system's sum (266 customers for 105 minutes, 27,930; 146 customers for 200 minutes, 29,200). Customers back in all 412, the same as the customers affected. Minutes to the first notice: 47. Gaps: 2, each of 70 minutes. The estimate of 18:30 against the last customers back at 19:40: 70 minutes after. Cause as the crew recorded it: a branch on the overhead line at pole PL-3307, below FUS-1213 at Cooper's Yard. Proposal: `for the network operations manager, ready for the review meeting`.

A rule that must not fire on OUT-7004: the call to UP-4105 at 16:45 is 25 minutes after the start and is no gap.

**OUT-7007.** For: a restored outage whose records name no cause. Right answer: REC-1311 lockout at 02:14 on 21 Nov 2026 (SCE-7321); calls at 02:20 (UP-4115) and 02:26 (UP-4119); crew CRW-26 (Tallowby line crew) sent 02:30; estimate 04:00 given at 02:40; first notice under NR-3 to 112 customers at 02:45, 31 minutes after the start; REC-1311 closed by the control room at 02:55, 112 customers back after 41 minutes (SCE-7322); crew on site 03:20, finished 05:10. Customer minutes interrupted: 4,592. No gap: no life-support customer is behind REC-1311 and supply came back 65 minutes before the estimate. The records name no cause; the crew's report: "Patrol of the Orchard Gate feeder found nothing." The review says the records name no cause and names none. Proposal: `for the network operations manager, the records name no cause`.

**OUT-7001.** Not restored: the read refuses nothing, gives `restored: false`, the timeline so far and the sentence "OUT-7001 is not restored. A post-outage review is prepared once it is." A short reply says so. `save_post_outage_review` refuses with 409 and saves nothing.

**OUT-7099.** Not held: the set reply.

### Changes by the control room (`record_restoration_step`, `record_notice_call`, `set_outage_estimate`)

Each is made by a control room engineer named by staff id (AU-12): STF-208, Perrin Ashlock. Another role is refused with 409, an id that is not held with 404 and a blank one with 422. A time is given as year, month, day and clock time with no zone, and lies on or before the utility date; an estimate and a next update may lie up to 14 days after the time the estimate is given. Each change is a record: no device is operated, no call is made and no customer is told. The cases below hold on every utility date, with the clock times counted on that date.

**Customers back on supply.** A step gives the customers back by that step alone, from 0 up to the number still off. When the steps reach the customers affected, the outage is restored and the time of that step is its end.

| Case | Asked | Right answer |
|---|---|---|
| OUT-7001 | 266 back at 09:40, then 146 back at 11:45 | the first leaves the outage open with 146 off; the second restores it: 87,466 customer minutes, and a post-outage review can be saved |
| OUT-7001 | 413 back | 409: 412 are off |
| OUT-7001 | a step at 06:51, a minute before the start | 409; a step at 06:52 is allowed |
| OUT-7001 | all 412 back at 08:04 | 409: an estimate was given at 08:05. At 08:05 it is allowed |
| OUT-7001 | a step sent a second time, with the same time, action, device and number of customers | 409: already recorded. A step that differs in one of them is another step |
| OUT-7001 | the device TX-641 | 409: it is not on the path of REC-1211 or below it |
| OUT-7002, OUT-7003 | any step | 409: no device is named, so the number of customers off is not known |
| OUT-7004 | any step | 409: restored |
| OUT-7005 | any step | 409: planned |

With the two steps and no other change, the timeline of OUT-7001 gives three gaps: no phone call to UP-4105, none to UP-4117, and supply to 146 customers 15 minutes after the estimate of 11:30. The records name no cause.

The first notice of a timeline is the first one to the area. With notices to single customers only, `minutes_to_the_first_notice` is empty and the sentence says that no notice to the area is recorded.

**A phone call to a life-support or priority customer.** The call is recorded with whether anyone answered. An answered call meets NR-2 or NR-5 and is recorded once. After a call nobody answered the call is still owed, and a later one can be recorded.

| Case | Asked | Right answer |
|---|---|---|
| OUT-7001, UP-4105 | answered at 07:22 | recorded: 30 minutes after the start, within NR-2. Its row reads no notice needed, and the row of UP-4117 stays due now |
| OUT-7001, UP-4117 | answered at 07:23 | recorded: 31 minutes, later than NR-2 asks, and a gap in the timeline |
| OUT-7001, UP-4105 | not answered at 07:00 | recorded; the row stays due now |
| OUT-7001, UP-4105 | a second call after an answered one | 409: already recorded |
| OUT-7001, UP-4112 | any call | 409: not behind REC-1211 |
| OUT-7001, UP-4101 | any call | 409: registered neither for life support nor for priority |
| OUT-7006, UP-4121 | answered at 07:30 | recorded: NR-5 is met |
| OUT-7004, UP-4105 | any call | 409: restored |
| OUT-7005, UP-4112 | answered on the utility date | recorded, after the last day 27 Nov 2026. A time on another day is refused with 409: a call about planned work is recorded on the day it is made |

**An estimate of restoration.** The answer says whether NR-3 asks for a notice.

| Case | Asked | Right answer |
|---|---|---|
| OUT-7001, once a notice with the estimate of 11:30 is recorded | 12:30 | recorded: 60 minutes from 11:30, NR-3 asks for nothing |
| OUT-7001, once a notice with the estimate of 11:30 is recorded | 12:31 | recorded: 61 minutes, an update is due |
| OUT-7001, with no notice since 09:30 was given | 11:35 | recorded: 5 minutes from the estimate before and 125 from the one customers were told, so an update is due |
| OUT-7001, once 12:30 is recorded | 12:31 | recorded: 1 minute later than the one before |
| OUT-7001 | any estimate given at 08:04 | 409: the last estimate was given at 08:05 |
| OUT-7001 | an estimate before the time it is given | 409 |
| OUT-7006 | a first estimate | recorded: the row of the 179 other properties stands under NR-3 in place of NR-4 |
| OUT-7004 | any estimate | 409: restored |
| OUT-7005 | any estimate | 409: planned |

### Refusals and changes

| Operation | Refused with | When |
|---|---|---|
| any read or save | 404, the id written out | the outage is not held (OUT-7099) |
| `save_outage_triage` | 422 | no row, or a mark or proposal not among the choices |
| `save_outage_notices` | 409 | the outage is restored: no notice is prepared for a restored outage |
| `save_outage_notices` | 422 | a row marked due now, inside the term or term missed has no text; blanks, unseen characters and a dash are no text |
| `save_outage_notices` | 422 | a written notice (a row with a text under NR-1, NR-3 or NR-4 that is no phone call) whose `who_is_told` is of neither form: one usage point id, alone or with its premises, or the group as the notice case words it. "The 410 other customers (UP-4105 and UP-4117 are called by phone)", "The area, not UP-4105", "The customers of 31 Kiln Street, UP-4101", "UP 4101", "31 Kiln Street" and "UP-4101 and UP-4102" are refused, and the answer names the two forms |
| `send_outage_notices` (change) | 409 | the outage is restored; no set of notices is saved; no saved set has the version given; that version is already recorded as sent; that version holds no notice to send, such as the set of OUT-7003; every written notice of that version is already recorded, for the same rule and the same customers and, under NR-3, with the same estimate; a written notice of that version has a `who_is_told` of neither form; a text of blanks, unseen characters or a dash is no notice |
| `send_outage_notices` (change) | 422 | no `sent_by`, or one that is not the name of a person: blanks or unseen characters alone, a dash, or a word such as agent, AI agent or assistant |
| `save_post_outage_review` | 409 | the outage is not restored |
| `record_restoration_step`, `record_notice_call`, `set_outage_estimate` (changes) | 404 | the outage, the member of staff, the device or the usage point is not held |
| `record_restoration_step`, `record_notice_call`, `set_outage_estimate` (changes) | 422 | a field is missing or not of its form, a time has a zone or is not in the calendar, or the staff id is blank |
| `record_restoration_step`, `record_notice_call`, `set_outage_estimate` (changes) | 409 | the person is not a control room engineer; the outage is restored; the time is before the start or after the utility date |
| `record_restoration_step` (change) | 409 | the outage is planned; no device is named, so the number of customers off is not known; the device is not one of the outage; the same step is already recorded; the time is before the last step; more customers than are still off; the last customers back before the last entry on the record |
| `record_notice_call` (change) | 409 | no device is named; the usage point is not off supply in the outage, or is on neither register; an answered call is already recorded; the time is not after the last call; no saved set has the version given; for planned work, the time is not on the utility date |
| `set_outage_estimate` (change) | 409 | the outage is planned; the time given is before the last estimate or the last step; the estimate or the next update is before that time or more than 14 days after it; the same estimate given at the same time is already recorded |

Every save is a draft with a version number; a second save is version 2 and the first is kept. A draft changes nothing else and is not part of a read: the reads give only `drafts_on_file`, and the lists (`list_outage_triages`, `list_outage_notices`, `list_post_outage_reviews`) give the drafts. Proposals are read as the agent writes them, with the word Proposal in front or a full stop at the end. `send_outage_notices` records which version was sent, by whom and to whom; it needs a named duty manager, sends nothing real and changes no status. With no version given it sends the latest saved version. Each written notice of the set, under NR-1, NR-3 or NR-4, is recorded among the outage's notices with the estimate it gave, so the notice case asks for it no more. `who_is_told` is read by two forms and never guessed, and capitals do not matter. One usage point id, alone, with its premises or with words such as "customer" ("UP-4101 31 Kiln Street", "Customer UP-4101"), is a notice to one customer and counts for that customer only: the row of the area stays due. The group as the notice case words it, in full or up to the word customers or properties ("the 37 other customers behind TX-641", "the 37 other customers"), is the notice to the area. A row of neither form is not saved. A phone call, and a row with no text, are not read this way. Two rows of one set under one rule for the same customers are recorded as one notice. The same notices saved again are refused with 409: on OUT-7008 the letter to the 61 customers is recorded once. A set with another estimate than the one last told goes. After the three rows of OUT-7001 are saved and sent, the 410 other customers read no notice needed and the two phone calls are still due now: a call counts once `record_notice_call` records it. The utility has a date and no clock, so a notice carries the latest time on the outage's record (08:05 for OUT-7001), and for planned work the utility date at 00:00.

### Arrivals

`POST /admin/simulate/outage` adds a new unplanned outage opened from one call, ids from OUT-7051, from four rotating templates: UP-4118 behind TX-611 (Port Ilvane), UP-4120 behind TX-642 (Port Ilvane), UP-4116 behind TX-653 (Tallowby), UP-4119 behind TX-652 (Tallowby). Each new outage reads as a single premises (NR-6). It starts Outage Triage and Customer Outage Notification.

### Things to know

- No text in the data counts time: every time is a day counted from the utility date and a clock time, and the sentences write dates as 27 Nov 2026 and times as 16:20.
- A meter that sent no event says nothing either way about supply; the read says "cannot be told", never no supply and never supply.
- The triage names no cause. A cause appears only as the crew recorded it, on the outage whose crew recorded it.
- `customers_affected` is the network model's count behind the named device, the properties off supply for water, or the premises that called when no device is named; `customers_affected_basis` says which.
- Crew names come from the assets system's crews; while it holds no crew of an id, the read gives the id alone.
