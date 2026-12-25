| mes | /mes | Manufacturing execution: stoppages with their reason codes, production and scrap counts, batch records and shift logs | 0 |

Things to know

- One read gives each whole check, for example `get_downtime_review`; `get_downtime_week` (the MCP read) gives the week as held.
- A week is written YYYY-Wnn and runs seven days from its first day; a stoppage counts in the week it starts. Exactly 120 minutes of one cause on one line is above the limit.
- A month is written YYYY-MM; the company date's own month runs to the company date. A scrap rate exactly on the work centre's target is within it; a work centre with no production count for the month cannot be told.
- A critical step of a batch record signed twice by the same person is unsigned; a lot released on the day of the batch is released; a result exactly on a limit is within.
- A line at exactly 95 per cent of plan is on plan; a line with a stoppage open at the end of the shift is stopped; a hold released before the end of the shift is not carried over.
- Arrival: `batch-record-closed` (BR-4170 onwards), from two rotating templates.
- A suspect lot LOT-7501 to LOT-7506 is traced by `get_lot_trace` through the lots made from it to the stock left, the units in the plant and the units shipped to each customer (RY-1 to RY-5).
- Arrival: `lot-held-as-suspect` (LOT-7570 onwards), from two rotating templates.
- `get_mes_decision_rules` gives the rules a change by a named member of staff is held to: who may decide, that a decision is recorded once, and the conditions of each decision (DR-1, DR-2, DR-3, DR-8).
- `decide_batch_release` (change) records the quality assurance reviewer's decision on a batch record: release, reject or send back. DR-8 allows one of the three for each result of the check, and it is taken once.
