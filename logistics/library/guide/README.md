# The customer service guide (simulated)

The customer service guide of Ilvane Ports and Logistics, a simulated port and logistics operator, as documents: one Markdown file for each of the forty numbered sections on the container terminal of Port Ilvane, the Northgate Free Zone Bonded Warehouse and the freight services. Nothing here describes a real port, a real service, a real charge or a real country.

| Section | File |
|---|---|
| CG-1 About this guide | [cg-01-about-this-guide.md](cg-01-about-this-guide.md) |
| CG-2 Opening hours | [cg-02-opening-hours.md](cg-02-opening-hours.md) |
| CG-3 Public holidays | [cg-03-public-holidays.md](cg-03-public-holidays.md) |
| CG-4 Delivery appointments | [cg-04-delivery-appointments.md](cg-04-delivery-appointments.md) |
| CG-5 Changing or cancelling a delivery appointment | [cg-05-changing-or-cancelling-a-delivery-appointment.md](cg-05-changing-or-cancelling-a-delivery-appointment.md) |
| CG-6 Free time for import containers | [cg-06-free-time-for-import-containers.md](cg-06-free-time-for-import-containers.md) |
| CG-7 Demurrage charges | [cg-07-demurrage-charges.md](cg-07-demurrage-charges.md) |
| CG-8 Detention charges | [cg-08-detention-charges.md](cg-08-detention-charges.md) |
| CG-9 Disputing a charge | [cg-09-disputing-a-charge.md](cg-09-disputing-a-charge.md) |
| CG-10 Paying charges | [cg-10-paying-charges.md](cg-10-paying-charges.md) |
| CG-11 Documents needed for import | [cg-11-documents-needed-for-import.md](cg-11-documents-needed-for-import.md) |
| CG-12 Getting your cargo released | [cg-12-getting-your-cargo-released.md](cg-12-getting-your-cargo-released.md) |
| CG-13 Dangerous goods bookings | [cg-13-dangerous-goods-bookings.md](cg-13-dangerous-goods-bookings.md) |
| CG-14 Dangerous goods in the free zone | [cg-14-dangerous-goods-in-the-free-zone.md](cg-14-dangerous-goods-in-the-free-zone.md) |
| CG-15 Free zone storage | [cg-15-free-zone-storage.md](cg-15-free-zone-storage.md) |
| CG-16 Free zone storage charges | [cg-16-free-zone-storage-charges.md](cg-16-free-zone-storage-charges.md) |
| CG-17 Taking goods out of the free zone | [cg-17-taking-goods-out-of-the-free-zone.md](cg-17-taking-goods-out-of-the-free-zone.md) |
| CG-18 Claims for damage | [cg-18-claims-for-damage.md](cg-18-claims-for-damage.md) |
| CG-19 Claims for loss | [cg-19-claims-for-loss.md](cg-19-claims-for-loss.md) |
| CG-20 Limits of our liability | [cg-20-limits-of-our-liability.md](cg-20-limits-of-our-liability.md) |
| CG-21 Following your shipment | [cg-21-following-your-shipment.md](cg-21-following-your-shipment.md) |
| CG-22 Contacting the case team | [cg-22-contacting-the-case-team.md](cg-22-contacting-the-case-team.md) |
| CG-23 Reefer containers | [cg-23-reefer-containers.md](cg-23-reefer-containers.md) |
| CG-24 Returning empty containers | [cg-24-returning-empty-containers.md](cg-24-returning-empty-containers.md) |
| CG-25 Verified gross mass and overweight containers | [cg-25-verified-gross-mass-and-overweight-containers.md](cg-25-verified-gross-mass-and-overweight-containers.md) |
| CG-26 Customs holds and inspections | [cg-26-customs-holds-and-inspections.md](cg-26-customs-holds-and-inspections.md) |
| CG-27 Goods the free zone does not store | [cg-27-goods-the-free-zone-does-not-store.md](cg-27-goods-the-free-zone-does-not-store.md) |
| CG-28 Export bookings and cut-offs | [cg-28-export-bookings-and-cut-offs.md](cg-28-export-bookings-and-cut-offs.md) |
| CG-29 Transhipment | [cg-29-transhipment.md](cg-29-transhipment.md) |
| CG-30 Out-of-gauge cargo | [cg-30-out-of-gauge-cargo.md](cg-30-out-of-gauge-cargo.md) |
| CG-31 Personal effects | [cg-31-personal-effects.md](cg-31-personal-effects.md) |
| CG-32 Trade samples | [cg-32-trade-samples.md](cg-32-trade-samples.md) |
| CG-33 Customer portal accounts | [cg-33-customer-portal-accounts.md](cg-33-customer-portal-accounts.md) |
| CG-34 Your data and our privacy notice | [cg-34-your-data-and-our-privacy-notice.md](cg-34-your-data-and-our-privacy-notice.md) |
| CG-35 Complaints about our service | [cg-35-complaints-about-our-service.md](cg-35-complaints-about-our-service.md) |
| CG-36 Vessel schedules | [cg-36-vessel-schedules.md](cg-36-vessel-schedules.md) |
| CG-37 Weather and terminal closures | [cg-37-weather-and-terminal-closures.md](cg-37-weather-and-terminal-closures.md) |
| CG-38 Security at the gate | [cg-38-security-at-the-gate.md](cg-38-security-at-the-gate.md) |
| CG-39 Seals and seal checks | [cg-39-seals-and-seal-checks.md](cg-39-seals-and-seal-checks.md) |
| CG-40 Feedback | [cg-40-feedback.md](cg-40-feedback.md) |

## Why they are here

The simulated operator serves each section as a numbered record through its customs system (`search_customer_guide`, `get_guide_section`), so that an agent can be tried before any document store is connected. A real operator keeps its guide as documents. These files are the same texts as documents, for trying the Customer Shipment Q&A agent with a knowledge source.

Some things in the texts are kept on purpose. CG-15 says storage in the free zone warehouse is free for the first 10 days after the goods enter bond, and CG-16 charges each pallet position from the day the goods enter bond; neither is corrected, so an answer states both. No section gives a charge for dangerous goods, and none speaks of customers visiting the free zone warehouse, so a question the guide does not answer has a real case. CG-6 to CG-9 repeat the terminal's charge rules DD-1 to DD-9 word for word.

The files are written from the operator's own data by [`demo-port/tools/make_guide_documents.py`](../../../demo-port/tools/make_guide_documents.py), and a test keeps them in step with the data. Do not edit them by hand. Run the script again after a change to the data.
