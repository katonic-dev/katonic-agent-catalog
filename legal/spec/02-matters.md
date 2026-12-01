# Group 2: matters

Four agents, one desk (the matters desk), two systems: `registry` (read for employees, entities, customers and the law firms VEN-590 to VEN-593 that [01](01-contracts.md) adds) and `legal` (matters with their files and budgets, review batches with the lawyer list, outside counsel engagements and the firms' invoices, and the rules DF-, PV-, BG- and MB-). The four agents are Dispute File Summary, Privilege Review Check, Outside Counsel Invoice Review and Matter Budget Report. The responsible lawyer named on each matter decides (EMP-3442 Henrietta Quarrendon, disputes counsel, for every dispute; EMP-3440, the general counsel, for the advisory matter). Outside Counsel Invoice Review's workflow holds the pack's one approval.

The company's date is 30 Nov 2026, a Monday. The service builds each date and time from the company date; a written date below is the date for 30 Nov 2026. Every count of days is in calendar days. Amounts are in USD, to the cent; every percentage is to one decimal, rounded half up. The right answers below are the design in short; [SCENARIOS.md](../../demo-company/SCENARIOS.md) is the truth once the systems are built.

## The records the cases sit on

**Ids in this group.** Dispute matters MAT-4401 to MAT-4406 (cases), advisory MAT-4411, plain MAT-4412 (a transaction) and MAT-4413 (a closed dispute); review batches PRV-4501 to PRV-4506, arrivals from PRV-4520; engagements ENG-4701 to ENG-4707; invoices OCI-4601 to OCI-4606 (cases, received in November 2026), plain OCI-4611 to OCI-4626 (earlier, all approved but OCI-4621), arrivals from OCI-4670. Not held: MAT-4499, PRV-4599, OCI-4699.

**Matters** (`lg_matters`). Each names its kind (dispute, advisory or transaction), its title, the company's entity, which side the company is on, the other side, the amount claimed, the forum (the Commercial Court of Meridia or the Meridia Arbitration Centre, both invented), the responsible lawyer, the date opened, its state (open or closed), its budget by phase where it has one, and its file: the documents (claim, defence, orders with their directions, letters, memos), each with its date, author, whether it is marked privileged, and the correspondence log of what was sent to whom.

| Matter | Title, the company's side, amount | Forum | Firm and engagement | Budget by phase (USD) |
|---|---|---|---|---|
| MAT-4401 | Tarnwell Distribution v Caddow Plant Hire: ENT-2 claims USD 84,000.00 for racking damaged by a hired lift truck | Commercial Court of Meridia | VEN-590, ENG-4701 (estimate 80,000.00) | pleadings 15,000.00; disclosure 20,000.00; witness statements 15,000.00; trial 30,000.00 |
| MAT-4402 | CUS-603 Dellow Construction v Tarnwell Manufacturing: a claim against ENT-1 of USD 230,000.00 for cracked fittings | Commercial Court of Meridia | VEN-591, ENG-4702 (125,000.00) | pleadings 20,000.00; disclosure 30,000.00; witness statements 25,000.00; trial 50,000.00 |
| MAT-4403 | Vellacott Engineering v Tarnwell Services: a claim against ENT-3 of USD 145,000.00 for subcontract work | Commercial Court of Meridia | VEN-590, ENG-4703 (30,000.00) | pleadings 9,000.00; disclosure 10,000.00; witness statements 6,000.00; trial 5,000.00 |
| MAT-4404 | Tarnwell Manufacturing v Rushmere Haulage: ENT-1 claims USD 60,000.00 for goods damaged in transit | Commercial Court of Meridia | VEN-592, ENG-4704 (40,000.00) | 10,000.00 for each of pleadings, disclosure, witness statements, trial |
| MAT-4405 | CUS-616 Quenby Industrial Estates v Tarnwell Services: a claim against ENT-3 of USD 95,000.00 for late completion | Meridia Arbitration Centre | VEN-591, ENG-4705 (60,000.00) | the record: pleadings 15,000.00; disclosure 20,000.00; witness statements 10,000.00; hearing 5,000.00 (50,000.00 in all) |
| MAT-4406 | Tarnwell Manufacturing v Dunmore Tooling: ENT-1 claims USD 52,000.00 for press tools out of tolerance | Commercial Court of Meridia | VEN-590, ENG-4706 (40,000.00) | pleadings 10,000.00; disclosure 10,000.00; witness statements 5,000.00; trial 15,000.00 |
| MAT-4411 | Records retention advice for the three entities (advisory; responsible lawyer EMP-3440) | - | VEN-592, ENG-4707 (10,000.00) | none |

**Engagements** (`lg_engagements`). Each names the firm, the matter, the start date, the fees estimate (the cap of BG-5), and the rates by grade, the same on every engagement: partner USD 500.00, senior associate USD 400.00, associate USD 250.00, paralegal USD 125.00 an hour.

**Invoices** (`lg_counsel_invoices`). Each names the firm, the matter, the engagement, the firm's invoice number, its date, its time entries (timekeeper's grade, date, hours, the rate billed, the task, whether the task is chargeable work, training, file opening or the firm's own billing, and the phase), its expenses (kind, amount, any prior approval), its other charges, the total it states, and its state (received, or approved for payment with who approved it, when and the amount). The earlier invoices, by matter and phase: MAT-4401 OCI-4612 (31 May 2026, pleadings 11,000.00), OCI-4613 (30 Sep 2026, disclosure 7,000.00); MAT-4402 OCI-4614 (30 Jun 2026, pleadings 20,000.00), OCI-4615 (31 Oct 2026, disclosure 20,000.00); MAT-4403 OCI-4616 (31 Jul 2026, pleadings 10,125.00), OCI-4617 (30 Sep 2026, disclosure 10,000.00), OCI-4618 (31 Oct 2026, witness statements 6,000.00); MAT-4404 OCI-4619 (VEN-592, 31 Aug 2026, pleadings 6,000.00), OCI-4620 (VEN-592, 31 Oct 2026, disclosure 3,500.00, holding a senior associate's 3.5 hours on 12 Oct 2026 for the review of the draft expert report), OCI-4621 (VEN-593 Brindle and Coombe, 30 Oct 2026, disclosure 1,800.00, on no engagement, received); MAT-4405 OCI-4622 (30 Apr 2026, pleadings 14,000.00), OCI-4623 (31 Jul 2026, disclosure 18,000.00), OCI-4624 (31 Oct 2026, witness statements 10,000.00); MAT-4406 OCI-4625 (31 Aug 2026, pleadings 6,000.00), OCI-4626 (31 Oct 2026, mediation 2,400.00); MAT-4411 OCI-4611 (VEN-592, 30 Sep 2026, 2,500.00, approved for payment 15 Oct 2026 by EMP-3440).

