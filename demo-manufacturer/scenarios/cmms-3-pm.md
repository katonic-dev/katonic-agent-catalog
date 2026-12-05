### Preventive Maintenance Compliance Report

Maintenance report scopes PMR-8201 to PMR-8203, each a set of lines; PMR-8299 is not held. The preventive maintenance tasks PMT-8211 to PMT-8252 are added on the assets of the CMMS; PMT-8213 was completed late, PMT-8215 is overdue on an asset of criticality A, PMT-8234 is overdue on one of criticality B, and PMT-8252 is recorded as completed with no day, on purpose. `get_pm_compliance` gives the whole case in one call; `get_pm_compliance_rules` gives PM-1 to PM-5 and `list_pm_tasks` lists the tasks.

| Rule | What is worked out |
|---|---|
| PM-1 | The seven days before the company date, on the assets of the scope's lines. |
| PM-2 | Done on time is completed on or before the due day; 80 per cent or more of the tasks due is on target; a completion with no day cannot be told. |
| PM-3 | Each task due before the company date and not completed on an asset of criticality A, with its days overdue. |
| PM-4 | Each line's backlog: tasks due before the company date and not completed. |
| PM-5 | The proposal: overdue on critical assets; otherwise below target; otherwise cannot tell; otherwise on target. |

Table heading `Draft preventive maintenance compliance report. For the maintenance planner. No task moved.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `on target`, `below target`, `overdue critical`, `none`, `cannot tell`. Proposals, the first that applies: `for the maintenance planner, overdue tasks on critical assets to reschedule`; `for the maintenance planner, compliance below target`; `for the maintenance planner, cannot tell: records missing`; `for the maintenance planner, on target, nothing overdue on a critical asset`. Saved with `save_pm_report` (draft); `list_pm_reports` lists the drafts; `get_pm_scope` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| PMR-8201 | a line below target and an overdue task on a critical asset | 3 rows. line LN-11 (PM-2) below target: LN-11 Housing machining line: 3 of 4 tasks due done on time (PMT-8213 completed late), 75 per cent against 80 per cent; backlog PMT-8215.; overdue PMT-8215 (PM-3) overdue critical: PMT-8215 Spindle vibration reading on AST-5002 Horizontal machining centre, criticality A: due 18 Nov 2026, 12 days overdue. | for the maintenance planner, overdue tasks on critical assets to reschedule |
| PMR-8202 | a line on target with backlog on an asset that is not critical | 1 rows. Every row on target | for the maintenance planner, on target, nothing overdue on a critical asset |
| PMR-8203 | a completion with no day recorded | 2 rows. line LN-22 (PM-2) cannot tell: LN-22 Valve assembly line: 2 tasks due; PMT-8252 recorded as completed with no day of completion, so the compliance cannot be told; no backlog. | for the maintenance planner, cannot tell: records missing |
| PMR-8299 | not held | `get_pm_compliance` answers 404: "No maintenance report scope with id PMR-8299. The CMMS holds no maintenance report scope with that id. Nothing else was looked up and nothing was saved." | nothing saved |
