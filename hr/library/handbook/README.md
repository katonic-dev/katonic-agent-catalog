# The employee handbook (simulated)

The employee handbook of Tarnwell Group, a simulated group of three companies, as documents: one Markdown file for each of the forty numbered sections on contracts and grades, probation, working hours, overtime, time sheets, annual leave, sick and family care leave, expenses, pay, flexible and part-time working, conduct, grievances, discipline, harassment, personal data, resigning and the last day, training, driving for work, pension and the other matters an employee asks about. Nothing here describes a real company, a real rule or a real country.

| Section | File |
|---|---|
| HB-1 About this handbook | [hb-01-about-this-handbook.md](hb-01-about-this-handbook.md) |
| HB-2 Who this handbook covers | [hb-02-who-this-handbook-covers.md](hb-02-who-this-handbook-covers.md) |
| HB-3 Contacting the HR team | [hb-03-contacting-the-hr-team.md](hb-03-contacting-the-hr-team.md) |
| HB-4 Your contract and your grade | [hb-04-your-contract-and-your-grade.md](hb-04-your-contract-and-your-grade.md) |
| HB-5 Probation | [hb-05-probation.md](hb-05-probation.md) |
| HB-6 Working hours | [hb-06-working-hours.md](hb-06-working-hours.md) |
| HB-7 Overtime | [hb-07-overtime.md](hb-07-overtime.md) |
| HB-8 Time sheets | [hb-08-time-sheets.md](hb-08-time-sheets.md) |
| HB-9 Annual leave | [hb-09-annual-leave.md](hb-09-annual-leave.md) |
| HB-10 Block days and team cover | [hb-10-block-days-and-team-cover.md](hb-10-block-days-and-team-cover.md) |
| HB-11 Public holidays | [hb-11-public-holidays.md](hb-11-public-holidays.md) |
| HB-12 Sick leave and sick pay | [hb-12-sick-leave-and-sick-pay.md](hb-12-sick-leave-and-sick-pay.md) |
| HB-13 Family care leave | [hb-13-family-care-leave.md](hb-13-family-care-leave.md) |
| HB-14 Expenses | [hb-14-expenses.md](hb-14-expenses.md) |
| HB-15 Pay day and payslips | [hb-15-pay-day-and-payslips.md](hb-15-pay-day-and-payslips.md) |
| HB-16 Pay reviews | [hb-16-pay-reviews.md](hb-16-pay-reviews.md) |
| HB-17 Variable pay | [hb-17-variable-pay.md](hb-17-variable-pay.md) |
| HB-18 Flexible working requests | [hb-18-flexible-working-requests.md](hb-18-flexible-working-requests.md) |
| HB-19 Part-time working | [hb-19-part-time-working.md](hb-19-part-time-working.md) |
| HB-20 Working from home | [hb-20-working-from-home.md](hb-20-working-from-home.md) |
| HB-21 Code of conduct | [hb-21-code-of-conduct.md](hb-21-code-of-conduct.md) |
| HB-22 Gifts and hospitality | [hb-22-gifts-and-hospitality.md](hb-22-gifts-and-hospitality.md) |
| HB-23 Conflicts of interest | [hb-23-conflicts-of-interest.md](hb-23-conflicts-of-interest.md) |
| HB-24 Raising a grievance | [hb-24-raising-a-grievance.md](hb-24-raising-a-grievance.md) |
| HB-25 The formal stage | [hb-25-the-formal-stage.md](hb-25-the-formal-stage.md) |
| HB-26 Disciplinary procedure | [hb-26-disciplinary-procedure.md](hb-26-disciplinary-procedure.md) |
| HB-27 Bullying and harassment | [hb-27-bullying-and-harassment.md](hb-27-bullying-and-harassment.md) |
| HB-28 Equal treatment | [hb-28-equal-treatment.md](hb-28-equal-treatment.md) |
| HB-29 Health and safety | [hb-29-health-and-safety.md](hb-29-health-and-safety.md) |
| HB-30 Data protection: your personal data | [hb-30-data-protection-your-personal-data.md](hb-30-data-protection-your-personal-data.md) |
| HB-31 Using company equipment and systems | [hb-31-using-company-equipment-and-systems.md](hb-31-using-company-equipment-and-systems.md) |
| HB-32 Resigning and notice | [hb-32-resigning-and-notice.md](hb-32-resigning-and-notice.md) |
| HB-33 Your last day | [hb-33-your-last-day.md](hb-33-your-last-day.md) |
| HB-34 References | [hb-34-references.md](hb-34-references.md) |
| HB-35 Training and development | [hb-35-training-and-development.md](hb-35-training-and-development.md) |
| HB-36 Driving for work | [hb-36-driving-for-work.md](hb-36-driving-for-work.md) |
| HB-37 Pension | [hb-37-pension.md](hb-37-pension.md) |
| HB-38 Employee assistance | [hb-38-employee-assistance.md](hb-38-employee-assistance.md) |
| HB-39 Whistleblowing | [hb-39-whistleblowing.md](hb-39-whistleblowing.md) |
| HB-40 Changes to this handbook | [hb-40-changes-to-this-handbook.md](hb-40-changes-to-this-handbook.md) |

## Why they are here

The simulated company serves each section as a numbered record through its people system (`search_handbook`, `get_handbook_section`), so that an agent can be tried before any document store is connected. A real company keeps its handbook as documents. These files are the same texts as documents, for trying the Handbook Q&A agent with a knowledge source.

Some things in the texts are kept on purpose. HB-18 says a written decision on a flexible working request comes within 20 working days, and HB-19 says a written reply on a part-time request comes within 4 weeks; neither is corrected, so an answer states both. HB-9 says how annual leave builds up, carries over and may fall below zero, and nothing about buying leave; HB-14 gives no rule or limit for a taxi, which the expense policy holds; so a question the handbook does not answer, or answers in part, has a real case. Several sections restate the rules of the company's systems word for word: HB-5 the probation rules PB-1 to PB-4 and PB-7, HB-24, HB-25 and HB-27 the grievance rules GR-1 to GR-5, HB-32 and HB-33 the leaving rules OB-1 to OB-5 and OB-7, HB-14 the expense rules EX-2, EX-4 and EX-7, and HB-6, HB-7, HB-9, HB-10, HB-12, HB-13 and HB-15 the leave, time and payroll rules of the pay and time desk. No section names a day of the week: the working week is written as the first five days of the week.

The files are written from the company's own data by [`demo-company/tools/make_handbook_documents.py`](../../../demo-company/tools/make_handbook_documents.py), and a test keeps them in step with the data. Do not edit them by hand. Run the script again after a change to the data.
