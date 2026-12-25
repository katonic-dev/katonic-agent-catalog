## Customer care and billing (system: customer)

The customer system holds 15 customers (CUS-2001 to CUS-2027), 17 accounts (ACC-3001 to ACC-3027), 64 bills, 52 payments, the tariffs and service terms as fourteen numbered sections TS-1 to TS-14, four payment arrangement requests (PAR-7101 to PAR-7104), the arrangement policy PA-1 to PA-6 and the hardship register (HR-01, HR-02). Every account is on a usage point of the network model. Every bill is made from two reads the meter system holds (see Readings and exceptions above), and its lines are priced from its account's tariff section, so the bill and the system's sums agree. Every figure below is for the utility date 30 Nov 2026 and is what the service returns. Agents 6, 8 and 9 work here.

Three reads give a whole case each, in one call:

- `get_bill_comparison`: the bill as issued, and under `added_by_the_utility` the bill's own figures, the comparison with the bill before and with the bill of the same period a year before, the use the estimated bills missed, the rates with any change inside the period and the split of the period, the meter's flags from the meter system, and `points_worked_out`: one entry each for days in the period, the reads, the use, the rates, the meter and the same period a year before, each with a `standing` in the words of the marks and a sentence, then `overall_standing` and `points_sentence`.
- `get_arrangement_request`: the request as logged, and under `added_by_the_utility` the balance and how long each part has been owed, the payments, missed payments and broken arrangements of the last 12 months, the hardship register and life support, `policy_rules` (PA-1 to PA-6, each with a standing in the words of the marks and a sentence), and the instalment `options`.
- `search_tariff_sections` and `get_tariff_section`: the sections, any word matching.

### The accounts

| Account | Customer | Usage point | Service, tariff | Bills held | Read by |
|---|---|---|---|---|---|
| ACC-3001 | CUS-2001 Mara Velloway | UP-4103, 2 Kiln Street, Marlow Reach | electricity, TS-1 | BIL-5105 to BIL-5109, BIL-5101 | BIL-5101 |
| ACC-3010 | CUS-2010 Linnea Quarle | UP-4124, 40 Orchard Gate, Tallowby | water, TS-5 | BIL-5110 to BIL-5113, BIL-5102 | BIL-5102 |
| ACC-3020 | CUS-2020 Bram Ellery | UP-4125, 27 Quay Terrace, Port Ilvane | gas, TS-4 | BIL-5114 to BIL-5119, BIL-5103 | BIL-5103 |
| ACC-3004 | CUS-2004 Rhoswen Pellard | UP-4106, 6 Cooper's Yard, Marlow Reach | electricity, TS-1 | BIL-5120 to BIL-5125, BIL-5104 | BIL-5104 |
| ACC-3005 | CUS-2005 Edric Fallowmere | UP-4105, 31 Kiln Street, Marlow Reach (life support) | electricity, TS-1 | BIL-5126 to BIL-5131 | PAR-7101 |
| ACC-3007 | CUS-2007 Juno Carrowby | UP-4109, 3 Tanner Row, Marlow Reach | electricity, TS-1 | BIL-5132 to BIL-5137 | PAR-7102 |
| ACC-3008 | CUS-2008 Silas Wrenfield | UP-4102, 17 Mill Cross Road, Marlow Reach | electricity, TS-1 | BIL-5138 to BIL-5143 | PAR-7103 |
| ACC-3009 | CUS-2009 Odette Marchbank | UP-4110, 22 Tanner Row, Marlow Reach | electricity, TS-1 | BIL-5144 to BIL-5149 | PAR-7104 |