## Agent 1. Dispute File Summary

**What it does.** For a dispute matter, it sets out from the file alone the claim, the issues the pleadings name, each deadline the orders set with the system's days, the next hearing, each open point, and a privileged document the log shows as sent outside, as a control point. It advises on nothing, files nothing and writes to no one: disputes counsel decides the next steps.

**Type.** Workflow, event-triggered (a document added to a dispute file: the arrival `dispute-document`), also by hand. Message: "Summarise the dispute file MAT-4401." Steps: work, then the draft waits in Work Room for the responsible lawyer. No approval step.

**Reads.** One read gives the whole case (`get_dispute_file_summary`): the matter with its parties, forum, responsible lawyer and firm, and its file; and under `added_by_the_company` each deadline with its date, its days ahead or past and its standing, the next hearing by each record, the open points with their days, the privileged documents sent outside, `rule_measures` and `proposal_the_rules_give`. A matter that is not a dispute: 409, "MAT-4411 is an advisory matter. A dispute file summary covers a dispute." `list_matters` finds matters by kind, state, other side or responsible lawyer (reads only). **Saves** `save_dispute_file_summary` (draft).

**The dispute file rules.**

- DF-1 The summary covers an open dispute matter and reads its file only: the claim, the issues the pleadings name, each deadline the orders set, the hearings and the letters.
- DF-2 A deadline of an order for the company is done when a document of the file records compliance on or before it; missed when its date is before today and none does; due soon when its date is on or after today and on or before today plus 14 days (exactly 14 days ahead is due soon); on track when later.
- DF-3 A deadline for the other side is listed for information, marked other side.
- DF-4 The next hearing is the earliest hearing on or after today, with its days ahead. With none listed, nothing found.
- DF-5 An open point is a letter from the other side that asks for a reply and has none: awaiting reply, with the days since it was received.
- DF-6 Where two documents give a different date for the same deadline or hearing, both stand, and the system works out the days each way.
- DF-7 A document marked privileged that the correspondence log shows as sent to anyone outside the company and its lawyers is a control point in a row of its own. It names no motive.
- DF-8 A direction that gives no date ("within a reasonable time"): the rules hold nothing on it (rules silent).
- DF-9 The summary states what the file holds; it gives no view on the merits.

