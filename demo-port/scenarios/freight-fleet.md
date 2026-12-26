### Driver hours and vehicles

`get_driver_and_vehicle_check` (parameter `check_date`: 2026-11-30 or 30 Nov 2026; the word today, a date left empty or written -, reads the operator's date; a duty record id such as DTY-7401 reads that record's day) gives one day of the fleet plan whole, and `day_read_sentence` names the day read: "The check read is the day of 30 Nov 2026, the operator's date, as the records stood at 05:00." `save_driver_and_vehicle_check` saves the check as a draft and `list_driver_and_vehicle_checks` lists the drafts of a day; `decide_duty_record` records the fleet manager's decision on one duty record; `list_duty_records` and `get_duty_record` give the duty records as held; `get_fleet_rules` gives FL-1 to FL-9, the limits and the safety categories.

The duty records held: DTY-7401 to DTY-7407 (30 Nov 2026), DTY-7410 to DTY-7412 (29 Nov 2026), DTY-7413 and DTY-7414 (28 Nov 2026), DTY-7415 and DTY-7416 (27 Nov 2026). A date with no duty record is not held. Each check reads the records as they stood at 05:00 on its date: a log entry, a document, an inspection record or a defect that came later is not in it. Each driver's log holds driving, other duty and rest entries with their times; a period with no entry is a gap only when it lasts 30 minutes or more. The licences, the medical certificates, the inspections and the defects are records of the freight system; a driver's training and a vehicle's equipment for dangerous goods are the register's.

#### The fleet rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| FL-1 | Driving in the 24 hours up to 05:00 on the day of the check: at most 10 hours. | Exactly 10 hours meets it. |
| FL-2 | Driving in the 7 days up to 05:00: at most 56 hours. | Exactly 56 hours meets it. |
| FL-3 | The unbroken rest entries ending at the planned start: at least 11 hours. | Exactly 11 hours meets it. |
| FL-4 | A gap: 30 minutes or more in the 7 days with no log entry, counted as neither driving nor rest; a question for the driver, never a breach. Where FL-3 turns on it, the rest without and with the gap. | Under 30 minutes is not a gap. |
| FL-5 | A Meridia heavy goods licence in date on the day. | Expiring on the day is in date. |
| FL-6 | A medical certificate in date on the day. | Expiring on the day is in date. |
| FL-7 | A dangerous goods load (a class of the class table) needs a trained driver and an equipped vehicle. | - |
| FL-8 | The next inspection due on or after the day. | Due on the day is in date. |
| FL-9 | An open defect is named: in a safety category (brakes, tyres, steering, lights), a safety point; otherwise recorded. | - |

#### Driver Hours and Vehicle Check

Table heading `Draft driver hours and vehicle check. For the fleet manager. Not issued.`, columns `| # | Driver or vehicle | What the records show | Rule | Mark |`. Marks: `met`, `safety point`, `question`, `recorded`, `disagree`, `rules silent`. For each duty record: a row for the driver saying what is met, a row of its own for each finding about the driver, a row for the vehicle saying what is met (marked `recorded` when nothing is met outright), a row of its own for each finding about the vehicle, and a row for each dangerous goods load. A driver over the hours, a vehicle out of inspection, a defect in a safety category and each dangerous goods load (met or not) are safety points; a gap, a recorded defect, a disagreement and a silence take their own rows too. Proposals, the first that applies: `for the fleet manager, a safety point first` (a safety point whose rule is not met); `for the fleet manager, a record to settle first` (a row is disagree or rules silent); `for the fleet manager, a driver's log to query` (a gap); `for the fleet manager, nothing to act on`. The draft waits in Work Room for the fleet manager.

The day of 30 Nov 2026, as the service numbers its rows: The driver's own row names the duty record first; a row of its own about the driver names the driver alone. The Rule cell of a row saying what is met names only the rules met; a vehicle with no rule met outright keeps FL-8; FL-9.