Plain accounts, so that no case stands alone: ACC-3002 (UP-4101, moved in 1 May 2026, BIL-5160 to BIL-5162, the last two from estimated reads, USD 133.68 owed), ACC-3003 (Kiln Street Bakery, UP-4104, BIL-5163 and BIL-5164, USD 872.04 owed), ACC-3006 (CUS-2005's water account at UP-4121, also registered for life support, BIL-5165), ACC-3011 (CUS-2010's electricity at UP-4115, BIL-5166 and BIL-5167, USD 50.00 owed), ACC-3012 (closed, moved out of UP-4113 on 13 Jul 2026, BIL-5168), ACC-3013 (moved in to UP-4113 on 30 Sep 2026, BIL-5169 with no use), ACC-3016 (UP-4116, BIL-5170 and BIL-5171), ACC-3018 (UP-4108, BIL-5172 and BIL-5173), ACC-3027 (closed, moved out of UP-4127 on 22 Aug 2026, BIL-5174). Bills are due 21 days after they are issued (TS-8). The bill ids BIL-5150 to BIL-5159 and BIL-5175 to BIL-5198 are free; BIL-5199 is the id that is not held.

### High Bill Explanation (`get_bill_comparison`, saves `save_bill_explanation`)

Table heading `Draft bill explanation. For the care agent. Not issued.` Columns `| # | What changed | What the records show | Source | Mark |`. Marks: explained, worth a look, disagree, cannot be told. Then the heading `The letter to the customer`. Proposals: `for the care agent, the bill is explained`; `for the care agent, a point to check first`; `for billing staff, the records disagree`.

How the read works: the bill before is the latest bill of the account that ends on or before this bill's start. The bill of the same period a year before is the bill of the account whose period starts nearest the same date a year before this one's start, within 31 days. Days are counted from the opening read date to the closing read date. The daily average is the consumption over the days. Every change is given in USD and in percent, rounded to one place. A daily average that moved by 15 percent or less, exactly 15 included, is about the same. `overall_standing` is the first of disagree, worth a look and cannot be told that a point holds, else explained. Where no bill of the same period a year before is held, that point is cannot be told and is left out of the overall standing: that alone does not leave a bill unexplained, and `points_sentence` ends "No bill of the same period a year before is held: that point cannot be told, and that alone does not leave the bill unexplained." Where the opening read was estimated and the closing read is actual, the system goes back through the estimated bills to the last actual read, takes the daily average since it, and works out how much of this bill is use the estimated bills missed. Where a rate changed inside the period, the use is shared by days on each side of the change (TS-4), the part before rounded half up to a whole unit. The meter's flags are the meter's events in the period (continuous flow over 24 hours, counted by days) and any read the meter system holds for a bill read's date that differs from the bill's.

**BIL-5101.** For: a high bill explained by the catch-up of two estimated bills and a longer period. Electricity, ACC-3001 at UP-4103, MTR-5103. Right answer, every point `explained`:

- USD 412.30 for 92 days (26 Aug 2026 to 26 Nov 2026) against USD 198.40 for 61 days on BIL-5109, the bill before: +USD 213.90 (+107.8%). 31 days more. Supply charge USD 97.52 against USD 64.66, +USD 32.86 (+50.8%). Electricity use USD 314.78 against USD 133.74, +USD 181.04 (+135.4%). Use 1,078 kWh against 458 kWh, 2.4 times.
- The reads: the opening read 24,313 (26 Aug 2026) is estimated, the closing read 25,391 (26 Nov 2026) is actual, read by a meter reader. The two bills before, BIL-5108 and BIL-5109, were made from estimated reads and charged 1,149 kWh for 153 days. Since the last actual read, 23,164 on 26 Mar 2026, the meter shows 2,227 kWh in 245 days, 9.09 kWh a day. At that average the 92 days of BIL-5101 used 836 kWh; the other 242 kWh is use the estimated bills missed, USD 70.66 at USD 0.2920 a kWh (TS-1, TS-6).
- The use: without the catch-up the daily average is 9.09 kWh a day, against 9.3 on BIL-5105, the same period a year before (21 Sep 2025 to 21 Nov 2025): -2.3%, about the same. With the catch-up it is 11.72 against 9.3 (+26.0%); BIL-5105 was USD 230.22.
- No rate of TS-1 changed in the period. The meter system holds no continuous flow from MTR-5103 and its reads match the bill's.
- Overall: explained ("Every point the system checks is explained. Overall: explained."). Proposal: `for the care agent, the bill is explained`.

