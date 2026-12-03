# The safety procedures (simulated)

The safety procedures of Varrowby Energy, a simulated oil, gas and energy company, as documents: one Markdown file for each of the twenty-four numbered procedures for its Tolland Alpha installation and its Brackwater terminal. Nothing here describes a real company, a real installation, a real procedure or a real country.

| Procedure | File |
|---|---|
| SP-1 About these procedures | [sp-01-about-these-procedures.md](sp-01-about-these-procedures.md) |
| SP-2 Stop work authority | [sp-02-stop-work-authority.md](sp-02-stop-work-authority.md) |
| SP-3 Arrival and induction | [sp-03-arrival-and-induction.md](sp-03-arrival-and-induction.md) |
| SP-4 Muster | [sp-04-muster.md](sp-04-muster.md) |
| SP-5 Emergency response team | [sp-05-emergency-response-team.md](sp-05-emergency-response-team.md) |
| SP-6 Gas testing | [sp-06-gas-testing.md](sp-06-gas-testing.md) |
| SP-7 Permit to work | [sp-07-permit-to-work.md](sp-07-permit-to-work.md) |
| SP-8 Isolations | [sp-08-isolations.md](sp-08-isolations.md) |
| SP-9 Confined space entry | [sp-09-confined-space-entry.md](sp-09-confined-space-entry.md) |
| SP-10 Working at height | [sp-10-working-at-height.md](sp-10-working-at-height.md) |
| SP-11 Dropped objects | [sp-11-dropped-objects.md](sp-11-dropped-objects.md) |
| SP-12 Drills | [sp-12-drills.md](sp-12-drills.md) |
| SP-13 Personal protective equipment | [sp-13-personal-protective-equipment.md](sp-13-personal-protective-equipment.md) |
| SP-14 Hydrocarbon releases | [sp-14-hydrocarbon-releases.md](sp-14-hydrocarbon-releases.md) |
| SP-15 Reporting an incident | [sp-15-reporting-an-incident.md](sp-15-reporting-an-incident.md) |
| SP-16 Hot work | [sp-16-hot-work.md](sp-16-hot-work.md) |
| SP-17 Lifting operations | [sp-17-lifting-operations.md](sp-17-lifting-operations.md) |
| SP-18 Smoking | [sp-18-smoking.md](sp-18-smoking.md) |
| SP-19 Helideck | [sp-19-helideck.md](sp-19-helideck.md) |
| SP-20 Fatigue | [sp-20-fatigue.md](sp-20-fatigue.md) |
| SP-21 Chemicals | [sp-21-chemicals.md](sp-21-chemicals.md) |
| SP-22 Vehicles at the terminal | [sp-22-vehicles-at-the-terminal.md](sp-22-vehicles-at-the-terminal.md) |
| SP-23 Contractors | [sp-23-contractors.md](sp-23-contractors.md) |
| SP-24 First aid | [sp-24-first-aid.md](sp-24-first-aid.md) |

## Why they are here

The simulated company serves each procedure as a numbered record through its HSE system (`search_safety_procedures`, `get_safety_procedure`), so that an agent can be tried before any document store is connected. A real company keeps its procedures as documents. These files are the same texts as documents, for trying the Safety Procedures Q&A agent with a knowledge source.

Some things in the texts are kept on purpose. SP-4 asks for everyone to be accounted for at muster within 15 minutes of the alarm and SP-12 within 10 minutes at a drill, and neither is corrected: an answer about muster time states both. No procedure says anything of mobile phones on the process decks, so a question the procedures do not answer has a real case. SP-6 copies the control of work rule CW-2 of the operations system word for word.

The files are written from the company's own data by [`demo-energy/tools/make_procedure_documents.py`](../../../demo-energy/tools/make_procedure_documents.py), and a test keeps them in step with the data. Do not edit them by hand. Run the script again after a change to the data.
