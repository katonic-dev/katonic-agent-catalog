### Food inspection due lists

The eighth part of the licensing system holds a risk category, A to E, for eight food businesses at premises (FRC-5801 to FRC-5808), set by STF-404 Linnea Drake, environmental health manager, and the intervention frequencies IF-1 to IF-5: category A every 6 months, B every 12, C every 18, D every 24 and E every 36. The next food inspection falls due that many months after the last one, which is the latest food inspection report held at the premises or, where none is held, the date the category records. The system plans the authority's month and the three after it, 2026-11 to 2027-02. Premises Inspection Due List works here; Premises Pre-Inspection Brief prepares a visit once it is booked.

`get_inspection_due_list` gives a month (YYYY-MM) whole in one call: the month's row with its counts, then each food premises listed by its due date, each with a standing (due this month, overdue, records disagree, no category). A due date on the first or last day of the month is in that month. The authority's month also lists every inspection overdue at the authority's date and every food premises with an inspection but no risk category, so each is listed once. `save_inspection_due_list` saves a draft and `list_inspection_due_lists` lists the drafts.

#### Premises Inspection Due List

Table heading `Draft food inspection due list. For the environmental health manager. No visit is booked.` Columns `| # | Month or premises | What the records show | Source | Standing |`. Proposals, the first that holds: `for the environmental health manager, the records disagree: settle them before the visits are booked`; `for the environmental health manager, inspections are overdue: book them first`; `for the environmental health manager, premises have no risk category: set one before a visit is due`; `for the environmental health manager, the inspections due in the month are listed: book them`; `for the environmental health manager, no inspection falls due in the month`.

| Case | What it is for | Right answer |
|---|---|---|
| 2026-12 | Two due, one on the last day of the month; a category that names a closed business. | PRM-1135 Saltmarsh Fish Bar, category B, last food inspection INR-5460 on 2 Dec 2025, next due on 2 Dec 2026: due this month. PRM-1151 Ferry Row Repair Cafe, category E, no food inspection report held, the category records 31 Dec 2023, next due on 31 Dec 2026, the last day of the month: due this month. PRM-1111: FRC-5808 names BUS-2122 Cinder Lane Cafe, closed, and the registry holds BUS-2123 Marsh Lane Takeaway there: records disagree, neither chosen. PRM-1150, due on 1 Jan 2027, is not listed. Proposal: the records disagree. |
| 2026-11 | The authority's month: an overdue inspection and a premises with no category. | No inspection falls due in November. PRM-1139 Furnace Row Coffee Roasters, category A, last food inspection INR-5461 on 10 Feb 2026, next due on 10 Aug 2026: overdue by 112 days at 30 Nov 2026. PRM-1130 Northgate Canteen, food inspection INR-5403 on 26 Nov 2026, no risk category: no due date. Proposal: inspections are overdue. |
| 2027-01 | One due on the first day of the month. | PRM-1150 Kiln Quarter Residents' Association, category E, the category records 1 Jan 2024, next due on 1 Jan 2027, the first day of the month: due this month. PRM-1151 is not listed. Proposal: the inspections due are listed. |
| 2027-02 | Nothing due. | The month's row alone. Proposal: no inspection falls due in the month. |
| 2027-06 | A month the system does not plan. | 404 that names 2027-06 and says nothing was saved. |

#### Things to know

- A due list is a draft with earlier versions kept. No category is set and no visit is booked.
- The premises whose next inspection falls after February 2027 (PRM-1104, PRM-1118, PRM-1121) are counted in the month's row and not listed.
