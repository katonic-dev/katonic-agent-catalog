# The finance policy (simulated)

The finance policy of Tarnwell Group, a simulated group of three companies, as documents: one Markdown file for each of the forty numbered sections on approval limits, purchase orders, paying vendors, travel and expenses, corporate cards, manual journals, lock dates, the month-end close, customer terms, credit limits, collections, write-offs, budgets and delegation. Nothing here describes a real company, a real rule or a real country.

| Section | File |
|---|---|
| FP-1 About this policy | [fp-01-about-this-policy.md](fp-01-about-this-policy.md) |
| FP-2 Approval limits | [fp-02-approval-limits.md](fp-02-approval-limits.md) |
| FP-3 Purchase orders | [fp-03-purchase-orders.md](fp-03-purchase-orders.md) |
| FP-4 Invoices with no purchase order | [fp-04-invoices-with-no-purchase-order.md](fp-04-invoices-with-no-purchase-order.md) |
| FP-5 Paying vendors | [fp-05-paying-vendors.md](fp-05-paying-vendors.md) |
| FP-6 Vendor bank detail changes | [fp-06-vendor-bank-detail-changes.md](fp-06-vendor-bank-detail-changes.md) |
| FP-7 Travel booking | [fp-07-travel-booking.md](fp-07-travel-booking.md) |
| FP-8 Hotels and meals | [fp-08-hotels-and-meals.md](fp-08-hotels-and-meals.md) |
| FP-9 Taxis, mileage and parking | [fp-09-taxis-mileage-and-parking.md](fp-09-taxis-mileage-and-parking.md) |
| FP-10 Expense claims | [fp-10-expense-claims.md](fp-10-expense-claims.md) |
| FP-11 Corporate cards | [fp-11-corporate-cards.md](fp-11-corporate-cards.md) |
| FP-12 Home working costs | [fp-12-home-working-costs.md](fp-12-home-working-costs.md) |
| FP-13 Gifts and hospitality | [fp-13-gifts-and-hospitality.md](fp-13-gifts-and-hospitality.md) |
| FP-14 Training and conferences | [fp-14-training-and-conferences.md](fp-14-training-and-conferences.md) |
| FP-15 Petty cash | [fp-15-petty-cash.md](fp-15-petty-cash.md) |
| FP-16 Manual journals | [fp-16-manual-journals.md](fp-16-manual-journals.md) |
| FP-17 Lock dates and posting periods | [fp-17-lock-dates-and-posting-periods.md](fp-17-lock-dates-and-posting-periods.md) |
| FP-18 Reversals and recurring journals | [fp-18-reversals-and-recurring-journals.md](fp-18-reversals-and-recurring-journals.md) |
| FP-19 Bank reconciliation | [fp-19-bank-reconciliation.md](fp-19-bank-reconciliation.md) |
| FP-20 Intercompany charges | [fp-20-intercompany-charges.md](fp-20-intercompany-charges.md) |
| FP-21 Month-end close timetable | [fp-21-month-end-close-timetable.md](fp-21-month-end-close-timetable.md) |
| FP-22 Month-end deadlines for staff | [fp-22-month-end-deadlines-for-staff.md](fp-22-month-end-deadlines-for-staff.md) |
| FP-23 Fixed assets | [fp-23-fixed-assets.md](fp-23-fixed-assets.md) |
| FP-24 Customer payment terms | [fp-24-customer-payment-terms.md](fp-24-customer-payment-terms.md) |
| FP-25 Customer credit limits | [fp-25-customer-credit-limits.md](fp-25-customer-credit-limits.md) |
| FP-26 Collections and dunning | [fp-26-collections-and-dunning.md](fp-26-collections-and-dunning.md) |
| FP-27 Disputed invoices and credit notes | [fp-27-disputed-invoices-and-credit-notes.md](fp-27-disputed-invoices-and-credit-notes.md) |
| FP-28 Write-offs | [fp-28-write-offs.md](fp-28-write-offs.md) |
| FP-29 Budgets | [fp-29-budgets.md](fp-29-budgets.md) |
| FP-30 Budget variance commentary | [fp-30-budget-variance-commentary.md](fp-30-budget-variance-commentary.md) |
| FP-31 Capital expenditure | [fp-31-capital-expenditure.md](fp-31-capital-expenditure.md) |
| FP-32 Foreign currency | [fp-32-foreign-currency.md](fp-32-foreign-currency.md) |
| FP-33 Sales and purchase tax | [fp-33-sales-and-purchase-tax.md](fp-33-sales-and-purchase-tax.md) |
| FP-34 Record keeping | [fp-34-record-keeping.md](fp-34-record-keeping.md) |
| FP-35 Segregation of duties | [fp-35-segregation-of-duties.md](fp-35-segregation-of-duties.md) |
| FP-36 Fraud and whistleblowing | [fp-36-fraud-and-whistleblowing.md](fp-36-fraud-and-whistleblowing.md) |
| FP-37 Insurance | [fp-37-insurance.md](fp-37-insurance.md) |
| FP-38 Cash and bank accounts | [fp-38-cash-and-bank-accounts.md](fp-38-cash-and-bank-accounts.md) |
| FP-39 Delegation of authority | [fp-39-delegation-of-authority.md](fp-39-delegation-of-authority.md) |
| FP-40 Changes to this policy | [fp-40-changes-to-this-policy.md](fp-40-changes-to-this-policy.md) |

## Why they are here

The simulated company serves each section as a numbered record through its ledger (`search_finance_policy`, `get_policy_section`), so that an agent can be tried before any document store is connected. A real company keeps its policy as documents. These files are the same texts as documents, for trying the Finance Policy Q&A agent with a knowledge source.

Some things in the texts are kept on purpose. FP-10 says each expense line is submitted within 60 calendar days of the expense, and FP-22 says expense claims are submitted within 30 days; neither is corrected, so an answer states both. FP-12 covers phone and internet at home and nothing about furniture or equipment, and no section speaks of signing a lease or any contract, so a question the policy does not answer has a real case. Several sections restate the rules of the company's systems word for word (FP-16 restates the ledger rules GL-1 to GL-3 and GL-5 to GL-7, FP-25 the credit rules CR-1 to CR-7, FP-26 the collections rules DN-2, DN-5 and DN-6, and so on). Sections held by their title only say so and give no rule.

The files are written from the company's own data by [`demo-company/tools/make_policy_documents.py`](../../../demo-company/tools/make_policy_documents.py), and a test keeps them in step with the data. Do not edit them by hand. Run the script again after a change to the data.
