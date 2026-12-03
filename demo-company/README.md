# Tarnwell Group (invented)

Tarnwell Group is invented, and so is every employee, candidate, vendor, customer, invoice, journal and record in this service. Nothing here describes a real company, bank, tax authority or person.

This is one small service that plays the systems of a company's finance and HR departments, so that AI agents have something realistic to read from and act on. Each system has its own OpenAPI document, its own docs page and its own MCP address, the way a real authority keeps separate systems. It is built on the same skeleton as [the invented utility](../demo-utility/README.md).

Every JSON answer carries `"demo_data": true` at the top level, and every response carries the header `X-Demo-Data: invented`.

Licence: Apache-2.0.

The agents of the six department packs ([finance](../finance/README.md), [HR](../hr/README.md), [procurement](../procurement/README.md), [sales](../sales/README.md), [customer service](../customer-service/README.md) and [legal](../legal/README.md)) are built against these systems.

## The systems

| System | Path | What it holds | Operations |
|---|---|---|---|
| registry | `/registry` | The fixed register both packs read: the three entities, 15 departments with 30 cost centres, the grades G1 to G7, 118 employees (EMP-3001 to EMP-3060, EMP-3150 to EMP-3153, EMP-3170, HR group 1's EMP-3100 to EMP-3137, HR group 2's EMP-3200 to EMP-3220 and HR group 3's EMP-3240 to EMP-3267 as named) with their positions, the positions with no holder, entity, grade, manager, start date and the approval limits each holds, 40 vendors (VEN-501 to VEN-540) with country, email domain, terms and the non-PO list, 25 customers (CUS-601 to CUS-620, CUS-640 to CUS-644), the invented banks and countries, and the approval matrix AL-1 to AL-9 | 8 |
| payables | `/payables` | Purchase orders, goods receipts, vendor invoices and credit notes with delivery notes and AP-1 to AP-9; vendor bank details (last four digits only) and bank change requests with callbacks and VB-1 to VB-9; expense claims with receipts, company card lines and the expense policy EX-1 to EX-8; payment runs with the treasury's cash records and RN-1 to RN-7 | 24 |
| ledger | `/ledger` | The chart of accounts, the three lock dates and the OSM rates; manual journals with their lines, approvals and documents and GL-1 to GL-9; the five bank accounts with statements, statement lines, ledger items, matches and BR-1 to BR-9 (last four digits only); intercompany balances by pair and month with IR-1 to IR-7; the close checklist CL-1 to CL-20 of each month with CK-1 to CK-8; the finance policy FP-1 to FP-40; the month-end accrual worksheets with AC-1 to AC-6 | 26 |
| receivables | `/receivables` | Customer invoices and credit notes with disputes and promises, receipts, sales orders, payment history, credit records and credit limit requests with CR-1 to CR-9; dunning letters with DN-1 to DN-9; budget lines by cost centre with actuals, explanations, overrides and revision memos and BV-1 to BV-7 | 16 |
| people | `/people` | HR's records: requisitions with their criteria and the headcount budgets, leave requests with the leave types, teams and block list, time sheets with the rosters, candidates with their applications, documents seen, references and interview scores (the name and protected fields never read), offers and the send of an offer letter, onboarding cases with their tasks; grievances, probation reviews with objectives and check-ins, leavers with their assets, access removals and final statements; the employee handbook HB-1 to HB-40; the grade table and the rules RQ-, SC-, OF-, ON-, GR-, PB- and OB- | 42 |
| payroll | `/payroll` | The pay elements, the payroll calendar (cut-off and pay day of each month), payroll changes PCH-6101 to PCH-6105 and PCH-6110 to PCH-6115 with the payroll rules PC-1 to PC-7, payslips for October 2026, the overtime conditions and the overtime approvals, and the sales incentive plans 2025 and 2026 with their results VPR-6201 to VPR-6243 and the plan rules VP-1 to VP-8 | 10 |
| procurement | `/procurement` | The procurement pack's own system. So far the requisitions and sourcing desk: purchase requisitions PRQ-7601 to PRQ-7605 and PRQ-7611 to PRQ-7625 with the purchasing budgets PB-CC-101-2026 to PB-CC-130-2026, the catalogue items CAT-8440, CAT-8441, CAT-8445 to CAT-8447 and the contract price lines CPL-8540 to CPL-8542 under CTR-8640 and CTR-8641, requests for quotation RFQ-7701 to RFQ-7706 and RFQ-7711 with their quotes, sole-source requests SSR-7901 to SSR-7906, SSR-7911 and SSR-7912, purchase order change requests POC-8001 to POC-8006 and POC-8011, and the rules PU-1 to PU-9, SO-1 to SO-9, SS-1 to SS-9 and CO-1 to CO-9. Then the supplier desk: prospective suppliers SUP-8101 to SUP-8105 with their onboarding checks SOB-8201 to SOB-8205, declarations of interest DOI-8701 and DOI-8702, the delivery promises, receipt inspections and invoice returns kept beside the payables records, supplier scorecards, the risk register SRK-8301 to SRK-8313, the vendors' categories with twelve months of spend, the catalogue items CAT-8401 to CAT-8411 with the price lines CPL-8501 to CPL-8513, and the rules OB-1 to OB-9, SP-1 to SP-9, SR-1 to SR-9 and CP-1 to CP-9. Then the contracts desk and the procurement policy: active contracts CTR-8601 to CTR-8608 (and fields added to CTR-8640 and CTR-8641) with the clauses of their signed text, draft contracts CTR-8650 to CTR-8655 with every clause, the standard clause library STD-1 to STD-30, the catalogue items CAT-8450 to CAT-8452 with the price lines CPL-8550 to CPL-8552, the spend lines SPL-8801 to SPL-8819 and SPL-8831 to SPL-8845 with the purchasing cards they were bought on, eight more vendors' category spend, the rules CT-1 to CT-9, OC-1 to OC-9 and CS-1 to CS-9, and the procurement policy PP-1 to PP-40 | 49 |
| sales | `/sales` | The sales pack's own system, the customer relationship records of the sales team. The leads and accounts desk: leads LD-1401 to LD-1406 and LD-1411 to LD-1415 with the plain open leads LD-1001 to LD-1109, accounts with their contacts (ACC-1201 to ACC-1206 and their candidates ACC-1211 to ACC-1215), partners PRT-2101 to PRT-2104 with their deal registrations DR-2201 to DR-2205 and DR-2211, and the rules QL-, RT-, DU- and PD-. The deal desk: the products PRD-1701 to PRD-1709 and the price book, opportunities OPP-1501 to OPP-1505, OPP-1511 to OPP-1515 and OPP-1541 to OPP-1545 with their stage and close date history, quotes QUO-1801 to QUO-1806, QUO-1811 to QUO-1815, QUO-1821 and QUO-1831 to QUO-1835 with the quote documents sent, deal approvals, order forms ORF-1901 to ORF-1905, and the rules RC-, QC-, DA- and OFC-. The pipeline desk: activities and the calendar's meeting record, closed won opportunities, quotas with a quota letter and the forecast calls of 2026-Q4, maintenance subscriptions SUB-2301 to SUB-2305 with their usage, price index records and support cases, the rules SD-, FO- and RW-, and the sales policy SLP-1 to SLP-40 | 45 |
| support | `/support` | The customer service pack's own system, the customer service team's records. The contacts desk: the service profiles SVP-CUS-601 to SVP-CUS-644 with their authorised contacts, the contacts CNT-2601 to CNT-2650, the five teams and six ticket categories, emails EML-4201 to EML-4207, new tickets TKT-4101 to TKT-4106, the context customers CUS-607, CUS-610, CUS-612, CUS-614 and CUS-619, calls CALL-4301 to CALL-4305, the customers' orders as the service desk holds them, the service levels SV-1 to SV-4 and the rules EM-, TR-, CX- and CN-. The resolutions desk: tickets waiting on the team (TKT-4121 to TKT-4125), escalation (TKT-4151 to TKT-4157 and the day's list), complaints CMP-4701 to CMP-4706 with the one change `send_complaint_response`, refund requests RFD-4601 to RFD-4607, and the rules RD-, ES-, CM- and RF-. The quality and knowledge desk: chats CHT-4401 to CHT-4405 and calls CALL-4311 and CALL-4312 with the weekly review samples, the contact topics TP-1 to TP-20, the help centre KB-1 to KB-40, survey comments FBK-4801 to FBK-4836 with the themes FT-1 to FT-6, and the rules QR-, KG- and FB- | 44 |
| legal | `/legal` | The legal pack's own system: requests to legal LRQ-9501 to LRQ-9505; NDAs received NDA-9601 to NDA-9607; the customer agreements AGR-9751 to AGR-9768 and the counterparties' markups MKP-9701 to MKP-9706; signature packets SIG-9801 to SIG-9807 with the signing authority SA-1 to SA-5; the obligations register OBL-9851 to OBL-9865 over customer agreements and procurement contracts; matters MAT-4401 to MAT-4413 with their files and budgets; review batches PRV-4501 to PRV-4506; engagements ENG-4701 to ENG-4707 and law firm invoices OCI-4601 to OCI-4626; requests for personal data DSR-4801 to DSR-4807; the IP register IPR-4901 to IPR-4912; the legal playbook LPB-1 to LPB-12, the rules TG-, NR-, MK-, SG-, OG-, DF-, PV-, BG-, MB-, DS- and IP-, and the legal policy LGP-1 to LGP-40 | 50 |

