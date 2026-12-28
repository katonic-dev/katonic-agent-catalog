## Table row

| payables | /payables | Purchase orders, goods receipts, vendor invoices and credit notes with delivery notes and AP-1 to AP-9; vendor bank details (last four digits only) and bank change requests with callbacks and VB-1 to VB-9; expense claims with receipts, company card lines and the expense policy EX-1 to EX-8; payment runs with the treasury's cash records and RN-1 to RN-7; the payment record with DP-1 to DP-6; incoming tax invoices and the vendors' sales tax registrations with TX-1 to TX-6 | 24 |

## Things to know

- Six reads give a whole case each: `get_invoice_match`, `get_bank_change_check`, `get_expense_claim_review`, `get_payment_run_review` (by date: 2026-12-01, 1 Dec 2026 or PR-2026-12-01; empty, today or a hyphen is the company date, and the answer names the date read), `get_duplicate_payment_check` and `get_tax_invoice_check`. Each gives `rule_measures` with a standing in the words of the design's marks and `proposal_the_rules_give`.
- Six saves are drafts (`save_invoice_match`, `save_bank_change_check`, `save_expense_claim_review`, `save_payment_run_review`, `save_duplicate_payment_check`, `save_tax_invoice_check`). There is no change operation: nothing approves, posts, pays, changes a bank detail or releases a run.
- `get_duplicate_payment_check` (by invoice of the payment record, PYI-6301 to PYI-6342) gives the vendor's other paid and proposed invoices matched by DP-1 to DP-6; `save_duplicate_payment_check` saves a draft and holds or pays nothing. The payment record is apart from the vendor invoices INV-73xx.
- `get_tax_invoice_check` (by tax invoice, TXI-6601 to TXI-6605) gives each line's tax against the vendor's registration by TX-1 to TX-6; `save_tax_invoice_check` saves a draft and pays nothing.
- Account numbers are held in full and every read gives only `account_ending`, the last four digits.
- An invoice with the same vendor invoice number as the one read is left out of the quantity already invoiced on the PO line and named under AP-5, so a duplicate entry does not also show as an over-invoiced quantity.
- Working days (VB-4) leave out Saturdays, Sundays and the holidays of Meridia and run forward from the company date.
- A date filter on a list (invoice date, date received, date submitted) is left out for every date; today or a hyphen is the company date.
