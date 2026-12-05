# The service guide (simulated)

The service guide of Port Ilvane Municipality, a simulated city authority, as documents: one Markdown file for each of the forty numbered sections about the city's services, fees and procedures. Nothing here describes a real authority, a real service, a real fee or a real country.

| Section | File |
|---|---|
| SG-1 Household bin collections | [sg-01-household-bin-collections.md](sg-01-household-bin-collections.md) |
| SG-2 Missed bin collections | [sg-02-missed-bin-collections.md](sg-02-missed-bin-collections.md) |
| SG-3 Assisted collections | [sg-03-assisted-collections.md](sg-03-assisted-collections.md) |
| SG-4 Bulky waste collections | [sg-04-bulky-waste-collections.md](sg-04-bulky-waste-collections.md) |
| SG-5 Garden waste collections | [sg-05-garden-waste-collections.md](sg-05-garden-waste-collections.md) |
| SG-6 Reporting fly-tipping | [sg-06-reporting-fly-tipping.md](sg-06-reporting-fly-tipping.md) |
| SG-7 Resident parking permits | [sg-07-resident-parking-permits.md](sg-07-resident-parking-permits.md) |
| SG-8 Visitor parking permits | [sg-08-visitor-parking-permits.md](sg-08-visitor-parking-permits.md) |
| SG-9 Parking for blue badge holders | [sg-09-parking-for-blue-badge-holders.md](sg-09-parking-for-blue-badge-holders.md) |
| SG-10 Disabled parking bays | [sg-10-disabled-parking-bays.md](sg-10-disabled-parking-bays.md) |
| SG-11 Paying council fees | [sg-11-paying-council-fees.md](sg-11-paying-council-fees.md) |
| SG-12 Council fee reductions | [sg-12-council-fee-reductions.md](sg-12-council-fee-reductions.md) |
| SG-13 Business licence fees | [sg-13-business-licence-fees.md](sg-13-business-licence-fees.md) |
| SG-14 Applying for a business licence | [sg-14-applying-for-a-business-licence.md](sg-14-applying-for-a-business-licence.md) |
| SG-15 Licence conditions and inspections | [sg-15-licence-conditions-and-inspections.md](sg-15-licence-conditions-and-inspections.md) |
| SG-16 Temporary event notices | [sg-16-temporary-event-notices.md](sg-16-temporary-event-notices.md) |
| SG-17 Food business inspections | [sg-17-food-business-inspections.md](sg-17-food-business-inspections.md) |
| SG-18 Building permits | [sg-18-building-permits.md](sg-18-building-permits.md) |
| SG-19 Building control inspections | [sg-19-building-control-inspections.md](sg-19-building-control-inspections.md) |
| SG-20 Street lighting and road repairs | [sg-20-street-lighting-and-road-repairs.md](sg-20-street-lighting-and-road-repairs.md) |
| SG-21 Complaints, stage 1 | [sg-21-complaints-stage-1.md](sg-21-complaints-stage-1.md) |
| SG-22 Complaints, stage 2 | [sg-22-complaints-stage-2.md](sg-22-complaints-stage-2.md) |
| SG-23 After stage 2 | [sg-23-after-stage-2.md](sg-23-after-stage-2.md) |
| SG-24 Compliments and comments | [sg-24-compliments-and-comments.md](sg-24-compliments-and-comments.md) |
| SG-25 Hardship assistance: who can apply | [sg-25-hardship-assistance-who-can-apply.md](sg-25-hardship-assistance-who-can-apply.md) |
| SG-26 Applying for hardship assistance | [sg-26-applying-for-hardship-assistance.md](sg-26-applying-for-hardship-assistance.md) |
| SG-27 Hardship assistance: kinds and limits | [sg-27-hardship-assistance-kinds-and-limits.md](sg-27-hardship-assistance-kinds-and-limits.md) |
| SG-28 Information requests | [sg-28-information-requests.md](sg-28-information-requests.md) |
| SG-29 Your own personal information | [sg-29-your-own-personal-information.md](sg-29-your-own-personal-information.md) |
| SG-30 Contacting the city service centre | [sg-30-contacting-the-city-service-centre.md](sg-30-contacting-the-city-service-centre.md) |
| SG-31 What every reply from the city contains | [sg-31-what-every-reply-from-the-city-contains.md](sg-31-what-every-reply-from-the-city-contains.md) |
| SG-32 How we write | [sg-32-how-we-write.md](sg-32-how-we-write.md) |
| SG-33 Replies in the format you need | [sg-33-replies-in-the-format-you-need.md](sg-33-replies-in-the-format-you-need.md) |
| SG-34 Updates on open requests | [sg-34-updates-on-open-requests.md](sg-34-updates-on-open-requests.md) |
| SG-35 When our record and your account differ | [sg-35-when-our-record-and-your-account-differ.md](sg-35-when-our-record-and-your-account-differ.md) |
| SG-36 Noise problems | [sg-36-noise-problems.md](sg-36-noise-problems.md) |
| SG-37 Pest control | [sg-37-pest-control.md](sg-37-pest-control.md) |
| SG-38 Markets and public toilets | [sg-38-markets-and-public-toilets.md](sg-38-markets-and-public-toilets.md) |
| SG-39 Cemeteries and burials | [sg-39-cemeteries-and-burials.md](sg-39-cemeteries-and-burials.md) |
| SG-40 Access to city buildings | [sg-40-access-to-city-buildings.md](sg-40-access-to-city-buildings.md) |

## Why they are here

The simulated authority serves each section as a numbered record through its case system (`search_service_guide`, `get_guide_section`), so that an agent can be tried before any document store is connected. A real authority keeps its guide as documents. These files are the same texts as documents, for trying the Service and Policy Q&A agent with a knowledge source.

Two things in the texts are kept on purpose. SG-7 gives the price of a book of visitor parking permits as USD 15.00 and SG-8 gives it as USD 12.00, and neither is corrected: an answer states both. And SG-4 gives the bulky waste fees and says nothing of any reduction, while SG-25 to SG-27 say nothing of bulky waste, so a question the guide does not answer has a real case.

The files are written from the authority's own data by [`demo-municipality/tools/make_service_guide_documents.py`](../../../demo-municipality/tools/make_service_guide_documents.py), and a test keeps them in step with the data. Do not edit them by hand. Run the script again after a change to the data.
