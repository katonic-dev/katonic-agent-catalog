# Scenarios: the cases and their right answers

Corrowdale University is simulated, and so is every student, member of staff, application, award, timetable, fee account, grant, concern and record below.

This page lists every case the simulated university holds, what each is for, and the right answer with its figures as the service gives them. The tests in `tests/` prove every answer on this page against the running service. An agent's tests are written from this page, and a person reading it alone can mark an agent's work.

The right answers are written for the university date **2026-11-30** (`UNI_TODAY=2026-11-30`). The university has a pinned date and no clock. A date in the data is a day counted from the university date. Every count of days, working days, hours, percentages and amounts on this page is a figure the service returns. No agent works one out.

Sections: [records](#student-records-system-records), [admissions](#admissions-system-admissions), [timetabling](#timetabling-system-timetabling), [finance](#finance-system-finance), [welfare](#welfare-system-welfare).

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

## Admissions (system: admissions)

Not built yet.

## Timetabling (system: timetabling)

Not built yet.

## Finance (system: finance)

Not built yet.

## Welfare (system: welfare)

Not built yet.
