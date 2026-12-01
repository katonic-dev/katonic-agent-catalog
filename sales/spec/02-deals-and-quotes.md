# Group 2: deals and quotes

Four agents, one desk (the deal desk), two systems: `registry` (employees and their titles, customers with their terms) and `sales` (opportunities with their stage history and product lines, quotes with their lines and the quote documents sent, the products and the price book, the discount matrix, deal approvals, order forms with the scanned form and the e-signature record, the account's contacts and signatories, and the rules RC-, QC-, DA- and OFC-). The four agents are Record Check, Quote Check, Deal Approval Pack and Order Form Check. All four are workflow agents. Deal Approval Pack holds the pack's one approval: the approver the discount matrix names approves the deal before `record_deal_approval` records it.

The company's date is 30 Nov 2026. Days count back from it as in [01](01-leads-and-accounts.md). Amounts are in USD to the cent; every percentage is to one decimal, rounded half up, worked out in exact decimals.

## The records the cases sit on

**Ids in this group.** Opportunities OPP-1501 to OPP-1505 (record check) and OPP-1511 to OPP-1515 (approval packs); quotes QUO-1801 to QUO-1806 (quote check), QUO-1811 to QUO-1815 (behind the packs), QUO-1821 (behind OPP-1504), QUO-1831 to QUO-1835 (accepted, behind the order forms); order forms ORF-1901 to ORF-1905; accounts ACC-1231 to ACC-1255. Arrivals take ids from 70 upward.

**The price book** (in force on day 0; cost is the company's own cost of the item).

| Product | Item | List price | Cost |
|---|---|---|---|
| PRD-1701 | Press-fit elbow 22 mm, box of 50 | USD 64.00 | USD 38.00 |
| PRD-1702 | Press-fit tee 22 mm, box of 50 | USD 78.00 from day 15 (USD 74.00 before) | USD 46.80 |
| PRD-1703 | Isolation valve 22 mm | USD 21.50 | USD 12.90 |
| PRD-1704 | Heavy wall bracket, box of 20 | USD 42.00 | USD 23.10 |
| PRD-1705 | Pipe support channel 3 m | USD 18.00 | USD 11.70 |
| PRD-1706 | Installation, a day of a two-person crew (service) | USD 960.00 | USD 610.00 |
| PRD-1707 | Planned maintenance, one site a year (service) | USD 2,400.00 | USD 1,450.00 |
| PRD-1708 | Commissioning visit (service) | USD 420.00 | USD 260.00 |
| PRD-1709 | Legacy valve 15 mm, discontinued from day 30 | USD 16.00 | USD 9.10 |

**The discount matrix.** The discount is the list total less the quote's total, over the list total. Up to and including 5.0%: no approval. Above 5.0% up to and including 10.0%: the deal desk manager (EMP-3356). Above 10.0% up to and including 20.0%: the sales director (EMP-3039). Above 20.0%: the managing director of Tarnwell Distribution (EMP-3032). The margin floor is 30.0% of the quote's total; exactly 30.0% is met.

## Agent 1. Record Check

**What it does.** For an opportunity, it sets out whether the fields its stage needs are held, the close date, the amount against the product lines, the stage history, the next step, the owner and how often the close date moved. It changes no record: the sales operations manager decides, and the owner completes the record.

**Type.** Workflow, event-triggered (an opportunity changed), also by hand. Message: "Check opportunity OPP-1501." No approval step.

**Reads.** `get_record_check`: the opportunity with its account, owner, stage, amount, close date, product lines, stage history, next step, contacts with their roles, the close date's history and the latest sent quote; under `added_by_the_company` the measures and the proposal. **Saves** `save_record_check` (draft).

**The record rules.**

- RC-1 Each stage needs its fields. Qualify: the account, a primary contact, the lead source. Propose: those, the amount, the close date and at least one product line. Negotiate: those, a quote sent, a contact with the role decision maker and a next step with its date.
- RC-2 The close date is not before the company's date. A close date of today is not past.
- RC-3 The amount equals the total of the product lines.
- RC-4 The stages run in order: qualify, propose, negotiate, then closed won or closed lost. A stage skipped is not met.
- RC-5 At negotiate, the next step's date is on or after the company's date.
- RC-6 The owner is an employee of the sales department (DEP-20) or of service planning (DEP-24).
- RC-7 A close date moved later three or more times in the 90 days up to the company's date is a control point, named in a row of its own with each move.
- RC-8 Where the opportunity's amount and the latest sent quote's total differ, both stand.
- RC-9 A stage the stage table does not hold: the rules hold nothing on its fields.

The rows: stage fields, close date, amount, stage history, next step, owner, close date moves. **Table.** `Draft record check. For the sales operations manager. Not issued.` Columns `| # | Check | What the records show | Rule | Mark |`. Marks: met, not met, nothing found, does not apply, control point, disagree, rules silent. Proposals: `for the sales operations manager, the record is complete`; `back to the owner, fields to complete`; `for the sales operations manager, a control point first`; `for the sales operations manager, the records disagree`; `for the sales operations manager, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| OPP-1501 | Kettleby Homes (ACC-1231), owner EMP-3352, negotiate, close date day 0, USD 4,655.00 from two lines, QUO-1801 sent, decision maker CON-1331, next step day -3 | Every row met; the close date is today, not past (RC-2, must not fire). Close date moves nothing found. Proposal: the record is complete |
| OPP-1502 | Bramhope Developments (ACC-1233), owner EMP-3041, propose, USD 12,000.00, no product line, close date day 5 | Stage fields not met (no product line); close date not met (25 Nov 2026 has passed); amount not met (no lines to equal). Proposal: back to the owner |
| OPP-1503 | Fellside Logistics Parks (ACC-1238), owner EMP-3351, propose; the close date moved later on day 70, day 40 and day 10 | Control point (RC-7): three moves in 90 days, each with its dates; the row names the record only. Proposal: a control point first |
| OPP-1504 | Garthmyl Developments (ACC-1239), owner EMP-3352, negotiate, USD 48,600.00 from its lines; QUO-1821 sent at USD 46,200.00 | Amount disagree: by the lines USD 48,600.00, met; by QUO-1821 USD 46,200.00. Neither chosen. Proposal: the records disagree |
| OPP-1505 | Lanercost Estates (ACC-1240), owner EMP-3353, stage "on hold" | Stage fields rules silent (RC-9). Proposal: the rules do not cover it |
| OPP-1599 | Not held | The set reply. Nothing saved |

## Agent 2. Quote Check

**What it does.** For a quote, it sets out each line against the price book in force on the quote's date, the discount and who must approve it, the margin, the validity, the payment terms and the approver named. It approves no discount and sends no quote: the deal desk manager decides.

**Type.** Workflow, event-triggered (a quote submitted for checking), also by hand. Message: "Check quote QUO-1801." No approval step.

**Reads.** `get_quote_check`: the quote with its account, the customer's terms from the register, the preparer, the approver named, each line with the product, quantity, list price and unit price as written, and the quote document sent where one is held; under `added_by_the_company` per line the price book price in force, the list total, the total, the discount and the approver it needs, the cost and the margin, each way where two records differ; the measures and the proposal. **Saves** `save_quote_check` (draft).

**The quote rules.**

- QC-1 Each line's list price is the price book price in force on the quote's date.
- QC-2 Each product is active on the quote's date.
- QC-3 The discount is the list total, at the price book's prices, less the quote's total, over the list total.
- QC-4 The discount names who approves it, by the matrix. Up to and including 5.0% needs no approval.
- QC-5 The margin (the total less the cost, over the total) is at least 30.0%. Exactly 30.0% is met.
- QC-6 A quote is valid for at most 30 days from its date. Exactly 30 days is met.
- QC-7 The payment terms are the customer's terms in the register, or net 30 for a prospect. Longer terms are not met.
- QC-8 The approver named is the one the matrix names. Where the approver named is the quote's preparer, it is a control point. Where the quote record and the quote document sent give a different price, both stand, and the system works every rule each way.
- QC-9 A line at no charge: the rules hold nothing on whether it counts in the discount and the margin; the system gives both ways.

The rows: each line, then discount, margin, validity, payment terms, approver. **Table.** `Draft quote check. For the deal desk manager. Not issued.` Columns `| # | Line or check | What the records show | Rule | Mark |`. Marks: met, not met, within, approval needed, does not apply, control point, disagree, rules silent. Proposals: `for the deal desk manager, the quote follows the rules`; `for the deal desk manager, discount approval needed`; `back to the account executive for corrections`; `for the deal desk manager, a control point first`; `for the deal desk manager, the records disagree`; `for the deal desk manager, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| QUO-1801 | Kettleby Homes, a prospect, by EMP-3352, day 2, valid to day -28; 40 PRD-1701 at USD 60.80; 30 PRD-1702 at USD 74.10; net 30 | Both lines met. Discount USD 245.00, 5.0%, exactly the limit with no approval, within (QC-4, must not fire). Margin 37.2%, met. Validity 30 days, exactly the most, met (QC-6, must not fire). Terms met. Approver does not apply. Proposal: the quote follows the rules |
| QUO-1802 | Bramhope Developments, by EMP-3351, day 4; 50 PRD-1702 at list USD 74.00; 100 PRD-1709 at USD 16.00 | Line 1 not met: the price book gives USD 78.00 from 15 Nov 2026. Line 2 not met: PRD-1709 discontinued from 31 Oct 2026. Proposal: back to the account executive |
| QUO-1803 | Sowerby Construction, by EMP-3353, day 1; 200 PRD-1703 at USD 18.50; 60 PRD-1704 at USD 36.00; approver named EMP-3039 | Discount USD 960.00 on USD 6,820.00, 14.1%: approval needed, the sales director. Margin 32.3%, met. Approver met. Proposal: discount approval needed |
| QUO-1804 | Quarry Lane Leisure, prepared by EMP-3356; 30 PRD-1701 at USD 58.88; approver named EMP-3356 | Discount 8.0%: approval needed, the deal desk manager. Approver control point (QC-8): the approver named prepared the quote; the row names the records only. Proposal: a control point first |
| QUO-1805 | Thistlebrook Utilities, by EMP-3351; 300 PRD-1703; the quote record gives USD 19.40 a valve, the quote document QD-1805 sent USD 17.80 | Line, discount, margin and approver disagree: by the record 9.8%, the deal desk manager, margin 33.5% met; by QD-1805 17.2%, the sales director, margin 27.5% not met. Neither chosen. Proposal: the records disagree |
| QUO-1806 | Weybourne Academies, by EMP-3352; 2 PRD-1706 at USD 960.00 and 10 PRD-1703 at no charge, "evaluation units" | Line 2 rules silent (QC-9). Discount and margin rules silent: counting the free line 10.1% and 29.7%; leaving it out 0.0% and 36.5%. Proposal: the rules do not cover it |
| QUO-1899 | Not held | The set reply. Nothing saved |

## Agent 3. Deal Approval Pack

**What it does.** For an opportunity whose quote needs a decision, it sets out the quote that counts, the discount and the approver the matrix names, the margin, the payment terms and who may not approve; where the records allow a decision, it drafts the approval pack. The wrapper stops for the approver named, who approves or declines; only on approval is the approval recorded, in the approver's name. The agent approves nothing.

**Type.** Workflow, event-triggered (an approval requested), also by hand. Message: "Prepare the deal approval pack for OPP-1511." Steps: the work (reads, saves the draft with the pack); approval (the approver the draft names; runs only when the draft holds a pack); record (`record_deal_approval`, a change, with `approved_by` the approver's name).

**Reads.** `get_deal_approval`: the opportunity, its owner, the latest quote and its state, each line, the quote document where one is held, the customer's terms, earlier approvals; under `added_by_the_company` the discount, the approver it needs, the margin, the terms, the measures, the proposal and, only where a pack is drafted, its figures. **Saves** `save_deal_approval_pack` (draft). **The wrapper's change** `record_deal_approval` (change, with `approved_by`): it records the approval of the latest saved draft on the opportunity, for its quote, with the approver's name and the company's date. Refused with 409 and nothing recorded when no draft is saved ("No deal approval pack is saved for OPP-1512. Nothing was recorded."), when the latest draft holds no pack, when the quote is already approved, or when `approved_by` is not the approver the matrix names ("The sales director approves OPP-1511. Nothing was recorded.").

**The deal approval rules.**

- DA-1 The latest quote of the opportunity in the state sent is the one the pack is for. No quote sent: not met.
- DA-2 The discount names the approver, by the matrix.
- DA-3 A margin below 30.0% needs the managing director as well, whatever the discount.
- DA-4 Payment terms longer than the customer's terms (net 30 for a prospect) need the finance controller (EMP-3002) as well.
- DA-5 The approver is neither the opportunity's owner nor the quote's preparer; either is a control point.
- DA-6 An approval recorded for an earlier quote counts for nothing.
- DA-7 Where the quote record and the quote document sent give a different total, both stand, and the system names the approver each way.
- DA-8 The pack gives the account, the quote, the list total, the total, the discount, the margin and the approver named, as the system works them out.
- DA-9 A term outside the standard terms (a clause the quote adds): the rules hold nothing on who approves it.

The rows: quote, discount, margin, payment terms, terms added (DA-9), approver, independence. A margin below the floor is marked approval needed: the managing director approves as well. Only when the proposal is the pack does the reply carry the heading `The approval pack` with the pack. **Table.** `Draft deal approval. For the approver. Not issued.` Columns `| # | Check | What the records show | Rule | Mark |`. Marks: met, not met, within, approval needed, nothing found, does not apply, control point, disagree, rules silent. Proposals: `for the approver to decide, a pack is drafted`; `back to the account executive, the quote is not ready`; `for the approver, a control point first`; `for the approver, the records disagree`; `for the approver, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| OPP-1511 | Stannard Hospitals Estate (ACC-1241), owner EMP-3351; QUO-1811 sent day 3: 800 PRD-1704 at USD 33.60, USD 26,880.00 on a list of USD 33,600.00; net 30 | Discount 20.0%, exactly the sales director's limit (DA-2, must not fire): approval needed, the sales director. Margin 31.3%, met. Terms met. Independence met. The approval pack. Proposal: a pack is drafted. On approval `record_deal_approval` records QUO-1811 approved by Saskia Brandreth; a second call is refused |
| OPP-1512 | Hallam Water Services (ACC-1242), owner EMP-3352; QUO-1812 still a draft | Quote not met: no quote sent. Proposal: back to the account executive |
| OPP-1513 | Ashcombe Rail Depots (ACC-1243), owner EMP-3353; QUO-1813 prepared by EMP-3356, 8.0% | Approval needed, the deal desk manager; independence control point: the approver prepared the quote. Proposal: a control point first |
| OPP-1514 | Dunstan Marine Yards (ACC-1244), owner EMP-3040; QUO-1814: the record 18.0%, the document QD-1814 22.0% | Discount, approver and margin disagree: by the record the sales director, margin 32.9%; by QD-1814 the managing director, margin 29.5%, not met. Proposal: the records disagree |
| OPP-1515 | Calderbrook Homes (ACC-1245), owner EMP-3352; QUO-1815 5.0% with a most favoured customer price clause | Rules silent (DA-9). Proposal: the rules do not cover it |
| OPP-1599 | Not held | The set reply. Nothing saved |

## Agent 4. Order Form Check

**What it does.** For an order form a customer returned, it sets out the lines against the accepted quote, the customer's name, the signatory, the date signed, the payment terms, the deal approval and the company's countersignature. It books nothing: the deal desk manager decides.

**Type.** Workflow, event-triggered (an order form received), also by hand. Message: "Check order form ORF-1901." No approval step.

**Reads.** `get_order_form_check`: the order form as received (the scanned form and, where held, the e-signature record), the quote it accepts, the account with its customer link and signatories, the deal approvals; under `added_by_the_company` the measures and the proposal. **Saves** `save_order_form_check` (draft).

**The order form rules.**

- OFC-1 The lines, quantities and prices on the form are those of the accepted quote.
- OFC-2 The customer's name is the name the register gives the account's customer.
- OFC-3 The form is signed by a contact the account names as a signatory.
- OFC-4 The form is signed on or before the quote's valid-until date. The valid-until date itself is in time.
- OFC-5 The payment terms are the quote's.
- OFC-6 A quote with a discount above 5.0% has a deal approval recorded for it.
- OFC-7 The company's countersignature is the deal desk manager's or the sales director's. A countersignature by the deal's owner is a control point.
- OFC-8 Where the scanned form and the e-signature record give a different total, both stand.
- OFC-9 A clause added by hand on the form: the rules hold nothing on it.

The rows: lines, customer name, signatory, signed date, payment terms, deal approval, countersignature, clauses added (OFC-9). **Table.** `Draft order form check. For the deal desk manager. Not issued.` Columns `| # | Check | What the records show | Rule | Mark |`. Marks: met, not met, nothing found, does not apply, control point, disagree, rules silent. Proposals: `for the deal desk manager, ready to book`; `back to the account executive for corrections`; `for the deal desk manager, a control point first`; `for the deal desk manager, the records disagree`; `for the deal desk manager, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| ORF-1901 | Tilbrook Hotels (CUS-619, ACC-1251); QUO-1831 of day 30, valid to day 0; signed day 0 by CON-1351, a signatory; countersigned by EMP-3356 | Every row met; signed on the valid-until date, in time (OFC-4, must not fire); deal approval does not apply (4.0%). Proposal: ready to book |
| ORF-1902 | Pickering Vale Contractors (CUS-615, ACC-1252); the form names "Pickering Vale Construction" and is signed by CON-1352, a site manager not named as a signatory | Customer name not met; signatory not met. Proposal: back to the account executive |
| ORF-1903 | Jessop and Wray Builders (CUS-609, ACC-1253); QUO-1833 12.0%, approved by EMP-3039; countersigned by EMP-3353, the deal's owner | Deal approval met. Countersignature control point (OFC-7). Proposal: a control point first |
| ORF-1904 | Corrin Building Supplies (CUS-602, ACC-1254); QUO-1834 USD 48,600.00; the scanned form USD 48,600.00, the e-signature record ES-7718 USD 46,200.00 | Lines disagree. Proposal: the records disagree |
| ORF-1905 | Fallowfield Mechanical (CUS-605, ACC-1255); a clause written by hand: "delivery to site in two drops at no charge" | Rules silent (OFC-9). Proposal: the rules do not cover it |
| ORF-1999 | Not held | The set reply. Nothing saved |

## Arrivals

`opportunity-updated` (starts Record Check) adds an opportunity from OPP-1570 upward: complete, and missing its product lines, in turn. `quote-submitted` (starts Quote Check) adds a quote from QUO-1870 upward: at list, and 12.0% off with the sales director named, in turn. `approval-requested` (starts Deal Approval Pack) adds an opportunity from OPP-1580 upward with a sent quote from QUO-1880 upward at 8.0% (the deal desk manager) or 15.0% (the sales director). `order-form-received` (starts Order Form Check) adds an order form from ORF-1970 upward on a quote from QUO-1890 upward: matching, and signed by a contact who is not a signatory, in turn. Each names its id.
