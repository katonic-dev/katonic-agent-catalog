# The sales policy (simulated)

The sales policy of Tarnwell Group, a simulated group of three companies, as documents: one Markdown file for each of the forty numbered sections on who decides, leads and the fit score, routing, duplicate records, opportunity records, discounts and who approves them, margin, quote validity, payment terms, deal approval, order forms, price book changes, partners and registered deals, activities, stalled deals, forecasts, quotas, renewals and the product range. Nothing here describes a real company, a real product, a real rule or a real country.

| Section | File |
|---|---|
| SLP-1 About this policy | [slp-01-about-this-policy.md](slp-01-about-this-policy.md) |
| SLP-2 Who decides | [slp-02-who-decides.md](slp-02-who-decides.md) |
| SLP-3 Leads | [slp-03-leads.md](slp-03-leads.md) |
| SLP-4 Inbound leads | [slp-04-inbound-leads.md](slp-04-inbound-leads.md) |
| SLP-5 The fit score | [slp-05-the-fit-score.md](slp-05-the-fit-score.md) |
| SLP-6 Routing leads | [slp-06-routing-leads.md](slp-06-routing-leads.md) |
| SLP-7 Enquiries from competitors | [slp-07-enquiries-from-competitors.md](slp-07-enquiries-from-competitors.md) |
| SLP-8 Duplicate records | [slp-08-duplicate-records.md](slp-08-duplicate-records.md) |
| SLP-9 Opportunity records | [slp-09-opportunity-records.md](slp-09-opportunity-records.md) |
| SLP-10 Discounts and who approves them | [slp-10-discounts-and-who-approves-them.md](slp-10-discounts-and-who-approves-them.md) |
| SLP-11 Margin | [slp-11-margin.md](slp-11-margin.md) |
| SLP-12 Quote validity | [slp-12-quote-validity.md](slp-12-quote-validity.md) |
| SLP-13 Payment terms | [slp-13-payment-terms.md](slp-13-payment-terms.md) |
| SLP-14 Deal approval | [slp-14-deal-approval.md](slp-14-deal-approval.md) |
| SLP-15 Approving your own deal | [slp-15-approving-your-own-deal.md](slp-15-approving-your-own-deal.md) |
| SLP-16 Order forms | [slp-16-order-forms.md](slp-16-order-forms.md) |
| SLP-17 Booking an order | [slp-17-booking-an-order.md](slp-17-booking-an-order.md) |
| SLP-18 Price book changes | [slp-18-price-book-changes.md](slp-18-price-book-changes.md) |
| SLP-19 Working with partners | [slp-19-working-with-partners.md](slp-19-working-with-partners.md) |
| SLP-20 Partner agreements and tiers | [slp-20-partner-agreements-and-tiers.md](slp-20-partner-agreements-and-tiers.md) |
| SLP-21 Registered deals | [slp-21-registered-deals.md](slp-21-registered-deals.md) |
| SLP-22 How long a registration runs | [slp-22-how-long-a-registration-runs.md](slp-22-how-long-a-registration-runs.md) |
| SLP-23 Activities and meetings | [slp-23-activities-and-meetings.md](slp-23-activities-and-meetings.md) |
| SLP-24 Stalled deals | [slp-24-stalled-deals.md](slp-24-stalled-deals.md) |
| SLP-25 Forecast categories | [slp-25-forecast-categories.md](slp-25-forecast-categories.md) |
| SLP-26 Forecast calls | [slp-26-forecast-calls.md](slp-26-forecast-calls.md) |
| SLP-27 Quotas | [slp-27-quotas.md](slp-27-quotas.md) |
| SLP-28 Renewals | [slp-28-renewals.md](slp-28-renewals.md) |
| SLP-29 Maintenance usage | [slp-29-maintenance-usage.md](slp-29-maintenance-usage.md) |
| SLP-30 Customer complaints | [slp-30-customer-complaints.md](slp-30-customer-complaints.md) |
| SLP-31 Press-fit fittings | [slp-31-press-fit-fittings.md](slp-31-press-fit-fittings.md) |
| SLP-32 Valves | [slp-32-valves.md](slp-32-valves.md) |
| SLP-33 Brackets and supports | [slp-33-brackets-and-supports.md](slp-33-brackets-and-supports.md) |
| SLP-34 Installation and commissioning | [slp-34-installation-and-commissioning.md](slp-34-installation-and-commissioning.md) |
| SLP-35 Planned maintenance | [slp-35-planned-maintenance.md](slp-35-planned-maintenance.md) |
| SLP-36 Gifts and hospitality | [slp-36-gifts-and-hospitality.md](slp-36-gifts-and-hospitality.md) |
| SLP-37 Customer data | [slp-37-customer-data.md](slp-37-customer-data.md) |
| SLP-38 Records and retention | [slp-38-records-and-retention.md](slp-38-records-and-retention.md) |
| SLP-39 Breaches of this policy | [slp-39-breaches-of-this-policy.md](slp-39-breaches-of-this-policy.md) |
| SLP-40 Changes to this policy | [slp-40-changes-to-this-policy.md](slp-40-changes-to-this-policy.md) |

## Why they are here

The simulated company serves each section as a numbered record through its sales system (`search_sales_policy`, `get_sales_policy_section`), so that an agent can be tried before any document store is connected. A real company keeps its policy as documents. These files are the same texts as documents, for trying the Product and Policy Q&A agent with a knowledge source.

Some things in the texts are kept on purpose. SLP-12 says a quote is valid for at most 30 days from its date, and SLP-18 says the prices on a quote are held for 45 days; neither is corrected, so an answer states both. No section speaks of commission or of sharing a deal's credit between two people, so a question the policy does not answer has a real case. Several sections restate the rules of the company's systems word for word (SLP-10 restates the quote rule QC-4, SLP-16 the order form rules OFC-3, OFC-4 and OFC-7, SLP-28 the renewal rules RW-1 and RW-4, and so on). Sections held by their title only say so and give no rule.

The files are written from the company's own data by [`demo-company/tools/make_sales_policy_documents.py`](../../../demo-company/tools/make_sales_policy_documents.py), and a test keeps them in step with the data. Do not edit them by hand. Run the script again after a change to the data.
