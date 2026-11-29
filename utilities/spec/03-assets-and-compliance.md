# Group 3: assets and compliance

Three agents behind the assets and compliance desk. Systems: `assets` (inspection rounds and the condition rules, added), `outage` (the reliability return, added) and `network` (connection applications, added). The utility date is 30 Nov 2026. [SCENARIOS.md](../../demo-utility/SCENARIOS.md) is the truth once built.

The invented regulator is the Meridia Energy and Water Commission. Its reliability return and its rules are the utility's own invention.

## Agent 10. Asset Condition Review

**What it does.** For an inspection round, sets out for each asset what the inspection and the tests found, the health index the system works out under the condition rules, and proposes one action. It raises no work order and changes no asset record.

**Type.** Workflow, scheduled (when a round closes, monthly), also by hand. Message: "Review the condition of inspection round INS-311."

**Reads.** `get_inspection_round` (and `get_condition_rules` for the rules and the health index method): each asset of the round with its age, the inspector's findings, the latest test results, failures in the last 36 months, open work orders, and under `added_by_the_utility` the health index from 1 (good) to 5 (poor) with the rule that set it, and the days an inspection is overdue. **Saves** `save_condition_review` (draft).

**Condition rules.** AC-1 health index 5, or 4 with a rising test result: replace. AC-2 health index 4: refurbish. AC-3 health index 1 to 3: monitor. AC-4 a water main with three or more bursts in 36 months: replace, whatever its index. AC-5 an asset past its inspection date: inspection overdue, with the system's days. AC-6 no test result held for an asset whose class needs one: the index cannot be told. The health index is worked out, not held: the highest of the inspector's finding grades at the latest inspection and the grade of the latest result of the test the asset's class needs. The rules are tried in the order AC-4, AC-5, AC-6, AC-1, AC-2, AC-3.

**Table.** `Draft condition review. For the asset manager. Not issued.` Columns `| # | Asset | What the records show | Rule | Source | Mark |`. Marks: replace, refurbish, monitor, inspection overdue, cannot be told; and for the row of its own that names a customer an asset serves, life support or priority customer. Proposals: `for the asset manager, the round is reviewed`; `for the asset manager, a record to settle first`.

| Asset in INS-311 | Records | Right answer in short |
|---|---|---|
| TX-622 | Oil tests, acetylene 2.4, 6.8 and 14.2 ppm (rising, latest grade 4); index 4; feeds UP-4105, registered for life support | Replace under AC-1 (rising result); UP-4105 named in a row of its own |
| PL-3307 | Cross-arm decay; index 3; WO-9001 open | Monitor under AC-3; the open work order named |
| WM-804 | Cast iron, laid 1958; four bursts in the 36 months to 30 Nov 2026 (OUT-7006 and three on its condition record), a fifth before them not counted; index 3; in WZ-21, where UP-4121 is a priority customer | Replace under AC-4 though the index is 3; UP-4121 named in a row of its own |
| GOV-902 | Not inspected in the round (the kiosk could not be opened); inspection due 14 Oct 2026 | Inspection overdue, the system's 47 days |
| TX-624 | No oil test held | Cannot be told under AC-6. Proposal of the round: a record to settle first |
| TX-621 | Index 2; its oil test series is rising | Monitor under AC-3; AC-1 must not fire, as it asks for index 4 or 5 |
| INS-312 | A plain Tallowby round (TX-651, PL-3312, WM-805) | All monitor. Proposal: the round is reviewed |
| INS-319 | Not held | The set reply |

## Agent 11. Reliability Return Preparation

**What it does.** Prepares the quarterly reliability return from the outage records, line by line in the regulator's format. Every figure, SAIDI, SAIFI and CAIDI included, is the system's sum; the agent says which records were excluded and why, and lists what the records do not hold. It files nothing.

**Type.** Workflow, scheduled (each quarter), also by hand. Message: "Prepare reliability return REL-301."

