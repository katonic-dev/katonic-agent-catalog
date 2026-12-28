### Downtime Cause Review

The weeks 2026-W45 to 2026-W48, the four weeks before the company date's week, with the stoppages STP-7101 to STP-7133; STP-7141, on the company date, falls in 2026-W49, which is not held, and so is 2026-W30. Every other stoppage keeps its week and its day of the week on any company date, so the four weeks hold the same cases. `get_downtime_review` gives the whole case in one call; `get_dt_rules` gives DT-1 to DT-4, `list_reason_codes` the reason codes and `list_stoppages` the stoppages.

| Rule | What is worked out |
|---|---|
| DT-1 | A week runs seven days from its first day; a stoppage counts in the week it starts, even when it runs past the end of the week. |
| DT-2 | The minutes of the stoppages with the same reason code on the same line, added up: at least 120 minutes is above the limit; exactly 120 is above it. |
| DT-3 | A stoppage without a reason code is a row of its own, and its cause cannot be told. |
| DT-4 | The proposal, the first that holds: cannot tell; causes above the limit to look at; no cause above the limit. |

Table heading `Draft downtime review. For the production manager. Not acted on.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `above limit`, `within limit`, `cannot tell`. Proposals, the first that applies: `for the production manager, cannot tell: stoppages without a reason code`; `for the production manager, causes above the limit to look at`; `for the production manager, no cause above the limit`. Saved with `save_downtime_review` (draft); `list_downtime_reviews` lists the drafts; `get_downtime_week` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| 2026-W48 | a cause above the limit, and a stoppage late on the last day that counts in the week | 3 rows. LN-11 RC-MECH (DT-2) above limit: LN-11 Housing machining line, RC-MECH mechanical failure: 3 stoppages, 135 minutes, at least the limit of 120 minutes: STP-7101 (45 minutes from 23 Nov 2026 at 06:40: "Spindle stalled under load."); STP-7102 (50 minutes from 25 Nov 2026 at 10:15: "Spindle stalled again, reset twice."); STP-7103 (40 minutes from 27 Nov 2026 at 13:05: "Pallet changer jammed."). | for the production manager, causes above the limit to look at |
| 2026-W47 | exactly 120 minutes, which is above the limit | 2 rows. LN-21 RC-ELEC (DT-2) above limit: LN-21 Seal compound and moulding line, RC-ELEC electrical failure: 2 stoppages, 120 minutes, at least the limit of 120 minutes: STP-7111 (70 minutes from 16 Nov 2026 at 07:20: "Mixer drive tripped."); STP-7112 (50 minutes from 19 Nov 2026 at 15:45: "Mixer drive tripped, fuse replaced."). | for the production manager, causes above the limit to look at |
| 2026-W46 | every cause within the limit, one at 119 minutes | 2 rows. Every row within limit | for the production manager, no cause above the limit |
| 2026-W45 | a stoppage closed without a reason code | 2 rows. LN-12 RC-MECH (DT-2) above limit: LN-12 Pump assembly line, RC-MECH mechanical failure: 2 stoppages, 150 minutes, at least the limit of 120 minutes: STP-7131 (90 minutes from 3 Nov 2026 at 08:30: "Press-fit fixture broke."); STP-7132 (60 minutes from 6 Nov 2026 at 14:00: "Press-fit fixture slipping.").; STP-7133 (DT-3) cannot tell: STP-7133 on LN-21 Seal compound and moulding line: 25 minutes from 5 Nov 2026 at 14:10, closed by EMP-429 Idris Vale with no reason code; the operator wrote: "Press stopped, not sure why.". The cause cannot be told. | for the production manager, cannot tell: stoppages without a reason code |
| 2026-W30 | not held | `get_downtime_review` answers 404: "No downtime week with id 2026-W30. The MES holds no downtime week with that id. Nothing else was looked up and nothing was saved." | nothing saved |
