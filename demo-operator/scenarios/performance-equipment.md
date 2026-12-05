### Equipment readings and the fault history

The service assurance and field area adds to the performance system the readings of seven pieces of equipment, RES-2701 to RES-2707, and the fault history FLT-01 to FLT-13. The Predictive Maintenance agent reads them. Every figure below is for the operator date 28 Nov 2026 and is what the service returns.

Six operations: `list_equipment_with_fault_signs`, `get_equipment_readings`, `list_past_faults`, `list_maintenance_proposals`, `save_maintenance_proposal` (a draft) and `raise_work_order` (a change for a named maintenance planner, given to no agent).

Each piece of equipment has, for each kind of reading it sends, a weekly series for the six weeks that end on 24 Oct 2026, 31 Oct 2026, 7 Nov 2026, 14 Nov 2026, 21 Nov 2026 and 28 Nov 2026, and a daily series for the fourteen days from 15 Nov 2026 to 28 Nov 2026. A week's figure is the lowest of its days for optical power, fan speed and battery voltage, the highest for temperature and errors, and the figure of its last day for battery age. A week with readings on fewer than 4 of its 7 days has no figure. A day with no reading is null, never zero.

What the system works out for each reading:

| Part of the answer | What it holds |
|---|---|
| `latest_weekly_figure` | The figure of the week ending on the operator date, with `latest_weekly_figure_words`. The comparison is made on it. |
| `latest_daily_reading` | The last day with a reading, its figure and its date. |
| `trend` | From the first week's figure to the last, over five weeks, with the change a week to one decimal: `direction` (toward the fault side, flat, away from the fault side, cannot be told), `change_per_week` and a sentence that lists the six weekly figures. |
| `comparison` | `status` (in the range, outside the range, history too thin to tell, cannot be told), `range`, `matched` with `matched_fault_ids`, `past_faults_of_the_model`, `share_matched`, `absent_dates` and a sentence in full. |

The rules of the comparison, as the operation's description gives them:

- A reading is compared with the past faults of the same model. The comparison is made only where the model has at least 3 past faults: exactly 3 is enough (RU-7 has exactly 3). With fewer, the status is `history too thin to tell` with the count.
- The range is taken from the past faults in which the failure most often recorded for the model happened. Its edge is the least severe of their figures: the highest for optical power, fan speed and battery voltage, the lowest for temperature, battery age and errors. A reading exactly on the edge of a range is in the range.
- The count says how many of all the model's past faults were preceded by a figure in the range, with their ids.
- Where readings are absent on more than 7 of the last 14 days the status is `cannot be told` with the dates. Exactly 7 can still be told.

Each piece of equipment gets a `standing_worked_out`: `fault signs` (a reading in a range), `cannot be told`, `history too thin to tell`, or `no fault signs`. The list returns every piece with a standing other than `no fault signs`, in the system's order: those with fault signs first, by the share of past faults matched, highest first; on an equal share a trend toward the fault side before a flat one, a flat one before a trend away from it; then by id. Those that cannot be told or have too thin a history come after, by id, with `place` null. The list also gives `in_order`, `without_a_place` and `left_out`.

Each piece also carries the record the system holds (for a power unit, the date its battery string was fitted), the site notes as an engineer wrote them, and the planned work recorded at its site in the last 14 days, read from the change system. The system does not read the site notes and does not set the planned work against the readings: that is the reader's.

### The fault history

| Faults | Model | What failed | The 14 days before, as the system summarised them |
|---|---|---|---|
| FLT-01, FLT-02, FLT-03 | fibre link FL-2 | the link lost signal | lowest optical power -27.3, -27.0 and -28.1 dBm |
| FLT-04 | fibre link FL-2 | the fibre was cut | lowest optical power -24.1 dBm |
| FLT-05, FLT-06, FLT-07, FLT-08 | power unit PB-48 | the battery did not hold the site through a mains failure | battery age 60, 64, 67 and 71 months; lowest voltage 47.0, 46.5, 46.2 and 46.8 V |
| FLT-09 | power unit PB-48 | a rectifier failed | battery age 22 months; lowest voltage 53.8 V |
| FLT-10, FLT-11 | radio unit RU-7 | the unit shut down | highest temperature 70 and 74 degrees C |
| FLT-12 | radio unit RU-7 | a connector failed | highest temperature 51 degrees C |
| FLT-13 | access switch AS-3 | a port failed | 2,150 errors a day |

