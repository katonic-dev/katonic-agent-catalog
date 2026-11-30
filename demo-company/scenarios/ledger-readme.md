## Table row

| ledger | /ledger | The chart of accounts, the three lock dates and the OSM rates; manual journals with their lines, approvals and documents and GL-1 to GL-9; the five bank accounts with statements, statement lines, ledger items, matches and BR-1 to BR-9 (last four digits only); intercompany balances by pair and month with IR-1 to IR-7; the close checklist CL-1 to CL-20 of each month with CK-1 to CK-8; the finance policy FP-1 to FP-40 | 0 |

## Things to know

- Four reads give a whole case each: `get_journal_review` (by journal), `get_bank_reconciliation` (by account and statement date), `get_intercompany_reconciliation` (by month) and `get_close_checklist` (by month). Each gives `rule_measures` with a standing in the words of the area file's marks and `proposal_the_rules_give`. A date or a month sent empty, as today or as a hyphen is the company's date or month, and the answer names what was read.
- Four saves are drafts (`save_journal_review`, `save_bank_reconciliation_review`, `save_intercompany_reconciliation`, `save_close_checklist_review`). Nothing posts, matches, enters, settles, marks a task done or sets a lock date.
- Bank account numbers are held in full and every read gives only `account_ending`. A statement lists the lines the cases name; the other lines the system matched are summed in `other_lines_matched`, so each closing balance follows from its opening balance, and the ledger's balance at the end of each day is a held figure.
- The close checklist checks CL-7 and CL-15 against the ledger's own bank and intercompany reads, so the close answer moves with them.
- The finance policy (`search_finance_policy`, `get_policy_section`) restates rules of the systems word for word, and the same texts are the documents in `finance/library/policy/`, written by `tools/make_policy_documents.py`.
- Arrival: `manual-journal` adds JE-8170 upward, never posted, touching no bank account, intercompany account or close task.

## Where the built service differs from finance/spec/02-close-and-controls.md and the policy of 03

- The plain statements do not list every line: the ids BSL-8201 to BSL-8299 are too few. Corrected sentence: "the statements of each of the five accounts for every working day from 2 Nov 2026 to 27 Nov 2026 and for 30 Oct 2026, each listing the lines the cases name and summing the other lines the system matched".
- 03 says RCT-9401 to RCT-9407 sit on the ledger's statements as matched lines, "three of them" the ledger's own. Four name a line of the ledger (RCT-9404 BSL-8222, RCT-9405 BSL-8241, RCT-9406 BSL-8232, RCT-9407 BSL-8231). RCT-9401 and RCT-9402 (1030, 27 Nov 2026) are on no line the ledger holds, so that the 1030 case of 27 Nov 2026 keeps its two lines and its closing balance of USD 233,010.90; RCT-9403 names no line either. Corrected sentence: "RCT-9404 to RCT-9407 sit on the ledger's statements as BSL-8222, BSL-8241, BSL-8232 and BSL-8231."
- JE-8143 carries no link, as the case needs, and a note of dispute from ENT-3; IR-6 does not name it, since IR-7 holds it. Corrected sentence: "No journal on 1200 or 2200 other than JE-8145 and the disputed JE-8143 lacks its link."
- GL-4 for a posted journal: a journal dated on or before a lock date and posted before that lock date was set reads met (JE-8111 to JE-8114). The area file is silent on journals already posted.
- The arrival's third template has EMP-3153 as preparer and approver; EMP-3153 holds no AL-9, so it gives two control points (GL-2 and GL-3). Corrected sentence: "an adjustment whose approver is its preparer, EMP-3153 (control points)."
- A payment line that no ledger item holds by its reference is marked entry needed (BR-3). No case holds one.
- The close day is given as the date a closed month closed. September 2026: CL-20 was done on 6 Oct 2026 and the answer says "none, closed on 7 Oct 2026, the close day", as the area file has it.
- CL-7's tie: where the statements of the month end are not held (July, August, September 2026 and June 2026), the result recorded in CL-7's evidence (USD 0.00 for each account) is used.
- November 2026 asked of the intercompany read and of a variance commentary answers 200 with the sentence and no rows; a save for it is refused with 409.
- FP-5 and FP-26 name no weekday, since no text of the data may: "a payment run on the two run days of each week" and "reviews overdue accounts once a week". Corrected sentences as given.
- The sections that copy a rule give the rule's own text after a short lead sentence instead of 03's paraphrase, so the copy is word for word: FP-2 lists AL-1 to AL-9 row by row, FP-8, FP-9 and FP-12 give the expense policy's rows ("Hotel, per night: G1 to G3 USD 160; G4 to G5 USD 200; G6 to G7 USD 260."). Sections held by their title only say "This section is held by its title only. It gives no rule."
- Ids the area file does not fix: statements ST-<account>-<date>, ledger items LI-0001 upward, matches MT-0001 upward, close checklists CLK-<period>, rates OSM-<date>; JE-8121 was entered by EMP-3150 and approved by EMP-3011; JE-8114 to JE-8120 are the service's own; the documents of the plain journals are working papers WP-<number>.
