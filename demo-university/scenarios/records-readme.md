# Note for README.md: the student records system

| System | Path | What it holds | Operations |
|---|---|---|---|
| records | /records | The register every system reads: four schools, seven programmes, twelve courses, the staff with their role and the twenty-six students; attendance by month with the attendance rules AR-1 to AR-5; the assessments with their deadlines and the extension requests with the extension rules EX-1 to EX-6; academic integrity cases with the procedure's steps AI-1 to AI-7; course evaluations with the evaluation policy CE-1 to CE-5, their responses and comments, and the comment themes ET-1 to ET-6; the graduation applications with the graduation requirements GRQ-1 to GRQ-4; the module registration requests with the registration rules MRR-1 to MRR-3; the exam boards with the readiness rules EBR-1 to EBR-4; the sponsored students' reporting reviews with the reporting rules SPD-1 to SPD-4; the interruption requests with the interruption rules ISR-1 to ISR-5; the annual monitoring reviews with the monitoring rules PMR-1 to PMR-6; the outcome reports with the outcome rules OTH-1 to OTH-5; the return checks with the validation rules DVR-1 to DVR-5; and the advising appointments with the brief rules ADB-1 to ADB-5 | 0 |

Things to know

- The register (schools, programmes, courses, staff, students) is fixed: every other system reads it and none changes it. An age is in whole years on the university date, and a birthday on that date gives the new age.
- `get_student` gives one student with the age, the programme and the personal tutor by name; `list_students`, `list_staff`, `get_staff_member` and `list_programmes` read the rest of the register.
- `get_attendance_review` gives one month (YYYY-MM) whole with each student measured. 80.0% is not below 80% (clear) and 60.0% is not below 60% (the first threshold only); exactly a quarter of the registers missing can still be told. A part-time student is not monitored.
- `get_extension_review` gives one extension request whole with each rule measured. A request made on the deadline day is in time and exactly 7 days keeps to the most; grounds the rules do not list are rules silent.
- `get_integrity_case_file` gives one academic integrity case whole with each step measured. A referral on the 10th working day and a response on the last day are in time; a response period still running is outstanding. The case holds an allegation, never a finding.
- `get_course_evaluation_review` gives one module evaluation whole with each rule of the policy measured, the themes and the comments that may be summarised. Exactly 5 responses are reported and a rate of exactly 20% is reported as it stands; a comment that names a person is not shown and goes to the quality officer by id.
