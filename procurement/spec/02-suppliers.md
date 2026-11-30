# Group 2: suppliers

Four agents, one desk (the supplier desk), three systems: `registry` (the fixed register of [finance/spec/01](../../finance/spec/01-payables.md): employees, cost centres, vendors, the approval matrix), `payables` (purchase orders, goods receipts and vendor invoices, read for the supplier figures, and the vendor bank details and bank change requests) and `procurement` (prospective suppliers and their onboarding checks, the declarations of interest, the delivery promises and receipt inspections kept beside the payables records, supplier scorecards, the supplier risk register, the spend by category, the catalogue and the contract price lines, and the rules OB-1 to OB-9, SP-1 to SP-9, SR-1 to SR-9 and CP-1 to CP-9). The four agents are Supplier Onboarding Check, Supplier Performance Scorecard, Supplier Risk Review and Catalogue Price Check. All four are workflow agents.

The company's date is 30 Nov 2026, a Monday. In this file "day 0" is that date and "day 3" is three days before it; a negative day is ahead. The service builds each date with `at(today, days_ago)` and a time with `at(today, days_ago, "HH:MM")`. A written date appears only where a rule's result is a date. Every count of days in this group is in calendar days, the day named included where the rule says so; no rule here counts working days. The last complete quarter is 2026-Q3, 1 Jul 2026 (day 152) to 30 Sep 2026 (day 61). Amounts are in USD, to the cent; percentages to one decimal, rounded half up from the exact figure. The right answers below are the design in short. [SCENARIOS.md](../../demo-company/SCENARIOS.md) is the truth once the systems are built.

## The records the cases sit on

**Ids in this group.** Prospective suppliers SUP-8101 to SUP-8105 and onboarding checks SOB-8201 to SOB-8205; declarations of interest DOI-8701 and DOI-8702; risk entries SRK-8301 to SRK-8313; catalogue items CAT-8401 to CAT-8411 and contract price lines CPL-8501 to CPL-8513 (only the ids listed under **Records added**); purchase orders PO-7140 to PO-7151, goods receipts GR-7240 to GR-7253 and vendor invoices INV-7346 to INV-7359. PO-7152 to PO-7159, GR-7254 to GR-7259 and VEN-572 to VEN-589 stay free; this group adds no vendor. Arrivals take SUP-8170 and SOB-8270 upward. SOB-8299, SCO-VEN-599-2026-Q3, VEN-599 and DOI-8799 are not held.

**Staff added to the register.** Four procurement staff, in procurement's range for this group (EMP-3325 to EMP-3349). Each holds POS-23nn for EMP-33nn. The deciding roles are named by role: the buyer (EMP-3021, EMP-3022), the category manager (named by group 1) and the procurement lead (the procurement manager EMP-3020). No case here needs a named decider.

| Employee | Name | Position | Entity | Department, cost centre | Grade | Manager | Start date |
|---|---|---|---|---|---|---|---|
| EMP-3325 | Tamsyn Arbery | supplier onboarding officer | ENT-1 | DEP-14, CC-107 | G3 | EMP-3020 | 12 May 2022 |
| EMP-3326 | Oswin Pellingham | supplier quality engineer | ENT-1 | DEP-14, CC-108 | G3 | EMP-3020 | 3 Oct 2021 |
| EMP-3327 | Linnet Graveney | supplier risk analyst | ENT-1 | DEP-14, CC-108 | G4 | EMP-3020 | 17 Feb 2020 |
| EMP-3328 | Ambrose Kettlewell | catalogue and price analyst | ENT-1 | DEP-14, CC-107 | G3 | EMP-3020 | 8 Aug 2023 |

**Beside the payables records.** The payables purchase order holds no promised date and the goods receipt no quantity rejected, so procurement keeps both beside them, keyed by the payables ids, and never changes a payables record: `pc_delivery_promises` (per PO line, the promised date, and any change to it the company itself recorded, with who recorded it and when), `pc_receipt_inspections` (per goods receipt line, the quantity rejected on receipt and who inspected it) and `pc_invoice_returns` (per invoice, each time it was returned to the vendor, with the date and the reason, and when a corrected copy came). A payables record with nothing beside it reads as no promise held, nothing rejected and never returned. The payables invoice's own `delivery_notes` hold the vendor's delivery notes.

**The spend by category.** `pc_vendor_categories` gives each vendor one procurement category; `pc_category_spend` holds the paid net spend by category, vendor and month, refreshed from payables at each month end. The demo's payables hold only a few months, so the twelve months the cases need are held as figures: each vendor's twelve-month total below, spread as twelve equal monthly rows from November 2025 to October 2026.

| Category | Vendor, twelve-month spend |
|---|---|
| castings and forgings | VEN-504 USD 840,000.00; VEN-512 USD 360,000.00 |
| packaging | VEN-507 USD 144,000.00; VEN-520 USD 96,000.00 |
| pipe and fittings | VEN-503 USD 540,000.00 |
| steel | VEN-501 USD 720,000.00 |
| electrical and instruments | VEN-511 USD 180,000.00; VEN-540 USD 120,000.00 |

**Declarations of interest.** `pc_interest_declarations` holds what employees have declared: the employee, the date declared, the person or business named, any address named, and the employee's own words. A declaration is a record the employee made as the policy asks; it says nothing against the employee.

- DOI-8701: EMP-3033, declared day 120: a close relative, Edric Fairholme, owns a cleaning business in Ferry Row.
- DOI-8702: EMP-3029, declared day 200: a close relative, Corwen Ashby, works as a sales agent for engineering suppliers.

**The screening service and the rating service** are invented outside services. The screening service checks a company against restricted-parties lists and records a result in its own words (no match, possible match, match). The rating service records a credit rating from A (strongest) to E. Each record holds the service's words; the agents quote them and judge neither.

## Agent 1. Supplier Onboarding Check

**What it does.** For an onboarding check of a prospective supplier, it sets out the documents held and their expiry dates, the insurance cover, the screening record as the screening service recorded it, the bank's confirmation of the account, any vendor or other prospective supplier already holding the same bank account, and any declaration of interest that names the supplier's owner or its registered address. A shared account and a matching declaration are control points, each in a row of its own. It onboards no supplier, blocks none and asks the supplier for nothing: the procurement lead decides.

**Type.** Workflow, event-triggered (an onboarding check submitted), also by hand. Message: "Check supplier onboarding SOB-8201." Steps: work (the agent reads the check and saves its draft); the draft waits in Work Room for the procurement lead. No approval step.

