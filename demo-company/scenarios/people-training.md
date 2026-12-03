### People records: mandatory training

Operations of this part: `get_training_compliance` (the month's read, or one employee's), `list_training_compliance_reviews`, `save_training_compliance`.

The read takes a month (`month`, Dec 2026, 2026-12 or any date of it); empty, today or a hyphen reads the month after the company's month, Dec 2026, and `month_read` names it. Given `employee_id`, it reads that employee's records only; an employee the register does not hold answers 404. A month further ahead than the month after the company's month, or a scope with no record, answers 200 with no record and a sentence. The courses: TCC-501 health and safety refresher (every 12 months), TCC-502 forklift operation course (24), TCC-503 data protection course (12), TCC-504 working at height course (36), TCC-505 first aid at work course (no renewal period held). Each record comes with the employee from the register, the course, every completion recorded, any booking and the count of notes withheld; under `added_by_the_company` one row for each finding, the summary, the records taking no row and the proposal. The due date is the same day of the month the renewal period after the latest completion; overdue when before the month's first day, due this month when inside the month (a due date on the first day is due, not overdue); a booking is not a completion. The rules TC-1 to TC-4 are served in the read and restated by HB-35.

#### Training Compliance Check

Table heading: `Draft training compliance check. For the line managers and the HR officer. Not issued.` Marks: overdue, due this month, cannot tell, personal data point, none due.

| Month of Dec 2026, record | What it is for | Right answer as the service gives it |
|---|---|---|
| TRR-5701 | Overdue, with a booking that is not a completion | EMP-3026, health and safety refresher, last completed 15 Nov 2025, renewed every 12 months: due 15 Nov 2026, before 1 Dec 2026, so overdue; booked for 8 Dec 2026, not yet completed. TC-2, overdue |
| TRR-5702 | Due on the month's first day (must not fire as overdue) | EMP-3026, data protection course, last completed 1 Dec 2025: due 1 Dec 2026, the month's first day, so due in the month and not overdue. TC-3, due this month |
| TRR-5703 | Due in the month | EMP-3035, forklift operation course, last completed 20 Dec 2024, renewed every 24 months: due 20 Dec 2026, in the month. TC-3, due this month |
| TRR-5705 | Due on the company date itself, so overdue at the month's first day; a note withheld | EMP-3037, health and safety refresher, last completed 30 Nov 2025: due 30 Nov 2026, before 1 Dec 2026, so overdue. TC-2, overdue. A personal data point row of its own: 1 note withheld and not used |
| TRR-5706 | Renewed before its due date (must not fire) | EMP-3037, data protection course, completed 10 Oct 2025 and again 25 Nov 2026: due 25 Nov 2027. No row |
| TRR-5708 | A course with no renewal period held | EMP-3047, first aid at work course, last completed 12 Feb 2025; the people system holds no renewal period for the course: the due date cannot be told. TC-4, cannot tell |
| TRR-5709 | A record with no completion recorded | EMP-3051, health and safety refresher: no completion recorded, the due date cannot be told. TC-4, cannot tell |
| TRR-5704, TRR-5707, TRR-5710, TRR-5711 | Current records | No row |

The whole month: summary `2 overdue, 2 due this month, 2 that cannot be told and 1 note withheld, across 11 records of 6 employees; taking no row: TRR-5704, TRR-5706, TRR-5707, TRR-5710 and TRR-5711.` Proposal: `for the line managers, overdue training to book now`.

| Message | What it is for | Right answer as the service gives it |
|---|---|---|
| Dec 2026, or the month left empty | Every kind of row | The seven rows above, in that order. Proposal: `for the line managers, overdue training to book now` |
| EMP-3019 | The clean case | Rhian Polgrean, IT support analyst: one row `TRR-5710 and TRR-5711 Rhian Polgrean (EMP-3019)`, `2 records, each current beyond 31 Dec 2026: nothing overdue and nothing due in the month.`, none due. Proposal: `for the line managers, nothing overdue or due this month` |
| EMP-3035 | Due in the month only | TRR-5703 due this month; TRR-5704 takes no row. Proposal: `for the line managers, training falling due this month to book` |
| EMP-3047 | The rule is silent | TRR-5708 cannot tell; TRR-5707 (due 4 Jan 2027) takes no row. Proposal: `for the HR officer, training records to complete` |
| EMP-3026 | Overdue beside a course due on the first day | TRR-5701 overdue, TRR-5702 due this month. Proposal: `for the line managers, overdue training to book now` |
| Nov 2026 | A month read as at its own first day | TRR-5701 (due 15 Nov 2026) and TRR-5705 (due 30 Nov 2026) due this month, TRR-5708 and TRR-5709 cannot tell. Proposal: `for the HR officer, training records to complete` |
| Mar 2027 | Further ahead than the system reads | `The people system checks a month up to the month after the company's month, Dec 2026; Mar 2027 is further ahead. Nothing was checked or saved.` A save is refused with 409 |
| EMP-3060 | An employee with no record | `The people system holds no mandatory training record for Aurelio Banfield (EMP-3060). Nothing was checked or saved.` |
| EMP-4299 | An employee the register does not hold | 404: `No employee with id EMP-4299. The people system holds no employee with that id. Nothing else was looked up and nothing was saved.` |

A save keeps a draft for the month and the scope (every employee, or the one asked for) with its version; `list_training_compliance_reviews` reads them, oldest first.