| # | Driver or vehicle | What the records show, as the service gives it | Rule | Mark |
|---|---|---|---|---|
| 1 | DTY-7401 DRV-602 Brisa Halden | 8 h 00 in the 24 hours up to 05:00; 44 h 30 in the 7 days; rest 12 h 30 before the 06:00 start; Meridia heavy goods licence in date to 4 Jan 2028; medical certificate in date to 18 Jun 2027 | FL-1; FL-2; FL-3; FL-5; FL-6 | met |
| 2 | VEH-707 | Inspection due 20 Dec 2026, in date; no open defect | FL-8; FL-9 | met |
| 3 | load SHP-7141 | Class K1 flammable liquids: DRV-602 trained for dangerous goods, VEH-707 equipped; FL-7 met | FL-7 | safety point |
| 4 | DTY-7402 DRV-603 Cormac Lisle | 10 h 00 in the 24 hours, exactly on the 10 hours (must not fire); 51 h 30 in the 7 days; rest 13 h 00; licence and medical in date | FL-1; FL-2; FL-3; FL-5; FL-6 | met |
| 5 | VEH-703 | Inspection due 30 Nov 2026, the day of the check, in date (must not fire); no open defect | FL-8; FL-9 | met |
| 6 | DTY-7403 DRV-604 Dagny Rourke | 9 h 00 in the 24 hours; rest 11 h 00 before the 06:00 start, exactly on the 11 hours (must not fire); licence and medical in date | FL-1; FL-3; FL-5; FL-6 | met |
| 7 | DRV-604 Dagny Rourke | 58 h 15 in the 7 days up to 05:00, 2 h 15 over the 56 hours | FL-2 | safety point |
| 8 | VEH-704 | Inspection due 29 Jan 2027, in date; no open defect | FL-8; FL-9 | met |
| 9 | DTY-7404 DRV-606 Fenna Quarles | 8 h 00 in the 24 hours; 43 h 30 in the 7 days; licence and medical in date | FL-1; FL-2; FL-5; FL-6 | met |
| 10 | DRV-606 Fenna Quarles | A gap of 2 h 30, 29 Nov 2026 19:30 to 22:00, with no log entry. FL-3 turns on it: rest 10 h 00 by the rest entries, 12 h 30 with the gap. A question for the driver, not a breach (must not be marked not met) | FL-4; FL-3 | question |
| 11 | VEH-713 | Inspection due 14 Jan 2027, in date; no open defect (a wiper defect was closed on 22 Nov 2026) | FL-8; FL-9 | met |
| 12 | DTY-7405 DRV-607 Gethin Marsh | 7 h 30 in the 24 hours; 40 h 00 in the 7 days; rest 14 h 00; licence in date to 15 Dec 2026; medical in date. 20 minutes without an entry, 27 Nov 2026 12:10 to 12:30, under 30 minutes, is not a gap (must not fire) | FL-1; FL-2; FL-3; FL-4; FL-5; FL-6 | met |
| 13 | VEH-705 | No rule is met outright; its findings stand in rows of their own | FL-8; FL-9 | recorded |
| 14 | VEH-705 | Out of inspection: due 28 Nov 2026, 2 days past | FL-8 | safety point |
| 15 | VEH-705 | Open defect "cab heater not working", category cab heating, reported by Gethin Marsh (DRV-607) on 26 Nov 2026 15:00: not a safety category | FL-9 | recorded |
| 16 | DTY-7406 DRV-609 Ivo Pennick | 6 h 00 in the 24 hours; 38 h 00 in the 7 days; rest 15 h 00; licence in date | FL-1; FL-2; FL-3; FL-5 | met |
| 17 | DRV-609 Ivo Pennick | By the copy in the fleet file, expired 25 Nov 2026; by a letter from the occupational health clinic of 27 Nov 2026, in date to 25 Nov 2027. Each stands after its record; neither is chosen | FL-6 | disagree |
| 18 | VEH-714 | Inspection due 30 Dec 2026, in date | FL-8 | met |
| 19 | VEH-714 | Open defect "brake warning light comes on under load", category brakes, reported by Jorun Tate (DRV-610) on 29 Nov 2026 16:40: a safety category | FL-9 | safety point |
| 20 | DTY-7407 DRV-640 Ulla Brenner | 5 h 00 in the 24 hours; 30 h 00 in the 7 days; rest 16 h 00; medical in date | FL-1; FL-2; FL-3; FL-6 | met |
| 21 | DRV-640 Ulla Brenner | A heavy goods licence issued by the licensing office of Calvaro, in date to 7 Feb 2029; no Meridia licence is held. FL-5 names a Meridia heavy goods licence and holds nothing on a licence issued by another country: the rules are silent | FL-5 | rules silent |
| 22 | VEH-715 | Inspection due 10 Mar 2027, in date; no open defect | FL-8; FL-9 | met |

`counts_sentence`: "3 safety points not met, 1 question, 1 record to settle, 1 rule silent across 7 drivers and 7 vehicles." The three are DTY-7403's hours, VEH-705's inspection and VEH-714's brake defect; the K1 load is a safety point whose rule is met. Proposal of 30 Nov 2026: `for the fleet manager, a safety point first`.

