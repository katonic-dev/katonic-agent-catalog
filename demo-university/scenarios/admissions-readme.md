# Note for README.md: the admissions system

| System | Path | What it holds | Operations |
|---|---|---|---|
| admissions | /admissions | The entry requirements ER-1 to ER-7, the table of qualifications, each programme's entry figures, the intake's closing and start dates, and the applications with their results, documents and English test scores; the scholarship awards AWD-61 to AWD-63 with the criteria SC-1 to SC-7 and the scholarship applications; the transfer credit requests with the articulation table and the rules TCE-1 to TCE-6; the conditional offers with the condition rules OCR-1 to OCR-4; the applicant enquiries with the topics AET-1 to AET-4; the transcript uploads with the grade entry rules TGR-1 to TGR-3; and the decision rules ADR-1 to ADR-5 | 0 |

Things to know

- `get_application_check` gives one application whole with each entry requirement measured under `added_by_the_university`; `get_application` is the plain read.
- A value exactly on a limit meets it: a subject result on the minimum, an English score on the minimum, an application received on the closing date, a birthday on the start date, an average mark on the award's minimum, a household income on the threshold.
- `get_scholarship_assessment` gives one scholarship application whole with each criterion measured; the student's programme, mode and fee status come from the register.
- A qualification the table of qualifications does not list is rules silent: no points are worked out for it. A part-time student is rules silent for a full-time award.
- Every save is a draft with earlier versions kept: nothing makes an offer, rejects an application or writes to an applicant.
- Arrival: `application-received` (APP-5170 onwards) from two rotating templates.
