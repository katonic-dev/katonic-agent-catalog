# Note for README.md: the timetabling system

| System | Path | What it holds | Operations |
|---|---|---|---|
| timetabling | /timetabling | The rooms with their capacity, the student groups with their size, the timetabling rules TT-1 to TT-6 and each school's draft timetable for the spring term with its events; the workload model WM-1 to WM-4 and each team's draft workload allocation for the year; the draft exam timetables with the exam timetabling rules ECR-1 to ECR-4; the exam adjustments and adjustment lists with the exam adjustment rules EAR-1 to EAR-4; and the decision rules TDR-1 to TDR-7 | 0 |

Things to know

- `get_timetable_clash_review` gives one draft timetable whole with each rule measured; every clash sentence names its events, and the source lists them.
- An event that starts as another ends does not clash with it, and a group exactly a room's capacity fits.
- An event without a room or a member of staff is left out of the clash checks and named under TT-5. A kind of event other than a lecture, a seminar or a laboratory class is rules silent.
- `get_workload_allocation_review` gives one draft workload allocation whole with each member measured. Exactly 90% and exactly 110% are within the range and exactly 20% research keeps to the model; a visiting fellow's contract is rules silent and hours to be confirmed cannot be told.
- Every save is a draft with earlier versions kept: it moves no event, books no room, publishes no timetable and moves no hours.
- `move_timetable_event`, `publish_timetable` and `change_exam_booking` change the records in the name of a member of staff given by staff id; the role comes from the register and the rules TDR-1 to TDR-7 say what stops each. A publication names the saved clash review it follows by its version, and one whose marks do not agree with the records is refused. A published timetable is not changed, and another timetable of the term that shares a room, a member of staff or a student group with it at an overlapping time is not published. No agent holds any of the three.
- `change_exam_booking` looks at the rooms and the student groups of every exam timetable. Where the room does not provide an approved adjustment the exams officer says how it is met another way; `get_exam_adjustment_review` still reads it not provided and ends its sentence with those words.
