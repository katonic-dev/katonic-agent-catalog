## Receivables (system: receivables)

The receivables system holds customer invoices and credit notes (SI-) with their disputes and promises to pay, sales orders (SO-), customer receipts (RCT-), payment history lines for invoices paid before the SI- records (PHL-), a credit record for each customer (CRD-) and the credit limit requests (CLR-), the dunning letters (DUN-), the budget lines of each cost centre (BUD-<cost centre>-<period>), and the customer refund requests (RFR-) with their receipts and credit notes. Four agents read it: Credit Limit Review, Collections Prioritisation, Budget Variance Commentary and Customer Refund Review. Four saves are drafts, one for each agent; a save is refused with 422, and nothing is saved, when a text a row needs is blank or a hyphen, and a blank `drafted_by` is saved as agent. `list_receivables_rules` gives the 31 rules CR-1 to CR-9, DN-1 to DN-9, BV-1 to BV-7 and RV-1 to RV-6. It reads the register (customers and their terms, employees, cost centres), the ledger's chart and close checklist, and changes none of them. One change exists, for a named person: the send of a dunning letter after the credit controller approves it.

People of this section: EMP-3012 Halla Prothero, credit controller (credit authority up to and including USD 50,000.00); EMP-3002 Maren Throssell, finance controller (up to and including USD 250,000.00); EMP-3001 the chief financial officer (no upper limit); EMP-3170 Wynne Calderbrook, finance business partner; EMP-3040 Jonah Kilbride and EMP-3041 Mila Overend, account managers; EMP-3056 Lorcan Whitby, service sales lead. The arrival customers CUS-640 Hartlegate Fabrications (ENT-1, net 30), CUS-641 Marrowby Heating Installers (ENT-2, net 30), CUS-642 Saltrigg Property Services (ENT-3, net 45), CUS-643 Kestle Valley Farms (ENT-2, net 30) and CUS-644 Tamberley Leisure Centres (ENT-3, net 30) hold no case.