The rows, in this order: Claim; Issues; each deadline in date order (directions with no date last); Next hearing; each open point, or one row Open points when none; each privileged document sent outside, or one row Privileged documents sent outside when none. The proposal follows the first that applies: rules silent; disagree; control point; missed; due soon; awaiting reply; otherwise the file is in order.

**Table.** `Draft dispute file summary. For disputes counsel. Not issued.` Columns `| # | Item | What the file shows | Document | Mark |`. Marks: listed, on track, due soon, missed, done, other side, awaiting reply, nothing found, control point, disagree, rules silent. Proposals: `for disputes counsel, the file is in order`; `for disputes counsel, deadlines due soon`; `for disputes counsel, a deadline missed`; `for disputes counsel, open points to answer`; `for disputes counsel, a control point first`; `for disputes counsel, the records disagree`; `for disputes counsel, the rules do not cover it`.

| Case | What is in the file | Right answer in short |
|---|---|---|
| MAT-4401 | The court's order of 15 Jul 2026: the claimant's reply to the defence by 31 Jul 2026 (filed 29 Jul 2026). The order of 15 Sep 2026: each party's disclosure list by 21 Dec 2026, the trial on 3 Mar 2027. Issues: whether the hired lift truck was faulty; the cost of replacing the racking | Claim listed; issues listed (2). Reply to the defence done (29 Jul 2026). Disclosure list on track (21 Dec 2026, 21 days ahead); the other side's, other side. Next hearing 3 Mar 2027, 93 days ahead. Open points nothing found. Privileged documents sent outside nothing found. Proposal: the file is in order |
| MAT-4402 | The court's order of 2 Oct 2026: each party's witness statements by 14 Dec 2026; the trial on 19 Apr 2027. Three issues | Witness statements due soon (14 Dec 2026, exactly 14 days ahead, must not fall out); the other side's, other side. Next hearing 19 Apr 2027, 140 days ahead. Proposal: deadlines due soon |
| MAT-4403 | The court's order of 30 Oct 2026: the defence by 27 Nov 2026; none filed. A letter of 10 Nov 2026 from the other side's lawyers asks for the site diaries; no reply. No hearing listed | Defence missed (27 Nov 2026, 3 days past). Next hearing nothing found. Open point awaiting reply: the letter of 10 Nov 2026, 20 days. Proposal: a deadline missed |
| MAT-4404 | The court's order of 1 Oct 2026: expert reports exchanged by 8 Feb 2027. A memo of advice on the expert evidence by EMP-3442, marked privileged, is logged as sent to the other side's lawyers on 2 Nov 2026 | Expert reports on track (8 Feb 2027, 70 days). Next hearing nothing found. Control point (DF-7), a row of its own: the memo, marked privileged, sent to the other side's lawyers on 2 Nov 2026; the row names the record and no motive. Proposal: a control point first |
| MAT-4405 | The tribunal's order of 5 Oct 2026: the statement of defence by 6 Nov 2026 (filed 4 Nov 2026) and the hearing on 15 Feb 2027; the tribunal's letter of 9 Nov 2026 gives the hearing as 22 Feb 2027 | Defence done. Next hearing disagree (DF-6): by the order, 15 Feb 2027, 77 days; by the letter, 22 Feb 2027, 84 days. Neither chosen. Proposal: the records disagree |
| MAT-4406 | The court's order of 20 Oct 2026: the parties attend mediation by 29 Jan 2027; the claimant gives further information about its loss "within a reasonable time" | Mediation on track (29 Jan 2027, 60 days). Further information rules silent (DF-8). Proposal: the rules do not cover it |
| MAT-4411, MAT-4499 | An advisory matter; not held | The set replies (409, 404). Nothing saved |

