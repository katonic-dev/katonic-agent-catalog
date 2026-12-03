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
