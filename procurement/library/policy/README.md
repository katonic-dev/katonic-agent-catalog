# The procurement policy (invented)

The procurement policy of Tarnwell Group, an invented group of three companies, as documents: one Markdown file for each of the forty numbered sections on who decides, requisitions, approval limits, quotes, requests for quotation, sole source, purchase orders and their changes, purchasing cards, purchases with no purchase order, contracts, off-contract spend, new suppliers, supplier performance and risk, payment terms, signing contracts, the standard clause library, contract terms, notice dates and price reviews. Nothing here describes a real company, a real rule or a real country.

| Section | File |
|---|---|
| PP-1 About this policy | [pp-01-about-this-policy.md](pp-01-about-this-policy.md) |
| PP-2 Who decides | [pp-02-who-decides.md](pp-02-who-decides.md) |
| PP-3 Purchase requisitions | [pp-03-purchase-requisitions.md](pp-03-purchase-requisitions.md) |
| PP-4 Approval limits | [pp-04-approval-limits.md](pp-04-approval-limits.md) |
| PP-5 Budget | [pp-05-budget.md](pp-05-budget.md) |
| PP-6 Catalogue and contract prices | [pp-06-catalogue-and-contract-prices.md](pp-06-catalogue-and-contract-prices.md) |
| PP-7 Split requisitions | [pp-07-split-requisitions.md](pp-07-split-requisitions.md) |
| PP-8 Quotes by value | [pp-08-quotes-by-value.md](pp-08-quotes-by-value.md) |
| PP-9 Requests for quotation | [pp-09-requests-for-quotation.md](pp-09-requests-for-quotation.md) |
| PP-10 Scoring and award | [pp-10-scoring-and-award.md](pp-10-scoring-and-award.md) |
| PP-11 Late quotes | [pp-11-late-quotes.md](pp-11-late-quotes.md) |
| PP-12 Sole source | [pp-12-sole-source.md](pp-12-sole-source.md) |
| PP-13 Purchase orders | [pp-13-purchase-orders.md](pp-13-purchase-orders.md) |
| PP-14 Changing a purchase order | [pp-14-changing-a-purchase-order.md](pp-14-changing-a-purchase-order.md) |
| PP-15 Receiving goods | [pp-15-receiving-goods.md](pp-15-receiving-goods.md) |
| PP-16 Purchasing cards | [pp-16-purchasing-cards.md](pp-16-purchasing-cards.md) |
| PP-17 Purchases with no purchase order | [pp-17-purchases-with-no-purchase-order.md](pp-17-purchases-with-no-purchase-order.md) |
| PP-18 Using contracts | [pp-18-using-contracts.md](pp-18-using-contracts.md) |
| PP-19 Off-contract spend | [pp-19-off-contract-spend.md](pp-19-off-contract-spend.md) |
| PP-20 New suppliers | [pp-20-new-suppliers.md](pp-20-new-suppliers.md) |
| PP-21 Supplier bank details | [pp-21-supplier-bank-details.md](pp-21-supplier-bank-details.md) |
| PP-22 Declarations of interest | [pp-22-declarations-of-interest.md](pp-22-declarations-of-interest.md) |
| PP-23 Gifts and hospitality from suppliers | [pp-23-gifts-and-hospitality-from-suppliers.md](pp-23-gifts-and-hospitality-from-suppliers.md) |
| PP-24 Supplier performance | [pp-24-supplier-performance.md](pp-24-supplier-performance.md) |
| PP-25 Supplier risk | [pp-25-supplier-risk.md](pp-25-supplier-risk.md) |
| PP-26 Catalogue price checks | [pp-26-catalogue-price-checks.md](pp-26-catalogue-price-checks.md) |
| PP-27 Payment terms | [pp-27-payment-terms.md](pp-27-payment-terms.md) |
| PP-28 Signing contracts | [pp-28-signing-contracts.md](pp-28-signing-contracts.md) |
| PP-29 The standard clause library | [pp-29-the-standard-clause-library.md](pp-29-the-standard-clause-library.md) |
| PP-30 Liability and insurance in contracts | [pp-30-liability-and-insurance-in-contracts.md](pp-30-liability-and-insurance-in-contracts.md) |
| PP-31 Contract term and renewal | [pp-31-contract-term-and-renewal.md](pp-31-contract-term-and-renewal.md) |
| PP-32 Notice dates and the renewal watch | [pp-32-notice-dates-and-the-renewal-watch.md](pp-32-notice-dates-and-the-renewal-watch.md) |
| PP-33 Price reviews | [pp-33-price-reviews.md](pp-33-price-reviews.md) |
| PP-34 Contract spend against value | [pp-34-contract-spend-against-value.md](pp-34-contract-spend-against-value.md) |
| PP-35 Contract records | [pp-35-contract-records.md](pp-35-contract-records.md) |
| PP-36 Supplier code of conduct | [pp-36-supplier-code-of-conduct.md](pp-36-supplier-code-of-conduct.md) |
| PP-37 Confidential supplier information | [pp-37-confidential-supplier-information.md](pp-37-confidential-supplier-information.md) |
| PP-38 Records and retention | [pp-38-records-and-retention.md](pp-38-records-and-retention.md) |
| PP-39 Breaches of this policy | [pp-39-breaches-of-this-policy.md](pp-39-breaches-of-this-policy.md) |
| PP-40 Changes to this policy | [pp-40-changes-to-this-policy.md](pp-40-changes-to-this-policy.md) |

## Why they are here

The invented company serves each section as a numbered record through its procurement system (`search_procurement_policy`, `get_procurement_policy_section`), so that an agent can be tried before any document store is connected. A real company keeps its policy as documents. These files are the same texts as documents, for trying the Procurement Policy Q&A agent with a knowledge source.

Some things in the texts are kept on purpose. PP-16 says each purchasing card transaction is at most USD 2,500.00, and PP-17 says the most for one purchase on a purchasing card is USD 3,000.00, and a purchase up to that amount may be made on the card with no purchase order; neither is corrected, so an answer states both. PP-27 gives payment at least 30 calendar days after a correct invoice, and no section speaks of paying a supplier before the goods arrive, so a question the policy does not answer has a real case. Several sections restate the rules of the company's systems word for word (PP-8 restates the requisition rule PU-4, PP-12 the sole-source rules SS-1 to SS-6, PP-32 the contract rules CT-2 and CT-3, PP-4 the approval matrix rows AL-1 to AL-6 and AL-8, and so on). Sections held by their title only say so and give no rule.

The files are written from the company's own data by [`demo-company/tools/make_procurement_policy_documents.py`](../../../demo-company/tools/make_procurement_policy_documents.py), and a test keeps them in step with the data. Do not edit them by hand. Run the script again after a change to the data.
