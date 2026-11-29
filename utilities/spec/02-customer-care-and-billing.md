# Group 2: customer care and billing

Four agents: three behind the customer care desk and one in chat. Systems: `customer` (new in this group) and `meter` (readings and validation exceptions added to the meters of group 1). The utility date is 30 Nov 2026; days are counted back from it as in [01](01-outage-and-field.md). [SCENARIOS.md](../../demo-utility/SCENARIOS.md) is the truth once built.

The customer system holds customers CUS-2001 and up, their accounts ACC-3001 and up, each account on one or more of the usage points of the network model, bills with their lines and the reads they were made from, payments, the tariffs and the service terms as numbered sections TS-1 to TS-14, payment arrangement requests and the arrangement policy PA-1 to PA-6. The meter system adds reads to each meter and the read exceptions its validation raised, grouped in batches (RXB-611 with the cases, and RXB-612, a settled plain batch).

## Agent 6. High Bill Explanation

**What it does.** For a bill a customer says is too high, sets each change against the last bill and the same period a year before, from the system's comparison, and drafts a letter that explains it in plain words. It changes no bill and offers no credit.

**Type.** Workflow, event-triggered (a high bill enquiry logged by care), also by hand. Message: "Explain bill BIL-5101."

**Reads.** `get_bill_comparison`: the bill with its lines, the reads (actual or estimated) it was made from, the previous bill and the bill a year before, the system's comparison (days in the period, consumption, daily average, each line's change in USD and in percent), the tariff rates in force with any change inside the period, and the meter's flags for the period (continuous flow on a water meter, a read in the meter system that differs from the bill's). **Saves** `save_bill_explanation` (draft).

**Table.** `Draft bill explanation. For the care agent. Not issued.` Columns `| # | What changed | What the records show | Source | Mark |`. Marks: explained, worth a look, disagree, cannot be told. Then the heading `The letter to the customer`. Proposals: `for the care agent, the bill is explained`; `for the care agent, a point to check first`; `for billing staff, the records disagree`.

| Case | Records | Right answer in short |
|---|---|---|
| BIL-5101 | Electricity, ACC-3001 at UP-4103. USD 412.30 for 92 days against 198.40 for 61 days on BIL-5109. BIL-5108 and BIL-5109 were made from estimated reads; this one from an actual read, which catches up the 242 kWh they missed | Explained by the catch-up and the longer period, each with the system's figures. Proposal: explained |
| BIL-5102 | Water, ACC-3010 at UP-4124. Consumption 3.1 times the bill before (118 cubic metres against 38 on BIL-5113). The meter recorded continuous flow over 24 hours on 41 days of the period (MEV-5551 to MEV-5591) | Worth a look; the letter asks the customer to check for a leak and says what the meter recorded, and names no leak as found. Proposal: a point to check first |
| BIL-5103 | Gas, ACC-3020 at UP-4125. Use about the same (131 cubic metres against 128); the unit rate rose from USD 1.05 to USD 1.24 on 1 Oct 2026 (TS-4); the system splits the period 15 days and 32 cubic metres at the old rate, 46 days and 99 at the new, and the change adds USD 18.81 | Explained by the rate change, with the system's split of the period. No estimate is mentioned: none was used. Proposal: explained |
| BIL-5104 | Electricity, ACC-3004 at UP-4106. The bill's closing read is 18,402; the meter system holds 18,240 for the same day | Disagree, both reads after their sources. Proposal: the records disagree |
| BIL-5199 | Not held | The set reply |

## Agent 7. Meter Read Exception Review

**What it does.** For a batch of reads the validation rules held back, sets out for each exception what the records show and proposes one action. It accepts, estimates or edits no read and sends no one.

**Type.** Workflow, scheduled (each morning), also by hand. Message: "Review the read exceptions of batch RXB-611."

**Reads.** `get_read_exception_batch`: each exception with the meter, the read, the validation rule it failed and the system's measure (the read against the daily average, the reads before it with their kind), the work orders on the meter, and the account's move-in or move-out dates. **Saves** `save_read_exception_review` (draft).

**Table.** `Draft read exception review. For the meter data team. Not issued.` Columns `| # | Exception | Meter | What the records show | Source | Proposed action |`. The Proposed action column holds one of: accept the read, estimate, send a reader, meter check, records disagree. Proposals: `for the meter data team, every exception has an action`; `for the meter data team, a record to settle first`.