Each system serves, under its path: `openapi.json` (OpenAPI 3.0.3), `docs` (a page that loads nothing from the internet), and the MCP addresses `mcp` (streamable HTTP) and `sse`. Every operation is an MCP tool with the same name and description.

Where a public standard has words for the records, the systems use them: the words of double-entry bookkeeping and the open e-invoicing vocabularies for finance, and the words of the HR Open Standards for people. The company is not an implementation of any of them and claims no conformance.

## Things to know

- The company has a pinned date and no clock. Every date and time in the data is built from `COMPANY_TODAY`; the right answers are written for `2026-11-30`.
- The system does the sums: areas, percentages, setbacks, fees, working days, deadlines, thresholds and weighted scores are returned as figures, each with a sentence where a rule turns on it.
- A saved draft is not part of a record's read: the read gives only `drafts_on_file`, and a separate read lists the drafts. A draft changes nothing else. A change needs a named person and is refused with 409 when its precondition fails.
- The register (entities, cost centres, departments, positions, employees, vendors, customers, the approval matrix) is fixed: every other system reads it and none changes it.

### Registry

- The register is fixed: no operation writes. Later groups add employees by appending rows to `EMPLOYEE_ROWS` (or a list of their own added to `EMPLOYEE_PARTS`) in `seed_registry.py`, each with a written start date that the service moves with the company date; vendors from VEN-550 go in `VENDOR_PARTS` the same way.
- Positions with no holder are rows of `POSITION_PARTS` (HR group 1's vacant and new seats POS-2102, POS-2104, POS-2110 to POS-2115 and POS-2140 to POS-2149), each with its entity, department, cost centre and grade; a held position takes its holder's grade and cost centre.
- The limits an employee holds are worked out from the grade (AL-1 to AL-5), the position (AL-6 POS-2001, AL-7 POS-2002, AL-8 POS-2060) and the department (AL-9: grade G5 or above in DEP-11, the finance controller, the chief financial officer). A new employee row needs no limits of its own.
- `approver_limit(d, employee_id, kind, on)` gives the highest limit an employee holds for a kind of approval (purchase orders, expense claims, requisitions, offers, payments, manual journals) on a date, and `covers(limit, amount)` whether it covers an amount; an amount equal to the limit is within it, and an employee holds nothing before the start date. `get_approval_matrix` gives the same through the service.
- The head of each department is the manager of its two cost centres (`manager_id`), the person who approves an invoice with no purchase order within their limit.

### Payables

- Four reads give a whole case each: `get_invoice_match`, `get_bank_change_check`, `get_expense_claim_review` and `get_payment_run_review` (by date: 2026-12-01, 1 Dec 2026 or PR-2026-12-01; empty, today or a hyphen is the company date, and the answer names the date read). Each gives `rule_measures` with a standing in the words of the design's marks and `proposal_the_rules_give`.
- Four saves are drafts (`save_invoice_match`, `save_bank_change_check`, `save_expense_claim_review`, `save_payment_run_review`). There is no change operation: nothing approves, posts, pays, changes a bank detail or releases a run.
- Account numbers are held in full and every read gives only `account_ending`, the last four digits.
- An invoice with the same vendor invoice number as the one read is left out of the quantity already invoiced on the PO line and named under AP-5, so a duplicate entry does not also show as an over-invoiced quantity.
- Working days (VB-4) leave out Saturdays, Sundays and the holidays of Meridia and run forward from the company date.
- A date filter on a list (invoice date, date received, date submitted) is left out for every date; today or a hyphen is the company date.

### Ledger

- Four reads give a whole case each: `get_journal_review` (by journal), `get_bank_reconciliation` (by account and statement date), `get_intercompany_reconciliation` (by month) and `get_close_checklist` (by month). Each gives `rule_measures` with a standing in the words of the design's marks and `proposal_the_rules_give`. A date or a month sent empty, as today or as a hyphen is the company's date or month, and the answer names what was read.
- Four saves are drafts (`save_journal_review`, `save_bank_reconciliation_review`, `save_intercompany_reconciliation`, `save_close_checklist_review`). Nothing posts, matches, enters, settles, marks a task done or sets a lock date.
- Bank account numbers are held in full and every read gives only `account_ending`. A statement lists the lines the cases name; the other lines the system matched are summed in `other_lines_matched`, so each closing balance follows from its opening balance, and the ledger's balance at the end of each day is a held figure.
- The close checklist checks CL-7 and CL-15 against the ledger's own bank and intercompany reads, so the close answer moves with them.
- The finance policy (`search_finance_policy`, `get_policy_section`) restates rules of the systems word for word, and the same texts are the documents in `finance/library/policy/`, written by `tools/make_policy_documents.py`.
- `get_accrual_review` (by month) gives a month's accrual worksheet whole, with `rule_measures` and `proposal_the_rules_give`; `save_accrual_review` saves a draft and books nothing. The worksheet's orders and receipts (PO-78xx, GR-78xx, SCF-78xx) are the ledger's own copy and are not the payables system's purchase orders.
- Arrival: `manual-journal` adds JE-8170 upward, never posted, touching no bank account, intercompany account or close task.

### Receivables

- Three reads give a whole case each: `get_credit_limit_review` (by customer), `get_collections_list` (by day and, if named, entity, worked out from the records as they stood at 08:00 that day; no list is stored) and `get_variance_commentary` (by cost centre and month). Each gives `rule_measures` with a standing in the words of the design's marks and `proposal_the_rules_give`.
- Three saves are drafts (`save_credit_limit_review`, `save_collections_list` with the letter, `save_variance_commentary`). One change, for a named person: `send_dunning_letter` with `sent_by`, which records the letter of the latest saved draft as a new DUN- letter; refused with 409 when no draft holds a letter, the day is not today, the first account has no stage due, or the same stage went to the same customer today.
- The collections read gives the figures of the letter (`letter`) for the account first in the order when its stage is due and its row is neither disagree nor rules silent.
- A variance commentary covers a month whose ledger close task CL-20 is done; the budget holder recorded on the line is the manager the commentary goes to.
- Days past due, days since a letter and days to pay count calendar days; percentages and days sales outstanding are to one decimal, rounded half up.
- Arrival: `credit-limit-request` adds a request for the next of CUS-640 to CUS-644 (CLR-9540 upward) with an order (SO-9370 upward), replacing that customer's earlier arrival request.

### People

- One read gives one whole case with every rule measured under `added_by_the_company` (`rule_measures` in the order the agent writes its rows, then `proposal_the_rules_give`): `get_requisition_check`, `get_screening_summary`, `get_offer_check`, `get_onboarding_readiness`, `get_grievance_triage`, `get_probation_review_prep`, `get_offboarding_check`. `get_requisition` (parameter `requisition_id`) is the MCP read. The clocks read `list_onboarding_due` and `list_probation_reviews_due`, each taking a day where empty, today or a hyphen is the company's date.
- Each save is a draft kept on its record; `send_offer_letter` is the one change, for the HR business partner, refused with 409 when no offer check is saved ("No offer check is saved for OFR-5301. Nothing was sent.").
- A candidate's name and protected fields, panel notes, a grievance's statement and evidence, any note marked as holding personal details and what a leaver said at an exit interview never leave the system. Approved leave is read as dates only, never its type.
- Positions with no holder are rows of `POSITION_PARTS` in `seed_registry.py`; the people system holds the facts beside the register (`pp_employee_facts`: leaving dates, a leave category, a first day by contract, an earlier employment) and the position facts (`pp_position_facts`: drives for work, tasks, courses required).
- HR group 2 (built: leave requests and time sheets in the people-time part, and the payroll system) shares the people app: its record sets may share `pp_leave_requests` and `pp_leave_records` (this part holds LV-5540 to LV-5543 and the leavers' leave years) and `pp_employee_facts` (this part holds EMP-3214's leaving date, which LVR-5904 reads). Its rule texts LR-1 to LR-8, TO-1 to TO-7, PC-6, the rosters and the payroll calendar already sit in `seed_people_rules.py` for the handbook; import them from there. The grade table is `pp_grade_table`.
- The offboarding read takes the base salary from the latest payslip once `py_payslips` holds one for the employee (field `base_salary_yearly`), and the cut-off from `py_payroll_calendar` once it is held; until then the leaver record's salary and the calendar's rule.
- The handbook documents in `hr/library/handbook/` are written by `tools/make_handbook_documents.py`; a test keeps them word for word with the data.

### People, leave and time

- HR group 2's part of the people system (`seed_people_time.py`, `systems/people_time.py`): `get_leave_request_check` and `get_time_sheet_exceptions` each give one whole case with the rules measured under `added_by_the_company` (`rule_measures` or `exception_rows`, then `proposal_the_rules_give`). `list_leave_and_time_rules` gives the leave types, teams, block list, rosters and the rules LR-1 to LR-8 and TO-1 to TO-7 (held in `pp_leave_and_time_rules`, apart from `list_people_rules`).
- The week's read takes the first day of the week; empty, today or a hyphen reads the latest week ended (on 30 Nov 2026 the week of 23 Nov 2026), and a time sheet id reads its week. A week not ended answers 200 with the set sentence; a save for it is refused with 409.
- The time sheet read takes the base salary from the latest payslip, the overtime approvals and the overtime conditions from the payroll system (`py_payslips`, `py_overtime_approvals`, `py_overtime_conditions`). The records behind a pay change's reason (review records, the promotion record, assignments, approvals) are this part's `pp_pay_records`.
- Rule texts, the rosters' text and the grade table come from `seed_people_rules.py`, where the handbook reads them, so HB-6, HB-7, HB-9, HB-10, HB-12, HB-13 and HB-15 copy LR-1 to LR-8, TO-1, TO-2, TO-3, TO-6, TO-7, PC-6, the rosters and the payroll calendar word for word, as the people and payroll systems serve them (a test checks it).

### Payroll

- One read gives one whole case with every rule measured under `added_by_the_company`: `get_payroll_change_review` (`rule_measures`, then `proposal_the_rules_give`) and `get_variable_pay_check` (`check_rows`, the summary, then `proposal_the_rules_give`). `get_payroll_change` (parameter `change_id`) is the MCP read.
- The quarter's read takes 2026-Q3, Q3 2026 or the third quarter of 2026; empty, today or a hyphen reads the last quarter closed (on 30 Nov 2026 the third quarter of 2026), and a result id reads its quarter. A quarter not closed answers 200 with the set sentence; a save for it is refused with 409.
- Each save is a draft: the review on the change, the check kept for its quarter. Nothing here approves, applies or changes pay, approves a discretionary change or corrects a result.
- A month is counted from the company's month and a quarter from the last quarter closed, so every date moves with the company date. The payroll calendar holds the months from 14 before the company's month to 3 after it; the offboarding read of the people system reads its cut-offs.
- The people system reads `py_payslips` (field `base_salary_yearly`), `py_overtime_approvals` and `py_overtime_conditions` for the time sheet read; the payroll system reads the people system's `pp_pay_records` (the records behind a pay change's reason) and `pp_employee_facts` (leaving dates, positions held, a leave category).
- PC-6's text is the one `seed_people_rules.py` holds and HB-15 copies; PC-1 to PC-5, PC-7 and VP-1 to VP-8 are held in `seed_payroll.py`.

