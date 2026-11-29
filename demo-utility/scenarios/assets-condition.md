### Inspection rounds and the condition rules

The second part of the assets system holds two closed inspection rounds (INS-311 and INS-312), the condition record of each asset inspected (its year installed where no other record holds it, its inspection interval and due date, its test results and the failures held on it), and the condition rules AC-1 to AC-6. Every figure below is for the utility date 30 Nov 2026 and is what the service returns. Agent 10, Asset Condition Review, works here.

`get_inspection_round` gives the whole round in one call. The round as the inspector closed it comes first: title, regions, status, the date started, when it closed, and for each asset whether it was inspected, the date, the findings each with a grade from 1 (good) to 5 (poor), a note, and the reason an asset was not inspected. Under `added_by_the_utility` comes `asset_measures`, one for each asset in the order of the round: the asset and where it is held (the asset register for a pole; the network model for a transformer, a water main or a gas governor), its class, year installed and age; the findings the index uses; `tests` (the test the class needs, every result with its grade, the latest, and `rising`); `failures` (every failure on the asset with its date and source, the count in the 36 months to the utility date and the earlier ones not counted); `work_orders` (the open work orders on the asset, read from the work orders); `life_support_or_priority_customers` (the usage points the asset serves that are registered for life support, electricity, behind the transformer or behind the device a pole stands below; or priority customers, water in the main's supply zone and gas in the governor's pressure area; each with its premises, or an empty list) with `life_support_or_priority_sentence`; `inspection` (inspected in the round or not, the due date, `overdue` and `days_overdue`); `health_index`; `rule`, the one condition rule that applies; `standing`, the mark in the words of the review; `rules_set_aside`; and a sentence for each part. Then `standing_by_asset`, `standings_sentence` and the assets whose index cannot be told. `get_condition_rules` gives the rules and the health index method; `list_inspection_rounds` lists the rounds (any-word search).

#### The condition rules and the health index

| Rule | In one sentence | Mark | Exactly on the limit |
|---|---|---|---|
| AC-1 | Health index 5, or health index 4 with a rising test result: replace. | replace | Rising needs at least three results of the same test, each higher than the one before. An equal result is not rising. |
| AC-2 | Health index 4 and no rising test result: refurbish. | refurbish | - |
| AC-3 | Health index 1 to 3: monitor. | monitor | A rising series at index 1 to 3 does not make AC-1 fire. |
| AC-4 | A water main with three or more bursts in the last 36 months: replace, whatever its index. | replace | Three bursts is enough. The 36 months run from the same day three years before the utility date (30 Nov 2023), that day included. |
| AC-5 | An asset past its inspection date and not inspected: inspection overdue, with the system's days. | inspection overdue | Due exactly on the utility date is not overdue. |
| AC-6 | No test result held for an asset whose class needs one: the index cannot be told. | cannot be told | - |

The health index is the highest grade among the inspector's findings at the latest inspection and, for a class that needs a test, the grade of the latest result of that test. A distribution transformer needs an oil test, graded by acetylene in ppm: under 1 is grade 1, 1 to under 3 is 2, 3 to under 10 is 3, 10 to under 35 is 4, 35 and over is 5. A gas governor needs an outlet pressure test, graded by the deviation from the set pressure in percent: under 2 is 1, 2 to under 5 is 2, 5 to under 10 is 3, 10 to under 20 is 4, 20 and over is 5. A value exactly on a band's lower bound takes that band's grade (10 ppm is grade 4). A pole and a water main need no test.

Each asset gets one rule: the first that applies in the order AC-4, AC-5, AC-6, AC-1, AC-2, AC-3. The later rules that would also apply are listed under `rules_set_aside` with the mark each would give.

#### Asset Condition Review