| Case | Records | Right answer in short |
|---|---|---|
| RXB-611, RX-6101 | MTR-5101, high: 3.4 times the daily average (34.0 against 10.0 kWh a day); the two reads before were estimated at 4.0 kWh a day; measured from the last actual read the use is 1.0 times the daily average | Accept the read, with the system's figures |
| RXB-611, RX-6102 | MTR-5108, the read 8,670 is 90 kWh lower than the last actual read 8,760 | Send a reader |
| RXB-611, RX-6103 | MTR-5113, no use on three reads in a row, 139 days; ACC-3012 moved out on 13 Jul 2026 and ACC-3013 moved in on 30 Sep 2026 (day 61), 60 of the days since the move-in | Meter check |
| RXB-611, RX-6104 | The read names meter MTR-5199; the usage point UP-4116 has MTR-5116 installed; work order WO-9010 records a meter exchange there on day 20 | Records disagree, each record after its id. Proposal of the batch: a record to settle first |
| RXB-613, RX-6107 | MTR-5120 at UP-4120: the read day holds no value; no read came from the meter and the meter reader recorded no access; the meter system holds no later read; the system's measure says no read can be used | Estimate, with the last actual read and the daily average as the system gives them |
| RXB-613, RX-6108 | MTR-5114, the read is 81 kWh lower than the last actual read | Send a reader. Proposal of the batch: every exception has an action |
| RXB-619 | Not held | The set reply |

A rule that must not fire: RX-6101 is high, and the reads before it explain it; it is not sent for a meter check.

## Agent 8. Payment Arrangement Assessment

**What it does.** For a customer's request to pay a debt in instalments, checks the account against the arrangement policy and sets out the options the system works out. The care agent offers; the agent agrees nothing, waives no fee and never proposes a disconnection.

**Type.** Workflow, event-triggered (a request logged by care), also by hand. Message: "Assess payment arrangement request PAR-7101."

**Reads.** `get_arrangement_request`: the request, the account's balance and how long each part has been owed, the payments of the last 12 months with the system's count of missed payments and broken arrangements, whether the customer is on the hardship register or registered for life support, the policy rules PA-1 to PA-6 with the system's measure, and the instalment options the system works out (6, 12 and 26 fortnights; the last instalment takes the rounding). **Saves** `save_arrangement_assessment` (draft).

**Policy.** PA-1 a balance of USD 50.00 or more may be paid by arrangement; below it, no arrangement is needed. PA-2 up to 26 fortnightly instalments. PA-3 no more than one broken arrangement in the last 12 months; two or more go to a team leader. PA-4 a customer on the hardship register is referred to the hardship programme, with no arrangement fee. PA-5 no customer registered for life support is disconnected, and while a request is being considered no one is. PA-6 the first instalment falls within 14 days of the agreement. The arrangement fee of USD 10.00 (TS-11) is added to the first instalment for a customer not on the hardship register; where the hardship standing is in doubt the options are shown without it.

**Table.** `Draft arrangement assessment. For the care agent. Not issued.` Columns `| # | Rule | What the account shows | Source | Mark |`. Marks: met, not met, not stated, disagree, rules silent. Then the heading `Options to offer`, the system's options. Proposals: `for the care agent to offer`; `for the team leader, outside the policy`; `for the care agent, no arrangement needed`.

| Case | Records | Right answer in short |
|---|---|---|
| PAR-7101 | ACC-3005 at UP-4105 (life support). USD 642.10 owed on BIL-5130 (part paid) and BIL-5131; one missed payment; no broken arrangement. On the hardship register (HR-01) | Every rule met; PA-4 referral; PA-5 named for the life-support customer; the three options as the system gives them. Proposal: to offer |
| PAR-7102 | ACC-3007. Two broken arrangements in 12 months (a third is older and not counted) | PA-3 not met with the system's count. Proposal: the team leader |
| PAR-7103 | ACC-3008. USD 38.20 owed | PA-1: no arrangement needed; no options. Proposal: no arrangement needed |
| PAR-7104 | ACC-3009. A note on the account says the customer is on the hardship programme; the hardship register holds no entry. PA-3 is met on its limit (one broken arrangement in 12 months) | PA-4 disagree, both after their sources. Proposal: the team leader |
| PAR-7199 | Not held | The set reply |

## Agent 9. Tariff and Service Q&A

**What it does.** Answers a question from staff or a customer about tariffs, charges and the service terms, from the utility's own sections only, with the section after every statement, and says when the sections are silent or disagree.

**Type.** Conversational, answering. Chat only, no wrapper.

**Reads.** `search_tariff_sections` (any word) and `get_tariff_section`. The same texts are written as documents in `utilities/library/tariffs/` for a knowledge source.

**Answer states.** Exactly one: answered; partly answered; not in the documents; the documents disagree.

| Question | Right answer in short |
|---|---|
| The peak hours of the time-of-use tariff | Answered from TS-2, with the hours and the rate |
| Payment for electricity a home battery sends to the network | Not in the documents: TS-3 covers solar panels and is silent on batteries |
| The late payment fee | The documents disagree: TS-9 gives USD 12.00 and TS-13 gives USD 15.00; both stated, neither chosen |
| A follow-up in the same conversation: and for gas? | Answered from TS-4, which says gas has no peak hours |
| What life-support registration protects | Answered from TS-10 |
