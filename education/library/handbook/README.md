# The student handbook (simulated)

The student handbook of Corrowdale University, a simulated university, as documents: one Markdown file for each of the twenty numbered sections. Nothing here describes a real university, a real service, a real fee or a real country.

| Section | File |
|---|---|
| HB-1 About this handbook | [hb-01-about-this-handbook.md](hb-01-about-this-handbook.md) |
| HB-2 The student support office | [hb-02-the-student-support-office.md](hb-02-the-student-support-office.md) |
| HB-3 Attendance | [hb-03-attendance.md](hb-03-attendance.md) |
| HB-4 Asking for an extension | [hb-04-asking-for-an-extension.md](hb-04-asking-for-an-extension.md) |
| HB-5 Mitigating circumstances | [hb-05-mitigating-circumstances.md](hb-05-mitigating-circumstances.md) |
| HB-6 Academic integrity | [hb-06-academic-integrity.md](hb-06-academic-integrity.md) |
| HB-7 Your fees | [hb-07-your-fees.md](hb-07-your-fees.md) |
| HB-8 Hardship and bursaries | [hb-08-hardship-and-bursaries.md](hb-08-hardship-and-bursaries.md) |
| HB-9 Appeals | [hb-09-appeals.md](hb-09-appeals.md) |
| HB-10 Your marks and results | [hb-10-your-marks-and-results.md](hb-10-your-marks-and-results.md) |
| HB-11 Course evaluations | [hb-11-course-evaluations.md](hb-11-course-evaluations.md) |
| HB-12 The library | [hb-12-the-library.md](hb-12-the-library.md) |
| HB-13 IT and your account | [hb-13-it-and-your-account.md](hb-13-it-and-your-account.md) |
| HB-14 Halls of residence | [hb-14-halls-of-residence.md](hb-14-halls-of-residence.md) |
| HB-15 Parking | [hb-15-parking.md](hb-15-parking.md) |
| HB-16 Wellbeing and counselling | [hb-16-wellbeing-and-counselling.md](hb-16-wellbeing-and-counselling.md) |
| HB-17 Disability support | [hb-17-disability-support.md](hb-17-disability-support.md) |
| HB-18 Raising a safeguarding concern | [hb-18-raising-a-safeguarding-concern.md](hb-18-raising-a-safeguarding-concern.md) |
| HB-19 Making a complaint | [hb-19-making-a-complaint.md](hb-19-making-a-complaint.md) |
| HB-20 Graduation | [hb-20-graduation.md](hb-20-graduation.md) |

## Why they are here

The simulated university serves each section as a numbered record through its student support system (`search_student_handbook`, `get_handbook_section`), so that an agent can be tried before any document store is connected. A real university keeps its handbook as documents. These files are the same texts as documents, for trying the Student Handbook Q&A agent with a knowledge source.

Some things in the texts are kept on purpose. HB-9 gives 10 working days to appeal a decision and HB-10 gives 15, and neither is corrected: an answer states both. HB-15 says how to get a parking permit and nothing of a charge, and no section says anything of pets in halls, so a question the handbook does not answer has a real case. HB-4 and HB-11 copy the rules of the records system in plain words.

The files are written from the university's own data by [`demo-university/tools/make_handbook_documents.py`](../../../demo-university/tools/make_handbook_documents.py), and a test keeps them in step with the data. Do not edit them by hand. Run the script again after a change to the data.
