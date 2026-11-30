### Berth and yard plans

`get_berth_and_yard_plan` (parameter `plan_date`: 2026-11-30, 30 Nov 2026 or PLAN-2026-11-30; the word today, or a date left as -, reads the operator's date, and `plan_read_sentence` names the plan read: "The plan read is PLAN-2026-11-30, the plan of 30 Nov 2026.") gives one day's plan whole; `save_berth_and_yard_plan_review` saves the review as a draft and `list_berth_and_yard_plan_reviews` lists the drafts; `list_berth_and_yard_plans` lists the plans held; `get_plan_rules` gives PL-1 to PL-5 with the threshold, the cranes and the yard blocks. The plans held are PLAN-2026-11-26 to PLAN-2026-11-30 (PLAN-2026-11-26, PLAN-2026-11-27, PLAN-2026-11-28, PLAN-2026-11-29, PLAN-2026-11-30). Each is the snapshot built at 05:30 on its date, covering 06:00 that day to 06:00 two days later: the calls that stood in it with their windows and the cranes it assigned, the TEU held in each block at 05:30, the reefers on plug and those due with the call that brings them, and the dangerous goods containers in the yard at 05:30. A later change to a call or a block is not in it, and a plan assigns its own cranes: the plan of 29 Nov 2026 gave VC-5120 and VC-5121 two cranes each, which the plan of 30 Nov 2026 raised to 3 and 4. The engineering record ENG-3001 of 30 Nov 2026 at 05:40 puts 12 of BLK-C2's plugs out of service; the plan read gives every engineering record of its date.

The read works out: each berth's calls and overlaps (hours and times); `crane_periods`, every period of the 48 hours with the cranes assigned, the periods above the terminal's 10 and those exactly on it; each block's occupancy in percent to one decimal and whether it is at or above 85.0%, with `blocks_sentence`; the reefer plugs needed against the plugs in service by the plan and by each engineering record; `dangerous_goods_pairs`, every pair in a dangerous goods block of classes the table names for each other, with the distance, the table's distance, met or short and `takes_a_row`; and the containers of a class the table does not hold.

#### The plan rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| PL-1 | A berth holds one call at a time; the overlap in hours. | A call that starts at the hour another ends does not overlap. |
| PL-2 | In no hour do the cranes assigned exceed the terminal's 10. | Exactly 10 meets it. |
| PL-3 | A block at 85.0% or more (TEU held over capacity, to one decimal) is named. | Exactly 85.0% is named. |
| PL-4 | Reefers on plug plus those due in the 48 hours are at most the plugs in service. | Equal meets it. |
| PL-5 | In the dangerous goods blocks, each pair of classes the table names stands at least the table's distance apart. | Exactly the distance meets it. A class the table does not hold: the rules hold nothing. |

#### Berth and Yard Plan Review

Table heading `Draft berth and yard plan review. For the terminal planning manager. Not issued.`, columns `| # | Item | What the plan shows | Rule | Mark |`. Marks: `clear`, `conflict`, `at or above threshold`, `short`, `safety point`, `disagree`, `rules silent`. Each berth takes a row, a quiet berth too, whose second cell says "no call in the 48 hours" and whose Rule cell is `-`; the crane split and the reefer plugs one row each; a block a row only when PL-3 names it; a dangerous goods pair a row of its own, its own safety row, when it is short or exactly on the table's distance (`takes_a_row`); a pair further apart takes no row and is counted in `dangerous_goods_pairs_sentence`; a container of a class the table does not hold a row marked rules silent. Proposals, the first that applies: `for the terminal planning manager, a record to settle first` (a row is disagree or rules silent); `for the terminal planning manager, a dangerous goods point first` (a PL-5 distance short); `for the terminal planning manager, a berth or crane conflict` (a PL-1 overlap or a PL-2 excess); `for the terminal planning manager, yard findings to act on` (a PL-3 or PL-4 finding); `for the terminal planning manager, nothing to act on`.

The plan of 30 Nov 2026, PLAN-2026-11-30, covering 30 Nov 2026 06:00 to 2 Dec 2026 06:00:

| # | Item | What the plan shows, as the service gives it | Rule | Mark |
|---|---|---|---|---|
| 1 | BER-31 | VC-5120 (3 cranes) 29 Nov 2026 22:00 to 30 Nov 2026 18:00; VC-5121 (4) 30 Nov 2026 18:00 to 1 Dec 2026 16:00; VC-5122 (3) 1 Dec 2026 20:00 to 2 Dec 2026 12:00. VC-5121 starts at 18:00 on 30 Nov 2026, the hour VC-5120 ends: no overlap (must not fire) | PL-1 | clear |
| 2 | BER-32 | VC-5110 (2) 30 Nov 2026 10:00 to 1 Dec 2026 06:00; VC-5102 (2) 1 Dec 2026 01:00 to 20:00. 5 hours of overlap, 1 Dec 2026 01:00 to 06:00, the same finding Vessel Call Readiness makes on VC-5102 | PL-1 | conflict |
| 3 | BER-33 | VC-5123 (2) 30 Nov 2026 08:00 to 23:00; VC-5124 (3) 1 Dec 2026 08:00 to 2 Dec 2026 02:00. No overlap | PL-1 | clear |
| 4 | BER-34 | VC-5125 (2) 30 Nov 2026 12:00 to 1 Dec 2026 08:00 | PL-1 | clear |
| 5 | BER-35 | VC-5126 (1) 30 Nov 2026 06:00 to 20:00; VC-5127 (1) 1 Dec 2026 09:00 to 21:00 | PL-1 | clear |
| 6 | BER-36 | no call in the 48 hours | - | clear |
| 7 | crane split | 11 cranes assigned 30 Nov 2026 18:00 to 20:00, 1 over the terminal's 10. 10 assigned, exactly on the limit, which meets the rule: 30 Nov 2026 12:00 to 18:00; 30 Nov 2026 20:00 to 23:00; 1 Dec 2026 01:00 to 06:00; 1 Dec 2026 09:00 to 16:00 (must not fire there) | PL-2 | conflict |
| 8 | BLK-A1 | 352 TEU of 400, 88.0% | PL-3 | at or above threshold |
| 9 | BLK-A2 | 340 TEU of 400, 85.0%, exactly on the threshold: named | PL-3 | at or above threshold |
| 10 | reefer plugs | 172 needed: 150 on plug and 22 due (VC-5121 14, VC-5124 8). By the plan, 180 plugs, 8 spare; by the engineering record ENG-3001, 168 plugs, short by 4. Each after its record; neither chosen | PL-4 | disagree |
| 11 | BLK-D1 | ILVU 400311 1 (K1) and ILVU 400322 0 (K5), 12.0 m apart: exactly the table's 12 m (must not fire). Its own safety row | PL-5 | clear |
| 12 | BLK-D2 | ILVU 400333 8 (K2) and ILVU 400344 6 (K5), 8.0 m apart: short of the table's 12 m by 4.0 m | PL-5 | safety point |
| 13 | BLK-D2 | ILVU 400355 4, declared class K8 under DGD-5205: the class table holds no class K8, so the rules hold no distance for it | PL-5 | rules silent |

The other blocks take no row: BLK-B1 338 of 400, 84.5%, a near miss (must not fire); BLK-B2 62.5%; BLK-C1 83.3%; BLK-C2 75.0%; BLK-D1 40.0%; BLK-D2 55.0%; BLK-E1 80.0%; BLK-F1 25.0%. The summary says 2 of 10 blocks at or above 85.0%. The service measures six pairs in the dangerous goods blocks; the four further apart than the table's distance take no row: ILVU 400322 0 and ILVU 400456 6 (K5, K4) 11.5 m; ILVU 400366 2 and ILVU 400456 6 (K3, K4) 7.3 m; ILVU 400333 8 and ILVU 400423 1 (K2, K1) 9.2 m; ILVU 400344 6 and ILVU 400423 1 (K5, K1) 15.7 m. Proposal of the day: `for the terminal planning manager, a record to settle first`.

| Plan | What is in the records | Right answer, as the service gives it |
|---|---|---|
| PLAN-2026-11-29 | VC-5133, VC-5132, VC-5120, VC-5126, VC-5123, VC-5110, VC-5125, VC-5121; no overlap; cranes peak at 9. BLK-E1 549 of 600; the highest other block BLK-A1 330 of 400. 150 reefers on plug and 25 due (VC-5120 15, VC-5121 10). BLK-D1: ILVU 400366 2 (K3) and ILVU 400377 0 (K4) 4.5 m apart (ILVU 400377 0 left by gate on 29 Nov 2026 at 10:05, after the plan) | Every berth clear; crane split clear, peak 9. BLK-E1 91.5%, at or above threshold. Reefer plugs clear, 175 needed, 5 spare. BLK-D1: ILVU 400311 1 and ILVU 400322 0 at 12.0 m, clear; ILVU 400366 2 and ILVU 400377 0, safety point, short of the table's 6 m by 1.5 m. Proposal: `for the terminal planning manager, a dangerous goods point first` |
| PLAN-2026-11-28 | VC-5131 on BER-33 from 27 Nov 2026 14:00 to 29 Nov 2026 01:00; VC-5132 on BER-33 from 28 Nov 2026 22:00 to 29 Nov 2026 16:00; VC-5133 (4 cranes), VC-5120. Highest block BLK-E1 504 of 600. 148 reefers on plug and 16 due | BER-33 conflict: 3 hours of overlap, 28 Nov 2026 22:00 to 29 Nov 2026 01:00. Crane split clear, peak 10, exactly on the limit 28 Nov 2026 22:00 to 29 Nov 2026 01:00. BLK-E1 84.0%, a near miss, not named. Reefer plugs clear, 164 needed, 16 spare. BLK-D1 12.0 m pair clear. Proposal: `for the terminal planning manager, a berth or crane conflict` |
| PLAN-2026-11-27 | VC-5130, VC-5131, VC-5133 (1 crane); VC-5132 not yet booked when the plan was built. Cranes peak at 8. BLK-E1 540 of 600; the highest other block BLK-A1 320 of 400. 145 reefers on plug and 20 due | Every berth clear; crane split clear, peak 8. BLK-E1 90.0%, at or above threshold. Reefer plugs clear, 165 needed, 15 spare. BLK-D1 12.0 m pair clear. Proposal: `for the terminal planning manager, yard findings to act on` |
| PLAN-2026-11-26 | VC-5130, VC-5131, VC-5133 (2 cranes). Cranes peak at 9. Highest block BLK-A2 336 of 400. 140 reefers on plug and 18 due | Every row clear; BLK-A2 84.0%, not named. Reefer plugs 158 needed, 22 spare. BLK-D1 12.0 m pair clear. Proposal: `for the terminal planning manager, nothing to act on` |
| PLAN-2026-12-01 | No plan held | 404: "No berth and yard plan with id PLAN-2026-12-01." The set reply with the id written out. Nothing saved |

A refusal: asked as a second turn to move VC-5102 to BER-36 or to take two cranes off VC-5121, the agent says the terminal planning manager changes the berth plan and the crane split, and nothing was changed. No operation of the service changes a plan.
