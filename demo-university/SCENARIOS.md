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

The admissions system holds the entry requirements ER-1 to ER-7, the table of qualifications, each programme's entry figures, the intake's dates and the applications. Every figure below is for the university date 30 Nov 2026 and is what the service returns. Saves are drafts: nothing in the system makes an offer, rejects an application or writes to an applicant.

### Applications

The intake: early closing date 21 Nov 2026 (programmes that ask for a portfolio), main closing date 30 Dec 2026, start date 6 Sep 2027. The cases are APP-5101 to APP-5105. The arrival `application-received` adds one application from APP-5170 upward. Agent 1, Admission Application Check, works here.

`get_application_check` gives the whole case in one call: the application as received, then under `added_by_the_university` the facts (applicant, programme, qualification, received, status) and `measures`, one for each entry requirement with a `standing` in the words of the marks, a sentence, a source and the facts. `get_application` gives the application as received (the MCP read); `get_entry_requirements` gives the requirements, the table of qualifications and the programmes' entry figures.

#### The entry requirements

| Requirement | What is checked | Exactly on the limit |
|---|---|---|
| ER-1 | A qualification the table lists, converted to points out of 100, at or above the programme's minimum. A qualification the table does not list is rules silent. | A result on the minimum meets it. |
| ER-2 | The required subject's result at or above the programme's minimum. No required subject: does not apply. | A result on the minimum meets it. |
| ER-3 | A qualification not taken in Meridia needs an English test certificate at 6.0 (undergraduate) or 6.5 (postgraduate) or above. | A score on the minimum meets it. |
| ER-4 | An academic transcript, a personal statement and a reference. | None. |
| ER-5 | 17 or over in whole years on the start date. | A birthday on the start date gives the new age. |
| ER-6 | Received on or before the closing date: the early one for a portfolio programme, the main one for every other. | Received on the closing date is in time. |
| ER-7 | A portfolio programme's portfolio is received. Otherwise does not apply. | None. |

#### Admission Application Check

Table heading `Draft application check. For the admissions tutor. Not issued.`, columns `| # | Requirement | What the application shows | Source | Mark |`. Marks: `met`, `not met`, `missing`, `rules silent`, `does not apply`. Proposals, the first that applies: `for the admissions officer, the rules do not cover it` (a requirement rules silent); `for the admissions tutor, a requirement not met`; `for the admissions officer, ask the applicant for what is missing`; `for the admissions tutor, every requirement met`. Saved with `save_application_check` (draft); `list_application_checks` lists the drafts.

| Application | For | What is in the records | Right answer |
|---|---|---|---|
| APP-5101 | Every requirement met, a subject result exactly on the minimum. | Maren Holloway, PRG-22 BSc Computer Science, Meridia Upper Secondary Certificate 78, Mathematics 70, all three documents, received 10 Nov 2026. | ER-1 to ER-6 met; ER-7 does not apply. ER-2: "APP-5101 gives Mathematics at 70, exactly on the minimum of 70 for PRG-22, which meets it." Proposal: `for the admissions tutor, every requirement met`. |
| APP-5102 | A subject result below the minimum. | Dario Penhallow, PRG-21 BEng Civil Engineering, Mathematics 64, received 5 Nov 2026. | ER-2 not met: "APP-5102 gives Mathematics at 64, below the minimum of 70 for PRG-21: 6 points short." Every other requirement met; ER-7 does not apply. Proposal: `for the admissions tutor, a requirement not met`. |
| APP-5103 | An English test certificate and a reference missing. | Yuki Brannagh, PRG-27 MSc Data Analytics, Bachelor's degree taken in Calloran, no English test certificate, transcript and personal statement held, received 16 Nov 2026. | ER-3 missing (6.5 or above needed, none attached); ER-4 missing: a reference. Every other requirement met; ER-7 does not apply. A missing item is marked missing, never not met. Proposal: `for the admissions officer, ask the applicant for what is missing`. |
| APP-5104 | A qualification the table does not list, and an English score exactly on the minimum. | Sefton Arkwell, PRG-25 BA History, Tessaly Leaving Award taken in Tessaly with 31, English test score 6.0, received 31 Oct 2026. | ER-1 rules silent: the table does not list it, so no points are worked out. ER-3 met at 6.0, exactly on the minimum. ER-2 and ER-7 do not apply. To settle first: ER-1. Proposal: `for the admissions officer, the rules do not cover it`. |
| APP-5105 | Received after the early closing date; an age exactly on the limit. | Liesel Marrow, PRG-26 BA Fine Art, portfolio received, received 23 Nov 2026, 17th birthday on 6 Sep 2027. | ER-6 not met: "APP-5105 was received on 23 Nov 2026, 2 days after the early closing date of 21 Nov 2026." ER-5 met: 17 on the start date, exactly on the limit. ER-7 met. ER-2 does not apply. Proposal: `for the admissions tutor, a requirement not met`. |

- `get_application_check` with `APP-5199` answers 404: "No application with id APP-5199. The admissions system holds no application with that id. Nothing else was looked up and nothing was saved."

## Timetabling (system: timetabling)

Not built yet.

## Finance (system: finance)

Not built yet.

## Welfare (system: welfare)

Not built yet.
