## Table row (the condition part of the assets system; add its count to the assets row)

| assets (inspection rounds) | /assets | Inspection rounds with each asset's findings and grades; the condition record of each asset (year installed, inspection interval and due date, test results, failures); the condition rules AC-1 to AC-6 and the health index method | 5 (get_condition_rules, list_inspection_rounds, get_inspection_round, list_condition_reviews, save_condition_review) |

## Things to know

- The read of a round works out, for each asset: its age, the grade of each test result, whether a test series is rising (at least three results, each higher than the one before; equal is not rising), the failures in the 36 months to the utility date (its first day included), the open work orders, whether the inspection is overdue and by how many days (due exactly on the utility date is not overdue), the health index from 1 to 5, and the one rule that applies, the first of AC-4, AC-5, AC-6, AC-1, AC-2, AC-3, with the later rules set aside.
- The health index is the highest of the inspector's finding grades and the grade of the latest result of the test the class needs (an oil test for a transformer, an outlet pressure test for a gas governor). A value on a band's lower bound takes that band's grade.
- Each asset of a round names the usage points it serves that are registered for life support (electricity, behind a transformer or behind the device a pole stands below) or as priority customers (water in the main's zone, gas in the governor's area), with a sentence; an empty list and a sentence where there are none. In INS-311: TX-622 UP-4105, PL-3307 UP-4117, WM-804 UP-4121.
- Failures come from two places: the outages of the outage system on the asset (OUT-7006 on WM-804, OUT-7011 on WM-805) and the failures held on the asset's condition record.
- Condition records are keyed CR-<asset id> so that they do not collide with the asset ids of the network model and the register.
- A review is a draft of one row per asset of the round, stored in the round's order; an asset left out, repeated or not in the round is refused with 422. Nothing raises a work order or changes an asset record.
- Arrivals: `inspection-round-closed` adds INS-351 onwards from three rotating templates.
