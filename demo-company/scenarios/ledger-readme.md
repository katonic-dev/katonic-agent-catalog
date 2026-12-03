## Table row

| ledger | /ledger | The chart of accounts, the three lock dates and the OSM rates; manual journals with their lines, approvals and documents and GL-1 to GL-9; the five bank accounts with statements, statement lines, ledger items, matches and BR-1 to BR-9 (last four digits only); intercompany balances by pair and month with IR-1 to IR-7; the close checklist CL-1 to CL-20 of each month with CK-1 to CK-8; the finance policy FP-1 to FP-40; the month-end accrual worksheets with AC-1 to AC-6; the capital invoices with FA-1 to FA-6; the cash forecast inputs with FC-1 to FC-7 | 0 |

## Things to know

- Four reads give a whole case each: `get_journal_review` (by journal), `get_bank_reconciliation` (by account and statement date), `get_intercompany_reconciliation` (by month) and `get_close_checklist` (by month). Each gives `rule_measures` with a standing in the words of the design's marks and `proposal_the_rules_give`. A date or a month sent empty, as today or as a hyphen is the company's date or month, and the answer names what was read.
- Four saves are drafts (`save_journal_review`, `save_bank_reconciliation_review`, `save_intercompany_reconciliation`, `save_close_checklist_review`). Nothing posts, matches, enters, settles, marks a task done or sets a lock date.
- Bank account numbers are held in full and every read gives only `account_ending`. A statement lists the lines the cases name; the other lines the system matched are summed in `other_lines_matched`, so each closing balance follows from its opening balance, and the ledger's balance at the end of each day is a held figure.
- The close checklist checks CL-7 and CL-15 against the ledger's own bank and intercompany reads, so the close answer moves with them.
- The finance policy (`search_finance_policy`, `get_policy_section`) restates rules of the systems word for word, and the same texts are the documents in `finance/library/policy/`, written by `tools/make_policy_documents.py`.
- `get_accrual_review` (by month) gives a month's accrual worksheet whole, with `rule_measures` and `proposal_the_rules_give`; `save_accrual_review` saves a draft and books nothing. The worksheet's orders and receipts (PO-78xx, GR-78xx, SCF-78xx) are the ledger's own copy and are not the payables system's purchase orders.
- `get_fixed_asset_check` (by capital invoice, CAP-4101 to CAP-4104) gives each line's coding against the capitalisation rules FA-1 to FA-6; `save_fixed_asset_check` saves a draft and recodes nothing.
- `get_cash_forecast` (by the date a forecast starts; empty is the company's week) gives the 13-week cash view by the forecast rules FC-1 to FC-7; `save_cash_forecast` saves a draft and moves no cash.
- Arrival: `manual-journal` adds JE-8170 upward, never posted, touching no bank account, intercompany account or close task.
