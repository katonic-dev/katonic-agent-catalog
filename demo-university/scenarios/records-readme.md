# Note for README.md: the student records system

| System | Path | What it holds | Operations |
|---|---|---|---|
| records | /records | The register every system reads: four schools, seven programmes, twelve courses, the staff with their role and the twenty students; attendance by month with the attendance rules; extension requests with the extension rules; academic integrity cases with the procedure; course evaluations with their comments and the evaluation themes | 0 |

Things to know

- The register (schools, programmes, courses, staff, students) is fixed: every other system reads it and none changes it. An age is in whole years on the university date, and a birthday on that date gives the new age.
- `get_student` gives one student with the age, the programme and the personal tutor by name; `list_students`, `list_staff`, `get_staff_member` and `list_programmes` read the rest of the register.