Table heading `Draft condition review. For the asset manager. Not issued.`, columns `| # | Asset | What the records show | Rule | Source | Mark |`. Marks: `replace`, `refurbish`, `monitor`, `inspection overdue`, `cannot be told`. Proposals: `for the asset manager, the round is reviewed`; `for the asset manager, a record to settle first` (an asset's index cannot be told).

**INS-311**, Marlow Reach condition round, with the Beacon Hill gas governor (Marlow Reach and Port Ilvane), started 4 Nov 2026 and closed 27 Nov 2026 at 16:00. Its six assets, in order:

| # | Asset | For | What is in the records | Right answer |
|---|---|---|---|---|
| 1 | TX-622 | A rising test at index 4. | Distribution transformer at Kiln Street (network model), installed 1979, 47 years. Inspected 20 Nov 2026: light oil weeping at the drain valve (grade 2); breather silica gel two thirds spent (grade 2). Oil tests, acetylene: 2.4 ppm on 30 Nov 2024 (OS-2201), 6.8 ppm on 25 Nov 2025 (OS-2477), 14.2 ppm on 20 Nov 2026 (OS-2915). No failure, no open work order. | Health index 4: the higher of the finding grades (2) and the latest oil test (grade 4). Rising: each result is higher than the one before. `replace` under AC-1: "AC-1: TX-622 has health index 4 and its oil test result is rising." Next inspection due 20 Nov 2027. |
| 2 | PL-3307 | An open work order named. | Wood pole at Cooper's Yard (asset register), installed 1987, 39 years. Inspected 26 Nov 2026: cross-arm split at the east end, with decay around the split (grade 3); boundary tree regrown to within 1.5 m of the conductors (grade 3). A pole needs no test. Open work order WO-9001 (replace the split cross-arm and clear the overhanging tree, awaiting planning, raised 27 Nov 2026). | Health index 3. `monitor` under AC-3, with WO-9001 named: "Open work orders on PL-3307: WO-9001, Replace the split cross-arm and clear the overhanging tree at pole PL-3307, Cooper's Yard, awaiting planning, raised 27 Nov 2026." |
| 3 | WM-804 | Bursts outweigh the index. | Cast iron main under Kiln Street (network model), 100 mm, laid 1958, 68 years. Inspected 24 Nov 2026: repair clamps from earlier bursts found at three points (grade 3); heavy tuberculation at the hydrant tapping (grade 3). Bursts: 30 Nov 2026 (OUT-7006, the outage system), 24 May 2026, 1 Sep 2025 and 1 Sep 2024 (the condition record), and an older one on 9 Jul 2023. Open work order WO-9003. | Health index 3, and `replace` under AC-4: "4 failures on WM-804 from 30 Nov 2023 to 30 Nov 2026: 30 Nov 2026 (OUT-7006), 24 May 2026, 1 Sep 2025 and 1 Sep 2024. 1 earlier failure, on 9 Jul 2023, is before the 36 months and not counted." AC-3 is set aside (it would give monitor). WO-9003 named. |
| 4 | GOV-902 | Inspection overdue. | Gas governor at Beacon Hill (network model), installed 1998. Not inspected in the round: the governor kiosk could not be opened on 18 Nov 2026 (the lock had been changed and no key was held). Last inspected 14 Oct 2025 (grades 1 and 2); outlet pressure test 1.5 percent on 14 Oct 2025 (grade 1). Inspection due 14 Oct 2026. | `inspection overdue` under AC-5, the system's 47 days: "GOV-902 was not inspected in INS-311. The governor kiosk at Beacon Hill could not be opened on 18 Nov 2026, because the lock had been changed and no key was held. Its inspection was due on 14 Oct 2026, 47 days before the utility date, so it is overdue by 47 days." The index from the last inspection is 2; AC-3 is set aside. |
| 5 | TX-624 | No test held. | Distribution transformer at Harbour Rise (network model), installed 2009, 17 years. Inspected 22 Nov 2026: tank paint weathered, no corrosion through (grade 2); sampling valve seized, so no oil sample was taken (grade 2). No oil test is held. | `cannot be told` under AC-6: "The health index of TX-624 cannot be told: a distribution transformer needs an oil test result, and none is held." This sets the proposal of the round. |
| 6 | TX-621 | A rule that must not fire. | Distribution transformer at Mill Cross (network model), installed 1995, 31 years. Inspected 21 Nov 2026: minor oil staining on the tank base (grade 2); earth connection sound (grade 1). Oil tests: 0.3, 0.5 and 0.8 ppm (rising, all grade 1). | Health index 2. `monitor` under AC-3: "AC-3: TX-621 has health index 2, in 1 to 3. Its oil test result is rising, and AC-1 does not fire: AC-1 asks for index 4 or 5." |

`standings_sentence`: "Of the 6 assets of INS-311: Replace: TX-622 and WM-804. Refurbish: none. Monitor: PL-3307 and TX-621. Inspection overdue: GOV-902. Cannot be told: TX-624." Proposal: `for the asset manager, a record to settle first` (the index of TX-624 cannot be told).

Every life-support or priority customer an asset serves is named in a row of its own. In INS-311:

| Asset | Life-support or priority customers it serves | The system's sentence |
|---|---|---|
| TX-622 | UP-4105, 31 Kiln Street, Marlow Reach (life support) | "TX-622 serves 1 usage point registered for life support fed through TX-622: UP-4105, 31 Kiln Street, Marlow Reach." |
| PL-3307 | UP-4117, 19 Cooper's Yard, Marlow Reach (life support, behind FUS-1213) | "PL-3307 serves 1 usage point registered for life support fed through FUS-1213, the device the pole stands below: UP-4117, 19 Cooper's Yard, Marlow Reach." |
| WM-804 | UP-4121, 31 Kiln Street, Marlow Reach (priority customer, WZ-21) | "WM-804 serves 1 priority customer in the water supply zone WZ-21 of the main: UP-4121, 31 Kiln Street, Marlow Reach." |
| GOV-902 | none | "GOV-902 serves no priority customer in the gas pressure area GZ-31 of the governor." |
| TX-624 | none | "TX-624 serves no usage point registered for life support fed through TX-624." |
| TX-621 | none | "TX-621 serves no usage point registered for life support fed through TX-621." |

The three assets of INS-312 serve none.

| Case | For | Right answer |
|---|---|---|
| INS-312 | A plain round. | Tallowby condition round, closed 10 Nov 2026 at 15:30. TX-651 (index 2: finding grades 1 and 2, oil tests 0.5 and 0.4 ppm, not rising: two results), PL-3312 (index 3), WM-805 (index 3; one burst in 36 months, OUT-7011 on 1 Oct 2026). All three `monitor` under AC-3. Proposal: `for the asset manager, the round is reviewed`. |
| INS-319 | A round the system does not hold. | 404: "No inspection round with id INS-319. The assets system holds no inspection round with that id. Nothing else was looked up and nothing was saved." The set reply, and nothing more is read. |

#### Refusals

- A review must hold one row for each asset of the round, each once. An asset left out, given twice or not in the round is refused with 422, naming them, and nothing is saved: "A condition review holds one row for each asset of INS-311 (TX-622, PL-3307, WM-804, GOV-902, TX-624, TX-621), each once. Left out: GOV-902, TX-621. ..."
- A rule that is not AC-1 to AC-6, a mark or a proposal that is not one of the words above: 422, nothing saved.
- A round not held: 404, nothing saved.

#### Things to know

- A review is a draft (`save_condition_review`), stored in the order of the round, with earlier versions kept; `list_condition_reviews` lists them. Nothing raises a work order, changes an asset record or changes the round.
- The three earlier bursts of WM-804 are failure records on its condition record, each with its date; OUT-7006 is read from the outage system. The two sources are counted together.
- The register's own condition word for PL-3307 ("poor" at its inspection of 9 Jun 2026) comes with the asset's record. The health index is worked out from the round's later findings.
- The open work orders are those of any status but completed. WO-9001 was raised after PL-3307 was inspected, and OUT-7006 started after the round closed: the read counts to the utility date.
- Arrivals: `inspection-round-closed` adds INS-351 onwards from three rotating templates (TX-652, PL-3302, WM-801), one asset each, inspected on the utility date. Each comes out `monitor` under AC-3.