### Procurement

- One read gives one whole case with every rule measured under `added_by_the_company` (`rule_measures`, then `proposal_the_rules_give`): `get_purchase_requisition_check`, `get_quote_comparison`, `get_sole_source_check`, `get_po_change_review`. `get_purchase_requisition_check` (parameter `requisition_id`) is the MCP read.
- Each save is a draft kept on its record; `record_award` is the one change, for the category manager after approval, refused with 409 when a precondition fails. It records the award and the notice as sent, and raises no purchase order.
- The procurement system reads the register (`rg_`) and the payables records (`ap_purchase_orders`, `ap_goods_receipts`, `ap_invoices`) with `.get`, and changes neither. The payables records of the cases are in `seed_payables_procurement.py` (PO-7160 to PO-7169, GR-7260 to GR-7265, INV-7360 to INV-7363 and INV-7365), merged into the payables seed; each of those orders names its buyer (`buyer_id`), which finance's orders do not hold.
- The system is built in parts so groups 2 and 3 plug in the same way: `systems/procurement.py` makes the app and calls `register(app, ctx)` of `procurement_sourcing`, `procurement_suppliers`, `procurement_contracts` and `procurement_policy`; `seed_procurement.py` joins `seed_procurement_sourcing`, `seed_procurement_suppliers` and `seed_procurement_contracts`. Two parts may give the same record set (`pc_rules`, `pc_catalogue_items`, `pc_contract_price_lines`, `pc_contracts`); their records are merged by id, and an id held twice stops the build. `seed_payables_procurement.PARTS` takes group 2's payables builder.
- Arrivals: `purchase-requisition` (PRQ-7670 upward), `rfq-closed` (RFQ-7770 and QTE-7870 upward), `sole-source-request` (SSR-7970 upward), `po-change-request` (POC-8070 upward on PO-7166 to PO-7169). Each names its id.
- A request for quotation closing on a later day than the company date is open. The company keeps no clock, so one closing on the company date counts as closed.
- Every percentage is to one decimal and every score to two decimals, rounded half up, worked out in exact decimals.
- The supplier desk (group 2): one read per case, `get_onboarding_check`, `get_supplier_scorecard` (vendor and quarter; empty is the last complete quarter), `get_supplier_risk_review` (vendor) and `get_catalogue_price_check` (vendor and month; empty is the current month). A scorecard is saved as SCO-<vendor>-<quarter> in `pc_scorecards`, a risk review on SRR-<vendor> in `pc_risk_reviews`, a price check as CPC-<vendor>-<month> in `pc_price_checks`; each is created by its first save and is empty at the start.
- The supplier desk's payables records (PO-7140 to PO-7151, GR-7240 to GR-7253, INV-7346 to INV-7359) are in `seed_payables_procurement_suppliers.py`, joined through `seed_payables_procurement.PARTS`. The promised dates, quantities rejected and returns are procurement's own (`pc_delivery_promises` keyed <PO>-<line>, `pc_receipt_inspections` keyed <GR>-<line>, `pc_invoice_returns` keyed RET-<invoice>); no payables record is changed.
- Every account of a prospective supplier or vendor is given by its last four digits only; the full numbers are held and compared, never returned.
- Arrival `supplier-onboarding`: SUP-8170 and SOB-8270 upward, every rule met or the cover USD 500,000.00 short, in turn.
- A score is 40% of the on-time rate, 30% of the accepted rate and 30% of the invoice accuracy rate, each rate to one decimal and the score to one decimal; a score exactly on 90.0 or 75.0 falls in the higher band.
- The contracts desk (group 3): one read per case, `get_renewal_watch` (a contract id, or today, a hyphen or nothing for the run for the company's date), `get_off_contract_review` (cost centre and closed month; empty is the month before the company's date) and `get_clause_check` (a draft contract). A renewal watch is saved as RNW-<date> or RNW-<contract> in `pc_renewal_watches`, an off-contract review as OCR-<cost centre>-<month> in `pc_off_contract_reviews`, a clause check on the draft contract; each set is empty at the start.
- A contract's dates are built as the same number of days from the company date as the design's written date is from 30 Nov 2026. A notice date in working days is counted back from the end date (the end date not counted), Saturdays, Sundays and the holidays of Meridia left out, and the read names the holidays left out and the date it would be with them counted.
- The spend lines (`pc_spend_lines`) are procurement's own records of purchases outside a purchase order. They are not loaded into the category spend and change no figure of the supplier desk. The purchasing cards are keyed CARD-<holder> (the register keys the employee itself).
- Arrival `contract-draft`: CTR-8670 upward with its clauses, goods (the clauses follow the library) and services (STD-27 missing) in turn, on VEN-534, VEN-535 and VEN-536 in turn. A draft is never active and enters no watch and no review.
- The procurement policy PP-1 to PP-40 is read with `search_procurement_policy` and `get_procurement_policy_section`; the same texts are documents in `procurement/library/policy/`, written by `tools/make_procurement_policy_documents.py`. A section that restates a rule copies it word for word after its own lead sentence. PP-16 and PP-17 disagree on purpose (USD 2,500.00 a transaction against a purchase of up to USD 3,000.00 on a card), and no section speaks of a deposit or of paying before delivery.

