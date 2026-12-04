## Timetabling and workload (system: timetabling)

The timetabling system holds the rooms with their capacity, the student groups with their size, the timetabling rules TT-1 to TT-6 and each school's draft timetable for the spring term 2027 with its events. Saves are drafts: nothing in the system moves an event, books a room or publishes a timetable.

### Timetables

Rooms: RM-101 Hartwell Lecture Theatre (120), RM-102 Seminar Room 2.04 (30), RM-103 Computing Lab 1 (40), RM-104 Seminar Room 3.11 (30), RM-105 Fernley Hall (200). Groups GRP-11 to GRP-42, each with its size. The cases are TTB-5601 to TTB-5605. Agent 6, Timetable Clash Review, works here.

`get_timetable_clash_review` gives the whole timetable in one call, with one measure for each rule under `added_by_the_university`; every clash sentence names the events concerned. `get_timetabling_rules` gives the rules, the rooms and the groups.

#### The timetabling rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| TT-1 | No room in two events at overlapping times. | One event starting as another ends is no clash. |
| TT-2 | No member of staff in two overlapping events. | As TT-1. |
| TT-3 | No student group in two overlapping events. | As TT-1. |
| TT-4 | The room's capacity is at or above the group's size. | A group exactly the capacity fits. |
| TT-5 | Every event has a room, a member of staff, a day and a time; else cannot tell, and the event is left out of TT-1 to TT-4. | None. |
| TT-6 | The rules cover lectures, seminars and laboratory classes; other kinds are rules silent. | None. |

#### Timetable Clash Review

Table heading `Draft clash review. For the timetabling officer. Not issued.`, columns `| # | Rule | What the timetable shows | Source | Mark |`. Marks: `clear`, `clash`, `cannot tell`, `rules silent`. Proposals, the first that applies: `for the timetabling officer, the rules do not cover it`; `for the timetabling officer, clashes to resolve`; `for the timetabling officer, events to complete`; `for the timetabling officer, no clash found`. Saved with `save_timetable_clash_review` (draft); `list_timetable_clash_reviews` lists the drafts.

| Timetable | For | What is in the records | Right answer |
|---|---|---|---|
| TTB-5601 | No clash; events one after the other; groups exactly a room's capacity. | SCL-11, 5 events. EVT-60101 (09:00 to 11:00) and EVT-60102 (11:00 to 12:00) in RM-101 on day 1 for GRP-11; GRP-11 (40) in RM-103 (40); GRP-13 (30) in RM-102 (30). | Every rule clear. TT-1: "EVT-60101 and EVT-60102 follow one another, one starting as the other ends, which is not a clash." TT-4: both groups exactly the capacity, which fits. Proposal: `for the timetabling officer, no clash found`. |
| TTB-5602 | A room clash. | SCL-12. EVT-60202 (09:00 to 11:00) and EVT-60203 (10:00 to 11:00) both in RM-104 on day 2. | TT-1 clash, source EVT-60202, EVT-60203. Every other rule clear. Proposal: `for the timetabling officer, clashes to resolve`. |
| TTB-5603 | A staff clash and a group clash. | SCL-11. STF-422 in EVT-60301 (09:00 to 11:00) and EVT-60302 (10:00 to 12:00); GRP-12 in EVT-60302 and EVT-60303 (11:00 to 12:00), all on day 1. | TT-2 and TT-3 clash; TT-1 clear, EVT-60301 and EVT-60303 one after the other in RM-101. Proposal: `for the timetabling officer, clashes to resolve`. |
| TTB-5604 | An event without a room. | SCL-13. EVT-60402, the MOD-306 seminar on day 3 10:00 to 12:00, has no room. | TT-5 cannot tell; TT-1 to TT-4 clear over the 2 events checked, each saying 1 event could not be checked. Proposal: `for the timetabling officer, events to complete`. |
| TTB-5605 | A kind of event the rules do not cover. | SCL-14. EVT-60502 is a studio session. | TT-6 rules silent. To settle first: TT-6. Proposal: `for the timetabling officer, the rules do not cover it`. |

- `get_timetable_clash_review` with `TTB-5699` answers 404: "No timetable with id TTB-5699. The timetabling system holds no timetable with that id. Nothing else was looked up and nothing was saved."

### Workload allocations

The allocations are WLD-6001 to WLD-6005, each a team's draft for 2026-27 in SCL-11 School of Engineering and Computing, giving each member's contract, fraction of full time and hours by activity (teaching, assessment, research, administration). Agent 10, Staff Workload Allocation Check, works here.

`get_workload_allocation_review` gives the whole allocation in one call, with one measure for each member of staff under `added_by_the_university`; `get_workload_model` gives the model.

#### The workload model

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| WM-1 | Contracted hours: 1,650 a year full time, that share for part time. | None. |
| WM-2 | Hours allocated from 90% to 110% of the contracted hours: over above, under below. | Exactly 90% and exactly 110% are within. |
| WM-3 | At least 20% for research on a teaching and research contract: research short below; teaching only: does not apply. | Exactly 20% keeps to it. |
| WM-4 | The model covers teaching and research and teaching only contracts; any other, such as a visiting fellow's: rules silent. Hours to be confirmed: cannot tell. | None. |

#### Staff Workload Allocation Check