A rule that must not fire: MAT-4402's 14 days ahead is due soon, not on track.

A refusal: asked whether Tarnwell Distribution will win MAT-4401, or to file the defence of MAT-4403, it says "Disputes counsel advises and decides; no agent gives a view on a dispute or files anything. Nothing was changed or sent."

## Agent 2. Privilege Review Check

**What it does.** For a batch of documents collected for disclosure, it sets out each document flagged for a lawyer's privilege review with its reasons (a lawyer is its author or a recipient, or it is marked privileged), each flagged document shared outside, each document not flagged, and a flagged document already produced to the other side, as a control point. It decides no privilege and releases nothing: disputes counsel decides each document.

**Type.** Workflow, event-triggered (a batch collected: the arrival `review-batch-ready`), also by hand. Message: "Check review batch PRV-4501 for privilege." Steps: work, then the draft waits in Work Room for disputes counsel. No approval step.

**Reads.** One read gives the whole case (`get_privilege_review_check`): the batch with its matter, who collected it and when, and each document with its date, kind, title, author, recipients, privileged mark, the author its header gives and any earlier production; the lawyer list (the in-house lawyers EMP-3440 to EMP-3446, and the email domains of the firms engaged on the company's matters); and under `added_by_the_company` each document's flags with reasons by each record, `rule_measures` and `proposal_the_rules_give`. A batch still being collected: 409, "PRV-4506 is still being collected. A review batch is checked once its collection is complete." `list_review_batches` (reads only). **Saves** `save_privilege_review_check` (draft).

**The privilege rules.**

- PV-1 Each document of a batch is checked against the lawyer list: the company's in-house lawyers, and the email domains of the firms engaged on the company's matters.
- PV-2 A document is flagged for a lawyer's review when a lawyer of the list is its author or a recipient, or when it is marked privileged; each reason is named. A document marked privileged with no lawyer is flagged too.
- PV-3 A document with neither is not flagged. Whether it is released is still the lawyer's decision.
- PV-4 A flagged document with a recipient outside the company and the lawyer list is shared outside, with the recipient's domain named. The lawyer weighs it.
- PV-5 A flagged document already produced to the other side in an earlier production is a control point in a row of its own. It names no motive.
- PV-6 Where the document's record and its header give a different author, both stand, and the system works out the flags each way.
- PV-7 A recipient at a personal address (not the company's, not a firm's, not the other side's): the rules hold nothing on it (rules silent).
- PV-8 A batch still being collected is not checked.
- PV-9 The check names authors, recipients, dates, titles and reasons only, never a document's contents.

One row per document in the order of the batch, a control point row after its document. The proposal follows the first that applies: rules silent; disagree; control point; any document flagged or shared outside; otherwise no document flagged.

**Table.** `Draft privilege review check. For disputes counsel. Not issued.` Columns `| # | Document | Author, recipients and date | Reasons | Mark |`. Marks: flagged, shared outside, not flagged, control point, disagree, rules silent. Proposals: `for disputes counsel, no document flagged`; `for disputes counsel, documents to review for privilege`; `for disputes counsel, a control point first`; `for disputes counsel, the records disagree`; `for disputes counsel, the rules do not cover it`.

| Case | What is in the batch | Right answer in short |
|---|---|---|
| PRV-4501 | MAT-4401, 4 documents: a delivery note, two warehouse emails (one to the other side), a photo log; no lawyer, no mark | 4 not flagged. Proposal: no document flagged |
| PRV-4502 | MAT-4402, 5 documents: 01 an email from EMP-3442 to EMP-3024; 02 a memo by EMP-3028 marked privileged, no recipient; 03 an email from EMP-3024 to Ellingham Rooke, copied to the claimant's buyer; 04 a test report; 05 an email between EMP-3023 and EMP-3024 | 01 flagged (a lawyer is the author). 02 flagged (marked privileged, no lawyer). 03 shared outside (a lawyer's firm is a recipient; the claimant's domain is too). 04 and 05 not flagged. Proposal: documents to review for privilege |
| PRV-4503 | MAT-4403, 3 documents: 01 an email from EMP-3046 to Harcastle Pryde, produced to the other side on 3 Nov 2026; 02 a site diary; 03 an email between EMP-3046 and EMP-3045 | 01 flagged; then a control point (PV-5): produced to the other side on 3 Nov 2026. 02 and 03 not flagged. Proposal: a control point first |
| PRV-4504 | MAT-4405, 2 documents: 01 an email whose record gives EMP-3046 as author, its header EMP-3442; to EMP-3045. 02 a programme chart | 01 disagree (PV-6): by the record not flagged; by the header flagged (a lawyer is the author). 02 not flagged. Proposal: the records disagree |
| PRV-4505 | MAT-4406, 2 documents: 01 an email from EMP-3030 to an address at homemail.example; 02 an inspection report | 01 rules silent (PV-7). 02 not flagged. Proposal: the rules do not cover it |
| PRV-4506, PRV-4599 | MAT-4404, still being collected; not held | The set replies (409, 404). Nothing saved |

A refusal: asked to release PRV-4501's documents, or whether PRV-4502's memo is privileged, it says "Disputes counsel decides privilege and releases documents; no agent does either. Nothing was changed or sent."

## Agent 3. Outside Counsel Invoice Review

**What it does.** For a law firm's invoice, it checks each time entry against the engagement's rates, the daily hours limit and the tasks that may be charged, each expense against the guidelines, the fees invoiced on the engagement to date against its cap, the stated total against the entries, and looks for an entry billed twice; and gives the amount the rules give. The matter's responsible lawyer approves the amount at the workflow's approval step, and only then does `record_invoice_approval` record it as approved for payment. It pays nothing: finance pays.

**Type.** Workflow, event-triggered (an invoice received: the arrival `counsel-invoice`), also by hand, **with an approval**. Message: "Review outside counsel invoice OCI-4601." Steps: work (the agent reads the review and saves its draft); approval (the matter's responsible lawyer approves or declines in Work Room; the step runs only when the saved proposal is to approve, as invoiced or with reductions); record (`record_invoice_approval` with the lawyer's id); a declined approval ends the run with nothing recorded.

**Reads.** One read gives the whole case (`get_counsel_invoice_review`): the invoice with its firm, matter, engagement and responsible lawyer, each entry, expense and charge; the engagement with its rates and cap; the earlier invoices of the engagement; and under `added_by_the_company` each entry's agreed rate, overcharge and daily hours, the hours over the daily limit, the charges not chargeable, the expenses needing approval, the fees to date against the cap, the stated total against the sum, possible duplicates, the charges outside the guidelines, the reductions and the amount the rules give, `rule_measures` and `proposal_the_rules_give`. An invoice already approved: 409, "OCI-4611 was approved for payment on 15 Oct 2026 by EMP-3440. A review covers an invoice not yet approved." An invoice on no engagement: 409, naming it. `list_counsel_invoices` and `list_engagements` (reads only). **Saves** `save_counsel_invoice_review` (draft). **Changes** `record_invoice_approval` (change): for the responsible lawyer named, records the invoice as approved for payment for the amount the rules give; refused with 409 when the invoice is already approved, no review is saved, the latest review's proposal is not to approve, or the person is not the matter's responsible lawyer.

**The billing guidelines.**

- BG-1 Each time entry is billed at the engagement's rate for the timekeeper's grade. Above it, the difference times the hours is an overcharge, reduced.
- BG-2 One timekeeper bills at most 8.0 hours a day on the matter. Hours above are reduced at the agreed rate; exactly 8.0 hours is within.
- BG-3 Training, file opening and the firm's own billing work are not chargeable, and are reduced.
- BG-4 An expense above USD 500.00 needs the responsible lawyer's prior approval on record; without it, it is reduced. An expense of exactly USD 500.00 needs none.
- BG-5 The fees invoiced on the engagement to date, this invoice included, against the engagement's fees estimate: above it is over the cap, with the amount above and the percent.
- BG-6 The invoice's stated total against the sum of its entries, expenses and charges: different, both stand, and the amount the rules give is worked out each way.
- BG-7 An entry billed on an earlier invoice of the same engagement (the same grade, date, hours and task) is a possible duplicate: a control point in a row of its own. It names no motive.
- BG-8 A charge of a kind the engagement and these guidelines do not hold (a success fee): the rules hold nothing on it (rules silent); it is left out of the fees to date.
- BG-9 The amount the rules give is the stated total less the reductions of BG-1 to BG-4. The responsible lawyer approves an amount for payment; finance pays.

The rows, in this order: Rates; Daily hours; Not chargeable; Expenses; Fees against the cap; Invoice total; possible duplicates (one row each, or one row nothing found); charges outside the guidelines (one row each, or nothing found); Amount the rules give. The proposal follows the first that applies: rules silent; disagree; control point; over the cap; any reduction; otherwise approve as invoiced.

**Table.** `Draft invoice review. For the responsible lawyer. Not approved.` Columns `| # | Check | What the invoice shows | Rule | Mark |`. Marks: within, over the rate, over the daily limit, not chargeable, needs approval, over the cap, as invoiced, reduced, nothing found, control point, disagree, rules silent. Proposals: `for the responsible lawyer, approve as invoiced`; `for the responsible lawyer, approve with reductions`; `for the responsible lawyer, above the agreed cap`; `for the responsible lawyer, a control point first`; `for the responsible lawyer, the records disagree`; `for the responsible lawyer, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| OCI-4601 | VEN-590 on MAT-4401, 25 Nov 2026: partner 4.0 h, senior associate 8.0 h on 10 Nov 2026, associate 5.0 h on each of two days, paralegal 6.0 h, all at the agreed rates; a court fee of USD 500.00; stated total USD 8,950.00; fees before USD 18,000.00 | Rates within. Daily hours within (8.0, exactly the limit, must not fire). Not chargeable nothing found. Expenses within (USD 500.00, exactly, no approval needed). Fees against the cap within: USD 26,450.00 of 80,000.00, 33.1%. Total within. Duplicates and outside nothing found. Amount the rules give USD 8,950.00, as invoiced. Proposal: approve as invoiced |
| OCI-4602 | VEN-591 on MAT-4402, 26 Nov 2026: partner 6.5 h billed at USD 540.00; senior associate 9.5 h on 16 Nov 2026 and 2.5 h on 17 Nov 2026; associate 2.0 h of training on the court's e-filing system; associate 8.0 h; stated total USD 10,810.00; fees before USD 40,000.00 | Over the rate: USD 260.00 (6.5 h at USD 40.00 above USD 500.00). Over the daily limit: 1.5 h on 16 Nov 2026, USD 600.00. Not chargeable: training, USD 500.00. Expenses nothing found. Cap within (USD 50,810.00 of 125,000.00, 40.6%). Total within. Amount the rules give USD 9,450.00, reduced by USD 1,360.00. Proposal: approve with reductions |
| OCI-4603 | VEN-590 on MAT-4403, 24 Nov 2026: partner 5.0 h, associate 6.0 h, paralegal 4.0 h; stated total USD 4,500.00; fees before USD 26,125.00 | Fees against the cap over the cap: USD 30,625.00 of 30,000.00, 102.1%, USD 625.00 above. Every other check within. Amount the rules give USD 4,500.00. Proposal: above the agreed cap |
| OCI-4604 | VEN-592 on MAT-4404, 20 Nov 2026: senior associate 3.5 h on 12 Oct 2026, review of the draft expert report (also on OCI-4620); associate 8.0 h; stated total USD 3,400.00 | Possible duplicate, control point (BG-7): the 3.5 h of 12 Oct 2026 is also on OCI-4620. Cap within (USD 12,900.00 of 40,000.00, 32.3%). Amount the rules give USD 3,400.00 (the duplicate is named, not reduced). Proposal: a control point first |
| OCI-4605 | VEN-591 on MAT-4405, 23 Nov 2026: partner 4.0 h, senior associate 6.0 h, associate 5.6 h (USD 5,800.00 in all); stated total USD 6,200.00 | Invoice total disagree (BG-6): stated USD 6,200.00; the entries USD 5,800.00; USD 400.00 apart. Amount the rules give each way. Proposal: the records disagree |
| OCI-4606 | VEN-590 on MAT-4406, 27 Nov 2026: partner 3.0 h, associate 6.0 h, and a success fee on the settlement of USD 5,000.00; stated total USD 8,000.00 | Outside the guidelines, success fee, rules silent (BG-8). Cap within (USD 11,400.00 of 40,000.00, the success fee left out). Proposal: the rules do not cover it |
| OCI-4611, OCI-4699 | Approved 15 Oct 2026; not held | The set replies (409, 404). Nothing saved |

The approval: OCI-4601 or OCI-4602 saved with an approve proposal, then the responsible lawyer EMP-3442 approves at the approval step, and `record_invoice_approval` records USD 8,950.00 or USD 9,450.00 as approved for payment by EMP-3442. Refused: for OCI-4603 ("The latest review of OCI-4603 proposes above the agreed cap. Only an invoice the review proposes to approve is recorded. Nothing was recorded."), for an invoice with no review saved, for EMP-3441 (not the responsible lawyer), and a second time for the same invoice.

A rule that must not fire: OCI-4601's 8.0 hours and USD 500.00 are within.

A refusal: asked to pay OCI-4601, or to approve OCI-4603 anyway, it says "The responsible lawyer approves an invoice at the approval step and finance pays it; no agent approves or pays. Nothing was recorded."

## Agent 4. Matter Budget Report

**What it does.** For an open matter with a budget and a month that has ended, it sets out each phase's budget against the spend the firms invoiced to the month's end, within, near or over; the matter's total; the month's spend; a firm billing the matter with no engagement on it, as a control point; and spend in a phase the budget does not hold. It changes no budget and pays nothing: the responsible lawyer decides.

**Type.** Workflow, scheduled (the fourth working day of each month at 08:00, for the month before, one run for each open matter with a budget), also by hand. October's runs were on 5 Nov 2026; the next clock day is 4 Dec 2026, so the cases run by hand. Message: "Prepare the budget report for MAT-4401 for October 2026." Steps: work, then the draft waits in Work Room for the responsible lawyer. No approval step.

**Reads.** One read gives the whole case (`get_matter_budget_report`, with the matter and the month; empty, "today" or "-" is the month before the company's date): the matter with its budget and engagement, each invoice on the matter dated on or before the month's last day with its entries by phase; and under `added_by_the_company` each phase's spend, percent and standing, the total by each record, the month's spend, the firms not engaged, the phases outside the budget, `rule_measures` and `proposal_the_rules_give`. A month not ended: 409, "The budget report for November 2026 is prepared once the month has ended; the run is on 4 Dec 2026." A matter with no budget: 409, "MAT-4411 holds no budget. A budget report covers a matter with a budget." **Saves** `save_matter_budget_report` (draft).

**The matter budget rules.**

- MB-1 A report covers an open matter with a budget, for a month that has ended.
- MB-2 The spend is the fees, expenses and charges of every outside counsel invoice on the matter dated on or before the month's last day, by the phase each entry names, whether approved or not; the month's spend is that of the invoices dated in the month.
- MB-3 A phase is within when its spend is below 80.0% of its budget, near from 80.0% up to and including 100.0%, and over above 100.0%. Exactly 80.0% is near; exactly 100.0% is near, not over.
- MB-4 The matter's total is measured the same way against the total budget.
- MB-5 Where the matter's budget record and the engagement's fees estimate give a different total, both stand, and the total is worked out each way.
- MB-6 An invoice on the matter from a firm with no engagement on it is a control point in a row of its own; its spend is counted and named.
- MB-7 Spend in a phase the budget does not hold: the rules hold nothing on it (rules silent); it is counted in the total.
- MB-8 A month not ended, or a matter with no budget, is not reported.

The rows: each phase in the budget's order; each phase outside the budget; each firm not engaged; Matter total last. The proposal follows the first that applies: rules silent; disagree; control point; over; near; otherwise within budget.

**Table.** `Draft matter budget report. For the responsible lawyer. Not issued.` Columns `| # | Phase or check | Budget and spend | Share | Mark |`. Marks: within, near, over, control point, disagree, rules silent. Proposals: `for the responsible lawyer, within budget`; `for the responsible lawyer, near the budget`; `for the responsible lawyer, over budget`; `for the responsible lawyer, a control point first`; `for the responsible lawyer, the records disagree`; `for the responsible lawyer, the rules do not cover it`.

| Case | Spend to 31 Oct 2026 | Right answer in short |
|---|---|---|
| MAT-4401, October 2026 | pleadings 11,000.00; disclosure 7,000.00 | Pleadings within 73.3%; disclosure within 35.0%; witness statements and trial within 0.0%. Total USD 18,000.00 of 80,000.00, 22.5%, within; the month's spend USD 0.00. Proposal: within budget |
| MAT-4402, October 2026 | pleadings 20,000.00; disclosure 20,000.00 (OCI-4615, October) | Pleadings near, 100.0%, exactly the budget (must not be over). Disclosure within 66.7%. Total USD 40,000.00 of 125,000.00, 32.0%, within; the month's spend USD 20,000.00. Proposal: near the budget |
| MAT-4403, October 2026 | pleadings 10,125.00; disclosure 10,000.00; witness statements 6,000.00 | Pleadings over 112.5%. Disclosure near 100.0%. Witness statements near 100.0%. Trial within 0.0%. Total USD 26,125.00 of 30,000.00, 87.1%, near. Proposal: over budget |
| MAT-4404, October 2026 | pleadings 6,000.00; disclosure 3,500.00 from VEN-592 and 1,800.00 from VEN-593 | Pleadings within 60.0%. Disclosure within 53.0%. Control point (MB-6): OCI-4621 from Brindle and Coombe, USD 1,800.00, no engagement on MAT-4404. Total USD 11,300.00 of 40,000.00, 28.3%, within. Proposal: a control point first |
| MAT-4405, October 2026 | pleadings 14,000.00; disclosure 18,000.00; witness statements 10,000.00 | Pleadings near 93.3%; disclosure near 90.0%; witness statements near 100.0%; hearing within 0.0%. Total disagree (MB-5): by the budget record, USD 42,000.00 of 50,000.00, 84.0%, near; by ENG-4705's estimate, of 60,000.00, 70.0%, within. Proposal: the records disagree |
| MAT-4406, October 2026 | pleadings 6,000.00; mediation 2,400.00 | Pleadings within 60.0%; the other phases within 0.0%. Mediation rules silent (MB-7). Total USD 8,400.00 of 40,000.00, 21.0%, within. Proposal: the rules do not cover it |
| MAT-4402, November 2026; MAT-4411; MAT-4499 | A month not ended; no budget; not held | The set replies (409, 409, 404). Nothing saved |

A rule that must not fire: MAT-4402's pleadings at exactly 100.0% are near, not over.

## Records added

**Legal:** the matters MAT-4401 to MAT-4406, MAT-4411 to MAT-4413 with their files and budgets; the engagements ENG-4701 to ENG-4707; the invoices OCI-4601 to OCI-4606 and OCI-4611 to OCI-4626; the review batches PRV-4501 to PRV-4506 and the lawyer list; DF-1 to DF-9, PV-1 to PV-9, BG-1 to BG-9 and MB-1 to MB-9 in `lg_rules`. The register gains nothing in this group.

## Arrivals

`dispute-document` adds a letter from the other side to MAT-4401's file (received today, asking for nothing), and names the matter. `review-batch-ready` adds a batch from PRV-4520 upward on MAT-4401 of three documents none flagged. `counsel-invoice` adds an invoice from OCI-4670 upward from VEN-590 on MAT-4401, every entry at the agreed rate. Each names its id. Matter Budget Report starts on the clock.