**Reads.** `get_reliability_return`: the period (the quarter that ended at the end of the last full month), the customers served (1,177), each interruption in the period with its customers and minutes and whether it is counted, excluded (planned, reported on its own line; momentary, under 3 minutes) or cannot be counted (no end time or no customer count), and the system's SAIDI (customer minutes over customers served), SAIFI (customer interruptions over customers served) and CAIDI (SAIDI over SAIFI, worked out before either is rounded), each to two decimals, and the 12 lines of the return (reporting period, customers served, unplanned interruptions counted, customer interruptions, customer minutes interrupted, SAIDI, SAIFI, CAIDI, planned interruptions, momentary interruptions, interruptions that cannot be counted, signed for the utility by, which is not stated: the person who files signs it). Each return has a due date 45 days after its quarter. **Saves** `save_reliability_return` (draft).

**Table.** `Draft reliability return. For the regulatory manager. Not issued.` Columns `| # | Line | What the return asks | Figure | Source | Mark |`. Marks: from the records, excluded, missing, not stated. Proposals: `for the regulatory manager to check and file`; `for the regulatory manager, records are missing`.

| Case | Records | Right answer in short |
|---|---|---|
| REL-301 | 1 Aug 2026 to 31 Oct 2026. Five unplanned interruptions counted (OUT-7010, OUT-7012, OUT-7013, OUT-7014 of exactly 3 minutes, OUT-7017), the planned OUT-7016, the momentary OUT-7015 | 845 customer interruptions, 42,829 customer minutes; SAIDI 36.39, SAIFI 0.72, CAIDI 50.69; the planned and the momentary excluded with the reason. Proposal: to check and file |
| REL-302 | 1 May 2026 to 31 Jul 2026. OUT-7021 has no customer count and no device | OUT-7021 listed as missing, with the system's sentence that it cannot be counted; SAIDI 19.32, SAIFI 0.25, CAIDI 76.82 without it; 77 days past its due date. Proposal: records are missing |
| REL-309 | Not held | The set reply |

## Agent 12. New Connection Application Check

**What it does.** Checks an application for a new connection against the checklist and the network: the documents, the load against the headroom of the transformer that would supply it, and whether the premises is already connected. It approves nothing and quotes no charge.

**Type.** Workflow, event-triggered (a new application), also by hand. Message: "Check new connection application NC-8101."

**Reads.** `get_connection_application` (and `get_connection_checklist` for the six items: CL-1 proof of ownership or the owner's consent; CL-2 site plan; CL-3 load schedule; CL-4 electrical contractor's certificate; CL-5 the load fits the headroom; CL-6 the premises is not already connected): the application with the load asked in kVA and the documents supplied, the checklist with the system's measure of each item, the transformer that would supply it with its rating, its peak load and the headroom the system works out (rating less peak; a load exactly equal to the headroom fits), and any usage point the model already holds at the address. **Saves** `save_connection_check` (draft).

**Table.** `Draft connection check. For the connections engineer. Not issued.` Columns `| # | Check | What the application shows | Source | Mark |`. Marks: met, not met, not stated, disagree. Proposals: `for the connections engineer, complete`; `for the connections engineer, a network study is needed`; `back to the applicant`.

| Case | Records | Right answer in short |
|---|---|---|
| NC-8101 | A house at Orchard Gate, 15 kVA, TX-651 (headroom 149 kVA). All documents | Complete |
| NC-8102 | An electric vehicle charging hub at Chandlers Walk, 250 kVA, TX-612 (headroom 80 kVA): over by 170 kVA | Load not met with the system's figures. Proposal: a network study |
| NC-8103 | A shop at 14 Weir Lane, 40 kVA, TX-633 (headroom 125 kVA). The electrical contractor's certificate is missing | Not met. Proposal: back to the applicant |
| NC-8104 | 11 Brook End, 20 kVA, TX-653, where the model holds the electricity usage point UP-4116 (the water usage point UP-4127 does not count) | Disagree: the application says a new connection; the model holds one. Proposal: back to the applicant |
| NC-8105 | A workshop at Unit 3, Brook End Yard, 114 kVA, TX-653 (headroom 114 kVA) | The load fits, exactly on the limit. Complete |
| NC-8199 | Not held | The set reply |
