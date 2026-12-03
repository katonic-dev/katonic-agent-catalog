## Student records (system: records)

The student records system holds the register every other system reads and none changes: four schools, seven programmes, twelve courses (modules), the staff with their role and the twenty students with their date of birth, programme, year of study, mode of study, fee status and personal tutor. Each part an agent reads sits beside the register, with its own section below.

### The register

| What | Ids | Notes |
|---|---|---|
| Schools | SCL-11 to SCL-14 | Engineering and Computing; Business School; Health Sciences; Arts and Humanities |
| Programmes | PRG-21 to PRG-27 | PRG-26 BA Fine Art asks for a portfolio; PRG-27 MSc Data Analytics is postgraduate taught |
| Courses | MOD-301 to MOD-312 | each with its programme, credits and course leader |
| Staff | STF-401 to STF-414 (offices and heads), STF-421 to STF-438 (academic staff) | each named role decides what an agent prepares |
| Students | STU-24001 to STU-24020 | STU-24015 Kasia Morrow is 17 on 30 Nov 2026; STU-24012 Agnes Whitlow studies part-time; STU-24005 and STU-24009 have the international fee status |

The roles that decide: STF-401 Dr Ilsa Fernhow, admissions tutor; STF-402 Tobiah Crane, admissions officer; STF-403 Marisol Penhale, scholarships officer; STF-404 Garrick Lunde, student attendance officer; STF-405 Wenna Thorley, extensions officer; STF-406 Dr Osmund Vey, academic integrity officer; STF-407 Petronella Ashby, timetabling officer; STF-408 Cyrus Banfield, student finance officer; STF-409 Elowen Strand, quality officer; STF-410 Hadrian Moss, research finance officer; STF-411 Prof Imelda Rook, head of the School of Engineering and Computing; STF-412 Bertrand Okonjo-Hale, safeguarding lead; STF-413 Sabine Quarrie, school manager.

- `get_student` with `STU-24001` gives Aled Brightwater, BEng Civil Engineering, year 2, full-time, home fee status, personal tutor STF-421 Dr Annika Sollis.
- `get_student` with `STU-24015` gives Kasia Morrow, 17 in whole years on 30 Nov 2026.
- `get_student` with `STU-29999` answers 404: "No student with id STU-29999. The register holds no student with that id. Nothing else was looked up."

### Attendance

The records hold attendance for 2026-09, 2026-10 and 2026-11 (the month of the university date and the two before it), for seven students: STU-24001, STU-24002, STU-24003, STU-24006, STU-24011, STU-24012 (part-time) and STU-24014. For each student and month: sessions held, sessions attended, authorised absences and sessions with no register taken. The system works out every percentage: the sessions attended out of the sessions counted, after the authorised absences and the sessions with no register are taken out, to one decimal place. Agent 3, Student Attendance Exception Review, works here.

`get_attendance_review` gives the whole month in one call, with one measure for each student under `added_by_the_university`; `get_attendance_rules` gives the rules and the months held.

#### The attendance rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| AR-1 | Full-time students are monitored; a part-time student is not monitored. | None. |
| AR-2 | The percentage: attended out of counted, authorised absences and sessions without a register taken out. | None. |
| AR-3 | Below 80% reaches the first threshold. | 80.0% is not below 80%: clear. |
| AR-4 | Below 60% reaches the second threshold. | 60.0% is not below 60%: the first threshold only. |
| AR-5 | More than a quarter of the sessions held without a register: cannot tell. | Exactly a quarter can still be told. |

#### Student Attendance Exception Review

Table heading `Draft attendance review. For the student attendance officer. Not issued.`, columns `| # | Student | What the attendance shows | Source | Mark |`, one row for each student with attendance held. Marks: `clear`, `first threshold`, `second threshold`, `cannot tell`, `not monitored`. Proposals, the first that applies: `for the student attendance officer, a second threshold reached`; `for the student attendance officer, a first threshold reached`; `for the student attendance officer, registers missing`; `for the student attendance officer, no threshold reached`. Saved with `save_attendance_review` (draft); `list_attendance_reviews` lists the drafts.

| Month | For | What is in the records | Right answer |
|---|---|---|---|
| 2026-09 | Every monitored student clear, one exactly on 80%. | STU-24002 attended 28 of 35. | Every monitored student clear. STU-24002: "STU-24002 attended 28 of 35 sessions counted in September 2026: 80.0%, exactly 80%, which is not below 80%: no threshold reached (AR-3)." STU-24012 not monitored. Proposal: `for the student attendance officer, no threshold reached`. |
| 2026-10 | Both thresholds, one exactly on 60%, authorised absences. | STU-24001 26 of 40; STU-24002 21 of 40; STU-24003 24 of 40; STU-24011 33 of 40 with 2 authorised absences. | STU-24002 second threshold at 52.5%. STU-24001 first threshold at 65.0%. STU-24003 first threshold only at 60.0%, exactly 60%. STU-24011 clear at 86.8% after 2 authorised absences taken out. STU-24006 and STU-24014 clear; STU-24012 not monitored. Proposal: `for the student attendance officer, a second threshold reached`. |
| 2026-11 | Registers missing; exactly a quarter missing; authorised absences that bring a student to 80%. | STU-24002 12 of 40 sessions without a register; STU-24011 9 of 36 without a register, 24 attended; STU-24003 24 attended of 36 with 6 authorised absences. | STU-24002 cannot tell: "12 of the 40 sessions held for STU-24002 in November 2026 have no register taken, 30.0%, more than a quarter: the attendance cannot be told (AR-5)." STU-24011 clear at 88.9%, exactly a quarter without a register, which can still be told. STU-24003 clear at 80.0%. To settle first: STU-24002. Proposal: `for the student attendance officer, registers missing`. |

- `get_attendance_review` with `2026-12` answers 404: "No attendance is held for 2026-12. The records system holds attendance for 2026-09, 2026-10, 2026-11 only. Nothing else was looked up and nothing was saved."