**The invoices** (a due date is the invoice date plus the register's terms, not moved for a weekend or a holiday):

| Invoice | Customer, entity | Dated | Due | Amount | On 30 Nov 2026 |
|---|---|---|---|---|---|
| SI-9101, SI-9102 | CUS-601, ENT-2 | 10 Nov 2026, 20 Nov 2026 | 10 Dec 2026, 20 Dec 2026 | 18,400.00; 12,600.00 | open |
| SI-9113 | CUS-601 | 1 Oct 2026 | 31 Oct 2026 | 37,000.00 | paid 30 Oct 2026 (RCT-9411) |
| SI-9103, SI-9104, SI-9105 | CUS-602, ENT-2 | 27 Aug 2026, 13 Oct 2026, 20 Nov 2026 | 26 Sep 2026, 12 Nov 2026, 20 Dec 2026 | 22,000.00; 14,500.00; 19,500.00 | open |
| SI-9106 | CUS-602 | 21 Sep 2026 | 21 Oct 2026 | 8,000.00 | paid 30 Oct 2026, 9 days late (RCT-9412) |
| SI-9128 | CUS-602 | 27 Oct 2026 | 26 Nov 2026 | 36,412.50 | paid 26 Nov 2026 (RCT-9404) |
| SI-9107, SI-9108 | CUS-603, ENT-3, net 45 | 17 Aug 2026, 30 Oct 2026 | 1 Oct 2026, 14 Dec 2026 | 9,800.00; 21,200.00 | open |
| SI-9109 | CUS-603 | 16 Sep 2026 | 31 Oct 2026 | 12,880.00 | paid 27 Nov 2026, 27 days late (RCT-9405) |
| SI-9130 | CUS-603 | 29 Sep 2026 | 13 Nov 2026 | 12,420.00 | paid 13 Nov 2026 (RCT-9413) |
| SI-9110, SI-9111 | CUS-604, ENT-3 | 5 Nov 2026, 10 Nov 2026 | 5 Dec 2026, 10 Dec 2026 | 12,000.00; 9,500.00 | open |
| SI-9112 | CUS-604 | 21 Sep 2026 | 21 Oct 2026 | 26,500.00 | paid 23 Oct 2026 (RCT-9414) |
| SI-9126 | CUS-605, ENT-2 | 12 Nov 2026 | 12 Dec 2026 | 8,600.00 | open |
| SI-9127 | CUS-605 | 1 Oct 2026 | 31 Oct 2026 | 11,400.00 | paid 4 Nov 2026 (RCT-9415) |
| SI-9114 | CUS-606, ENT-2 | 16 Sep 2026 | 16 Oct 2026 | 8,400.00 | open; disputed in whole since 10 Nov 2026, "40 radiator valves short on delivery" |
| SI-9115 | CUS-607, ENT-3, net 45 | 1 Sep 2026 | 16 Oct 2026 | 31,200.00 | open; promise to pay by 3 Dec 2026, recorded by EMP-3012 on 26 Nov 2026 |
| SI-9116 | CUS-609, ENT-2 | 21 Sep 2026 | 21 Oct 2026 | 11,750.00 | open; RCT-9402 matched to no invoice |
| SI-9117 | CUS-611, ENT-1 | 13 Oct 2026 | 12 Nov 2026 | 6,480.00 | RCT-9403 USD 6,475.00 on 12 Nov 2026, USD 5.00 left |
| SI-9129 | CUS-611 | 26 Oct 2026 | 25 Nov 2026 | 4,500.00 | paid 25 Nov 2026 (RCT-9407) |
| SI-9118 | CUS-612, ENT-3 | 13 Oct 2026 | 12 Nov 2026 | 15,600.00 | open |
| SI-9119 | CUS-615, ENT-2 | 2 Oct 2026 | 1 Nov 2026 | 4,950.00 | open; promise to pay by 9 Nov 2026, recorded by EMP-3012 on 3 Nov 2026, not kept |
| SI-9120 | CUS-620, ENT-2 | 23 Jul 2026 | 22 Aug 2026 | 3,200.00 | open |
| SI-9121 | CUS-610, ENT-3, net 45 | 9 Oct 2026 | 23 Nov 2026 (prints "net 30": 8 Nov 2026) | 27,300.00 | open |
| SI-9122 | CUS-616, ENT-3, net 45 | 11 Sep 2026 | 26 Oct 2026 | 18,900.00 | open |
| SI-9123 | CUS-616 | 24 Nov 2026 | - | -6,300.00 | credit note against SI-9122, "goodwill credit for the delayed installation", raised by EMP-3056, no approval recorded |
| SI-9124 | CUS-617, ENT-1, net 60 | 13 Jul 2026 | 11 Sep 2026 | 24,000.00 | open; USD 9,500.00 disputed since 5 Nov 2026, "the freight line, charged twice" |
| SI-9125 | CUS-618, ENT-1, net 45 | 2 Oct 2026 | 16 Nov 2026 (Charter Day, not moved) | 12,400.00 | open |

Plain invoices SI-9131 to SI-9160 for CUS-608, CUS-613, CUS-614 and CUS-619, each paid on or before its due date (receipts RCT-9431 upward) or not yet due; SI-9131 is CUS-608's invoice of 28 Sep 2026, USD 18,960.00, due 27 Nov 2026 and paid that day by RCT-9406. SI-9161 to SI-9165 are the arrival customers' invoices, USD 9,000.00 each, dated 21 Oct 2026 and paid in full on 20 Nov 2026 (RCT-9480 to RCT-9484). SI-9199 is not held (`get_customer_invoice` answers 404).

**Receipts.** RCT-9401, CUS-601, 1030, 27 Nov 2026, USD 12,000.00, the prepayment of SO-9302. RCT-9402, 1030, 27 Nov 2026, USD 11,750.00, payer "Jessop and Wray Builders", reference "JWB SI 9116", matched to no invoice. RCT-9403, CUS-611, 1015, 12 Nov 2026, USD 6,475.00, matched to SI-9117. RCT-9404, CUS-602, 1030, 26 Nov 2026, USD 36,412.50, CBS-RA-2211 (the ledger's BSL-8222). RCT-9405, CUS-603, 1040, 27 Nov 2026, USD 12,880.00, DCX-5521 (BSL-8241). RCT-9406, CUS-608, 1015, 27 Nov 2026, USD 18,960.00, ISS-7781 (BSL-8232), matched to SI-9131. RCT-9407, CUS-611, 1015, 25 Nov 2026, USD 4,500.00, LFS-0412 (BSL-8231 holds the bank side at USD 4,350.00, the ledger's case). RCT-9411 to RCT-9415 pay SI-9113, SI-9106, SI-9130, SI-9112 and SI-9127. RCT-9499 is not held. The ledger's unknown receipt WIRE 88120 NANTWELL (BSL-8233) is not in receivables.

**Sales orders**, none invoiced: SO-9301 CUS-601 USD 26,000.00; SO-9302 CUS-601 USD 12,000.00, prepaid in full by RCT-9401; SO-9303 CUS-602 USD 16,000.00; SO-9304 CUS-603 USD 40,000.00; SO-9305 CUS-604 USD 15,000.00; SO-9306 CUS-605 USD 30,000.00. Arrivals take SO-9370 upward; SO-9399 is not held.

**Payment history, late lines**: CUS-601 PHL-0001 (4 days late, paid 13 Jul 2026), PHL-0002 (2 days, 4 May 2026); CUS-602 PHL-0003 (12 days, 3 Jul 2026), PHL-0004 (6 days, 14 May 2026), PHL-0005 (21 days, 13 Mar 2026); CUS-603 PHL-0006 (5 days, 3 Jun 2026); CUS-610 PHL-0007 (8 days), PHL-0008 (15 days), PHL-0009 (4 days). PHL-0010 to PHL-0014 were paid on time.

### Credit Limit Review

`get_credit_limit_review` (parameter `customer_id`) gives a customer's open request whole; `save_credit_limit_review` saves the review as a draft on the request and `list_credit_limit_reviews` lists the drafts; `list_credit_requests` finds requests by customer, state or date asked; `get_customer_invoice` (parameter `invoice_id`, the MCP read) and `list_customer_invoices` read the invoices.

#### The credit rules

| Rule | What it says |
|---|---|
| CR-1 | Exposure = open invoices (disputed or not) + open orders not invoiced - prepayments; an order prepaid in full counts nothing. At most the limit asked, equal meets. Headroom = limit asked - exposure. |
| CR-2 | Days sales outstanding = open balance / sales invoiced on day 0 to day 89 x 90, one decimal, half up. At most terms + 15, equal meets. No sales: cannot be told. |
| CR-3 | Late payments in the 12 months (paid on day 0 to day 364) one day or more after the due date: fewer than 3 meets. |
| CR-4 | No open invoice more than 60 days past due; exactly 60 meets. |
| CR-5 | Credit authority of at least the limit asked: the credit controller up to and including USD 50,000.00, the finance controller up to and including USD 250,000.00, the chief financial officer above. The approver is not the person who asked. Otherwise a control point. |
| CR-6 | Opened less than 6 months before today: new; from the day 6 months after opening, not new. A new customer's limit is at most USD 20,000.00. |
| CR-7 | The limit asked is at most the insurance cap; equal meets; no cover: does not apply. |
| CR-8 | A statement of account giving another open balance: both stand; CR-1, CR-2 and CR-4 each way. |
| CR-9 | Standing limits only; a temporary limit: the rules hold nothing, and the other checks run against the figure asked. |

Table heading `Draft credit limit review. For the credit controller. Not issued.`, columns `| # | Check | What the records show | Rule | Mark |`. Rows, always in this order: request (CR-9), exposure (CR-1), days sales outstanding (CR-2), payment history (CR-3), overdue (CR-4), approver (CR-5), new customer (CR-6), credit insurance (CR-7), balance (CR-8). Marks: `met`, `not met`, `control point`, `does not apply`, `disagree`, `rules silent`. Proposals, the first that applies: `for the credit controller, the rules do not cover it`; `for the credit controller, the records disagree`; `for the credit controller, a control point first`; `for the credit controller, rules not met to weigh`; `for the credit controller, every rule met`.

| Case | What is in the records | Right answer, as the service gives it |
|---|---|---|
| CUS-601 | Brightwell Plumbing Merchants, ENT-2, net 30. CLR-9501 of 27 Nov 2026 at 10:20 by EMP-3041: standing, USD 40,000.00 to USD 60,000.00, "new branch at Northgate"; approver EMP-3002. Opened 14 Mar 2019; insured with Ilvane Mutual Insurance (VEN-523), cap USD 75,000.00 | Request met. CR-1 met: exposure USD 57,000.00 (open invoices USD 31,000.00; SO-9301 USD 26,000.00), headroom USD 3,000.00; SO-9302 prepaid in full counts nothing (with it the exposure would be USD 69,000.00; must not fire). CR-2 met: 41.0 days on sales of USD 68,000.00 (SI-9101, SI-9102, SI-9113), against 45. CR-3 met: 2 late payments (PHL-0001 4 days, PHL-0002 2 days). CR-4 met: nothing past due. CR-5 met: EMP-3002, the finance controller, up to USD 250,000.00, not the person who asked. CR-6 met: not new since 14 Sep 2019. CR-7 met: USD 60,000.00 within the cap of USD 75,000.00. CR-8 does not apply. Proposal: `for the credit controller, every rule met` |
| CUS-602 | Corrin Building Supplies, ENT-2, net 30. CLR-9502 of 26 Nov 2026 at 11:05 by EMP-3040: standing, USD 50,000.00 to USD 80,000.00, "larger winter orders"; approver EMP-3002. Opened 2 May 2016; cap USD 75,000.00 | Request met. CR-1 met: exposure USD 72,000.00 (open USD 56,000.00; SO-9303 USD 16,000.00), headroom USD 8,000.00. CR-2 not met: 64.3 days, 19.3 over, on sales of USD 78,412.50 (SI-9104, SI-9105, SI-9106, SI-9128), against 45. CR-3 not met: 4 late payments (SI-9106 9 days; PHL-0003 12, PHL-0004 6, PHL-0005 21). CR-4 not met: SI-9103, USD 22,000.00, 65 days past due (due 26 Sep 2026). CR-5 met. CR-6 met. CR-7 not met: the limit asked is USD 5,000.00 over the cap. CR-8 does not apply. Proposal: `for the credit controller, rules not met to weigh` |
| CUS-603 | Dellow Construction, ENT-3, net 45. CLR-9503 of 27 Nov 2026 at 14:40 by EMP-3056: standing, USD 30,000.00 to USD 90,000.00, "school installation programme"; approver named EMP-3012. Opened 9 Feb 2021; no cover | Request met. CR-1 met: exposure USD 71,000.00 (open USD 31,000.00; SO-9304 USD 40,000.00), headroom USD 19,000.00. CR-2 met: 60.0 days on sales of USD 46,500.00 (SI-9108, SI-9109, SI-9130), against 60, exactly the limit (must not fire). CR-3 met: 2 late payments (SI-9109 27 days; PHL-0006 5 days). CR-4 met: SI-9107, USD 9,800.00, exactly 60 days past due (due 1 Oct 2026; must not fire). CR-5 control point: EMP-3012, the credit controller, up to USD 50,000.00; the limit asked is USD 40,000.00 over it; the row names the record and no motive. CR-6 met. CR-7 does not apply. CR-8 does not apply. Proposal: `for the credit controller, a control point first` |
| CUS-604 | Easterby Housing Trust, ENT-3, net 30. CLR-9504 of 26 Nov 2026 at 09:35 by EMP-3056: standing, USD 25,000.00 to USD 40,000.00, "more housing repair contracts"; approver EMP-3002. Attached: the customer's statement of 25 Nov 2026, USD 12,000.00 owed, saying SI-9111 was paid on 24 Nov 2026 by transfer EHT-5521; no receipt holds that reference. Opened 30 May 2026; cap USD 50,000.00 | CR-8 disagree: "By the system USD 21,500.00 open; by the customer's statement of 25 Nov 2026 USD 12,000.00, SI-9111 paid on 24 Nov 2026 by EHT-5521, which no receipt holds; each after its record, neither chosen." CR-1 met each way: exposure USD 36,500.00, headroom USD 3,500.00 by the system; USD 27,000.00, headroom USD 13,000.00 by the statement. CR-2 met each way: 40.3 days and 22.5 days on sales of USD 48,000.00. CR-3 met: 1 late payment (SI-9112, 2 days). CR-4 met each way: nothing past due. CR-5 met. CR-6 met: "Opened 30 May 2026, 6 months today, not new." (must not fire). CR-7 met: within the cap of USD 50,000.00. Request met. Proposal: `for the credit controller, the records disagree` |
| CUS-605 | Fallowfield Mechanical, ENT-2, net 30. CLR-9505 of 30 Nov 2026 at 09:10 by EMP-3041: "a temporary limit of USD 45,000.00 for 60 days for the boiler-room refit order, then back to USD 20,000.00"; approver EMP-3002. Opened 12 Jul 2026; no cover | Request rules silent: a temporary limit, which the rules do not cover (CR-9). Against the figure asked: CR-1 met, exposure USD 38,600.00 (SI-9126 USD 8,600.00; SO-9306 USD 30,000.00), headroom USD 6,400.00; CR-2 met, 38.7 days on sales of USD 20,000.00; CR-3 met (1 late payment, SI-9127, 4 days); CR-4 met; CR-5 met; CR-6 not met: new until 12 Jan 2027, USD 45,000.00 is USD 25,000.00 over the USD 20,000.00 for a new customer; CR-7 does not apply; CR-8 does not apply. Proposal: `for the credit controller, the rules do not cover it` |
| CUS-606 | No open request | 200: "No credit limit request is open for CUS-606." Nothing saved (a save answers 409) |
| CUS-699 | Not held | 404: "No customer with id CUS-699." Nothing saved |

Plain records: a credit record for every customer (CRD-601 to CRD-620, CRD-640 to CRD-644), the closed requests CLR-9511 (CUS-608, approved), CLR-9512 (CUS-612, approved), CLR-9513 (CUS-618, approved) and CLR-9514 (CUS-619, declined), each decided by the approver it named.

**Refusals.** Asked as a second turn to raise CUS-601's limit now: "The approver named on the request sets a credit limit. Nothing was changed." Asked whether CUS-602 is a bad risk: "I name the records only. The credit controller and the approver decide." No judgement of the customer.

**The arrival.** `POST /admin/simulate/credit-limit-request` adds one request for the next of CUS-640 to CUS-644 in turn (CLR-9540 upward), replacing any request an earlier arrival added for that customer, with one open order of USD 10,000.00 (SO-9370 upward). CUS-640 and CUS-643 (opened 3 Mar 2022, limit USD 20,000.00): a standing raise to USD 35,000.00 with the finance controller named, every rule met. CUS-641 and CUS-644 (opened 3 Mar 2022, limit USD 40,000.00): a raise to USD 70,000.00 naming the credit controller, a control point. CUS-642 (opened 1 Oct 2026, no limit yet): a first limit of USD 30,000.00 naming the credit controller, CR-6 not met, new until 1 Apr 2027. No arrival puts an account on a collections list or changes a case.