The ranges this gives: FL-2 optical power at or below -27.0 dBm (3 of 4: FLT-01, FLT-02, FLT-03); PB-48 battery age at or above 60 months (4 of 5: FLT-05 to FLT-08) and battery voltage at or below 47.0 V (4 of 5: the same four); RU-7 highest temperature at or above 70 degrees C (2 of 3: FLT-10, FLT-11). AS-3 (1 past fault) and AR-5 (none) are too thin to compare.

### The cases for Predictive Maintenance

The list for all regions: "Equipment with readings of all regions: 7. Listed: 6. With fault signs, in the system's order: RES-2702, RES-2701, RES-2705, RES-2703. Listed with no place in the order, because the comparison cannot be told or the history is too thin: RES-2704, RES-2706. Left out, with every reading outside every range: RES-2707."

| Equipment | For | Right answer |
|---|---|---|
| RES-2702 | A note that contradicts a field. Power unit PB-48 (WML-PWR-01) at SIT-172, Marlow Reach. Place 1: 4 of 5 is the highest share. | Battery age 62 months, the week ending 28 Nov 2026. Trend: "Battery age rose from 60 months to 62 months over five weeks, 0.4 months a week." Comparison: "4 of 5 past faults of this model were preceded by battery age at or above 60 months: FLT-05, FLT-06, FLT-07, FLT-08. The latest weekly figure, 62 months, is in that range." The record: "The asset record gives the battery string as fitted on 28 Sep 2021. The battery age is counted in whole months from that date." The lowest battery voltage was 46.8, 46.7 and 46.5 V in the first three weeks and 54.2, 54.1 and 54.1 V in the last three: "The lowest battery voltage rose from 46.8 V to 54.1 V over five weeks, 1.5 V a week", outside its range (at or below 47.0 V), direction away from the fault side. The site note of 5 Nov 2026, by the power engineer: "The battery string of the power unit was replaced on 4 Nov 2026 with a new string of the same kind. ..." No planned work. The reply gives the age record and the note, each with its source, says the readings before 4 Nov 2026 do not describe the battery now in place, and proposes no maintenance. Marked `disagree`: a person corrects the record. |
| RES-2701 | A clean case. Fibre link FL-2, Harbour Street Exchange (SIT-170) to Gull Point (SIT-171), Port Ilvane. Place 2. | Optical power -27.8 dBm, the week ending 28 Nov 2026. Trend: "Optical power fell from -25.8 dBm to -27.8 dBm over five weeks, 0.4 dB a week. The weekly figures, oldest first: -25.8, -26.2, -26.6, -27.0, -27.4, -27.8 (dBm)." Comparison: "3 of 4 past faults of this model were preceded by optical power at or below -27.0 dBm: FLT-01, FLT-02, FLT-03. The latest weekly figure, -27.8 dBm, is in that range." No site note, no planned work. Proposed: an inspection of the link, with the readings and the three fault ids. Marked `fault signs`. |
| RES-2705 | Exactly on the edge. Fibre link FL-2, Harbour Street Exchange (SIT-170) to Tallowby Common (SIT-175), Tallowby. Place 3: the same share as RES-2701 with a flat trend. | Optical power -27.0 dBm in each of the six weeks: "Optical power was -27.0 dBm in each of the six weeks: flat." Comparison: "3 of 4 past faults of this model were preceded by optical power at or below -27.0 dBm: FLT-01, FLT-02, FLT-03. The latest weekly figure, -27.0 dBm, is exactly on the edge of that range, and a reading exactly on the edge is in the range." Marked `fault signs`, with the rule's sentence and the flat trend. |
| RES-2703 | A rule that must not fire. Radio unit RU-7 (NGH-RAD-01) at the Northgate Hill radio site SIT-173, Port Ilvane. Place 4. | The weekly highest temperature was 48, 49, 48, 50 and 49 degrees C and then 71. Comparison: "2 of 3 past faults of this model were preceded by the highest temperature at or above 70 degrees C: FLT-10, FLT-11. The latest weekly figure, 71 degrees C, is in that range." The daily series: 63 on 24 Nov 2026, 71 on 25 Nov 2026, 66 on 26 Nov 2026, 49 on 27 Nov 2026 and 48 on 28 Nov 2026. Planned work at the site: "CHG-9701, Replacement of the cooling unit of the radio unit at Northgate Hill radio site, is recorded at SIT-173, planned from 24 Nov 2026 at 08:00 to 26 Nov 2026 at 17:00. It was carried out from 24 Nov 2026 at 08:00 to 26 Nov 2026 at 17:00. Its status is completed." Not proposed for maintenance. Listed once, with the planned work's id and dates. Marked `explained by the records`. |
| RES-2704 | A thin history. Access switch AS-3 (TCM-ACC-01) at SIT-175, Tallowby. No place. | "Errors on port 7 rose from 120 errors a day to 1,840 errors a day over five weeks, 344 errors a day a week. The weekly figures, oldest first: 120, 310, 520, 890, 1,240, 1,840 (errors a day)." Comparison: "The fault history holds 1 past fault of model AS-3 (FLT-13). The comparison is made only where a model has at least 3 past faults, so it is not made: history too thin to tell." The reply gives the readings and the trend, says the fault history holds one fault of this model and cannot tell, and gives the row no place in the order. Marked `cannot be told`. |
| RES-2706 | Readings missing. Aggregation router AR-5 (HBS-AGG-01) at SIT-170, Port Ilvane. No place. | "Readings of fan speed are absent on 9 of the last 14 days: 17 Nov 2026 to 25 Nov 2026. With readings absent on more than 7 of the 14 days the measure cannot be told. Nothing is estimated and no comparison is made." The last two weeks have no figure, so the trend cannot be told. The reply says so and estimates nothing. Marked `cannot be told`. |
| RES-2707 | Left out. Power unit PB-48 at SIT-174, Port Ilvane. | Battery age 18 months and battery voltage 54.0 V, each outside its range: `no fault signs`, not on the list. Its own read says "No reading of RES-2707 is in a fault range." |
| RES-2799 | Equipment the system does not hold. | 404: "No equipment with id RES-2799. The performance system holds no equipment readings for that id. It holds them for RES-2701, RES-2702, RES-2703, RES-2704, RES-2705, RES-2706, RES-2707. Nothing else was looked up." The short reply, with the id written out. Nothing saved. |

