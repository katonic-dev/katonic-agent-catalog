# Note for README.md: the admissions system

| System | Path | What it holds | Operations |
|---|---|---|---|
| admissions | /admissions | The entry requirements ER-1 to ER-7, the table of qualifications, each programme's entry figures, the intake's closing and start dates, and the applications with their results, documents and English test scores | 0 |

Things to know

- `get_application_check` gives one application whole with each entry requirement measured under `added_by_the_university`; `get_application` is the plain read.
- A value exactly on a limit meets it: a subject result on the minimum, an English score on the minimum, an application received on the closing date, a birthday on the start date.
- A qualification the table of qualifications does not list is rules silent: no points are worked out for it.
- Every save is a draft with earlier versions kept: nothing makes an offer, rejects an application or writes to an applicant.
- Arrival: `application-received` (APP-5170 onwards) from two rotating templates.
