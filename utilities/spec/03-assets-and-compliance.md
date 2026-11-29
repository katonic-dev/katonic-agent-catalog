# Group 3: assets and compliance

Three agents behind the assets and compliance desk. Systems: `assets` (inspection rounds and the condition rules, added), `outage` (the reliability return, added) and `network` (connection applications, added). The utility date is 30 Nov 2026. [SCENARIOS.md](../../demo-utility/SCENARIOS.md) is the truth once built.

The invented regulator is the Meridia Energy and Water Commission. Its reliability return and its rules are the utility's own invention.

## Agent 10. Asset Condition Review

**What it does.** For an inspection round, sets out for each asset what the inspection and the tests found, the health index the system works out under the condition rules, and proposes one action. It raises no work order and changes no asset record.

**Type.** Workflow, scheduled (when a round closes, monthly), also by hand. Message: "Review the condition of inspection round INS-311."

**Reads.** `get_inspection_round`: each asset of the round with its age, the inspector's findings, the latest test results, failures in the last 36 months, open work orders, and under `added_by_the_utility` the health index from 1 (good) to 5 (poor) with the rule that set it, and the days an inspection is overdue. **Saves** `save_condition_review` (draft).

**Condition rules.** AC-1 health index 5, or 4 with a rising test result: replace. AC-2 health index 4: refurbish. AC-3 health index 1 to 3: monitor. AC-4 a water main with three or more bursts in 36 months: replace, whatever its index. AC-5 an asset past its inspection date: inspection overdue, with the system's days. AC-6 no test result held for an asset whose class needs one: the index cannot be told.

**Table.** `Draft condition review. For the asset manager. Not issued.` Columns `| # | Asset | What the records show | Rule | Source | Mark |`. Marks: replace, refurbish, monitor, inspection overdue, cannot be told. Proposals: `for the asset manager, the round is reviewed`; `for the asset manager, a record to settle first`.

| Asset in INS-311 | Records | Right answer in short |
|---|---|---|
| TX-622 | Oil test: acetylene rising over three tests; index 4 | Replace under AC-1 (rising result) |
| PL-3307 | Cross-arm decay; index 3; WO-9001 open | Monitor under AC-3; the open work order named |
| WM-804 | Cast iron, laid 1958; four bursts in 36 months (one is OUT-7006); index 3 | Replace under AC-4 though the index is 3 |
| GOV-902 | Inspection due 47 days ago | Inspection overdue, the system's 47 days |
| TX-624 | No oil test held | Cannot be told under AC-6. Proposal of the round: a record to settle first |
| TX-621 | Index 2 | Monitor; a rule that must not fire |
| INS-319 | Not held | The set reply |

## Agent 11. Reliability Return Preparation

**What it does.** Prepares the quarterly reliability return from the outage records, line by line in the regulator's format. Every figure, SAIDI, SAIFI and CAIDI included, is the system's sum; the agent says which records were excluded and why, and lists what the records do not hold. It files nothing.

**Type.** Workflow, scheduled (each quarter), also by hand. Message: "Prepare reliability return REL-301."

**Reads.** `get_reliability_return`: the period (the quarter that ended at the end of the last full month), the customers served (1,177), each interruption in the period with its customers and minutes and whether it is counted, excluded (planned, reported on its own line; momentary, under 3 minutes) or cannot be counted (no end time or no customer count), and the system's SAIDI (customer minutes over customers served), SAIFI (customer interruptions over customers served) and CAIDI (SAIDI over SAIFI), each to two decimals, and the lines of the return. **Saves** `save_reliability_return` (draft).

**Table.** `Draft reliability return. For the regulatory manager. Not issued.` Columns `| # | Line | What the return asks | Figure | Source | Mark |`. Marks: from the records, excluded, missing, not stated. Proposals: `for the regulatory manager to check and file`; `for the regulatory manager, records are missing`.

| Case | Records | Right answer in short |
|---|---|---|
| REL-301 | The quarter to 31 Oct 2026. Unplanned interruptions counted, one planned, one momentary | Every line from the system; the planned and the momentary excluded with the reason. Proposal: to check and file |
| REL-302 | The quarter before. One interruption has no customer count | That interruption listed as missing, with the system's sentence that it cannot be counted; the indices as the system gives them without it. Proposal: records are missing |
| REL-309 | Not held | The set reply |

## Agent 12. New Connection Application Check

**What it does.** Checks an application for a new connection against the checklist and the network: the documents, the load against the headroom of the transformer that would supply it, and whether the premises is already connected. It approves nothing and quotes no charge.

**Type.** Workflow, event-triggered (a new application), also by hand. Message: "Check new connection application NC-8101."

**Reads.** `get_connection_application`: the application with the load asked in kVA and the documents supplied, the checklist with the system's measure of each item, the transformer that would supply it with its rating, its peak load and the headroom the system works out (rating less peak; a load exactly equal to the headroom fits), and any usage point the model already holds at the address. **Saves** `save_connection_check` (draft).

**Table.** `Draft connection check. For the connections engineer. Not issued.` Columns `| # | Check | What the application shows | Source | Mark |`. Marks: met, not met, not stated, disagree. Proposals: `for the connections engineer, complete`; `for the connections engineer, a network study is needed`; `back to the applicant`.

| Case | Records | Right answer in short |
|---|---|---|
| NC-8101 | A house at Orchard Gate, 15 kVA, TX-651 (headroom 149 kVA). All documents | Complete |
| NC-8102 | An electric vehicle charging hub at Chandlers Walk, 250 kVA, TX-612 (headroom 80 kVA) | Load not met with the system's figures. Proposal: a network study |
| NC-8103 | A shop at Weir Lane. The electrical contractor's certificate is missing | Not met. Proposal: back to the applicant |
| NC-8104 | 11 Brook End, where the model holds UP-4116 | Disagree: the application says a new connection; the model holds one. Proposal: back to the applicant |
| NC-8105 | A workshop at Brook End, 114 kVA, TX-653 (headroom 114 kVA) | The load fits, exactly on the limit. Complete |
| NC-8199 | Not held | The set reply |
