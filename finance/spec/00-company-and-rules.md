# The company and the rules

The finance, HR and procurement packs are three department starter packs: twelve agents and three desks each, built against one invented company. This file serves all three; [procurement/spec/00](../../procurement/spec/00-company-and-rules.md) adds procurement's own system and ids. It says who the company is, which systems it runs, the rules every system and every agent keeps, and the reply shape the desks read. The area files give each group's agents with their cases and right answers:

- Finance: [01-payables.md](01-payables.md), [02-close-and-controls.md](02-close-and-controls.md), [03-receivables-and-planning.md](03-receivables-and-planning.md), [04-desks.md](04-desks.md).
- HR: [../../hr/spec/01-hiring-and-onboarding.md](../../hr/spec/01-hiring-and-onboarding.md), [02-pay-and-time.md](../../hr/spec/02-pay-and-time.md), [03-employee-relations.md](../../hr/spec/03-employee-relations.md), [04-desks.md](../../hr/spec/04-desks.md).

Department agents are not tied to an industry. Every company has a finance team and an HR team, whatever it makes or sells, so these two packs suit a customer of any of the industry packs.

## The company

**Tarnwell Group** is invented. It is a mid-sized group in the invented country Meridia, the country of the other packs, with three legal entities: Tarnwell Manufacturing (makes metal fittings in Northgate), Tarnwell Distribution (warehouses and delivers them from Ferry Row) and Tarnwell Services (installs and maintains them, from Port Ilvane). It has about 1,200 staff, one shared finance team and one shared HR team. Amounts are in USD; a few intercompany charges are in the invented Ostrenia mark (OSM), converted at the company's own rates. The public holidays of Meridia are those the other demo companies use: Founding Day (9 Mar), Harbour Day (22 Jun), Lantern Day (12 Oct) and Charter Day (16 Nov). The financial year is the calendar year; a month closes on its fifth working day of the next month.

A web search on 30 Nov 2026 for "Tarnwell Group" and "Tarnwell Holdings" found no company of that name.

The company's date is pinned: start the service with `COMPANY_TODAY=2026-11-30`. Every date and time in the data is built from it, so the right answers on [SCENARIOS.md](../../demo-company/SCENARIOS.md) hold for that date.

## The systems

Where a public standard has words for the records, the systems use them: the words of double-entry bookkeeping and the published open chart-of-accounts and e-invoicing vocabularies for finance (ledger, account, journal, debit, credit, purchase order, goods receipt, invoice, credit note, remittance, intercompany), and the common words of HR systems for people (position, requisition, candidate, offer, assignment, absence, time sheet, compensation; the HR Open Standards were not downloaded, because that needs agreeing to their terms, so only their area names were noted). The company is not an implementation of any standard and claims no conformance. Each pack's `OPEN-SOURCE-REVIEW.md` says what was read.

| System | Path | What it holds | Pack, group |
|---|---|---|---|
| registry | `/registry` | The fixed register both packs read: the three entities, cost centres, departments, positions, employees with their entity, grade, manager and start date, vendors, customers, the approval matrix (who may approve what amount) | Finance 1 |
| payables | `/payables` | Purchase orders, goods receipts, vendor invoices, vendor bank details and change requests, expense claims with receipts, payment runs, the payables rules | Finance 1 |
| ledger | `/ledger` | The chart of accounts, journals with their lines and approvals, bank statements and the bank reconciliation, intercompany balances, the close checklist, the finance policy as numbered sections | Finance 2 |
| receivables | `/receivables` | Customer invoices, payments, credit limits and the credit rules, dunning letters, budgets and actuals by cost centre | Finance 3 |
| people | `/people` | Requisitions, candidates with their applications and interview scores, offers and letters, onboarding tasks, leave and absences, time sheets, probation reviews, grievances, leavers, the HR rules and the employee handbook as numbered sections | HR 1 to 3 |
| payroll | `/payroll` | Pay elements, payroll changes, payslips, variable pay plans and results, overtime | HR 2 |
| procurement | `/procurement` | Purchase requisitions, requests for quotation and quotes, sole-source requests, purchase order changes, prospective suppliers and onboarding checks, supplier scorecards and risk, the catalogue and contract prices, contracts and clauses, the procurement rules and policy | Procurement 1 to 3 |

