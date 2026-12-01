## Table row

| payables | /payables | Purchase orders, goods receipts, vendor invoices and credit notes with delivery notes and AP-1 to AP-9; vendor bank details (last four digits only) and bank change requests with callbacks and VB-1 to VB-9; expense claims with receipts, company card lines and the expense policy EX-1 to EX-8; payment runs with the treasury's cash records and RN-1 to RN-7 | 24 |

## Things to know

- Four reads give a whole case each: `get_invoice_match`, `get_bank_change_check`, `get_expense_claim_review` and `get_payment_run_review` (by date: 2026-12-01, 1 Dec 2026 or PR-2026-12-01; empty, today or a hyphen is the company date, and the answer names the date read). Each gives `rule_measures` with a standing in the words of the area file's marks and `proposal_the_rules_give`.
- Four saves are drafts (`save_invoice_match`, `save_bank_change_check`, `save_expense_claim_review`, `save_payment_run_review`). There is no change operation: nothing approves, posts, pays, changes a bank detail or releases a run.
- Account numbers are held in full and every read gives only `account_ending`, the last four digits.
- An invoice with the same vendor invoice number as the one read is left out of the quantity already invoiced on the PO line and named under AP-5, so a duplicate entry does not also show as an over-invoiced quantity.
- Working days (VB-4) leave out Saturdays, Sundays and the holidays of Meridia and run forward from the company date.
- A date filter on a list (invoice date, date received, date submitted) is left out for every date; today or a hyphen is the company date.