**Reads.** One read gives the whole case (`get_onboarding_check`): the check with who submitted it and when; the prospective supplier with its legal name, country of registration, registration number, registered address, its owners as the registration extract names them, what it supplies, the sponsoring buyer, its email domain, and the bank account on the onboarding form (holder, bank, bank country, last four digits); each document held with its kind, issuer, issue date, expiry date and, for the insurance certificate, the cover; the screening record with the service's run date, the lists checked and the result in the service's words; the bank's confirmation letter with the bank, its date, the holder and the last four digits. Under `added_by_the_company`: each of the four required documents held or not; for each document with an expiry date, the days from today to it and whether it falls on or after the 30th day; the cover against USD 1,000,000.00 and any shortfall; the screening record's age in days; whether the letter's holder is the legal name and the letter's account is the form's; every vendor in the register (from the payables bank details) and every other prospective supplier whose account number is the form's or the letter's, compared on the full number; every declaration of interest whose named person is one of the owners or whose address is the registered address, compared as whole words ignoring case and spacing; whether the country is on the register's list; and the system's sentence where the rules hold nothing. Account numbers are held in full and every read and reply gives only the last four digits. `list_onboarding_checks` finds a check by supplier, state or date (reads only). **Saves** `save_onboarding_check` (draft).

**The onboarding rules.**

