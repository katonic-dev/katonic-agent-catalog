## Table row

| payables | /payables | Purchase orders, goods receipts, vendor invoices and credit notes with delivery notes and AP-1 to AP-9; vendor bank details (last four digits only) and bank change requests with callbacks and VB-1 to VB-9; expense claims with receipts, company card lines and the expense policy EX-1 to EX-8; payment runs with the treasury's cash records and RN-1 to RN-7 | 24 |

## Things to know

- Four reads give a whole case each: `get_invoice_match`, `get_bank_change_check`, `get_expense_claim_review` and `get_payment_run_review` (by date: 2026-12-01, 1 Dec 2026 or PR-2026-12-01; empty, today or a hyphen is the company date, and the answer names the date read). Each gives `rule_measures` with a standing in the words of the area file's marks and `proposal_the_rules_give`.
- Four saves are drafts (`save_invoice_match`, `save_bank_change_check`, `save_expense_claim_review`, `save_payment_run_review`). There is no change operation: nothing approves, posts, pays, changes a bank detail or releases a run.
- Account numbers are held in full and every read gives only `account_ending`, the last four digits.
- An invoice with the same vendor invoice number as the one read is left out of the quantity already invoiced on the PO line and named under AP-5, so a duplicate entry does not also show as an over-invoiced quantity.
- Working days (VB-4) leave out Saturdays, Sundays and the holidays of Meridia and run forward from the company date.
- A date filter on a list (invoice date, date received, date submitted) is left out for every date; today or a hyphen is the company date.

## Where the built service differs from finance/spec/01-payables.md

- EXP-7501: the lines were submitted 7 days at most after their expense dates (17 Nov 2026 and 18 Nov 2026 to 24 Nov 2026), not 13. Corrected sentence: "All lines in time (7 days at most)."
- EX-2: mileage needs no receipt; the kilometres are its record. Without this EXP-7502 line 1 (USD 106.00) would also be a receipt missing. Corrected sentence: "EX-2 A receipt is held for every line of USD 25.00 or more, mileage aside. A line of exactly USD 25.00 needs one."
- AP-2: the quantity already invoiced leaves out an invoice with the same vendor invoice number, which AP-5 names. Without this INV-7303 line 1 would be over by 400, since INV-7311 already invoiced the 400 brackets on PO-7103. Corrected sentence: "AP-2 The quantity invoiced on a line is at most the quantity received on that PO line and not yet invoiced (an invoice with the same vendor invoice number is left out of the quantity invoiced: AP-5 names it), plus a tolerance ..."
- AP-8: the area file does not name the cost centre's manager. The service names the head of the cost centre's department (INV-7314: EMP-3023, the head of DEP-15, manager of CC-109).
- VB-9 takes a row on every check: met for a request to replace the account on file, rules silent otherwise. The area file names VB-9 only on BCR-7405.
- VB-4: an unpaid invoice already past its due date is a signal as well (no case holds one).
- INV-7302 line 3 names no PO line; the service says "It names no PO line, and PO-7102 holds no such line".
- INV-7311 read alone, and INV-7326 and INV-7327, each name the other under AP-5 (control point), as INV-7303 names INV-7311.
- Ids the area file does not fix: PO-7104 is not held (INV-7304 names no PO); INV-7340 and INV-7341 are not held; INV-7313 and INV-7315 are Netherby Security (VEN-530) on PO-7111; the run invoices sit on PO-7112 to PO-7130 with GR-7212 to GR-7230; the credit note INV-7343 is on PO-7128; the vendor bank details are VBD-501 to VBD-540, each with a phone number on file 555 0 and the vendor's number; the company card line is CCL-8801; the plain claims are EXP-7511 (EMP-3025), EXP-7512 (EMP-3048), EXP-7514 (EMP-3056) and EXP-7515 (EMP-3010). Vendor invoice numbers of plain invoices and the earlier accounts of VEN-505, VEN-509, VEN-519 and VEN-525 are the service's own.
- BCR-7401's callback: the area file says "the person who answered"; the record says "a person at that number".
