# The patient and staff guide (simulated)

The patient and staff guide of Halverne Health, a simulated hospital and clinic network, as documents: one Markdown file for each of the forty numbered sections for patients, visitors and staff. Nothing here describes a real hospital, a real service, a real charge or a real country.

| Section | File |
|---|---|
| GS-1 About Halverne Health | [gs-01-about-halverne-health.md](gs-01-about-halverne-health.md) |
| GS-2 Visiting hours on the wards | [gs-02-visiting-hours-on-the-wards.md](gs-02-visiting-hours-on-the-wards.md) |
| GS-3 Visiting on the children's ward and in critical care | [gs-03-visiting-on-the-children-s-ward-and-in-critical-care.md](gs-03-visiting-on-the-children-s-ward-and-in-critical-care.md) |
| GS-4 What to bring for a patient | [gs-04-what-to-bring-for-a-patient.md](gs-04-what-to-bring-for-a-patient.md) |
| GS-5 Interpreter services | [gs-05-interpreter-services.md](gs-05-interpreter-services.md) |
| GS-6 Your appointment | [gs-06-your-appointment.md](gs-06-your-appointment.md) |
| GS-7 Changing or cancelling an appointment | [gs-07-changing-or-cancelling-an-appointment.md](gs-07-changing-or-cancelling-an-appointment.md) |
| GS-8 Parking | [gs-08-parking.md](gs-08-parking.md) |
| GS-9 Getting here by public transport | [gs-09-getting-here-by-public-transport.md](gs-09-getting-here-by-public-transport.md) |
| GS-10 Making a complaint, stage 1 | [gs-10-making-a-complaint-stage-1.md](gs-10-making-a-complaint-stage-1.md) |
| GS-11 Complaints, stage 2 | [gs-11-complaints-stage-2.md](gs-11-complaints-stage-2.md) |
| GS-12 The patient advice service | [gs-12-the-patient-advice-service.md](gs-12-the-patient-advice-service.md) |
| GS-13 Compliments | [gs-13-compliments.md](gs-13-compliments.md) |
| GS-14 Getting a copy of your records | [gs-14-getting-a-copy-of-your-records.md](gs-14-getting-a-copy-of-your-records.md) |
| GS-15 Correcting your records | [gs-15-correcting-your-records.md](gs-15-correcting-your-records.md) |
| GS-16 Who can see your records | [gs-16-who-can-see-your-records.md](gs-16-who-can-see-your-records.md) |
| GS-17 Patient transport | [gs-17-patient-transport.md](gs-17-patient-transport.md) |
| GS-18 Chaperones | [gs-18-chaperones.md](gs-18-chaperones.md) |
| GS-19 Consent to treatment | [gs-19-consent-to-treatment.md](gs-19-consent-to-treatment.md) |
| GS-20 Raising a safety concern as a member of staff | [gs-20-raising-a-safety-concern-as-a-member-of-staff.md](gs-20-raising-a-safety-concern-as-a-member-of-staff.md) |
| GS-21 Reporting an incident (staff) | [gs-21-reporting-an-incident-staff.md](gs-21-reporting-an-incident-staff.md) |
| GS-22 Being open when things go wrong | [gs-22-being-open-when-things-go-wrong.md](gs-22-being-open-when-things-go-wrong.md) |
| GS-23 Safeguarding | [gs-23-safeguarding.md](gs-23-safeguarding.md) |
| GS-24 Food and drink on the wards | [gs-24-food-and-drink-on-the-wards.md](gs-24-food-and-drink-on-the-wards.md) |
| GS-25 Phones and wifi | [gs-25-phones-and-wifi.md](gs-25-phones-and-wifi.md) |
| GS-26 Personal belongings and valuables | [gs-26-personal-belongings-and-valuables.md](gs-26-personal-belongings-and-valuables.md) |
| GS-27 Spiritual care | [gs-27-spiritual-care.md](gs-27-spiritual-care.md) |
| GS-28 Questions about your care | [gs-28-questions-about-your-care.md](gs-28-questions-about-your-care.md) |
| GS-29 Leaving hospital | [gs-29-leaving-hospital.md](gs-29-leaving-hospital.md) |
| GS-30 Your bill | [gs-30-your-bill.md](gs-30-your-bill.md) |
| GS-31 Payment plans | [gs-31-payment-plans.md](gs-31-payment-plans.md) |
| GS-32 Health cover and payers | [gs-32-health-cover-and-payers.md](gs-32-health-cover-and-payers.md) |
| GS-33 Prior authorisation explained | [gs-33-prior-authorisation-explained.md](gs-33-prior-authorisation-explained.md) |
| GS-34 If your payer does not pay a claim | [gs-34-if-your-payer-does-not-pay-a-claim.md](gs-34-if-your-payer-does-not-pay-a-claim.md) |
| GS-35 Paying for yourself | [gs-35-paying-for-yourself.md](gs-35-paying-for-yourself.md) |
| GS-36 Clinical audit | [gs-36-clinical-audit.md](gs-36-clinical-audit.md) |
| GS-37 Smoking | [gs-37-smoking.md](gs-37-smoking.md) |
| GS-38 Volunteers | [gs-38-volunteers.md](gs-38-volunteers.md) |
| GS-39 Staff training and clinical privileges | [gs-39-staff-training-and-clinical-privileges.md](gs-39-staff-training-and-clinical-privileges.md) |
| GS-40 Access to our buildings | [gs-40-access-to-our-buildings.md](gs-40-access-to-our-buildings.md) |

## Why they are here

The simulated organisation serves each section as a numbered record through its quality system (`search_patient_guide`, `get_guide_section`), so that an agent can be tried before any document store is connected. A real organisation keeps its guide as documents. These files are the same texts as documents, for trying the Patient and Staff Guide Q&A agent with a knowledge source.

Some things in the texts are kept on purpose. GS-5 asks for an interpreter at least 48 hours before an appointment and GS-6 at least 24 hours before it, and neither is corrected: an answer states both. GS-8 gives the parking charges and says nothing of any concession, and no section says how to raise a safety concern without giving a name, so a question the guide does not answer has a real case. GS-30, GS-31 and GS-33 copy rules of the revenue system word for word.

The files are written from the organisation's own data by [`demo-health/tools/make_guide_documents.py`](../../../demo-health/tools/make_guide_documents.py), and a test keeps them in step with the data. Do not edit them by hand. Run the script again after a change to the data.
