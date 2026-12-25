# Note for README.md: the timetabling system

| System | Path | What it holds | Operations |
|---|---|---|---|
| timetabling | /timetabling | The rooms with their capacity, the student groups with their size, the timetabling rules TT-1 to TT-6 and each school's draft timetable for the spring term with its events; the workload model WM-1 to WM-4 and each team's draft workload allocation for the year; the draft exam timetables with the exam timetabling rules ECR-1 to ECR-4; the exam adjustments and adjustment lists with the exam adjustment rules EAR-1 to EAR-4; and the decision rules TDR-1 to TDR-7 | 0 |

Things to know

- `get_timetable_clash_review` gives one draft timetable whole with each rule measured; every clash sentence names its events, and the source lists them.
- An event that starts as another ends does not clash with it, and a group exactly a room's capacity fits.
- An event without a room or a member of staff is left out of the clash checks and named under TT-5. A kind of event other than a lecture, a seminar or a laboratory class is rules silent.
- `get_workload_allocation_review` gives one draft workload allocation whole with each member measured. Exactly 90% and exactly 110% are within the range and exactly 20% research keeps to the model; a visiting fellow's contract is rules silent and hours to be confirmed cannot be told.
- Every save is a draft with earlier versions kept: nothing moves an event, books a room, publishes a timetable or moves hours.