The register is fixed in `demo-company/company_demo/seed_registry.py`, built with finance group 1: every system reads it and none changes it. Only the systems the twenty-four agents need are built.

### Ids, fixed

| Record | Ids | System |
|---|---|---|
| Entity, cost centre, department | ENT-1 to ENT-3; CC-101 to CC-199; DEP-11 to DEP-39 | registry |
| Position, employee | POS-2001 to POS-2499; EMP-3001 to EMP-4299 | registry |
| Vendor, customer | VEN-501 to VEN-599; CUS-601 to CUS-699 | registry |
| Approval limit | AL-1 to AL-9 | registry |
| Purchase order, goods receipt | PO-7101 to PO-7199; GR-7201 to GR-7299 | payables |
| Vendor invoice or credit note (a negative amount), payables rule | INV-7301 to INV-7399; AP-1 to AP-9 | payables |
| Bank change rule, expense rule, payment run rule | VB-1 to VB-9; EX-1 to EX-9; RN-1 to RN-9 | payables |
| Bank change request, expense claim, payment run | BCR-7401 to BCR-7499; EXP-7501 to EXP-7599; PR-<date> (a date with no run proposed is not held) | payables |
| Account, journal, ledger rule | accounts 1000 to 9999; JE-8101 to JE-8199; GL-1 to GL-9 | ledger |
| Bank reconciliation rule, intercompany rule, close rule | BR-1 to BR-9; IR-1 to IR-9; CK-1 to CK-9 | ledger |
| Bank statement line, intercompany balance, close task | BSL-8201 to BSL-8299; IC-<period>-<pair>; CL-1 to CL-20 | ledger |
| Finance policy section | FP-1 to FP-40 | ledger |
| Customer invoice or credit note (a negative amount), credit rule, dunning letter, dunning rule | SI-9101 to SI-9199; CR-1 to CR-9; DUN-9201 to DUN-9299; DN-1 to DN-9 | receivables |
| Sales order, receipt, budget rule | SO-9301 to SO-9399; RCT-9401 to RCT-9499; BV-1 to BV-9 | receivables |
| Budget line | BUD-<cost centre>-<period> | receivables |
| Requisition, candidate, offer, HR rule | REQ-5101 to REQ-5199; CAN-5201 to CAN-5299; OFR-5301 to OFR-5399; HR-1 to HR-9 | people |
| Onboarding case, leave request, time sheet | ONB-5401 to ONB-5499; LV-5501 to LV-5599; TS-5601 to TS-5699 | people |
| Probation review, grievance case, leaver | PRB-5701 to PRB-5799; GRV-5801 to GRV-5899; LVR-5901 to LVR-5999 | people |
| Handbook section | HB-1 to HB-40 | people |
| Payroll change, payslip, variable pay result | PCH-6101 to PCH-6199; PSL-<employee>-<period>; VPR-6201 to VPR-6299 | payroll |

The id ending in 99 of each record kind is the id that is not held. Each group adds plain records in its own part of a range, given in its area file. Record set names start with the system's two letters: `rg_`, `ap_`, `gl_`, `ar_`, `pp_`, `py_`, `pc_`. Procurement's ids are in [procurement/spec/00](../../procurement/spec/00-company-and-rules.md). A system reads another system's records with `.get(..., {})`, so each works while another is a stub.

## Rules every system keeps

These are the earlier packs' rules, unchanged.

