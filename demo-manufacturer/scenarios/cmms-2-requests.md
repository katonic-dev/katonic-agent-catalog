### Maintenance Request Review

Maintenance requests MNR-5401 to MNR-5406; MNR-5499 is not held. MNR-5411 is an earlier open request on AST-5010. The assets AST-5008 to AST-5011 are added beside those of the job pack. The arrival `maintenance-request-raised` adds one from MNR-5470 upward, from two templates in turn. `get_request_review` gives the whole case in one call; `get_request_rules` gives MX-1 to MX-6 and `list_maintenance_requests` lists the requests. The planner's decision is made with `decide_maintenance_request`: see Rules for changes in the CMMS. The work order an accepted request raises is not counted as its duplicate or in its history.

| Rule | What is worked out |
|---|---|
| MX-1 | The asset is named and held, with its criticality; otherwise cannot tell. |
| MX-2 | The symptom, the production impact (line stopped, running reduced, none) and the safety concern are each recorded or missing. |
| MX-3 | An open work order or another open request on the same asset is a possible duplicate; without an asset, cannot tell. |
| MX-4 | The maintenance work orders (MWO) raised on the asset in the 365 days before the request, counted and named. The history of corrective work orders (MWH) is read by Repeat Failure Asset Review, not here. |
| MX-5 | A safety concern: priority 1. Otherwise impact or criticality unknown: cannot tell. Line stopped on A: 1; line stopped elsewhere or running reduced on A: 2; otherwise 3. |
| MX-6 | The proposal: check the possible duplicate first; otherwise details missing for any missing or cannot tell; otherwise ready to accept at the proposed priority. |

Table heading `Draft request review. For the maintenance planner. Not accepted.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `recorded`, `missing`, `cannot tell`, `possible duplicate`, `no duplicate`, `priority 1`, `priority 2`, `priority 3`. Proposals, the first that applies: `for the maintenance planner, check the possible duplicate first`; `for the maintenance planner, details missing: ask the requester`; `for the maintenance planner, ready to accept at the proposed priority`. Saved with `save_request_review` (draft); `list_request_reviews` lists the drafts; `get_maintenance_request` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| MNR-5401 | every detail recorded, no duplicate, priority 2 | 7 rows. Every row recorded or no duplicate or priority 2 | for the maintenance planner, ready to accept at the proposed priority |
| MNR-5402 | an open work order on the same asset, a possible duplicate | 7 rows. duplicates (MX-3) possible duplicate: 1 possible duplicate on AST-5006: open work order MWO-5104 raised 29 Nov 2026, "Replace the heater band on the lower platen". | for the maintenance planner, check the possible duplicate first |
| MNR-5403 | another open request on the same asset, a possible duplicate | 7 rows. duplicates (MX-3) possible duplicate: 1 possible duplicate on AST-5010: request MNR-5411 raised 28 Nov 2026, "Test rig pump noisy at full flow". | for the maintenance planner, check the possible duplicate first |
| MNR-5404 | the production impact not recorded, so the priority cannot be told | 7 rows. detail production impact (MX-2) missing: No production impact is recorded.; priority (MX-5) cannot tell: The priority cannot be told: the production impact is not recorded. | for the maintenance planner, details missing: ask the requester |
| MNR-5405 | no asset named, with a safety concern | 7 rows. asset (MX-1) cannot tell: The request names no asset, so the asset cannot be told.; duplicates (MX-3) cannot tell: Without an asset, duplicates cannot be told.; history (MX-4) cannot tell: Without an asset, the history cannot be told. | for the maintenance planner, details missing: ask the requester |
| MNR-5406 | a safety concern on a critical asset, priority 1, nothing missing | 7 rows. Every row recorded or no duplicate or priority 1 | for the maintenance planner, ready to accept at the proposed priority |
| MNR-5499 | not held | `get_request_review` answers 404: "No maintenance request with id MNR-5499. The CMMS holds no maintenance request with that id. Nothing else was looked up and nothing was saved." | nothing saved |