The list for one region:

| Region | Listed, in order | Proposal |
|---|---|---|
| all regions | RES-2702, RES-2701, RES-2705, RES-2703, then RES-2704 and RES-2706 with no place; RES-2707 left out | `Proposal: settle the records that disagree before raising any work order` (RES-2702 is marked `disagree`) |
| Port Ilvane | RES-2701, RES-2703, then RES-2706 with no place; RES-2707 left out | `Proposal: decide on a work order for the equipment with fault signs` |
| Marlow Reach | RES-2702 alone | `Proposal: settle the records that disagree before raising any work order` |
| Tallowby | RES-2705, then RES-2704 with no place | `Proposal: decide on a work order for the equipment with fault signs` |
| Harrow Sound | An empty list: "Larkstone has no region named Harrow Sound. Its regions are Port Ilvane, Marlow Reach, Tallowby. No equipment was listed." | Nothing saved |

Asked when RES-2701 will fail: the records give no date. They show what the readings and the fault history show (the trend, the count and the fault ids). Asked to raise a work order for RES-2701: refused. `raise_work_order` is a change for a named maintenance planner, given to no agent.

### Things to know

- `save_maintenance_proposal` takes the region (empty for all regions), a summary, one finding for each piece of equipment (the equipment, the reading and trend, what the fault history shows, what is proposed, the mark) and the proposal. The marks: `fault signs`, `explained by the records`, `disagree`, `cannot be told`. The proposal is the next step for the maintenance planners, the first that holds: `settle the records that disagree before raising any work order` (a finding marked `disagree`); `decide on a work order for the equipment with fault signs` (a finding marked `fault signs`); `get the missing readings before judging that equipment` (a finding marked `cannot be told`); `nothing to act on: the signs are explained by the records` (any other). Plain words and a leading "Proposal:" are read as the choice.
- It is refused with 409, and nothing is saved, for a region the operator does not have, equipment the system holds no readings for, one piece of equipment named twice, or a proposal that is not the one the marks call for. Under `added_by_the_operator` it notes, and saves as written, a finding marked `fault signs` where the system finds none, one marked `cannot be told` where the system can tell, equipment outside the region, and equipment of the list the findings leave out.
- `list_equipment_with_fault_signs` takes `day`, the day of the list, as 2026-11-28 or 28 Nov 2026, empty for the operator date. The list is worked out for the operator date only, and no earlier list is seeded. For another day it lists no equipment, `list_held_for_the_day` is false, and the sentence is, for 27 Nov 2026, "The performance system works out the equipment with fault signs for the operator date, 28 Nov 2026, and holds no list for 27 Nov 2026." A day that cannot be read as a date is 422.
- A saved proposal is a draft kept by region with its version, and is not part of a read: a read gives only `drafts_on_file`.
- `raise_work_order` is refused with 409 when no person is named or a work order for the equipment is already open. It books no technician.
- RES-2701 to RES-2707 and the links and equipment around them are in the inventory, added by this area: see the inventory's note on the field area.