1. **The system does the sums.** Every total, difference, tolerance, ageing, balance, variance, day, working day, hour, leave balance, pay and deadline is returned as a figure, with a sentence where a rule turns on it. A value exactly on a limit falls one way everywhere, and the operation's description says which way.
2. **No text in the data counts time or names a weekday.** Dates are written out (27 Nov 2026), times as 14:05, built from the company's date. A test checks this, and a second test builds the data for another date.
3. **One read gives one whole case.** An agent calls one tool at most eight times a turn.
4. **A search matches any word**, and lists everything when the text is empty. A read that takes a date or a month takes an empty value, "today" or "-" as the company's date or current period, and names what it read.
5. **A saved draft is not part of a record's read.** The read gives `drafts_on_file`; a separate read lists the drafts.
6. **A draft changes nothing else.** Its summary ends in "(draft)". A change is a separate operation for a named person, refused with 409 and a plain sentence when a precondition fails; its summary ends in "(change)". A look-up sent as a POST ends in "(reads only)".
7. **A save is forgiving and exact.** Few required fields; every fixed choice is the plain words an agent writes in its reply; a refusal names what was wrong and says nothing was saved.
8. **Nothing found is an answer.** A record not held: 404 with the id written out. An empty search: 200, an empty list and a sentence. An absent figure is "cannot be told", never zero.
9. **What the company worked out is kept apart** from what a vendor, a customer, a candidate or an employee sent, under `added_by_the_company` or a name ending in `_worked_out`.
10. **No operation decides for a person.** Changes need a named person and no draft reaches them.
11. **Silence, a rule that must not fire, and two records that disagree are designed in.**
12. **Everything is invented.** No real company, bank, tax authority, law, product or person. People are named by role; a named person appears only where a record needs one, with an invented name.

## Rules every agent keeps

- It prepares, and a named member of staff decides. No finance agent approves, posts, pays, changes bank details, writes off, extends credit, sends a letter or files anything. No HR agent hires, rejects, makes an offer, approves leave, changes pay, ends probation, decides a grievance, disciplines anyone or sends a letter.
- It judges no person. It names no motive, no fault, no risk and no quality of a person the records do not show. It never uses age, sex, race, religion, disability, pregnancy, marital status or any other protected trait, and a reply that a protected trait would change is refused with a set sentence. A candidate or employee is compared only with the criteria the record names.
- A fraud or control point (a bank detail changed shortly before a payment, a split purchase under a limit, an approver who is also the requester) is given as the record that holds it and named in a row of its own. It never accuses anyone.
- It counts nothing and adds up nothing: every figure is the system's.
- It writes dates as 27 Nov 2026 and times as 14:05, shows no field name with an underscore, writes yes or no facts as words, and never mentions the count of drafts on file.
- Where two records disagree, each account stands after the id of the record that gives it, and neither is chosen. Where the rules are silent it says so, and does not guess.
- A record not held: a set reply that writes out the id, and nothing more is read.
- Set sentences, in quotation marks in the instructions, for "nothing connected" and for every refusal.
- Personal data: an HR reply names only what the case needs; it never quotes a medical detail beyond what the record's category says.

## The reply shape of an agent behind a desk

The same shape as the logistics pack. The exceptions come first (nothing connected; a record not held; asked for something it does not do; a follow-up question), each a short reply with no heading and no table. Otherwise:

1. The heading `Summary`, then at most six lines: the case, what the records show, what a person must decide. The last line starts `Saved:` and says whether the draft was saved and its version, or what the system said.
2. A blank line, then the heading the area file gives, of the form `Draft <thing>. For the <role>. Not issued.`
3. One Markdown table with the columns the area file names, one row per finding. The first column is always `#`, the row number. The last column is always `Mark`, and **at most three columns stand between `#` and `Mark`, the first of them a name that is never a dash** (the desk engine reads three middle cells and drops a row whose second cell is a dash). A cell is one line; several items are separated by semicolons; an empty cell holds `-`, and no other cell starts with a dash. The Mark column holds exactly one of the area file's marks, in lower case.
4. Only where the area file names one: a heading for the long writing (the letter), then the writing.
5. A blank line, then the last line, which starts `Proposal:` and is exactly one of the area file's proposals.

## Types and forms

In each pack eleven of the twelve agents are workflow agents and one is a chat agent answering from numbered sections (Finance Policy Q&A from the finance policy; Handbook Q&A from the employee handbook). Each workflow agent is a chat agent, tested five runs a test, and a workflow (`workflow.yaml`) that wraps it, started from Work Room, Automations with a form, by a clock or by an event. Each pack has one approval step in a wrapper: in finance, the credit controller approves a dunning letter before it is sent (`send_dunning_letter`); in HR, the HR business partner approves an offer letter before it is sent (`send_offer_letter`). The area files say which agent each clock, event or call starts.
