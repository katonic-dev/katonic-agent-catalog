# The plant procedures (simulated)

The plant procedures of Tessmoor Components, a simulated maker of pumps and valves with two plants, as documents: one Markdown file for each of the twenty numbered sections for the people who work there. Nothing here describes a real company, a real plant, a real procedure or a real country.

| Section | File |
|---|---|
| PP-1 About Tessmoor Components | [pp-01-about-tessmoor-components.md](pp-01-about-tessmoor-components.md) |
| PP-2 Shift times | [pp-02-shift-times.md](pp-02-shift-times.md) |
| PP-3 Personal protective equipment | [pp-03-personal-protective-equipment.md](pp-03-personal-protective-equipment.md) |
| PP-4 Stopping work | [pp-04-stopping-work.md](pp-04-stopping-work.md) |
| PP-5 Emergencies | [pp-05-emergencies.md](pp-05-emergencies.md) |
| PP-6 First aid | [pp-06-first-aid.md](pp-06-first-aid.md) |
| PP-7 Reporting an incident | [pp-07-reporting-an-incident.md](pp-07-reporting-an-incident.md) |
| PP-8 Near misses | [pp-08-near-misses.md](pp-08-near-misses.md) |
| PP-9 Permits to work | [pp-09-permits-to-work.md](pp-09-permits-to-work.md) |
| PP-10 Isolation and locking off | [pp-10-isolation-and-locking-off.md](pp-10-isolation-and-locking-off.md) |
| PP-11 Stoppages and reason codes | [pp-11-stoppages-and-reason-codes.md](pp-11-stoppages-and-reason-codes.md) |
| PP-12 Scrap and rework | [pp-12-scrap-and-rework.md](pp-12-scrap-and-rework.md) |
| PP-13 Batch records | [pp-13-batch-records.md](pp-13-batch-records.md) |
| PP-14 Quality holds | [pp-14-quality-holds.md](pp-14-quality-holds.md) |
| PP-15 Non-conforming product | [pp-15-non-conforming-product.md](pp-15-non-conforming-product.md) |
| PP-16 Gauges | [pp-16-gauges.md](pp-16-gauges.md) |
| PP-17 Visitors | [pp-17-visitors.md](pp-17-visitors.md) |
| PP-18 Smoking | [pp-18-smoking.md](pp-18-smoking.md) |
| PP-19 Training and machine skills | [pp-19-training-and-machine-skills.md](pp-19-training-and-machine-skills.md) |
| PP-20 Pay, leave and personal matters | [pp-20-pay-leave-and-personal-matters.md](pp-20-pay-leave-and-personal-matters.md) |

## Why they are here

The simulated company serves each section as a numbered record through its QMS (`search_plant_procedures`, `get_procedure_section`), so that an agent can be tried before any document store is connected. A real company keeps its procedures as documents. These files are the same texts as documents, for trying the Plant Procedures Q&A agent with a knowledge source.

Some things in the texts are kept on purpose. PP-7 asks for an incident, a near miss among them, to be reported within 24 hours, and PP-8 asks for a near miss to be reported before the end of the shift in which it happened, and neither is corrected: an answer states both. PP-3 says when ear defenders are worn and nothing of hearing tests, and no section speaks of overtime pay, so a question the procedures do not answer has a real case. PP-7, PP-9 and PP-13 copy rules of the EHS system, the CMMS and the MES word for word.

The files are written from the company's own data by [`demo-manufacturer/tools/make_procedure_documents.py`](../../../demo-manufacturer/tools/make_procedure_documents.py), and a test keeps them in step with the data. Do not edit them by hand. Run the script again after a change to the data.
