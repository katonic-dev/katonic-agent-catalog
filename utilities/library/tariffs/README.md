# Tariffs and service terms (simulated)

The tariffs and service terms of Quillmoor Utilities, a simulated utility, as documents: one Markdown file for each of the fourteen numbered sections, and one PDF of all of them. Nothing here describes a real utility, a real tariff, a real price or a real country.

| Section | File |
|---|---|
| TS-1 General electricity tariff | [ts-01-general-electricity-tariff.md](ts-01-general-electricity-tariff.md) |
| TS-2 Time-of-use electricity tariff | [ts-02-time-of-use-electricity-tariff.md](ts-02-time-of-use-electricity-tariff.md) |
| TS-3 Solar export payment | [ts-03-solar-export-payment.md](ts-03-solar-export-payment.md) |
| TS-4 Gas tariff | [ts-04-gas-tariff.md](ts-04-gas-tariff.md) |
| TS-5 Water tariff | [ts-05-water-tariff.md](ts-05-water-tariff.md) |
| TS-6 Estimated reads | [ts-06-estimated-reads.md](ts-06-estimated-reads.md) |
| TS-7 Billing periods | [ts-07-billing-periods.md](ts-07-billing-periods.md) |
| TS-8 Paying a bill | [ts-08-paying-a-bill.md](ts-08-paying-a-bill.md) |
| TS-9 Late payment fee | [ts-09-late-payment-fee.md](ts-09-late-payment-fee.md) |
| TS-10 Life-support registration | [ts-10-life-support-registration.md](ts-10-life-support-registration.md) |
| TS-11 Payment arrangements | [ts-11-payment-arrangements.md](ts-11-payment-arrangements.md) |
| TS-12 Disconnection for an unpaid bill | [ts-12-disconnection-for-an-unpaid-bill.md](ts-12-disconnection-for-an-unpaid-bill.md) |
| TS-13 Fees and charges | [ts-13-fees-and-charges.md](ts-13-fees-and-charges.md) |
| TS-14 Questions about a bill | [ts-14-questions-about-a-bill.md](ts-14-questions-about-a-bill.md) |

All fourteen sections in one file: [tariffs-and-service-terms.pdf](tariffs-and-service-terms.pdf).

## Why they are here

The simulated utility serves each section as a numbered record through its customer system (`search_tariff_sections`, `get_tariff_section`), so that an agent can be tried before any document store is connected. A real utility keeps them as documents. These files are the same texts as documents, for trying the Tariff and Service Q&A agent with a knowledge source.

Three things in the texts are kept on purpose. TS-3 pays for electricity that solar panels send to the network and says nothing of any other equipment, so a question it does not cover has a real case. TS-9 gives the late payment fee as USD 12.00 and TS-13 gives it as USD 15.00, and neither is corrected: an answer states both. And the date of the gas rate change in TS-4 is written for the utility date 30 Nov 2026.

The files are written from the utility's own data by [`demo-utility/tools/make_tariff_documents.py`](../../../demo-utility/tools/make_tariff_documents.py), and a test keeps the Markdown in step with the data. Do not edit them by hand. Run the script again after a change to the data. The PDF needs the reportlab package.
