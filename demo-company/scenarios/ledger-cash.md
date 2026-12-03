### Cash Forecast Preparation

`get_cash_forecast` (parameter `week_starting`: 30 Nov 2026 or 2026-11-30; empty, today or a hyphen is the first day of the company's week) gives one cash forecast input CFW-<date> whole with the 13 weeks worked out; `save_cash_forecast` saves the forecast as a draft and `list_cash_forecasts` lists the drafts. An input holds the cash across the group's bank accounts at the start, the minimum cash balance, each customer's average days late, and the items: open customer invoices (with any dispute), open vendor invoices and the payment calendar's payroll, tax, rent and loan payments, each with its id CFI-<n>, who it is with, its due date or none and its amount. Inputs are held for the weeks starting 9 Nov, 16 Nov, 23 Nov and 30 Nov 2026; a date with none answers 404 with the date written out.

#### The cash forecast rules

| Rule | What it says |
|---|---|
| FC-1 | 13 weeks of seven days from the day the forecast starts; week 1 opens with the cash at the start, each week with the week before's closing; an item after week 13 is left out. |
| FC-2 | A customer invoice is counted in the week of its due date plus the customer's average days late. |
| FC-3 | A disputed customer invoice is left out of every week. |
| FC-4 | A vendor invoice is counted in the week of its due date. |
| FC-5 | Payroll, tax, rent and loan payments are counted in the week of the calendar's date. |
| FC-6 | A week closing below the minimum cash balance of USD 250,000.00 is named; exactly USD 250,000.00 is not below it. |
| FC-7 | An item with no due date cannot be placed: it is listed apart and left out of every week. |

FP-38 of the finance policy restates FC-1 to FC-7 word for word. Marks: `at or above minimum`, `below minimum`, `left out`, `cannot tell`, `worked out` (the assumptions). Rows: the 13 weeks, then each item left out, each item not placed, then the assumptions. Proposal, the first that holds: any `cannot tell`, "for the treasury analyst, items with no date first"; any `below minimum`, "for the treasury analyst, weeks below the minimum first"; otherwise "for the treasury analyst, ready to share".

| Week starting | Right answer |
|---|---|
| 30 Nov 2026 (CFW-2026-11-30; also the week read when the field is empty) | Opening USD 410,000.00; week 1 closes at USD 429,000.00; every week at or above the minimum; CFI-0901, Dellow Construction (CUS-603), USD 22,400.00, disputed, left out (FC-3); closing after week 13 USD 828,600.00. Proposal: ready to share |
| 23 Nov 2026 (CFW-2026-11-23) | The tax payment CFI-1901, USD 335,000.00, in week 3 (7 Dec 2026 to 13 Dec 2026): week 3 closes at USD 209,100.00, USD 40,900.00 below; week 4 at USD 179,200.00, USD 70,800.00 below; week 5 at USD 201,000.00, USD 49,000.00 below. Proposal: weeks below the minimum first |
| 16 Nov 2026 (CFW-2026-11-16) | CFI-2901, Kilnmoor Water Company (CUS-610), USD 48,000.00, no due date: not placed, cannot tell (FC-7); closing after week 13 USD 820,600.00. Proposal: items with no date first |
| 9 Nov 2026 (CFW-2026-11-09) | The loan payment CFI-3901, USD 79,000.00, takes week 1 to exactly USD 250,000.00, which is not below the minimum (the rule that must not fire); closing after week 13 USD 649,600.00. Proposal: ready to share |
| 7 Dec 2026 | 404: "No cash forecast input is held for the week starting 7 Dec 2026." Nothing is saved |

A saved forecast is a draft on the input with its version; the input's read only counts the drafts on file. No cash is moved.
