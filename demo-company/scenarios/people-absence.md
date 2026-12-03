### People records: absence

Operations of this part: `get_absence_pattern_review` (the read as at a date, or one employee's), `list_absence_pattern_reviews`, `save_absence_pattern_review`.

The read takes a date (`as_at`, 30 Nov 2026 or 2026-11-30); empty, today or a hyphen reads the company date, and `as_at_read` names it. The 26 weeks run up to and including that date, from 2 Jun 2026 as at 30 Nov 2026. Given `employee_id`, it reads that employee only, with or without an absence; an employee the register does not hold answers 404. A date after the company date answers 200 with no employee and a sentence. Each employee comes with the employee from the register, each absence record with its kind (sickness absence or unauthorised absence) and its first and last day, and the count of notes withheld; a reason is never held. Under `added_by_the_company` one row for each finding, the summary, the employees under every trigger and the proposal. Each record is one spell; working days leave out Saturdays, Sundays and the public holidays of Meridia; a count exactly on a trigger reaches it. The rules AB-1 to AB-5 are served in the read and restated by HB-12.

#### Absence Pattern Review

Table heading: `Draft absence pattern review. For the line managers and the HR officer. Not issued.` Marks: trigger reached, cannot tell, personal data point, none reached.

| As at 30 Nov 2026, employee | What it is for | Right answer as the service gives it |
|---|---|---|
| EMP-3031 | Exactly on the spells trigger; a note withheld | Ewan Stallard: AB-1 trigger reached, 3 spells starting in the 26 weeks (ABR-5901 2 Jul 2026, 1 working day; ABR-5902 14 Sep 2026 to 15 Sep 2026, 2 working days; ABR-5903 9 Nov 2026, 1 working day), at the spells trigger of 3. A personal data point row of its own |
| EMP-3052 | Exactly on the days trigger, a public holiday not counted | Osric Penfold: AB-2 trigger reached, 8 working days (ABR-5904 5 Oct 2026 to 14 Oct 2026, 7 working days, Lantern Day, 12 Oct 2026 not counted; ABR-5905 3 Nov 2026, 1 working day), at the days trigger of 8; 2 spells, under the spells trigger of 3 |
| EMP-3204 | A day of unauthorised absence | Jago Menhenick: AB-3 trigger reached, 1 working day of unauthorised absence (ABR-5906 17 Nov 2026) |
| EMP-3210 | An absence with no last day | Locryn Bray: AB-5 cannot tell, ABR-5910 sickness absence from 23 Nov 2026 with no last day recorded: its working days cannot be counted, so the days trigger cannot be told; 1 spell, under the spells trigger of 3 |
| EMP-3203 | Just under every trigger (must not fire); a spell before the 26 weeks | Tegen Rowse: 2 spells and 7 working days in the 26 weeks (ABR-5908, ABR-5909); ABR-5907 (20 Apr 2026 to 24 Apr 2026) falls before them and is not counted. No row in the whole review; read alone, one none reached row |

The whole review: summary `3 triggers reached by 3 employees, 1 that cannot be told and 1 note withheld, across 5 employees; under every trigger: Tegen Rowse (EMP-3203).` Proposal: `for the line managers and the HR officer, triggers reached to review`.

| Message | What it is for | Right answer as the service gives it |
|---|---|---|
| 30 Nov 2026, or the date left empty | Every trigger | The five rows above. Proposal: `for the line managers and the HR officer, triggers reached to review` |
| EMP-3203 | The clean case | One none reached row. Proposal: `for the line managers, no trigger reached` |
| EMP-3031, EMP-3052, EMP-3204 | Each trigger on its own | The employee's rows above. Proposal: `for the line managers and the HR officer, triggers reached to review` |
| EMP-3210 | The record is incomplete | The cannot tell row. Proposal: `for the HR officer, absence records to complete` |
| EMP-3031 as at 1 Nov 2026 | An earlier date moves the 26 weeks (from 4 May 2026) | 2 spells and 3 working days, none reached, and the personal data point row |
| EMP-3019 | An employee with no absence | One none reached row: 0 spells and 0 working days |
| 15 Dec 2026 | After the company date | `The review reads absence up to the company date, 30 Nov 2026; 15 Dec 2026 is after it. Nothing was reviewed or saved.` A save is refused with 409 |
| EMP-4299 | An employee the register does not hold | 404: `No employee with id EMP-4299. The people system holds no employee with that id. Nothing else was looked up and nothing was saved.` |

A save keeps a draft for the date and the scope with its version; `list_absence_pattern_reviews` reads them, oldest first.