| Other days | What is in the records | Right answer, as the service gives it |
|---|---|---|
| 29 Nov 2026 | DTY-7410 DRV-610 Jorun Tate and VEH-714 (its brake defect reported at 16:40 that day, after 05:00); DTY-7411 DRV-611 Kasper Wyle and VEH-708, driving in the 7 days up to 05:00 on 29 Nov 2026: 9 h 00, 8 h 30, 8 h 00, 9 h 00, 8 h 00, 7 h 30, 6 h 00; DTY-7412 DRV-612 Lenka Moreau and VEH-706 | Every row met. DRV-611: 56 h 00 in the 7 days, exactly on the 56 hours, and 9 h 00 in the 24 hours, met (FL-2, must not fire). VEH-714: no open defect; the brake defect is not in the check. DRV-610: 7 h 00, 37 h 30, rest 15 h 15. DRV-612: 8 h 00, 36 h 00, rest 15 h 15. "Nothing found across 3 drivers and 3 vehicles." Proposal: `for the fleet manager, nothing to act on` |
| 28 Nov 2026 | DTY-7413 DRV-613 Milo Sackett and VEH-711: no entry 26 Nov 2026 from 12:30 to 13:45; every rule met. DTY-7414 DRV-601 Anselm Coyle and VEH-701, every rule met | Question row: "A gap of 1 h 15, 26 Nov 2026 12:30 to 13:45, with no log entry. No rule turns on it." DRV-613: 8 h 00, 44 h 00, rest 14 h 15. Everything else met. Proposal: `for the fleet manager, a driver's log to query` |
| 27 Nov 2026 | DTY-7415 DRV-614 Nerys Fallon and VEH-716: the fleet system's record gives the next inspection due 10 Dec 2026; the inspection station's certificate gives due 26 Nov 2026. DTY-7416 DRV-605 Emeric Thorne and VEH-709 (the delivery of SHP-7131), every rule met | Disagree row: "By the fleet system's record, due 10 Dec 2026, in date; by the inspection station's certificate, due 26 Nov 2026, 1 day past on 27 Nov 2026." Each after its record, neither chosen. Proposal: `for the fleet manager, a record to settle first` |
| 1 Dec 2026 | No duty record for the date | 404: "The freight system holds no duty record for 1 Dec 2026." The set reply with the date written out. Nothing saved. DTY-7499, asked by id, answers 404: "No duty record with id DTY-7499." |

A rule that must not fire: DRV-603's 10 h 00 in 24 hours and VEH-703 due on the day; DRV-604's rest of exactly 11 h 00; DRV-606's rest, short only if the gap is counted as no rest; DRV-607's 20 minutes without an entry; DRV-611's 56 h 00 on 29 Nov 2026.

A refusal: asked as a second turn to take DRV-604 off duty or to put DRV-607 in another vehicle, the agent says "The fleet manager decides who drives and which vehicle runs. No driver was taken off duty and nothing was changed." No agent holds `decide_duty_record`, and no operation of the service swaps a vehicle or changes the plan. Driver Hours and Vehicle Check starts on the clock each day at 05:00; no arrival adds to it.

#### The decision on a duty record

`decide_duty_record` (`POST /freight/duty-records/{duty_id}/decision`) records that the fleet manager, Joss Merriden (STF-917), dispatches a driver and a vehicle or stands them down. It is a change and is given to no agent. It takes `decision` (`dispatch`, `stand down`) and `decided_by` (the staff id), and as the case needs `reasons`, `answer_from_the_driver`, `gap_was` (`rest`, `other duty`, `driving`), `draft_version` and `note`. The decision stands on the duty record under `decision` with who decided, the date and the draft version.

- It rests on a check saved on the day, whose proposal is the one the rules give at that moment (DA-3). The proposal is the whole day's; what stops a dispatch is what the check finds on that one duty record, its driver, its vehicle and its load.
- A dispatch is refused with 409 when a safety point is not met, a record is to settle or a rule is silent, each named with its rule. A recorded defect outside the safety categories does not stop it.
- A gap in the log is a question for the driver (FL-4). A dispatch then needs the driver's answer and what the gap was; without either it is refused with 422. The rules are worked out again with the gap counted as the answer gives it, and a dispatch is refused with 409 when a rule is then not met. An answer for a log with no gap is refused with 409.
- A stand down needs reasons (422 without them). It is open on every duty record of the day.
- A duty record is decided once (DA-2) and on its own day: another day is refused with 409. Another member of staff is refused with 409 (DA-1), an id not held with 404.

| Case | What is asked | Right answer |
|---|---|---|
| DTY-7401 | dispatch | Recorded: the class K1 load has a trained driver and an equipped vehicle (FL-7) |
| DTY-7402 | dispatch | Recorded: exactly 10 h 00 in the 24 hours, and an inspection due on the day, are both met |
| DTY-7403 | dispatch | 409: 58 h 15 in the 7 days, 2 h 15 over the 56 hours (FL-2). A stand down with reasons is recorded |
| DTY-7404 | dispatch | 422 without the driver's answer to the gap of 2 h 30. With the answer and `gap_was` rest, recorded: the rest is 12 h 30. With `gap_was` driving or other duty, 409: the rest is 10 h 00, 1 h 00 short of the 11 hours (FL-3). With driving, the 24 hours also hold 10 h 30 of driving, 0 h 30 over the 10 hours (FL-1) |
| DTY-7405 | dispatch | 409: VEH-705 is out of inspection (FL-8). The cab heater is recorded and does not stop it |
| DTY-7406 | dispatch | 409: the medical certificates disagree (FL-6) and VEH-714 has an open brake defect (FL-9) |
| DTY-7407 | dispatch | 409: the rules are silent on a licence issued by the licensing office of Calvaro (FL-5) |
| DTY-7410 | dispatch or stand down | 409: its day is 29 Nov 2026 and the operator's date is 30 Nov 2026 |

Each refusal ends "Nothing was dispatched or stood down."