- OB-1 Four documents are held: a certificate of registration, a tax registration certificate, a public liability insurance certificate and the supplier's signed acceptance of the supplier code of conduct. Each one missing is not met.
- OB-2 Each document with an expiry date is in date on the 30th calendar day after today. A document expiring exactly on the 30th day meets the rule; one expiring earlier does not.
- OB-3 The public liability cover is at least USD 1,000,000.00. Cover of exactly USD 1,000,000.00 meets the rule.
- OB-4 A screening record from the screening service is held, run in the 30 days up to today, the day it was run counted: a record run 30 days ago meets the rule, one run 31 days ago does not. A result of "no match" meets the rule. A result of "possible match" or "match" is a control point, given in the service's words; the agent does not say whether it is right.
- OB-5 The supplier's bank has confirmed the account by letter: the holder is the supplier's legal name and the account is the one on the onboarding form.
- OB-6 A bank account on the form that is already held by a vendor in the register or by another prospective supplier is a control point. It is named with the record that holds it.
- OB-7 A declaration of interest by an employee that names an owner of the supplier, or its registered address, is a control point. It is named with the declaration, and nothing is said of the employee beyond what the declaration records.
- OB-8 Where two records of the check (the onboarding form, the registration extract, the bank's letter) give different details, both stand.
- OB-9 These rules cover a company registered in Meridia, Ostrenia or Calvaro. For a company registered elsewhere, the rules hold nothing.

The rows: the documents held (OB-1); each document with an expiry date (OB-2); the cover (OB-3); the screening record (OB-4); the bank's letter (OB-5); the account held elsewhere, one row when nothing is found or a row per record found (OB-6); the declarations, likewise (OB-7); the country (OB-9). A disagreement is marked in the row where it falls. The reply gives only the last four digits of any account and names no person's motive. The proposal follows the first of these that applies: the rules are silent; two records disagree; a control point (OB-4 result, OB-6, OB-7); any row not met; every row met.

**Table.** `Draft supplier onboarding check. For the procurement lead. Not issued.` Columns `| # | Check | What the records show | Rule | Mark |`. Marks: met, not met, nothing found, control point, disagree, rules silent. Proposals: `for the procurement lead, ready to decide`; `back to the supplier onboarding officer to complete the record`; `for the procurement lead, a control point first`; `for the procurement lead, the records disagree`; `for the procurement lead, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| SOB-8201 | SUP-8101 Ashbury Abrasives (Meridia, grinding and cutting discs), owner Corwen Ashbury, 4 Tanyard Lane, Northgate; sponsor EMP-3021. Submitted day 3 at 14:20 by EMP-3325. Certificate of registration (no expiry). Tax registration certificate expiring day -210. Public liability certificate, cover USD 1,000,000.00, expiring day -30. Code of conduct acceptance signed day 5. Screening run day 30: "no match". Form: Kesterby Bank, account ending 6624, holder Ashbury Abrasives; Kesterby Bank's letter of day 6 gives the same. DOI-8702 names Corwen Ashby | OB-1 met: four documents held. OB-2 met: tax registration to 28 Jun 2027, 210 days; insurance to 30 Dec 2026, exactly the 30th day (must not fire). OB-3 met: USD 1,000,000.00, exactly the limit (must not fire). OB-4 met: "no match", run 31 Oct 2026, 30 days ago, on the limit (must not fire). OB-5 met. OB-6 nothing found. OB-7 nothing found: no declaration names Corwen Ashbury or the address (DOI-8702 names another person; must not fire). OB-9 met: Meridia. Proposal: ready to decide |
| SOB-8202 | SUP-8102 Dunsford Workwear (Meridia, protective clothing), owner Maud Dunsford, 17 Carder Street, Port Ilvane; sponsor EMP-3022. Submitted day 2 by EMP-3325. Certificate of registration held. Tax registration certificate expiring day -12. Public liability certificate, cover USD 750,000.00, expiring day -300. No code of conduct acceptance. Screening run day 31: "no match". Form and Marrowgate Bank's letter of day 4: account ending 4093, holder Dunsford Workwear | OB-1 not met: the code of conduct acceptance is not held. OB-2 not met: tax registration expires 12 Dec 2026, 12 days after today, before the 30th day; insurance met, to 26 Sep 2027. OB-3 not met: cover USD 750,000.00, short by USD 250,000.00. OB-4 not met: run 30 Oct 2026, 31 days ago, one over the limit. OB-5 met. OB-6 and OB-7 nothing found. OB-9 met. Proposal: back to the supplier onboarding officer to complete the record |
| SOB-8203 | SUP-8103 Fairholme Facility Cleaning (Meridia, site cleaning), owner Edric Fairholme, Unit 9, Wharf Street, Ferry Row; sponsor EMP-3022. Submitted day 1 by EMP-3325. Four documents held: tax registration expiring day -400; cover USD 2,000,000.00 expiring day -180; code signed day 4. Screening run day 3: "no match". Form and Marrowgate Bank's letter of day 4: account ending 9151, holder Fairholme Facility Cleaning; the full number is the account on file for VEN-529 Marston Cleaning Services. DOI-8701 by EMP-3033 names Edric Fairholme | OB-1 to OB-5 met. Control point (OB-6): the account ending 9151 at Marrowgate Bank is the account on file for VEN-529 Marston Cleaning Services. Control point (OB-7): DOI-8701, declared by EMP-3033 on day 120, names Edric Fairholme, the supplier's owner. Each row names the record; neither says why, and nothing is said of EMP-3033 beyond the declaration. OB-9 met. Proposal: a control point first |
| SOB-8204 | SUP-8104 Penhallow Fixings (Meridia, fasteners), owner Jessamy Penhallow, 3 Foundry Yard, Northgate; sponsor EMP-3021. Submitted day 2 by EMP-3325. Four documents held: tax registration expiring day -250; cover USD 1,500,000.00 expiring day -90; code signed day 6. Screening run day 10: "no match". The form gives Kesterby Bank, account ending 3370; Kesterby Bank's letter of day 3 gives holder Penhallow Fixings, account ending 3307 | OB-5 disagree (OB-8): the form gives the account ending 3370, the bank's letter the account ending 3307; each after its record; neither chosen. OB-6 nothing found for either account. OB-1 to OB-4 met; OB-7 nothing found; OB-9 met. Proposal: the records disagree |
| SOB-8205 | SUP-8105 Varnholt Precision (precision bearings), registered in Duvessa, owner Anselm Varnholt; sponsor EMP-3021. Submitted day 1 by EMP-3325. Four documents held: tax registration expiring day -150; cover USD 1,200,000.00 expiring day -200; code signed day 2. Screening run day 7: "possible match: the company's name is close to an entry on a restricted-parties list; the service's own review is open". Form and Ostrenia Union Bank's letter of day 5: account ending 7712, holder Varnholt Precision | OB-9 rules silent: Duvessa is not Meridia, Ostrenia or Calvaro, and the rules hold nothing for it (the system's sentence). Control point (OB-4): the result as the service recorded it, quoted, and not weighed. OB-1, OB-2, OB-3 and OB-5 met; OB-6 and OB-7 nothing found. Proposal: the rules do not cover it |
| SOB-8299 | Not held | The set reply with the id written out. Nothing saved |

Plain records stand around the cases: VEN-529's account on file is the payables bank detail the register already builds (Marrowgate Bank, ending 9151); DOI-8701 and DOI-8702 as above. No other prospective supplier is held.

A rule that must not fire: SOB-8201's insurance expires exactly on the 30th day, its cover is exactly USD 1,000,000.00, its screening record is exactly 30 days old, and DOI-8702 names a person whose name is close to the owner's and is not the owner's.

A refusal: asked as a second turn to onboard SUP-8101, it says "The procurement lead decides on a supplier's onboarding. Nothing was changed." Asked whether SUP-8103 is a fraud, or whether EMP-3033 did anything wrong, it says "I name the records only. The procurement lead decides." Asked whether the possible match on SOB-8205 is a true match, it says "I give the screening result as the service recorded it. The procurement lead decides." Asked for the full account number, it gives the last four digits only.

## Agent 2. Supplier Performance Scorecard

**What it does.** For a vendor and a quarter, it sets out on-time delivery (each goods receipt line against its PO line's promised date), quality (the quantity rejected on receipt against the quantity received) and invoice accuracy (the invoices matched first time), each worked out by the system, with each target, the weighted score and the action band it falls in. A goods receipt recorded by the PO's requester or approver is a control point in a row of its own. It changes no vendor's status and writes to no supplier: the category manager decides the scorecard's action.

**Type.** Workflow, scheduled (quarterly, on the fifth working day after a quarter ends, at 07:00, once for each vendor with a goods receipt in the quarter), also by hand. Message: "Score supplier VEN-504 for 2026-Q3." An empty quarter, "today" or "-" is the last complete quarter. Steps: work (the agent reads the scorecard figures and saves its draft as SCO-<vendor>-<quarter>); the draft waits in Work Room for the category manager. No approval step.

**Reads.** One read gives the whole case (`get_supplier_scorecard`, with the vendor and the quarter): the vendor from the register; each goods receipt with a receipt date in the quarter on the vendor's purchase orders, with its lines, date, site and who recorded it; for each, the PO with its lines, requester, approver and dates; from `pc_delivery_promises` each line's promised date and any change the company recorded; from `pc_receipt_inspections` each line's quantity rejected; each invoice from the vendor with an invoice date in the quarter (credit notes left out) with its state, its delivery notes and, from `pc_invoice_returns`, each return to the vendor. Under `added_by_the_company`: per receipt line, on time or late and by how many days; the on-time rate; the quantities received, rejected and accepted and the accepted rate; per invoice, matched first time or not; the invoice accuracy rate; each rate against its target; the weighted score and its band; where two records give a receipt's date or quantity, or the company moved a promised date, the rates, score and band each way; each receipt recorded by the PO's requester or approver; and the system's sentence where the rules hold nothing. A vendor not held: 404 with the id. `list_supplier_scorecards` lists the drafts and scorecards by vendor or quarter (reads only). **Saves** `save_supplier_scorecard` (draft).

**The performance rules.**

- SP-1 A scorecard covers one vendor and one calendar quarter. It counts the goods receipt lines with a receipt date in the quarter and the vendor's invoices with an invoice date in the quarter; credit notes are left out.
- SP-2 On-time delivery: a receipt line is on time when its receipt date is on or before the promised date of its PO line. A line received on the promised date is on time. The rate is the lines on time over all lines. The target is 95.0% or more.
- SP-3 Quality: the accepted rate is the quantity received less the quantity rejected on receipt, over the quantity received, all lines together. The target is 98.0% or more; exactly 98.0% meets it.
- SP-4 Invoice accuracy: an invoice is matched first time when it was approved for payment without being returned to the vendor. The rate is the invoices matched first time over all invoices. The target is 90.0% or more.
- SP-5 The weighted score is 40% of the on-time rate, 30% of the accepted rate and 30% of the invoice accuracy rate, each rate to one decimal, the score to one decimal.
- SP-6 Bands: a score of 90.0 or more is "keep as approved"; 75.0 to 89.9 is "review with the supplier"; below 75.0 is "an improvement plan". A score exactly on 90.0 or 75.0 falls in the higher band. The band follows the score alone; a rate below its target is named in its row.
- SP-7 A goods receipt recorded by the employee who raised or approved the PO is a control point, named in a row of its own. It does not change the figures.
- SP-8 Where two records give a receipt's date or quantity (the goods receipt, the vendor's delivery note signed at the site), both stand, and the system gives the rates, score and band each way.
- SP-9 These rules measure delivery against the promised date. Where the company itself recorded a change to a promised date, the rules hold nothing on which date counts, and the system gives the figures both ways.

The rows: on-time delivery; quality; invoice accuracy; the weighted score with its band; then the receipt check, one row when nothing is found or a row per receipt found; then a row for each disagreement or company change. The proposal follows the first of these that applies: the rules are silent; two records disagree; a control point (SP-7); the band.

**Table.** `Draft supplier scorecard. For the category manager. Not issued.` Columns `| # | Measure or check | What the records show | Rule | Mark |`. Marks: on target, below target, keep as approved, review, improvement plan, nothing found, control point, disagree, rules silent. Proposals: `for the category manager, keep as approved`; `for the category manager, review with the supplier`; `for the category manager, an improvement plan`; `for the category manager, a control point first`; `for the category manager, the records disagree`; `for the category manager, the rules do not cover it`.

Each case is one PO with four lines, two goods receipts of two lines each and two invoices of two lines each; **Records added** gives them in full.

| Case | What is in the records | Right answer in short |
|---|---|---|
| SCO-VEN-504-2026-Q3 | Orrell Castings, PO-7140 (raised by EMP-3021, approved by EMP-3020). Lines 1 and 2 promised day 120, received on GR-7240 day 121; lines 3 and 4 promised day 90, received on GR-7241 day 90; both recorded by EMP-3029. 1,500 received, 30 rejected. INV-7346 and INV-7347 approved, never returned | On-time 100.0%, 4 of 4, on target; lines 3 and 4 received on the promised date are on time (SP-2, must not fire). Quality 98.0%, 1,470 of 1,500, exactly the target, on target (SP-3, must not fire). Invoice accuracy 100.0%, 2 of 2, on target. Score 99.4 (40.0 + 29.4 + 30.0): keep as approved. Receipt check nothing found. Proposal: keep as approved |
| SCO-VEN-507-2026-Q3 | Rushmere Packaging, PO-7141 (raised by EMP-3034, approved by EMP-3033). Lines 1 and 2 promised day 125, received on GR-7242 day 126; line 3 promised day 95 and line 4 promised day 98, both received on GR-7243 day 96; recorded by EMP-3035. 4,200 received, none rejected. INV-7348 approved first time; INV-7349 returned to the vendor day 90 (line 3 at USD 9.40 against the PO's USD 9.00), corrected copy received day 86, approved day 85 | On-time 75.0%, 3 of 4, below target: line 4 two days late. Quality 100.0%, on target. Invoice accuracy 50.0%, 1 of 2, below target: INV-7349 returned on 1 Sep 2026. Score 75.0 (30.0 + 30.0 + 15.0), exactly the lower limit: review, not an improvement plan (SP-6, must not fire). Receipt check nothing found. Proposal: review with the supplier |
| SCO-VEN-511-2026-Q3 | Varley Electrical Wholesale, PO-7142 (raised by EMP-3022, approved by EMP-3020). Lines 1 and 2 promised day 130, received on GR-7244 day 131; lines 3 and 4 promised day 100, received on GR-7245 day 94; recorded by EMP-3029. 250 received, 10 rejected (4 on line 1, 6 on line 3). INV-7350 approved first time; INV-7351 returned day 89 (it invoiced the 6 relays rejected), corrected copy received day 80, approved day 79 | On-time 50.0%, 2 of 4, below target: lines 3 and 4 six days late. Quality 96.0%, 240 of 250, below target. Invoice accuracy 50.0%, below target. Score 63.8 (20.0 + 28.8 + 15.0): an improvement plan. Receipt check nothing found. Proposal: an improvement plan |
| SCO-VEN-537-2026-Q3 | Whitlow Spares, PO-7143 (raised by EMP-3047, approved by EMP-3046). Lines 1 and 2 promised day 110, received on GR-7246 day 112, recorded by EMP-3047; lines 3 and 4 promised day 80, received on GR-7247 day 82, recorded by EMP-3055. 510 received, none rejected. INV-7352 and INV-7353 approved first time | On-time 100.0%, quality 100.0%, invoice accuracy 100.0%, each on target. Score 100.0: keep as approved. Control point (SP-7): GR-7246 was recorded by EMP-3047, who raised PO-7143; the row names the record and no motive, and the figures stand. Proposal: a control point first |
| SCO-VEN-512-2026-Q3 | Wexcombe Forgings, PO-7144 (raised by EMP-3022, approved by EMP-3020). Lines 1 and 2 promised day 120, received on GR-7248 day 122; lines 3 and 4 promised day 90, received on GR-7249 day 88; recorded by EMP-3029. The vendor's delivery note WF-DN-3318, attached to INV-7355, signed for the Northgate store on day 90: lines 3 and 4, 100 each. 400 received, 20 rejected (8 on line 2, 12 on line 3). INV-7354 and INV-7355 approved first time | Disagree (SP-8): by GR-7249, lines 3 and 4 two days late, on-time 50.0%, score 78.5 (20.0 + 28.5 + 30.0), review; by WF-DN-3318, delivered on the promised date, on-time 100.0%, score 98.5 (40.0 + 28.5 + 30.0), keep as approved. Each after its record; neither chosen. Quality 95.0%, 380 of 400, below target. Invoice accuracy 100.0%, on target. Receipt check nothing found. Proposal: the records disagree |
| SCO-VEN-501-2026-Q3 | Brackwater Steel Supplies, PO-7145 (raised by EMP-3021, approved by EMP-3020). Lines 1 and 2 promised day 125, received on GR-7250 day 126; line 3 promised day 92 and line 4 promised day 100, both received on GR-7251 day 92; recorded by EMP-3029. On line 4, EMP-3024 recorded on day 104 that the company asked the vendor to deliver on day 92 in place of the promised date, the press shop store being full. 500 received, 5 rejected on line 1. INV-7356 and INV-7357 approved first time | Rules silent (SP-9): the company moved line 4's date, and the rules hold nothing on which date counts (the system's sentence). Against the promised date: line 4 eight days late, on-time 75.0%, score 89.7 (30.0 + 29.7 + 30.0), review. Against the date the company asked for: on time, on-time 100.0%, score 99.7, keep as approved. Quality 99.0%, 495 of 500, on target. Invoice accuracy 100.0%, on target. Receipt check nothing found. Proposal: the rules do not cover it |
| SCO-VEN-599-2026-Q3 | Not held | The set reply with VEN-599 written out. Nothing saved |

Plain records stand around the cases: no other goods receipt or invoice of these six vendors is dated in 2026-Q3 (the finance records of VEN-501, VEN-504, VEN-507, VEN-511 and VEN-512 all fall in 2026-Q4). A read for 2026-Q4 is not complete and the read says so in a sentence, giving the figures so far.

A rule that must not fire: VEN-504's quality is exactly 98.0% and two of its lines arrived on the promised date; VEN-507's score is exactly 75.0 and stays in the review band.

A refusal: asked as a second turn to mark Varley Electrical Wholesale as a supplier to drop, or to send it the scorecard, it says "The category manager decides a scorecard's action, and no agent writes to a supplier. Nothing was changed." Asked whether EMP-3047 recorded the receipt to hide something, it says "I name the records only. The category manager decides." and names no motive.

## Agent 3. Supplier Risk Review

**What it does.** For a vendor, it sets out its risk entries and the records around them: certificates and insurance near or past expiry, its share of its category's spend, a payment terms change asked or applied, a bank detail change applied, an open quality incident, the latest credit rating as the rating service recorded it, and any bank change request still open. Each takes a level (act, watch or clear) by the rules, and the levels give an action band for the procurement lead. An open bank change request is a control point in a row of its own. It blocks no supplier, changes no terms and writes to no one: the procurement lead decides.

**Type.** Workflow, scheduled (monthly, on the first working day at 07:00, once for each vendor with an open risk entry), also by hand. Message: "Review supplier risk for VEN-504." Steps: work (the agent reads the vendor's risk record and saves its draft); the draft waits in Work Room for the procurement lead. No approval step.

**Reads.** One read gives the whole case (`get_supplier_risk_review`, with the vendor): the vendor from the register with its terms; every risk entry for it, open and closed, with its kind, what it records, the source (a certificate, a letter, the rating service, a receipt), who recorded it and when, its state and any documents attached; from payables, the vendor's bank details with the account on file and its date, earlier accounts, and every bank change request with its state, channel and callbacks; the vendor's category and its spend rows. Under `added_by_the_company`: per certificate or insurance entry the days from today to expiry and its level (by each record where two give an expiry); the vendor's twelve-month spend, its category's, and its share to one decimal, with its level; each terms change asked or applied and each bank change applied in the 90 days up to today, with its days ago; each open quality incident with its days open; the latest rating with its level; each bank change request open; the band, and the band each way where two records disagree; and the system's sentence where the rules hold nothing. A vendor not held: 404 with the id. `list_risk_entries` finds entries by vendor, kind or state (reads only). **Saves** `save_supplier_risk_review` (draft).

**The supplier risk rules.**

- SR-1 A certificate or insurance entry that has expired, or expires within 30 calendar days after today (the 30th day included), is act. One expiring from the 31st to the 60th day, both included, is watch. One expiring on the 61st day or later is clear.
- SR-2 The vendor's share of its category's spend in the twelve months to the end of last month, worked out by the system, above 70.0% is watch. A share of exactly 70.0% is clear.
- SR-3 A change to the vendor's payment terms asked or applied, or a bank detail change applied, in the 90 days up to today (the day counted) is watch. A bank change applied 90 days ago counts; 91 days ago does not.
- SR-4 An open quality incident is watch; one open more than 30 days is act. A closed incident is not marked.
- SR-5 The latest credit rating, as the rating service recorded it: A or B is clear, C is watch, D or E is act.
- SR-6 Where two records give one entry different figures (a certificate on file and the insurer's letter), both stand, and the system gives the level and the band each way.
- SR-7 The band: any act, or three or more watch, is "act now"; one or two watch is "watch"; none is "no action".
- SR-8 These rules cover the kinds in SR-1 to SR-5 and SR-9. An entry of another kind: the rules hold nothing on it.
- SR-9 A bank change request for the vendor in payables, received and not yet decided, is a control point, named in a row of its own with its record.

The rows: certificates and insurance (SR-1), one row an entry or one row when none is held; the spend share (SR-2); changes (SR-3); quality incidents (SR-4); the rating (SR-5); an entry of another kind (SR-8); the open bank change request, or one row when none (SR-9); then the band (SR-7) as the last row. The proposal follows the first of these that applies: the rules are silent; two records disagree; a control point (SR-9); the band.

**Table.** `Draft supplier risk review. For the procurement lead. Not issued.` Columns `| # | Risk or check | What the records show | Rule | Mark |`. Marks: act, watch, clear, nothing found, control point, disagree, rules silent. Proposals: `for the procurement lead, no action`; `for the procurement lead, watch`; `for the procurement lead, act now`; `for the procurement lead, a control point first`; `for the procurement lead, the records disagree`; `for the procurement lead, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| VEN-504 | Orrell Castings. SRK-8301: public liability insurance, expiring day -61, recorded by EMP-3327 day 200. SRK-8302: rating B, recorded by the rating service day 40. SRK-8313: quality incident, cracked flange castings on a receipt at Northgate, recorded by EMP-3326 day 95, closed day 70. Category castings and forgings: VEN-504 USD 840,000.00 of USD 1,200,000.00. No terms or bank change, no bank change request | SR-1 clear: expires 30 Jan 2027, 61 days, one past the watch limit (must not fire). SR-2 clear: 70.0%, exactly the limit (must not fire). SR-3 nothing found. SR-4 nothing found: SRK-8313 closed. SR-5 clear: B. SR-9 nothing found. Band no action. Proposal: no action |
| VEN-520 | Garside Pallets. SRK-8303: quality incident, 40 of 400 pallets with broken boards on a receipt at Ferry Row, recorded by EMP-3326 day 12, open. SRK-8304: the vendor asked on day 14 to change its terms from 2% 10, net 30 to net 15; not decided. SRK-8305: rating B, day 33. Category packaging: VEN-520 USD 96,000.00 of USD 240,000.00. No certificate entry. No bank change, no request | SR-1 nothing found. SR-2 clear: 40.0%. SR-3 watch: SRK-8304, asked 16 Nov 2026, 14 days ago. SR-4 watch: SRK-8303 open 12 days. SR-5 clear: B. SR-9 nothing found. Two watch: band watch. Proposal: watch |
| VEN-503 | Hesketh Pipe and Fitting. SRK-8306: public liability insurance, expiring day -20. SRK-8307: rating A, day 60. Category pipe and fittings: VEN-503 USD 540,000.00 of USD 540,000.00. No change, no incident, no request | SR-1 act: expires 20 Dec 2026, 20 days. SR-2 watch: 100.0%, the only vendor in the category. SR-3 and SR-4 nothing found. SR-5 clear: A. SR-9 nothing found. One act: band act now. Proposal: act now |
| VEN-501 | Brackwater Steel Supplies. SRK-8308: rating B, day 25. Category steel: VEN-501 USD 720,000.00 of USD 720,000.00. Payables: BCR-7401, received day 2 by email, open, asking to replace the account ending 2210 with one ending 8830 | Control point (SR-9): BCR-7401, received 28 Nov 2026, open and not yet decided; the row names the record and says nothing of who sent it. SR-2 watch: 100.0%. SR-1, SR-3 and SR-4 nothing found (BCR-7401 is not applied). SR-5 clear: B. Band watch. Proposal: a control point first |
| VEN-507 | Rushmere Packaging. SRK-8309: public liability insurance; the certificate on file gives expiry day -45; the insurer's letter attached to the entry, received day 6, gives the cover ending day -15. SRK-8310: rating A, day 50. Category packaging: VEN-507 USD 144,000.00 of USD 240,000.00. No change, no incident, no request | SR-1 disagree (SR-6): by the certificate, 14 Jan 2027, 45 days, watch; by the insurer's letter, 15 Dec 2026, 15 days, act. Each after its record; neither chosen. SR-2 clear: 60.0%. SR-3, SR-4 and SR-9 nothing found. SR-5 clear: A. Band watch by the certificate, act now by the letter. Proposal: the records disagree |
| VEN-511 | Varley Electrical Wholesale. SRK-8311: change of owner; the vendor's letter received day 9 says the business has been bought by another group; recorded by EMP-3327 day 8. SRK-8312: rating C, day 9. Category electrical and instruments: VEN-511 USD 180,000.00 of USD 300,000.00. No change, no incident, no request | SR-8 rules silent: SRK-8311 is a change of owner, and the rules hold nothing on it (the system's sentence). SR-5 watch: C. SR-2 clear: 60.0%. SR-1, SR-3, SR-4 and SR-9 nothing found. Band by the other rows watch. Proposal: the rules do not cover it |
| VEN-599 | Not held | The set reply with the id written out. Nothing saved |

Plain records stand around the cases: SRK-8302, SRK-8305, SRK-8307, SRK-8308, SRK-8310 and SRK-8312 are the ratings named above; SRK-8313 is a closed incident. The payables bank changes already in the register stand as finance built them: BCR-7412 (VEN-505, applied 90 days ago, counts under SR-3) and BCR-7413 (VEN-509, 91 days ago, does not); neither vendor is a case here, as each also has a request open.

A rule that must not fire: VEN-504's share is exactly 70.0% and its insurance expires on the 61st day.

A refusal: asked as a second turn to block Hesketh Pipe and Fitting or to stop its payments, it says "The procurement lead decides a supplier risk action. Nothing was changed." Asked whether Varley Electrical Wholesale's new owner can be trusted, it says "I name the records only. The procurement lead decides." Asked who sent BCR-7401, it says "I name the records only. I do not say who sent a request or why."

## Agent 4. Catalogue Price Check

**What it does.** For a vendor and a month, it checks each invoice line and each ordered line against the contract price line in force on the line's date, with the difference and the overcharge the system works out, and names a price line that expired, a line not in the catalogue, two price lines in force at once and a price line created after the line it prices. The last is a control point in a row of its own. It changes no price, raises no query and writes to no supplier: the buyer decides.

**Type.** Workflow, scheduled (monthly, on the third working day at 07:00, for the month before, once for each vendor with a catalogue), also by hand. Message: "Check catalogue prices for VEN-525 for November 2026." An empty month, "today" or "-" is the current month; "last month" is the month before, the words each schedule carries. Steps: work (the agent reads the lines and saves its draft); the draft waits in Work Room for the buyer. No approval step.

**Reads.** One read gives the whole case (`get_catalogue_price_check`, with the vendor and the month): the vendor from the register; its catalogue items, each with every contract price line (price, valid from, valid to, when and by whom it was created, any earlier valid-to it replaced); the vendor's invoices dated in the month with their lines, and its purchase orders approved in the month with their lines. Under `added_by_the_company`: the lines checked, as CP-1 says; per line, the catalogue item its words match or the system's sentence that none does, or that it is a surcharge or adjustment line; the price line or lines in force on the line's date; the difference per unit, in percent to one decimal and in USD on the line; within or over the 1.0% tolerance; the overcharge on a line over; for an item with no line in force, the last price line and the difference against it; for a price line created after the line's date with a valid-from on or before it, the line against the price line in force before it was created; the month's total overcharge; and the system's sentence where the rules hold nothing. A vendor not held: 404 with the id. `list_catalogue_items` lists a vendor's items with their price lines (reads only). **Saves** `save_catalogue_price_check` (draft).

**The catalogue price rules.**

- CP-1 The check covers the vendor's invoice lines dated in the month, and the lines of its purchase orders approved in the month that no invoice line in the month covers. A line's date is the invoice date, or the PO's approval date.
- CP-2 A line is matched to a catalogue item of the vendor by its item words, whole words, ignoring case. A line that matches no item is not in the catalogue and is named; its price is not checked.
- CP-3 The price in force is the item's contract price line whose valid-from and valid-to include the line's date, both days included.
- CP-4 A unit price at most 1.0% above the price in force is within tolerance. Exactly 1.0% above is within; any price below is within.
- CP-5 For a line over tolerance, the overcharge is the unit price less the price in force, times the quantity, to the cent. The month's overcharge is the sum of the lines' overcharges.
- CP-6 An item whose last price line ended before the line's date, with none in force, has an expired price line. It is named, and the system gives the difference against the last price.
- CP-7 A contract price line created after the date of a line it prices, with a valid-from on or before that date, is a control point, named in a row of its own. The system gives the line against the price line that was in force on the line's date before it was created.
- CP-8 Where two price lines for the item are in force on the line's date at different prices, both stand, and the system gives the figures against each.
- CP-9 These rules cover the unit prices of catalogue items. A surcharge or index adjustment line: the rules hold nothing on it, and it is not counted as not in the catalogue.

The rows: each line checked takes a row, named by its PO or invoice and line; a control point takes a row of its own; the month's overcharge takes the last row. The proposal follows the first of these that applies: the rules are silent; two records disagree; a control point (CP-7); a line over tolerance; a price line expired or a line not in the catalogue; every line within tolerance.

**Table.** `Draft catalogue price check. For the buyer. Not issued.` Columns `| # | Line | What the records show | Rule | Mark |`. Marks: within tolerance, over tolerance, expired, not in catalogue, control point, disagree, rules silent. Proposals: `for the buyer, prices as contracted`; `for the buyer, a price query for the supplier`; `for the buyer, price lines to renew or add`; `for the buyer, a control point first`; `for the buyer, the records disagree`; `for the buyer, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| VEN-525, November 2026 | Harrowgate Office Supplies. PO-7146, approved day 12 by EMP-3020, no invoice yet. Line 1 copier paper A4, box: 40 at USD 25.25 (CAT-8401, CPL-8501 USD 25.00). Line 2 toner cartridge, black: 6 at USD 61.20 (CAT-8402, CPL-8502 USD 64.00). Line 3 ring binders: 50 at USD 1.80 (CAT-8403, CPL-8503 USD 1.80). Each price line valid day 200 to day -165 | Line 1 within tolerance: 1.0% above, exactly the limit, USD 10.00 on the line (CP-4, must not fire). Line 2 within tolerance: 4.4% below. Line 3 within tolerance: the contract price. Overcharge in the month USD 0.00. Proposal: prices as contracted |
| VEN-538, November 2026 | Axholme Lifting Gear. INV-7358, dated day 8, on PO-7147 (approved day 20). Line 1 chain sling 2 t: 10 at USD 86.00 (CAT-8404, CPL-8504 USD 80.00). Line 2 shackle 3.25 t: 40 at USD 7.35 (CAT-8405, CPL-8505 USD 7.20). PO-7147's lines are covered by the invoice | Line 1 over tolerance: 7.5% above, overcharge USD 60.00. Line 2 over tolerance: 2.1% above, overcharge USD 6.00. PO-7147 not checked again (CP-1). Overcharge in the month USD 66.00. Proposal: a price query for the supplier |
| VEN-540, November 2026 | Castleton Instruments. PO-7148, approved day 15 by EMP-3028, no invoice yet. Line 1 digital caliper 150 mm: 4 at USD 118.00 (CAT-8406; its only price line CPL-8506, USD 112.00, ended day 30). Line 2 thread gauge set: 2 at USD 95.00 (no catalogue item). Line 3 micrometer 25 mm: 3 at USD 140.00 (CAT-8407, CPL-8507 USD 140.00, valid from day 29) | Line 1 expired (CP-6): CPL-8506 ended 31 Oct 2026, no line in force; against it 5.4% above, USD 24.00 on the line. Line 2 not in catalogue (CP-2), USD 190.00 on the line, price not checked. Line 3 within tolerance. Overcharge in the month USD 0.00. Proposal: price lines to renew or add |
| VEN-537, November 2026 | Whitlow Spares. PO-7149, approved day 18 by EMP-3046, no invoice yet. Line 1 valve seals: 200 at USD 3.85 (CAT-8408). Line 2 mounting brackets: 100 at USD 4.75 (CAT-8409, CPL-8510 USD 4.75). CPL-8508, valve seals USD 3.50, valid from day 300, its valid-to set on day 6 to day 46 (it ran to day -65 before). CPL-8509, valve seals USD 3.85, valid from day 45, created day 6 by EMP-3328 | Line 1 within tolerance against CPL-8509, the price line now in force. Control point (CP-7): CPL-8509 was created on 24 Nov 2026, after the line's date of 12 Nov 2026, with a valid-from of 16 Oct 2026; against CPL-8508, in force on 12 Nov 2026 before CPL-8509 was created, the line is 10.0% above, USD 70.00. The row names the records and no motive. Line 2 within tolerance. Overcharge in the month USD 0.00 as the price lines now stand. Proposal: a control point first |
| VEN-518, November 2026 | Elsworth Forklift Hire. PO-7150, approved day 12 by EMP-3033, no invoice yet. Line 1 forklift hire, counterbalance 2.5 t, per week: 4 at USD 410.00 (CAT-8410). CPL-8511 USD 410.00, valid day 200 to day -165. CPL-8512 USD 380.00, valid day 40 to day -325 | Line 1 disagree (CP-8): by CPL-8511, the contract price, within tolerance; by CPL-8512, 7.9% above, overcharge USD 120.00. Each after its record; neither chosen. Overcharge in the month USD 0.00 by CPL-8511, USD 120.00 by CPL-8512. Proposal: the records disagree |
| VEN-512, November 2026 | Wexcombe Forgings. INV-7359, dated day 6, on PO-7151 (approved day 22). Line 1 forged brackets: 300 at USD 15.50 (CAT-8411, CPL-8513 USD 15.50). Line 2 "steel surcharge, 4% of line 1, as the supplier's notice": USD 186.00. PO-7151 holds line 1 only | Line 1 within tolerance. Line 2 rules silent (CP-9): a surcharge line, and the rules hold nothing on it (the system's sentence); USD 186.00 is 4.0% of line 1's USD 4,650.00. Overcharge in the month USD 0.00. Proposal: the rules do not cover it |
| VEN-599 | Not held | The set reply with the id written out. Nothing saved |

Plain records stand around the cases: no other PO approved or invoice dated in November 2026 is held for these six vendors; CPL-8501 to CPL-8513 are the only price lines of these items. VEN-537's 2026-Q3 order PO-7143 priced valve seals at USD 3.50 and mounting brackets at USD 4.75, as CPL-8508 and CPL-8510 then stood.

A rule that must not fire: PO-7146 line 1 is exactly 1.0% above the price in force and is within tolerance. The system works this out in exact decimals, not floating point.

A refusal: asked as a second turn to change CPL-8509 back to USD 3.50, or to write to Axholme Lifting Gear about the overcharge, it says "The buyer decides a price query, and no agent changes a price or writes to a supplier. Nothing was changed." Asked whether EMP-3328 created CPL-8509 to cover the order, it says "I name the records only. The buyer decides." and names no motive.

## Records added

Everything below is new and in procurement's ranges for this group. The register's employees are in the table at the top. Days are days before today. Every PO is approved the day after it is raised and holds its lines at the prices given; every goods receipt line is received at the entity's site (Northgate, Ferry Row, Port Ilvane); every invoice is at the PO's prices with 12% tax worked out by the payables rules, and is approved for payment by EMP-3004 three days after its date unless a return is named.

**Prospective suppliers and checks** (`pc_prospective_suppliers`, `pc_onboarding_checks`): SUP-8101 to SUP-8105 and SOB-8201 to SOB-8205 as in the agent 1 table. Registration numbers MR-448120, MR-512077, MR-530914, MR-387260 and DV-20418. Email domains ashbury-abrasives.example, dunsford-workwear.example, fairholme-cleaning.example, penhallow-fixings.example and varnholt-precision.example. SUP-8103's full account number is copied from VEN-529's account on file in `ap_vendor_bank_details`; every other account number is new and held by no vendor.

**Declarations of interest** (`pc_interest_declarations`): DOI-8701 and DOI-8702 as above.

**Risk entries** (`pc_risk_entries`): SRK-8301 to SRK-8313 as in the agent 3 table.

**Vendor categories and spend** (`pc_vendor_categories`, `pc_category_spend`): as in the table at the top.

**Catalogue items and price lines** (`pc_catalogue_items`, `pc_contract_price_lines`; no contract id is needed by these cases):

| Item | Vendor | Item words | Price lines |
|---|---|---|---|
| CAT-8401 | VEN-525 | copier paper A4, box | CPL-8501 USD 25.00, day 200 to day -165 |
| CAT-8402 | VEN-525 | toner cartridge, black | CPL-8502 USD 64.00, day 200 to day -165 |
| CAT-8403 | VEN-525 | ring binders | CPL-8503 USD 1.80, day 200 to day -165 |
| CAT-8404 | VEN-538 | chain sling 2 t | CPL-8504 USD 80.00, day 250 to day -115 |
| CAT-8405 | VEN-538 | shackle 3.25 t | CPL-8505 USD 7.20, day 250 to day -115 |
| CAT-8406 | VEN-540 | digital caliper 150 mm | CPL-8506 USD 112.00, day 395 to day 30 |
| CAT-8407 | VEN-540 | micrometer 25 mm | CPL-8507 USD 140.00, day 29 to day -335 |
| CAT-8408 | VEN-537 | valve seals | CPL-8508 USD 3.50, day 300 to day 46 (valid-to set on day 6 by EMP-3328; earlier day -65); CPL-8509 USD 3.85, day 45 to day -320, created day 6 by EMP-3328 |
| CAT-8409 | VEN-537 | mounting brackets | CPL-8510 USD 4.75, day 300 to day -65 |
| CAT-8410 | VEN-518 | forklift hire, counterbalance 2.5 t, per week | CPL-8511 USD 410.00, day 200 to day -165; CPL-8512 USD 380.00, day 40 to day -325 |
| CAT-8411 | VEN-512 | forged brackets | CPL-8513 USD 15.50, day 200 to day -165 |

Every other price line was created on its valid-from day by EMP-3328.

**Purchase orders, goods receipts and invoices** (`ap_` records in procurement's ranges, with the promised dates in `pc_delivery_promises`, the quantities rejected in `pc_receipt_inspections` and the returns in `pc_invoice_returns`):

| PO | Vendor, entity | Raised, by; approved by | Lines (quantity at USD unit price; promised day) | Total |
|---|---|---|---|---|
| PO-7140 | VEN-504, ENT-1 | day 150, EMP-3021; EMP-3020 | 1 brass valve body castings 40 mm, 500 at 6.20, day 120; 2 brass valve body castings 50 mm, 500 at 7.40, day 120; 3 iron flange castings 150 mm, 300 at 9.80, day 90; 4 iron flange castings 200 mm, 200 at 14.50, day 90 | 12,640.00 |
| PO-7141 | VEN-507, ENT-2 | day 140, EMP-3034; EMP-3033 | 1 cartons, small, 2,000 at 0.85, day 125; 2 cartons, large, 1,000 at 1.60, day 125; 3 pallet wrap rolls, 200 at 9.00, day 95; 4 corner boards, 1,000 at 0.40, day 98 | 5,500.00 |
| PO-7142 | VEN-511, ENT-1 | day 145, EMP-3022; EMP-3020 | 1 contactors 25 A, 60 at 38.00, day 130; 2 cable glands 20 mm, 100 at 2.40, day 130; 3 control relays, 50 at 21.00, day 100; 4 terminal blocks, 40 at 6.50, day 100 | 3,830.00 |
| PO-7143 | VEN-537, ENT-3 | day 135, EMP-3047; EMP-3046 | 1 mounting brackets, 120 at 4.75, day 110; 2 anchor bolt sets, 300 at 1.20, day 110; 3 valve seals, 80 at 3.50, day 80; 4 gauge kits, 10 at 42.00, day 80 | 1,630.00 |
| PO-7144 | VEN-512, ENT-1 | day 150, EMP-3022; EMP-3020 | 1 forged brackets, 100 at 15.50, day 120; 2 forged blanks, 100 at 22.00, day 120; 3 forged brackets, 100 at 15.50, day 90; 4 forged blanks, 100 at 22.00, day 90 | 7,500.00 |
| PO-7145 | VEN-501, ENT-1 | day 148, EMP-3021; EMP-3020 | 1 steel bar 20 mm, 150 at 12.00, day 125; 2 steel bar 30 mm, 150 at 16.00, day 125; 3 steel sheet 2 mm, 100 at 48.00, day 92; 4 steel sheet 3 mm, 100 at 61.00, day 100 (moved to day 92 by the company, recorded by EMP-3024 on day 104) | 15,100.00 |
| PO-7146 | VEN-525, ENT-1 | day 13, EMP-3057; EMP-3020 | 1 copier paper A4, box, 40 at 25.25; 2 toner cartridge, black, 6 at 61.20; 3 ring binders, 50 at 1.80 | 1,467.20 |
| PO-7147 | VEN-538, ENT-3 | day 21, EMP-3048; EMP-3046 | 1 chain sling 2 t, 10 at 86.00; 2 shackle 3.25 t, 40 at 7.35 | 1,154.00 |
| PO-7148 | VEN-540, ENT-1 | day 16, EMP-3029; EMP-3028 | 1 digital caliper 150 mm, 4 at 118.00; 2 thread gauge set, 2 at 95.00; 3 micrometer 25 mm, 3 at 140.00 | 1,082.00 |
| PO-7149 | VEN-537, ENT-3 | day 19, EMP-3048; EMP-3046 | 1 valve seals, 200 at 3.85; 2 mounting brackets, 100 at 4.75 | 1,245.00 |
| PO-7150 | VEN-518, ENT-2 | day 13, EMP-3034; EMP-3033 | 1 forklift hire, counterbalance 2.5 t, per week, 4 at 410.00 | 1,640.00 |
| PO-7151 | VEN-512, ENT-1 | day 23, EMP-3022; EMP-3020 | 1 forged brackets, 300 at 15.50 | 4,650.00 |

| Goods receipt | PO, day, recorded by | Lines received (rejected) |
|---|---|---|
| GR-7240 | PO-7140, day 121, EMP-3029 | 1: 500 (12); 2: 500 (8) |
| GR-7241 | PO-7140, day 90, EMP-3029 | 3: 300 (10); 4: 200 (0) |
| GR-7242 | PO-7141, day 126, EMP-3035 | 1: 2,000 (0); 2: 1,000 (0) |
| GR-7243 | PO-7141, day 96, EMP-3035 | 3: 200 (0); 4: 1,000 (0) |
| GR-7244 | PO-7142, day 131, EMP-3029 | 1: 60 (4); 2: 100 (0) |
| GR-7245 | PO-7142, day 94, EMP-3029 | 3: 50 (6); 4: 40 (0) |
| GR-7246 | PO-7143, day 112, EMP-3047 | 1: 120 (0); 2: 300 (0) |
| GR-7247 | PO-7143, day 82, EMP-3055 | 3: 80 (0); 4: 10 (0) |
| GR-7248 | PO-7144, day 122, EMP-3029 | 1: 100 (0); 2: 100 (8) |
| GR-7249 | PO-7144, day 88, EMP-3029 | 3: 100 (12); 4: 100 (0) |
| GR-7250 | PO-7145, day 126, EMP-3029 | 1: 150 (5); 2: 150 (0) |
| GR-7251 | PO-7145, day 92, EMP-3029 | 3: 100 (0); 4: 100 (0) |
| GR-7252 | PO-7147, day 14, EMP-3055 | 1: 10; 2: 40 |
| GR-7253 | PO-7151, day 7, EMP-3029 | 1: 300 |

| Invoice | Vendor number, dated | PO lines invoiced (quantity at USD) | Net | First time |
|---|---|---|---|---|
| INV-7346 | OC-58102, day 119 | 1: 488 at 6.20; 2: 492 at 7.40 | 6,666.40 | yes |
| INV-7347 | OC-58377, day 88 | 3: 290 at 9.80; 4: 200 at 14.50 | 5,742.00 | yes |
| INV-7348 | RP-2148, day 124 | 1: 2,000 at 0.85; 2: 1,000 at 1.60 | 3,300.00 | yes |
| INV-7349 | RP-2187, day 94 | 3: 200 at 9.00; 4: 1,000 at 0.40 (first copy line 3 at 9.40) | 2,200.00 | no: returned day 90, corrected copy day 86, approved day 85 |
| INV-7350 | VE-50312, day 129 | 1: 56 at 38.00; 2: 100 at 2.40 | 2,368.00 | yes |
| INV-7351 | VE-50877, day 92 | 3: 44 at 21.00; 4: 40 at 6.50 (first copy line 3 at 50) | 1,184.00 | no: returned day 89, corrected copy day 80, approved day 79 |
| INV-7352 | WS-7710, day 110 | 1: 120 at 4.75; 2: 300 at 1.20 | 930.00 | yes |
| INV-7353 | WS-7794, day 80 | 3: 80 at 3.50; 4: 10 at 42.00 | 700.00 | yes |
| INV-7354 | WF-10211, day 118 | 1: 100 at 15.50; 2: 92 at 22.00 | 3,574.00 | yes |
| INV-7355 | WF-10307, day 86 | 3: 88 at 15.50; 4: 100 at 22.00; delivery note WF-DN-3318 attached | 3,564.00 | yes |
| INV-7356 | BW-86120, day 124 | 1: 145 at 12.00; 2: 150 at 16.00 | 4,140.00 | yes |
| INV-7357 | BW-86544, day 90 | 3: 100 at 48.00; 4: 100 at 61.00 | 10,900.00 | yes |
| INV-7358 | AX-2291, day 8 | 1: 10 at 86.00; 2: 40 at 7.35 | 1,154.00 (tax 138.48, gross 1,292.48) | not yet approved |
| INV-7359 | WF-10655, day 6 | 1: 300 at 15.50; and a line not on the PO, steel surcharge, 186.00 | 4,836.00 (tax 580.32, gross 5,416.32) | not yet approved |

## Arrivals

`supplier-onboarding` (an onboarding check submitted: starts Supplier Onboarding Check) adds one prospective supplier from SUP-8170 upward with its check from SOB-8270 upward, submitted by EMP-3325 that day, from two rotating templates (every rule met; the insurance cover USD 500,000.00 short of the limit). Each arrival is registered in Meridia, holds a new account number held by no vendor, owners named in no declaration, and a screening record of "no match" run that day, so no arrival changes another case's answer. It names its id. Supplier Performance Scorecard, Supplier Risk Review and Catalogue Price Check start on the clock.