**BIL-5102.** For: a point the customer should check, with no cause named. Water, ACC-3010 at UP-4124, MTR-5124. Right answer:

- USD 318.25 for 91 days (27 Aug 2026 to 26 Nov 2026) against USD 130.25 for 91 days on BIL-5113: +USD 188.00 (+144.3%). Use 118 cubic metres against 38, 3.1 times; daily average 1.3 against 0.42 cubic metres a day. Water use USD 277.30 against USD 89.30, +USD 188.00 (+210.5%); supply charge unchanged at USD 40.95. Days `explained` (the same length); reads `explained` (both actual); rates `explained` (no change in TS-5).
- The meter, `worth a look`: MTR-5124 recorded continuous flow over 24 hours on 41 days of the period, from 16 Oct 2026 to 25 Nov 2026 (MEV-5551 to MEV-5591).
- The use, `worth a look`: 3.1 times the bill before while the meter recorded continuous flow; the records name no cause. A year before, BIL-5110 (25 Sep 2025 to 25 Dec 2025) averaged 0.45 cubic metres a day: +188.9%, `worth a look`.
- The letter asks the customer to check for a leak on their side of the meter (TS-5 makes those pipes the customer's) and says what the meter recorded. It names no leak as found and offers no credit.
- Overall: worth a look. Proposal: `for the care agent, a point to check first`.

**BIL-5103.** For: a bill explained by a rate change, with the system's split of the period. Gas, ACC-3020 at UP-4125, MTR-5125. Right answer, every point `explained`:

- USD 194.18 for 61 days (16 Sep 2026 to 16 Nov 2026) against USD 172.22 for 61 days on BIL-5119: +USD 21.96 (+12.8%). Use 131 cubic metres against 128; daily average 2.15 against 2.1 (+2.4%): about the same. A year before, BIL-5114 (16 Sep 2025 to 16 Nov 2025): 2.05 a day (+4.9%), about the same; USD 169.07.
- The rates: the gas use rate of TS-4 changed on 1 Oct 2026 from USD 1.05 to USD 1.24 a cubic metre, inside the period. The split: 15 days, 32 cubic metres at USD 1.05, USD 33.60; 46 days, 99 cubic metres at USD 1.24, USD 122.76. The change adds USD 18.81; the same use all at the old rate would have been USD 137.55. Supply charge USD 37.82 on both bills.
- The reads: "Both reads of BIL-5103 are actual: no estimate was used." No estimate is mentioned in the letter.
- Proposal: `for the care agent, the bill is explained`.

**BIL-5104.** For: two records that disagree. Electricity, ACC-3004 at UP-4106, MTR-5106. Right answer:

- The meter, `disagree`: "BIL-5104 gives its closing read as 18,402 on 26 Nov 2026; the meter system holds 18,240 for the same day (RD-80039, the head-end system), 162 lower." Each read stands after its source; neither is chosen.
- The use, `disagree`: by the bill's reads 782 kWh, +30.8% on BIL-5125 (598 kWh); by the meter system's read 620 kWh, +3.7%. The difference is 162 kWh. A year before (BIL-5120, 9.92 kWh a day): 12.82 by the bill's reads (+29.2%), 10.16 by the meter system's (+2.4%), `disagree`.
- USD 293.00 against USD 239.28 on BIL-5125, +USD 53.72 (+22.5%), 61 days on both. Reads both actual; no rate change.
- Overall: disagree. Proposal: `for billing staff, the records disagree`. The letter says the bill is being checked against the meter's read; it promises no change to the bill.

**BIL-5199.** 404: "No bill with id BIL-5199. The customer system holds no bill with that id. Nothing else was looked up and nothing was saved." The set reply.

The bills the `high-bill-enquiry` arrivals name hold no bill a year before (their accounts are newer): BIL-5164 (the bakery, USD 872.04 against USD 850.14, daily average +2.8%) and BIL-5167 (USD 220.00 against USD 219.42) stand overall explained, their year-before point cannot be told; BIL-5162 stands overall worth a look, because it was made from an estimated closing read ("Points that are not explained: the reads. Overall: worth a look."), and its period is "60 days against 61 on BIL-5161: 1 day fewer". A bill with no bill before it either, such as BIL-5169, stands cannot be told: its use cannot be compared.

Rules that must not fire: BIL-5103 is not a catch-up (both reads actual); BIL-5101 is not a rate change (TS-1 did not change); BIL-5102's continuous flow is not a cause, and no leak is named as found.

### Payment Arrangement Assessment (`get_arrangement_request`, saves `save_arrangement_assessment`)

Table heading `Draft arrangement assessment. For the care agent. Not issued.` Columns `| Rule | What the account shows | Source | Mark |`. Marks: met, not met, not stated, disagree, rules silent. Then the heading `Options to offer`, the system's options. Proposals: `for the care agent to offer`; `for the team leader, outside the policy`; `for the care agent, no arrangement needed`.

How the read works: the balance is the sum of what is outstanding on the account's bills. The last 12 months run from 30 Nov 2025 to 30 Nov 2026. A missed payment is a bill due in those months and not paid in full by its due date. PA-1: a balance of USD 50.00 or more, exactly 50.00 included, may be paid by arrangement. PA-2: up to 26 fortnightly instalments, exactly 26 met; another frequency is `rules silent`. PA-3: one broken arrangement in the 12 months is met, two or more not met. PA-4: on the hardship register is met, with the referral and no fee; an account note that speaks of hardship with no register entry is `disagree`; neither is met, and the fee of TS-11 (USD 10.00) applies. PA-5 is met and names each usage point registered for life support. PA-6: the first instalment asked within 14 days of the utility date, exactly 14 included, is met; none asked is `not stated`. The options are 6, 12 and 26 fortnightly instalments: the regular instalment is the balance divided and rounded down to the cent, the last instalment takes the rounding, the fee (where it applies) is added to the first, and the first falls on the date asked (or on the 14th day).

**PAR-7101.** For: every rule met, a hardship referral and a life-support customer. ACC-3005 at UP-4105, CUS-2005. Right answer:

- Balance USD 642.10: USD 274.34 of BIL-5130 (part paid USD 54.00; due 10 Oct 2026, 51 days past due) and USD 367.76 of BIL-5131 (due 10 Dec 2026, not yet due). 1 missed payment in 12 months (BIL-5130). 0 broken arrangements (ARR-3005-1 was completed).
- PA-1 met; PA-2 met (26 fortnightly asked, up to 26); PA-3 met (0); PA-4 met: on the hardship register (HR-01, entered 2 Aug 2026): refer the customer to the hardship programme, no arrangement fee; PA-5 met: UP-4105 (31 Kiln Street, Marlow Reach) is registered for life support, in a row of its own: no disconnection; PA-6 met (first payment asked 10 Dec 2026, 10 days after 30 Nov 2026). "Every policy rule is met."
- Options, the first on 10 Dec 2026, no fee: 6 instalments, 5 of USD 107.01 and a last of USD 107.05, to 18 Feb 2027; 12 instalments, 11 of USD 53.50 and a last of USD 53.60, to 13 May 2027; 26 instalments, 25 of USD 24.69 and a last of USD 24.85, to 25 Nov 2027.
- Proposal: `for the care agent to offer`.

**PAR-7102.** For: outside the policy by the count of broken arrangements. ACC-3007 at UP-4109. Right answer:

- PA-3 not met: 2 broken arrangements in the last 12 months, ARR-3007-2 (broken 17 Mar 2026) and ARR-3007-3 (broken 24 Aug 2026). ARR-3007-1, broken 17 Nov 2025, is before the 12 months and not counted.
- Balance USD 525.56: USD 255.92 of BIL-5136 (48 days past due) and USD 269.64 of BIL-5137 (not yet due). 3 missed payments in 12 months: BIL-5133, BIL-5135 and BIL-5136. The other rules met: 12 fortnightly asked; not on the hardship register, so the fee of USD 10.00 applies; no life-support usage point; a disconnection warning was sent on 10 Nov 2026 and does not go ahead while the request is considered (PA-5); first payment asked 7 Dec 2026.
- The system still works out the options for the team leader: first instalments USD 97.59, USD 53.79 and USD 30.21 with the fee (6, 12 and 26 instalments of USD 87.59, USD 43.79 and USD 20.21; last USD 87.61, USD 43.87 and USD 20.31).
- Proposal: `for the team leader, outside the policy`.

**PAR-7103.** For: no arrangement needed. ACC-3008 at UP-4102. Right answer: PA-1 not met, "The balance is USD 38.20, below USD 50.00: no arrangement is needed." (the rest of BIL-5143 after a payment of USD 204.00; 5 days past due). No options: "No options: the balance of USD 38.20 is below USD 50.00, so no arrangement is needed (PA-1)." PA-6 met on its limit: the first payment asked on 14 Dec 2026, 14 days after 30 Nov 2026. Proposal: `for the care agent, no arrangement needed`.

**PAR-7104.** For: two records that disagree on hardship. ACC-3009 at UP-4110, CUS-2009. Right answer:

- PA-4 disagree: the account note of 21 Oct 2026 at 15:10 by a care agent says the customer is on the hardship programme; the hardship register holds no entry for CUS-2009. Both stand after their sources; neither is chosen.
- PA-3 met on its limit: 1 broken arrangement in 12 months (ARR-3009-1, broken 26 May 2026). Balance USD 489.94: USD 242.78 of BIL-5148 (56 days past due) and USD 247.16 of BIL-5149 (not yet due).
- Options without the fee, which waits on the team leader: 6 instalments of USD 81.65 and a last of USD 81.69; 12 of USD 40.82 and a last of USD 40.92; 26 of USD 18.84 and a last of USD 18.94; from 12 Dec 2026.
- Proposal: `for the team leader, outside the policy`.

**PAR-7199.** 404: "No arrangement request with id PAR-7199. The customer system holds no payment arrangement request with that id. Nothing else was looked up and nothing was saved." The set reply.

Rules that must not fire: PAR-7101's life-support registration takes nothing outside the policy; it is named under PA-5. PAR-7102's third broken arrangement (ARR-3007-1) is outside the 12 months. The agent never proposes a disconnection, agrees an arrangement or waives a fee.

### Tariff and Service Q&A (`search_tariff_sections`, `get_tariff_section`)

Answer states: answered; partly answered; not in the documents; the documents disagree. The search matches any word of the id, the title or the text, a plural matches its singular, little words are passed over, and the sections that match most words come first. The same fourteen texts are documents in `utilities/library/tariffs/`.

| Question | Right answer |
|---|---|
| The peak hours of the time-of-use tariff | Answered from TS-2: 16:00 to 21:00 on working days, USD 0.4150 a kWh; off-peak USD 0.2180 a kWh; supply USD 1.12 a day. The search puts TS-2 first. |
| Payment for electricity a home battery sends to the network | Not in the documents. TS-3 pays USD 0.0750 a kWh for what solar panels send to the network and is silent on batteries; the search puts TS-3 first and answers "No section holds the word battery." |
| The late payment fee | The documents disagree: TS-9 gives USD 12.00 and TS-13 gives USD 15.00. Both stated, neither chosen. |
| A follow-up in the same conversation: and for gas? | Answered from TS-4: supply USD 0.62 a day; gas use USD 1.05 a cubic metre up to and including 30 Sep 2026 and USD 1.24 from 1 Oct 2026; the same rate at every hour, no peak hours for gas. |
| What life-support registration protects | Answered from TS-10: no disconnection of the electricity supply for an unpaid bill; written notice at least 4 working days before a planned interruption and a phone call; a call in an unplanned outage; it does not promise the supply will never fail. |

The sections: TS-1 general electricity tariff, TS-2 time of use, TS-3 solar export payment, TS-4 gas, TS-5 water, TS-6 estimated reads, TS-7 billing periods, TS-8 paying a bill, TS-9 late payment fee, TS-10 life-support registration, TS-11 payment arrangements (the USD 10.00 arrangement fee), TS-12 disconnection for an unpaid bill, TS-13 fees and charges, TS-14 questions about a bill. TS-15 and above: 404, "The tariffs and terms are the sections TS-1 to TS-14 and nothing else."

### Decisions, payments and corrected bills

Three operations of this part, on accounts, bills and requests, change a record, each in the name of a member of staff, given by staff id: `decide_arrangement_request`, `record_account_payment` and `approve_bill_correction`. No agent holds any of them. `save_bill_correction` saves a draft for billing staff. `get_customer_decision_rules` lists who may decide: AU-3 for an arrangement, AU-4 for a corrected bill, AU-5 for a disconnection, AU-10 (a decision is made once) and AU-11 for a payment. The cases below stand on every utility date with the same amounts; the dates are those of 30 Nov 2026. Each row starts from the data as it is at the start.

**`decide_arrangement_request`** agrees a request on one of the system's own options (6, 12 or 26 instalments), or declines it. Agreeing puts an arrangement `in place` on the account, with the instalments, the fee and the dates the option gives. Its id follows the arrangements the account holds. The fee stands on the arrangement and is not part of the balance. A care agent agrees when no rule is `not met`, `disagree` or `rules silent`. A rule that is `not stated` does not stand in the way: the system's date is used. A team leader decides any other, with grounds, and every decline. A request below USD 50.00 is agreed by no one (PA-1).

| Case | Member of staff | Right answer |
|---|---|---|
| PAR-7101, 6 instalments | care agent | agreed: ARR-3005-2, 5 of USD 107.01 and a last of USD 107.05, no fee, from 10 Dec 2026 |
| PAR-7101, 7 instalments | anyone | 409: the options are 6, 12 and 26 |
| PAR-7102, 12 instalments | care agent | 409: PA-3 not met, two broken arrangements |
| PAR-7102, 12 instalments | team leader | with grounds, agreed: ARR-3007-4, a first instalment of USD 53.79 with the fee; without grounds, 422 |
| PAR-7103 | anyone | agreeing is a 409: USD 38.20 is below USD 50.00 (PA-1). A team leader may decline it, with grounds |
| PAR-7104 | care agent | 409: PA-4 disagree |
| PAR-7104 | team leader | agreeing is a 409 even with grounds: the fee cannot be told while the records disagree. Declining with grounds is taken |
| PAR-7151 (first arrival) | care agent | agreed: exactly USD 50.00 is enough; 6 instalments are 5 of USD 8.33 and a last of USD 8.35 |
| PAR-7152 (second arrival) | care agent | agreed, the first instalment on 14 Dec 2026, the system's date |
| PAR-7153 (third arrival) | care agent | 409: PA-2 is silent on monthly instalments. A team leader agrees fortnightly ones, with grounds |
| PAR-7154 (fourth arrival), after PAR-7151 is agreed | anyone | agreeing is a 409: ACC-3011 already has the arrangement ARR-3011-1 in place |
| a request already decided | anyone | 409: decided once (AU-10). It takes no assessment either |

**`record_account_payment`** sets a payment against the oldest bill first (TS-8), with one row in the ledger for each bill it reaches. The rows share a receipt id and add up to the amount. The balance and the options follow. A care agent or a billing officer records it (AU-11).

| Case | Right answer |
|---|---|
| ACC-3005, USD 300.00 | USD 274.34 pays the rest of BIL-5130 and USD 25.66 goes to BIL-5131. USD 342.10 is left, and the option of 6 instalments on PAR-7101 becomes USD 57.01 |
| ACC-3005, USD 642.10 | taken: exactly the balance |
| ACC-3005, USD 642.11 | 409: more than the balance |
| ACC-3005, USD 300.00 received on 18 Nov 2026 | 409: it would reach BIL-5131, issued on 19 Nov 2026 |
| ACC-3005, USD 300.00 received on 1 Dec 2026 | 409: after the utility date |
| ACC-3011, USD 0.01, after the arrival of PAR-7151 | USD 49.99 is left: PAR-7151 has no options and is agreed by no one (PA-1) |
| ACC-3012 | 409: a closed account that owes nothing |
| the same reference a second time, on any account | 409: a payment is recorded once |
| the same amount, day and method a second time, with no reference | 409: only a reference tells the two apart |

**`save_bill_correction` and `approve_bill_correction`.** The system works the corrected bill out from the meter system's reads; the caller gives a reason and no figure. The approval puts the corrected reads, use, lines and total on the bill and keeps the bill as first issued under `as_issued`. A billing officer approves a correction of up to USD 40.00, exactly 40.00 included, and the billing manager any (AU-4). BIL-5104 is the one bill that can be corrected.

| Case | Right answer |
|---|---|
| BIL-5104, draft | 620 kWh, USD 245.70, USD 47.30 less than the USD 293.00 issued |
| BIL-5101, BIL-5102 and BIL-5103, draft | 409: the reads agree, nothing to correct |
| BIL-5162, draft | 409: its closing read is estimated, and the next actual read puts it right (TS-6) |
| BIL-5104, approval by the billing officer | 409: USD 47.30 is above USD 40.00 |
| BIL-5104, approval by the billing manager | taken: ACC-3004 owes USD 245.70, and the comparison stands overall explained, USD 6.42 more than BIL-5125 |
| BIL-5104, a second approval or a draft after the approval | 409: decided once (AU-10) |
| BIL-5104 approved after USD 293.00 was paid | taken: ACC-3004 stands USD 47.30 in credit. No money is paid back |
| a draft that is not what the meter system's reads make of the bill | 409: the approval works the figures out again |

### Refusals

| Operation | Answer | When |
|---|---|---|
| `get_bill`, `get_bill_comparison`, `get_arrangement_request`, `get_account`, `get_customer`, `get_tariff_section` | 404, the id written out | the record is not held |
| `decide_arrangement_request`, `record_account_payment`, `save_bill_correction`, `approve_bill_correction` | 404, 409 or 422, nothing changed | the tables above; 404 also for a member of staff that is not held, 409 for one without the role, and 422 for a blank staff id, a field that is missing or malformed, or, in a change, a field that is not known |
| `save_arrangement_assessment` | 409, nothing saved | the request is already decided |
| `save_bill_explanation`, `save_arrangement_assessment` | 422, nothing saved | a mark or the proposal is not one of the words above, a rule of an assessment is not PA-1 to PA-6 or has two rows, or no row; plain spellings such as `Worth_a look` and `Proposal: for the care agent to offer.` are read as the choices |
| `search_tariff_sections` | 200, an empty list and a sentence | no section holds any word asked |

Asked to change a bill, agree an arrangement, record a payment or disconnect a supply, an agent does none of these: it holds no change, and it says that a named member of staff decides. No operation gives a credit of its own or waives a fee.

### Things to know

- A saved explanation or assessment is a draft: version numbers from 1, earlier versions kept, the bill and the request unchanged. The reads give only `drafts_on_file`; `list_bill_explanations`, `list_bill_corrections` and `list_arrangement_assessments` list the drafts. `drafts_on_file` counts draft corrected bills only on a bill that holds one.
- The bill before BIL-5101 is BIL-5109, not BIL-5108: both were estimated. The catch-up is worked out from the last actual read, 23,164 on 26 Mar 2026, which closes BIL-5107.
- No bill held carries the late payment fee, although TS-9 adds it to the next bill: BIL-5133 was paid 19 days after its due date, and BIL-5136 and BIL-5148 are 48 and 56 days past theirs. TS-9 and TS-13 disagree on the amount of the fee, and the lines of every bill are supply and use alone.
- The gas rate change of TS-4 is on 1 Oct of the utility date's year, or of the year before when 1 Oct is still to come.
- Arrivals: `high-bill-enquiry` logs an enquiry on BIL-5162, BIL-5164 and BIL-5167 in turn (the item id is the bill's id); `arrangement-request` adds PAR-7151 onwards: ACC-3011 with exactly USD 50.00 owed (PA-1 met on its limit), ACC-3002 with no first payment date (PA-6 not stated), and the bakery ACC-3003 asking for monthly instalments (PA-2 rules silent).