Table heading `Draft workload allocation check. For the head of school. Not issued.`, columns `| # | Member of staff | What the allocation shows | Source | Mark |`, one row for each member. Marks: `within`, `over`, `under`, `research short`, `cannot tell`, `rules silent`. Proposals, the first that applies: `for the head of school, the workload model does not cover it`; `for the head of school, loads outside the range` (over, under or research short); `for the school manager, allocations to complete`; `for the head of school, every load within the range`. Saved with `save_workload_allocation_check` (draft); `list_workload_allocation_checks` lists the drafts.

| Allocation | For | What is in the records | Right answer |
|---|---|---|---|
| WLD-6001 | Every load within, one on the edge. | STF-421, STF-429 and STF-432 (0.5 of full time). | Every member within; STF-429 1,815 hours, exactly 110.0%. Proposal: `for the head of school, every load within the range`. |
| WLD-6002 | Over. | STF-422 1,850 hours. | STF-422 over, 112.1%. Proposal: `for the head of school, loads outside the range`. |
| WLD-6003 | Under, and research short. | STF-431 1,400 hours; STF-433 research 250 hours. | STF-431 under, 84.8%; STF-433 research short, 15.2%. Proposal: `for the head of school, loads outside the range`. |
| WLD-6004 | A contract the model does not cover. | STF-434 Dr Gideon Marsh, visiting fellow at 0.2; STF-435, teaching only. | STF-434 rules silent; STF-435 within. To settle first: STF-434. Proposal: `for the head of school, the workload model does not cover it`. |
| WLD-6005 | Hours to be confirmed. | STF-437, administration to be confirmed. | STF-437 cannot tell, 1,350 hours so far. Proposal: `for the school manager, allocations to complete`. |

- `get_workload_allocation_review` with `WLD-6099` answers 404: "No workload allocation with id WLD-6099. The timetabling system holds no workload allocation with that id. Nothing else was looked up and nothing was saved."

### Exam Clash and Capacity Check

The draft exam timetables are EXS-7201 to EXS-7205, each one school's exams for the January exam period, read against the exam timetabling rules ECR-1 to ECR-4 with the rooms and the student groups of the timetables. The students registered on a module are the students of its groups. `get_exam_timetable_review` gives the whole exam timetable in one call, with one measure for each rule ECR-1 to ECR-4 under `added_by_the_university`; `get_exam_timetabling_rules` gives the rules.

| Rule | Title | Words |
|---|---|---|
| ECR-1 | Clashes | No student group sits two exams in the same session of the same exam day. |
| ECR-2 | Back to back | No student group sits an exam in the morning and another in the afternoon of the same exam day. An exam in the afternoon and another the next morning are not back to back. |
| ECR-3 | Room capacity | The room holds every candidate: its capacity is at or above the number of students registered on the module. A number exactly the room's capacity fits. |
| ECR-4 | Complete exams | Every exam has a room, an exam day and a session. An exam without them cannot be checked. |

Table heading `Draft exam clash check. For the exams officer. Not published.`, columns `| # | Rule | What the timetable shows | Source | Mark |`. Marks: `clear`, `clash`, `back to back`, `over capacity`, `cannot tell`. Proposals, the first that applies: `for the exams officer, clashes to resolve`; `for the exams officer, exams back to back to review`; `for the exams officer, rooms too small`; `for the exams officer, exams to complete`; `for the exams officer, no clash found`. Saved with `save_exam_clash_check` (draft); `list_exam_clash_checks` lists the drafts.

| Exam timetable | For | Right answer |
|---|---|---|
| EXS-7201 | No clash found. | No clash, no exams back to back and no room too small. Rows: clear. Proposal: `for the exams officer, no clash found`. |
| EXS-7202 | A clash. | ECR-1 clash: "1 clash: GRP-22 BA Business Management year 2 sits EXM-72022 (MOD-305) and EXM-72023 (MOD-312), both exam day 2 morning." Every other row: clear. Proposal: `for the exams officer, clashes to resolve`. |
| EXS-7203 | Exams back to back and a room too small. | ECR-2 back to back: "1 pair back to back: GRP-12 BSc Computer Science year 2 sits EXM-72031 (MOD-309) in the morning and EXM-72032 (MOD-303) in the afternoon of exam day 1." ECR-3 over capacity: "1 room too small: EXM-72033 (MOD-302) has 76 students registered (GRP-11 and GRP-12) in RM-103 Computing Lab 1, capacity 40, 36 over." Every other row: clear. Proposal: `for the exams officer, exams back to back to review`. |
| EXS-7204 | An exam that cannot be checked. | ECR-4 cannot tell: "EXM-72042 (MOD-310, exam day 5 afternoon) has no room, so it cannot be checked." Every other row: clear. Proposal: `for the exams officer, exams to complete`. |
| EXS-7205 | A room too small. | ECR-3 over capacity: "1 room too small: EXM-72051 (MOD-307) has 42 students registered (GRP-41 and GRP-23) in RM-104 Seminar Room 3.11, capacity 30, 12 over." Every other row: clear. Proposal: `for the exams officer, rooms too small`. |

- `get_exam_timetable_review` with `EXS-7299` answers 404: "No exam timetable with id EXS-7299. The timetabling system holds no exam timetable with that id. Nothing else was looked up and nothing was saved."
