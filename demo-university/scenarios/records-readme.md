# Note for README.md: the student records system

| System | Path | What it holds | Operations |
|---|---|---|---|
| records | /records | The register every system reads: four schools, seven programmes, twelve courses, the staff with their role and the twenty students; attendance by month with the attendance rules AR-1 to AR-5; the assessments with their deadlines and the extension requests with the extension rules EX-1 to EX-6; academic integrity cases with the procedure; course evaluations with their comments and the evaluation themes | 0 |

Things to know

- The register (schools, programmes, courses, staff, students) is fixed: every other system reads it and none changes it. An age is in whole years on the university date, and a birthday on that date gives the new age.
- `get_student` gives one student with the age, the programme and the personal tutor by name; `list_students`, `list_staff`, `get_staff_member` and `list_programmes` read the rest of the register.
- `get_attendance_review` gives one month (YYYY-MM) whole with each student measured. 80.0% is not below 80% (clear) and 60.0% is not below 60% (the first threshold only); exactly a quarter of the registers missing can still be told. A part-time student is not monitored.
- `get_extension_review` gives one extension request whole with each rule measured. A request made on the deadline day is in time and exactly 7 days keeps to the most; grounds the rules do not list are rules silent.