### Sales

- Sales (the sales pack, three groups in one system): one read per case with every rule measured under `added_by_the_company` (`rule_measures`, then `proposal_the_rules_give`): `get_inbound_lead_check` (parameter `lead_id`, the MCP read), `get_lead_routing`, `get_duplicate_check`, `get_deal_registration_check`, `get_record_check`, `get_quote_check`, `get_deal_approval`, `get_order_form_check`, `get_stalled_deals` (an owner, the company's date), `get_forecast_preparation` (FCS-<owner>-<quarter>, the quarter running only) and `get_renewal_preparation`. Each save is a draft; a stalled deal list is kept as STL-<owner>-<date> in `sl_stalled_lists` and a forecast as FCS-<owner>-<quarter> in `sl_forecasts`, each made by its first save.
- `record_deal_approval` is the one change, for the approver the discount matrix names after the approval step of Deal Approval Pack's workflow: it records DAP-<quote> in `sl_deal_approvals`, and is refused with 409 when no pack is saved, the latest draft holds no pack, the quote is already approved or the name is not the approver's.
- The sales system is built in parts: `systems/sales.py` makes the app and calls `register(app, ctx)` of `sales_leads`, `sales_deals`, `sales_pipeline` and `sales_policy`; `seed_sales.py` joins `seed_sales_leads`, `seed_sales_deals` and `seed_sales_pipeline`, merging record sets by id and stopping on an id held twice. `systems/sales_shared.py` registers the read, the list of drafts and the save of each kind of case. The employees EMP-3350 to EMP-3358 are `SALES_ROWS` in `seed_registry.py`.
- The ledger already holds `list_accounts`, so the sales system's list of accounts is `list_sales_accounts`.
- Arrivals: `inbound-lead` (LD-1470 upward), `lead-qualified` (LD-1480 upward), `account-created` (ACC-1270 upward), `deal-registration` (DR-2270 upward, with a new prospect from ACC-1280), `opportunity-updated` (OPP-1570 upward), `quote-submitted` (QUO-1870 upward), `approval-requested` (OPP-1580 and QUO-1880 upward), `order-form-received` (ORF-1970 and QUO-1890 upward). The arrival opportunities are owned by EMP-3350, so no arrival changes an account owner's stalled list or forecast.
- The sales policy SLP-1 to SLP-40 is read with `search_sales_policy` and `get_sales_policy_section`; the same texts are documents in `sales/library/policy/`, written by `tools/make_sales_policy_documents.py`.

### Support

- Support (the customer service pack, three groups in one system): one read per case with every rule measured under `added_by_the_company` (`rule_measures`, then `proposal_the_rules_give`): `get_email_triage`, `get_ticket_triage`, `get_customer_context` (customer, and the contact on the line), `get_call_summary`, `get_reply_context`, `get_escalation_check` (a ticket, or the day's list), `get_complaint_response`, `get_refund_eligibility`, `get_conversation_review` (a call or a chat), `get_review_sample` (a week), `get_knowledge_gaps` and `get_feedback_themes` (a month). `get_ticket` (parameter `ticket_id`) is the MCP read.
- `send_complaint_response` is the one change, for the complaints handler (or the customer service lead where the remedy is above the handler's USD 250.00) after the approval step of Complaint Response Drafting's workflow: it records the response of the latest saved draft as sent, and is refused with 409 when no draft is saved, the draft holds no response or a proposal not ready to approve, the response was already sent, or `sent_by` is not the approver the proposal names.
- The support system is built in parts: `systems/support.py` makes the app and calls `register(app, ctx)` of `support_contacts`, `support_resolutions` and `support_quality`; `seed_support.py` joins `seed_support_contacts`, `seed_support_resolutions` and `seed_support_quality`, merging record sets by id and stopping on an id held twice. `systems/support_shared.py` holds the service levels and registers the read, the list of drafts and the save of each kind of case; `seed_support_common.py` holds the builders of orders, tickets, emails, calls and chats.
- The support system reads the register (`rg_customers`, `rg_employees`, `rg_vendors`) and changes nothing outside its own `su_` sets. Customer service's employees EMP-3380 to EMP-3391 are in the register.
- Every count of days is in calendar days and every count of hours in calendar hours. The company keeps no clock: a time due on the company's date has not passed. A month or a week not ended answers 200 with the set sentence, and a save for it is refused with 409.
- A card number in an email is given masked to its last four digits; an account a payment came from is held by its last four digits only. A reviewed conversation is given without its adviser. A survey comment is given with every name of a contact or an employee, every email address and every phone number removed.
- Arrivals: `email-received` (EML-4270 upward), `ticket-opened` (TKT-4170 upward), `call-ended` (CALL-4370 upward), `refund-requested` (RFD-4670 upward). Each names its id; none changes a case's answer.
- The help centre KB-1 to KB-40 is read with `search_help_articles` and `get_help_article`; the published texts are documents in `customer-service/library/help-centre/`, written by `tools/make_help_centre_documents.py`. An article that restates a rule copies it word for word after its own lead sentence. KB-12 and KB-27 disagree on purpose (30 calendar days against 28 days).

### Legal

- One read per case gives every rule worked out under `added_by_the_company` (`rule_measures` in the order of the table, then `proposal_the_rules_give`): `get_nda_review`, `get_markup_review`, `get_signature_packet_check`, `get_obligation_register` (a contract, or today), `get_dispute_file_summary`, `get_privilege_review_check`, `get_counsel_invoice_review`, `get_matter_budget_report` (matter and closed month), `get_legal_request_triage`, `get_data_subject_request_check`, `get_ip_renewal_check` (a right, or today).
- Each save is a draft. `record_invoice_approval` is the one change, for the matter's responsible lawyer after the approval step of Outside Counsel Invoice Review's workflow; refused with 409 when no review is saved, the latest review does not propose to approve, the person is not the responsible lawyer, or the invoice is already approved. It records the amount the rules give; finance pays.
- The system is built in parts: `systems/legal.py` makes the app and calls `register(app, ctx)` of `legal_contracts`, `legal_matters`, `legal_front` and `legal_policy`; `seed_legal.py` joins `seed_legal_contracts`, `seed_legal_matters` and `seed_legal_front`. The rules are kept in `lg_rules` under keys starting LG- (LG-NR-3 holds NR-3), so no key meets an id another system holds.
- The legal team EMP-3440 to EMP-3446 and the law firms VEN-590 to VEN-593 are rows of the register (`LEGAL_ROWS`, `LEGAL_VENDORS` in `seed_registry.py`). The legal system reads `pc_contracts` for the obligations of procurement contracts and `gl_rates` for the OSM rate of the day, each with `.get`, and changes neither.
- A fixed due date of an obligation is held as the end of its last day (`2026-12-30T23:59`), as a document's expiry is held elsewhere in the company.
- A privilege check, a personal data request and a dispute summary give authors, recipients, dates, titles, systems and counts, never a document's or record's contents.
- The legal policy LGP-1 to LGP-40 is read with `search_legal_policy` and `get_legal_policy_section`; the same texts are documents in `legal/library/policy/`, written by `tools/make_legal_policy_documents.py`. LGP-9 and LGP-10 disagree on purpose.
- Arrivals: `nda-received` (NDA-9670 upward), `markup-received` (AGR-9770 and MKP-9720 upward), `signature-packet` (AGR-9780 and SIG-9820 upward), `dispute-document` (a letter on MAT-4401), `review-batch-ready` (PRV-4520 upward), `counsel-invoice` (OCI-4670 upward), `legal-request` (LRQ-9570 upward), `data-subject-request` (DSR-4870 upward). Each names its id.

## Quick start

```
pip install -r requirements.txt
python -m uvicorn main:app --port 8080
```

The first start prints a key on the terminal, because `COMPANY_API_KEY` was not set. Use it:

```
curl -H "X-API-Key: <key>" http://localhost:8080/payables/invoices/INV-7301
curl -H "Authorization: Bearer <key>" http://localhost:8080/registry/employees/EMP-3001
```

For play on your own laptop only, `COMPANY_AUTH=off` turns the key check off. The landing page then shows a warning.

Tests: `pip install -r requirements-dev.txt` then `pytest`. One test file for each system proves the right answers of SCENARIOS.md against the service. `tests/test_scenarios_page.py` keeps SCENARIOS.md in step with the sections in `scenarios/` (write it again with `python tools/join_scenarios.py`) and checks that every case id the design notes name is on it, where the notes are present. `tests/test_agent_folders.py` checks every agent folder in `../finance/agents` against the service. This page is written by `python tools/make_readme.py` from the notes in `scenarios/`.

## Sign-in

Data operations, the MCP addresses and the admin routes need the key, as the header `X-API-Key: <key>` or as `Authorization: Bearer <key>`. Open without a key: `/`, `/health`, `/healthz`, the docs pages and the OpenAPI documents.

## Environment variables

| Variable | Meaning |
|---|---|
| `COMPANY_API_KEY` | The key. On a laptop, if it is not set, a random key is made at start and printed once on the terminal. On a cluster the service does not start without it. It is never shown on a page and never written by the logger. |
| `COMPANY_AUTH` | `off` turns the key check off, on a laptop only: on a cluster the service refuses to start with it. `/health` says whether the key check is on. |
| `COMPANY_TODAY` | The company date, `YYYY-MM-DD`. Default is today. With the same date the data is identical on every start. The right answers in SCENARIOS.md are written for `2026-11-30`. |
| `DATA_DIR` | A writable folder. State is written there as one JSON file. |
| `KATONIC_DATASET_PATH` | If `DATA_DIR` is not set and this is, state goes to `<KATONIC_DATASET_PATH>/demo-company-state`. |
| `COMPANY_WEBHOOKS` | A JSON list of subscriptions, each `{"event_kind": "...", "url": "...", "header_name": "...", "secret_value": "..."}`. |
| `COMPANY_WEBHOOK_HOSTS` | Host names the service may send events to, separated by commas. If set, it sends to no other host. If not set, on a cluster it sends only to a public `https` address; on a laptop it sends anywhere. A redirect is never followed. |
| `COMPANY_PUBLIC_SCHEME` | `https` or `http`. Forces the scheme in every address the service prints. |

With none of `DATA_DIR` and `KATONIC_DATASET_PATH`, the service writes no file at all. State lives in memory.

## Events

These routes need the key.

- `POST /admin/reset` puts the data back to the start; `POST /admin/reset/<system>` puts back only what that one system has changed.
- `GET /admin/state` gives counts, and under `changed_by` which system has changed what.
- `GET`, `POST` and `DELETE /admin/subscriptions` manage subscriptions: an event kind (one of those below, or `*`), a URL, a header name and a secret value.
- `POST /admin/simulate/account-created` makes one new item arrive in the sales system and tells every subscriber: `{"message": "...", "event_type": "account-created", "item_id": "...", "system": "sales", "demo_data": true}`.
- `POST /admin/simulate/application-complete` makes one new item arrive in the people system and tells every subscriber: `{"message": "...", "event_type": "application-complete", "item_id": "...", "system": "people", "demo_data": true}`.
- `POST /admin/simulate/approval-requested` makes one new item arrive in the sales system and tells every subscriber: `{"message": "...", "event_type": "approval-requested", "item_id": "...", "system": "sales", "demo_data": true}`.
- `POST /admin/simulate/bank-change-request` makes one new item arrive in the payables system and tells every subscriber: `{"message": "...", "event_type": "bank-change-request", "item_id": "...", "system": "payables", "demo_data": true}`.
- `POST /admin/simulate/call-ended` makes one new item arrive in the support system and tells every subscriber: `{"message": "...", "event_type": "call-ended", "item_id": "...", "system": "support", "demo_data": true}`.
- `POST /admin/simulate/contract-draft` makes one new item arrive in the procurement system and tells every subscriber: `{"message": "...", "event_type": "contract-draft", "item_id": "...", "system": "procurement", "demo_data": true}`.
- `POST /admin/simulate/counsel-invoice` makes one new item arrive in the legal system and tells every subscriber: `{"message": "...", "event_type": "counsel-invoice", "item_id": "...", "system": "legal", "demo_data": true}`.
- `POST /admin/simulate/credit-limit-request` makes one new item arrive in the receivables system and tells every subscriber: `{"message": "...", "event_type": "credit-limit-request", "item_id": "...", "system": "receivables", "demo_data": true}`.
- `POST /admin/simulate/data-subject-request` makes one new item arrive in the legal system and tells every subscriber: `{"message": "...", "event_type": "data-subject-request", "item_id": "...", "system": "legal", "demo_data": true}`.
- `POST /admin/simulate/deal-registration` makes one new item arrive in the sales system and tells every subscriber: `{"message": "...", "event_type": "deal-registration", "item_id": "...", "system": "sales", "demo_data": true}`.
- `POST /admin/simulate/dispute-document` makes one new item arrive in the legal system and tells every subscriber: `{"message": "...", "event_type": "dispute-document", "item_id": "...", "system": "legal", "demo_data": true}`.
- `POST /admin/simulate/email-received` makes one new item arrive in the support system and tells every subscriber: `{"message": "...", "event_type": "email-received", "item_id": "...", "system": "support", "demo_data": true}`.
- `POST /admin/simulate/expense-claim` makes one new item arrive in the payables system and tells every subscriber: `{"message": "...", "event_type": "expense-claim", "item_id": "...", "system": "payables", "demo_data": true}`.
- `POST /admin/simulate/grievance-raised` makes one new item arrive in the people system and tells every subscriber: `{"message": "...", "event_type": "grievance-raised", "item_id": "...", "system": "people", "demo_data": true}`.
- `POST /admin/simulate/inbound-lead` makes one new item arrive in the sales system and tells every subscriber: `{"message": "...", "event_type": "inbound-lead", "item_id": "...", "system": "sales", "demo_data": true}`.
- `POST /admin/simulate/lead-qualified` makes one new item arrive in the sales system and tells every subscriber: `{"message": "...", "event_type": "lead-qualified", "item_id": "...", "system": "sales", "demo_data": true}`.
- `POST /admin/simulate/leave-request-submitted` makes one new item arrive in the people system and tells every subscriber: `{"message": "...", "event_type": "leave-request-submitted", "item_id": "...", "system": "people", "demo_data": true}`.
- `POST /admin/simulate/leaver-recorded` makes one new item arrive in the people system and tells every subscriber: `{"message": "...", "event_type": "leaver-recorded", "item_id": "...", "system": "people", "demo_data": true}`.
- `POST /admin/simulate/legal-request` makes one new item arrive in the legal system and tells every subscriber: `{"message": "...", "event_type": "legal-request", "item_id": "...", "system": "legal", "demo_data": true}`.
- `POST /admin/simulate/manual-journal` makes one new item arrive in the ledger system and tells every subscriber: `{"message": "...", "event_type": "manual-journal", "item_id": "...", "system": "ledger", "demo_data": true}`.
- `POST /admin/simulate/markup-received` makes one new item arrive in the legal system and tells every subscriber: `{"message": "...", "event_type": "markup-received", "item_id": "...", "system": "legal", "demo_data": true}`.
- `POST /admin/simulate/nda-received` makes one new item arrive in the legal system and tells every subscriber: `{"message": "...", "event_type": "nda-received", "item_id": "...", "system": "legal", "demo_data": true}`.
- `POST /admin/simulate/offer-drafted` makes one new item arrive in the people system and tells every subscriber: `{"message": "...", "event_type": "offer-drafted", "item_id": "...", "system": "people", "demo_data": true}`.
- `POST /admin/simulate/opportunity-updated` makes one new item arrive in the sales system and tells every subscriber: `{"message": "...", "event_type": "opportunity-updated", "item_id": "...", "system": "sales", "demo_data": true}`.
- `POST /admin/simulate/order-form-received` makes one new item arrive in the sales system and tells every subscriber: `{"message": "...", "event_type": "order-form-received", "item_id": "...", "system": "sales", "demo_data": true}`.
- `POST /admin/simulate/payroll-change-submitted` makes one new item arrive in the payroll system and tells every subscriber: `{"message": "...", "event_type": "payroll-change-submitted", "item_id": "...", "system": "payroll", "demo_data": true}`.
- `POST /admin/simulate/po-change-request` makes one new item arrive in the procurement system and tells every subscriber: `{"message": "...", "event_type": "po-change-request", "item_id": "...", "system": "procurement", "demo_data": true}`.
- `POST /admin/simulate/purchase-requisition` makes one new item arrive in the procurement system and tells every subscriber: `{"message": "...", "event_type": "purchase-requisition", "item_id": "...", "system": "procurement", "demo_data": true}`.
- `POST /admin/simulate/quote-submitted` makes one new item arrive in the sales system and tells every subscriber: `{"message": "...", "event_type": "quote-submitted", "item_id": "...", "system": "sales", "demo_data": true}`.
- `POST /admin/simulate/refund-requested` makes one new item arrive in the support system and tells every subscriber: `{"message": "...", "event_type": "refund-requested", "item_id": "...", "system": "support", "demo_data": true}`.
- `POST /admin/simulate/requisition-raised` makes one new item arrive in the people system and tells every subscriber: `{"message": "...", "event_type": "requisition-raised", "item_id": "...", "system": "people", "demo_data": true}`.
- `POST /admin/simulate/review-batch-ready` makes one new item arrive in the legal system and tells every subscriber: `{"message": "...", "event_type": "review-batch-ready", "item_id": "...", "system": "legal", "demo_data": true}`.
- `POST /admin/simulate/rfq-closed` makes one new item arrive in the procurement system and tells every subscriber: `{"message": "...", "event_type": "rfq-closed", "item_id": "...", "system": "procurement", "demo_data": true}`.
- `POST /admin/simulate/signature-packet` makes one new item arrive in the legal system and tells every subscriber: `{"message": "...", "event_type": "signature-packet", "item_id": "...", "system": "legal", "demo_data": true}`.
- `POST /admin/simulate/sole-source-request` makes one new item arrive in the procurement system and tells every subscriber: `{"message": "...", "event_type": "sole-source-request", "item_id": "...", "system": "procurement", "demo_data": true}`.
- `POST /admin/simulate/supplier-onboarding` makes one new item arrive in the procurement system and tells every subscriber: `{"message": "...", "event_type": "supplier-onboarding", "item_id": "...", "system": "procurement", "demo_data": true}`.
- `POST /admin/simulate/ticket-opened` makes one new item arrive in the support system and tells every subscriber: `{"message": "...", "event_type": "ticket-opened", "item_id": "...", "system": "support", "demo_data": true}`.
- `POST /admin/simulate/vendor-invoice` makes one new item arrive in the payables system and tells every subscriber: `{"message": "...", "event_type": "vendor-invoice", "item_id": "...", "system": "payables", "demo_data": true}`.
- `GET /admin/events` shows what was sent and the outcome.

## Connecting it to a platform

The steps are the same as for the invented bank: [install guide](../demo-bank/docs/install-on-katonic.md), with the main file `demo-company/main.py` and the settings `COMPANY_API_KEY` and `COMPANY_TODAY`. [The build guide](../finance/BUILD-ON-A-CLUSTER.md) says how the agents are then built and tested.
