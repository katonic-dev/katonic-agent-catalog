# Note for README.md: the timetabling system

| System | Path | What it holds | Operations |
|---|---|---|---|
| timetabling | /timetabling | The rooms with their capacity, the student groups with their size, the timetabling rules TT-1 to TT-6 and each school's draft timetable for the spring term with its events | 0 |

Things to know

- `get_timetable_clash_review` gives one draft timetable whole with each rule measured; every clash sentence names its events, and the source lists them.
- An event that starts as another ends does not clash with it, and a group exactly a room's capacity fits.
- An event without a room or a member of staff is left out of the clash checks and named under TT-5. A kind of event other than a lecture, a seminar or a laboratory class is rules silent.
- Every save is a draft with earlier versions kept: nothing moves an event, books a room or publishes a timetable.
