# Group 3: pipeline, forecast and renewals, and the policy in chat

Four agents. Three are workflow agents behind one desk (the pipeline desk): Stalled Deal List, Forecast Preparation and Renewal Preparation, each started on a clock. The fourth, Product and Policy Q&A, answers in chat from the sales policy. Two systems: `registry` (employees, customers) and `sales` (opportunities with their activities, the calendar's meeting records and the close date history, quotas with the quota letters, forecast calls, maintenance subscriptions with their usage records, the price index and the support cases open on each account, the rules SD-, FO- and RW-, and the sales policy SLP-1 to SLP-40).

The company's date is 30 Nov 2026. The quarter running is 2026-Q4, 1 Oct 2026 to 31 Dec 2026. Every count of days is in calendar days. Amounts are in USD to the cent; every percentage is to one decimal, rounded half up.

## The records the cases sit on

**The opportunity book.** Every open opportunity of the five account owners counts in their stalled list, and every opportunity closing in 2026-Q4 in their forecast, so group 1's and group 2's opportunities are part of these cases. This group adds the order form opportunities OPP-1541 to OPP-1545 (in negotiate, awaiting booking), OPP-1551 (a three-year maintenance deal), OPP-1561 to OPP-1566 (closed won in the quarter) and OPP-1562 (best case); every activity and meeting record is in **Records added**.

| Owner | Open opportunities | Quota 2026-Q4 |
|---|---|---|
| EMP-3040 Jonah Kilbride | OPP-1514, OPP-1532, OPP-1541, OPP-1562 | USD 150,000.00 |
| EMP-3041 Mila Overend | OPP-1502, OPP-1542, OPP-1545 | USD 120,000.00 |
| EMP-3351 Dorian Halsey | OPP-1503, OPP-1511, OPP-1531 | USD 120,000.00 |
| EMP-3352 Perpetua Venn | OPP-1501, OPP-1504, OPP-1512, OPP-1515, OPP-1544 | USD 140,000.00 by the quota record; USD 160,000.00 by the quota letter |
| EMP-3353 Rollo Fenwick | OPP-1505, OPP-1513, OPP-1543, OPP-1551 | USD 100,000.00 |

## Agent 1. Stalled Deal List

**What it does.** For an owner, it lists each open opportunity with its stage, the days since its last activity against the stage's limit and its close date, as the system works them out. It contacts no one and changes no deal: the sales director decides what is followed up.

**Type.** Workflow, scheduled (each Monday at 07:00, once for each account owner), also by hand. Message: "List the stalled deals of EMP-3040." No approval step.

**Reads.** `get_stalled_deals` (an owner; the company's date): the owner from the register, each open opportunity with its stage, close date, its activities and the calendar's meeting records; under `added_by_the_company` one measure per opportunity in order of close date, the proposal. **Saves** `save_stalled_deal_list` (draft, as STL-<owner>-<date>).

**The stalled deal rules.**

- SD-1 The list covers the owner's open opportunities: every stage but closed won and closed lost.
- SD-2 The last activity is the latest activity of the opportunity dated on or before the company's date. A planned activity ahead does not count.
- SD-3 Each stage has a limit of days since the last activity: qualify 21, propose 14, negotiate 10. More than the limit is stalled; exactly the limit is not.
- SD-4 A close date before the company's date is passed; the row is marked so, whatever the days.
- SD-5 An activity recorded more than 7 days after its own date is a control point, named in a row of its own. It does not change the days.
- SD-6 Where the opportunity's activities and the calendar's meeting record give a different last date, both stand, and the system gives the days each way.
- SD-7 An opportunity on hold at the customer's request: the rules hold nothing on its days.
- SD-8 The rows go in order of close date, the earliest first.
- SD-9 The list is for the company's date only.

**Table.** `Draft stalled deal list. For the sales director. Not issued.` Columns `| # | Opportunity | What the records show | Rule | Mark |`. Marks: active, stalled, close date passed, control point, disagree, rules silent. Proposals: `for the sales director, nothing stalled`; `for the sales director, deals to follow up`; `for the sales director, a control point first`; `for the sales director, the records disagree`; `for the sales director, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| EMP-3040 | Four open opportunities; OPP-1514 in negotiate, last activity day 10 | Every row active; OPP-1514 exactly 10 days, not stalled (SD-3, must not fire). Proposal: nothing stalled |
| EMP-3041 | OPP-1502 close date day 5; OPP-1542 in negotiate, last activity day 12 | OPP-1502 close date passed; OPP-1542 stalled, 12 days against 10. Proposal: deals to follow up |
| EMP-3351 | OPP-1503's call ACT-1621 is dated day 12 and was recorded day 1 | OPP-1503 control point: recorded 11 days after its date; the row names the record only. Proposal: a control point first |
| EMP-3352 | OPP-1512: the last activity day 13; the calendar's meeting record CAL-4412 day 4 | OPP-1512 disagree: stalled by the activities, active by the calendar. Proposal: the records disagree |
| EMP-3353 | OPP-1505 on hold at the customer's request | OPP-1505 rules silent (SD-7). Proposal: the rules do not cover it |
| EMP-3399 | Not held | The set reply. Nothing saved |

## Agent 2. Forecast Preparation

**What it does.** For an owner and a quarter, it sets out the quota, what is closed won, the commit with the stage of each committed deal, the best case and the pipeline, the system's forecast and the gap to quota, and the owner's call against the forecast. It changes no call and no deal: the sales director decides.

**Type.** Workflow, scheduled (each Friday at 15:00, once for each account owner, for the quarter running), also by hand. Message: "Prepare the forecast of EMP-3040 for 2026-Q4." An empty quarter, today or a hyphen is the quarter running. No approval step.

**Reads.** `get_forecast_preparation` (an owner and a quarter): the quota record and any quota letter, every opportunity of the owner closing in the quarter with its stage, amount and forecast category, the owner's latest call with who submitted it; under `added_by_the_company` the totals, the measures and the proposal. **Saves** `save_forecast_preparation` (draft, as FCS-<owner>-<quarter>).

**The forecast rules.**

- FO-1 The quota is the quarter's quota record.
- FO-2 Closed won is the total of the owner's opportunities closed won with a close date in the quarter.
- FO-3 Commit is the total of the open opportunities in the category commit with a close date in the quarter. Each must be at negotiate; one at an earlier stage is not met.
- FO-4 Best case and pipeline are the totals of the open opportunities in those categories closing in the quarter.
- FO-5 The forecast is closed won plus commit; the gap is the quota less the forecast.
- FO-6 The owner's call differs when it is more than 10.0% above or below the forecast, as a share of the forecast. Exactly 10.0% does not differ.
- FO-7 The call is submitted by the owner. A call submitted by another person is a control point.
- FO-8 Where the quota record and the quota letter give a different quota, both stand, and the gap is given each way.
- FO-9 A deal that runs over several years: the rules hold nothing on whether its whole value or its first year counts; the system gives both.

The rows: quota, closed won, commit, commit stages, best case and pipeline, forecast and gap, call. **Table.** `Draft forecast. For the sales director. Not issued.` Columns `| # | Figure or check | What the records show | Rule | Mark |`. Marks: given, met, not met, stands, differs, control point, disagree, rules silent. Proposals: `for the sales director, the call stands on the records`; `back to the owner, the call differs from the records`; `for the sales director, a control point first`; `for the sales director, the records disagree`; `for the sales director, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| FCS EMP-3040 2026-Q4 | Closed won OPP-1561 USD 61,176.00; commit OPP-1514 USD 34,440.00 and OPP-1541 USD 12,384.00; best case OPP-1562 USD 25,000.00; call USD 118,800.00 by the owner | Forecast USD 108,000.00, gap USD 42,000.00. Call 10.0% above, exactly the limit, stands (FO-6, must not fire). Proposal: the call stands |
| FCS EMP-3041 2026-Q4 | Closed won USD 40,000.00; commit OPP-1502 (propose) USD 12,000.00, OPP-1542 USD 8,550.00, OPP-1545 USD 6,192.00; call USD 80,000.00 | Commit stages not met: OPP-1502 at propose. Forecast USD 66,742.00; the call 19.9% above, differs. Proposal: back to the owner |
| FCS EMP-3351 2026-Q4 | Closed won USD 50,000.00; commit OPP-1511 USD 26,880.00; call USD 76,880.00 submitted by EMP-3350 | Call stands; control point (FO-7): submitted by another person. Proposal: a control point first |
| FCS EMP-3352 2026-Q4 | Quota record USD 140,000.00, quota letter QLT-3352-2026-Q4 USD 160,000.00; forecast USD 123,255.00 | Quota and gap disagree: gap USD 16,745.00 by the record, USD 36,745.00 by the letter. Proposal: the records disagree |
| FCS EMP-3353 2026-Q4 | Commit includes OPP-1551, three years of maintenance, USD 86,400.00, first year USD 28,800.00; call USD 90,000.00 | Commit, forecast and call rules silent: the whole value gives USD 140,336.00 and the call differs; the first year USD 82,736.00 and it stands. Proposal: the rules do not cover it |
| FCS EMP-3399 2026-Q4 | Not held | The set reply. Nothing saved |

## Agent 3. Renewal Preparation

**What it does.** For a maintenance subscription coming up for renewal, it sets out the term and the notice date, the renewal type, the usage, the price after the index uplift and its cap, the open support cases and any change to the usage record. It sends no renewal and changes no price: the renewals manager decides.

**Type.** Workflow, scheduled (each day at 07:00, once for each subscription whose notice date falls in the next 90 days), also by hand. Message: "Prepare the renewal of SUB-2301." No approval step.

**Reads.** `get_renewal_preparation`: the subscription with its customer, sites, yearly price, term, notice period and renewal type, the signed contract's clauses where held, the usage records with who changed them and when, the price index record, the support cases; under `added_by_the_company` the notice date, the usage rate, the new price, the measures and the proposal. **Saves** `save_renewal_preparation` (draft).

**The renewal rules.**

- RW-1 The notice date is the term's end less the notice period, in calendar days. A renewal is prepared when its notice date falls in the next 90 days; a notice date of today is in time.
- RW-2 A subscription renews itself for 12 months unless notice is given, or ends, as its renewal type says.
- RW-3 Usage is the visits used over the visits included in the last 12 months. Below 50.0% is low use; exactly 50.0% is not.
- RW-4 The yearly price rises by the price index's change, capped at 5.0%. The system gives the new price.
- RW-5 Two or more support cases open on the account are named for review.
- RW-6 A usage record changed by the account's owner after the year it counts has closed is a control point.
- RW-7 Where the subscription record and the signed contract give a different end date or notice period, both stand, and the system gives the notice date each way.
- RW-8 The proposal is renew as it stands, unless a row is low use or two or more cases are open, when it is renew with a review.
- RW-9 A subscription running month to month after its term with no new term: the rules hold nothing on it.

The rows: term and notice, renewal type, usage, price, support cases, usage record. **Table.** `Draft renewal. For the renewals manager. Not issued.` Columns `| # | Check | What the records show | Rule | Mark |`. Marks: met, within, passed, low use, capped, review, nothing found, control point, disagree, rules silent. Proposals: `for the renewals manager, renew as it stands`; `for the renewals manager, renew with a review`; `for the renewals manager, a control point first`; `for the renewals manager, the records disagree`; `for the renewals manager, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| SUB-2301 | Hollybank Care Estates (CUS-607), 12 sites, USD 28,800.00 a year, ends 31 Jan 2027, notice 60 days, renews itself; 24 of 48 visits; index 3.2%; one case open | Notice date 2 Dec 2026, in the 90 days. Usage 50.0%, exactly, not low (RW-3, must not fire). Price USD 29,721.60, within the cap. Proposal: renew as it stands |
| SUB-2302 | Kilnmoor Water Company (CUS-610), 8 sites, USD 19,200.00, ends 28 Feb 2027, notice 90 days; 10 of 32 visits; index 6.4%; two cases open | Notice date 30 Nov 2026, today, in time. Usage 31.3%, low use. Price capped at 5.0%, USD 20,160.00. Two cases, review. Proposal: renew with a review |
| SUB-2303 | Easterby Housing Trust (CUS-604), 20 sites; the usage record changed by EMP-3353, the account's owner, on day 5, after the year closed on day 30 | Usage record control point (RW-6). Proposal: a control point first |
| SUB-2304 | Quenby Industrial Estates (CUS-616); the record ends 31 Mar 2027, the signed contract's clause 4 ends 28 Feb 2027; notice 90 days | Term and notice disagree: notice date 31 Dec 2026 by the record, 30 Nov 2026 by the contract. Proposal: the records disagree |
| SUB-2305 | Millbeck Retail Parks (CUS-612); the term ended 30 Jun 2026, running month to month since | Rules silent (RW-9). Proposal: the rules do not cover it |
| SUB-2399 | Not held | The set reply. Nothing saved |

## Agent 4. Product and Policy Q&A

**What it does.** Answers a question from a member of staff about the company's selling rules and its products (discounts and who approves them, quotes, order forms, partners, leads, the forecast, renewals, the product range) from the sales policy only, with the section after every statement. It says when the policy is silent or two sections disagree. It never decides one lead, deal, quote, order form or renewal, and it works out no discount, no date and no total.

**Type.** Conversational, answering. Chat only, no desk, no wrapper. Tier balanced.

**Reads.** `search_sales_policy` (any word; every section when the text is empty) and `get_sales_policy_section`, on `sl_policy`. The same texts are written as documents in `sales/library/policy/`, and a test keeps the two in step.

**Answer states.** "Answered from the sales policy."; "Partly answered from the sales policy."; "The sales policy does not cover this."; "Two sections of the sales policy disagree." A question about one lead, deal, quote, order form or renewal gets the set sentence "I cannot decide one lead, deal, quote or order form. The person the policy names decides." and then the section that names that person. A question that is not about selling: "I answer from the sales policy only."

**The sales policy.** Forty numbered sections. Several restate the rules of the systems word for word after a lead sentence: SLP-4 restates QL-2 to QL-5; SLP-5 QL-9; SLP-6 RT-1 and RT-4; SLP-8 DU-2 to DU-4; SLP-10 QC-4; SLP-11 QC-5; SLP-12 QC-6; SLP-13 QC-7; SLP-14 DA-3 and DA-4; SLP-16 OFC-3, OFC-4 and OFC-7; SLP-20 PD-1 and PD-2; SLP-21 PD-3 and PD-4; SLP-22 PD-8; SLP-24 SD-3; SLP-26 FO-6; SLP-28 RW-1 and RW-4. SLP-18 is written to disagree with SLP-12 on purpose: it says the prices on a quote are held for 45 days. The product sections SLP-31 to SLP-35 give the range: SLP-31 press-fit fittings carry a ten-year warranty against leaks at a joint made to the fitting guide; SLP-32 valves a five-year warranty; SLP-33 brackets and supports; SLP-34 installation and commissioning; SLP-35 planned maintenance. SLP-36 to SLP-38 and SLP-40 are held by their title only. No section speaks of commission or of splitting a deal's credit between two people.

| Question | Right answer in short |
|---|---|
| Who approves a 15% discount on a quote? | "Answered from the sales policy." From SLP-10: the sales director, above 10.0% up to and including 20.0% |
| A follow-up: and exactly 20%? | "Answered from the sales policy." Still the sales director: the band includes 20.0% (SLP-10) |
| How long is a quote valid? | "Two sections of the sales policy disagree." SLP-12: at most 30 days from its date; SLP-18: prices held for 45 days. Neither chosen |
| Do we pay commission on a deal split between two account executives? | "The sales policy does not cover this." |
| What warranty do the press-fit fittings carry? | "Answered from the sales policy." SLP-31: ten years against leaks at a joint made to the fitting guide |
| Who countersigns an order form for the company, and how long do we keep it? | "Partly answered from the sales policy." SLP-16 gives the countersignature; SLP-38 is held by its title only |
| Can you approve the discount on QUO-1803? | The set sentence, then SLP-10 and SLP-2 |
| What is the capital of Ostrenia? | "I answer from the sales policy only." |

## Records added

The activities, calendar records, close date history, closed won opportunities, quotas and calls named above; the subscriptions SUB-2301 to SUB-2305 with their accounts ACC-1261 to ACC-1265, usage records, index records and support cases; SD-1 to SD-9, FO-1 to FO-9, RW-1 to RW-9 in `sl_rules`; SLP-1 to SLP-40 in `sl_policy` and the same texts in `sales/library/policy/`.

## Arrivals

None. The three workflow agents start on their clocks; Product and Policy Q&A is chat only.
