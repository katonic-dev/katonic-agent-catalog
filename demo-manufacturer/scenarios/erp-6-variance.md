### Production Order Completion Variance

Completed production orders PRO-7231 to PRO-7236; PRO-7299 is not held, and an order not completed answers 404 here too. The material issues MIS-7301 onward and the labour bookings LAB-7301 onward are added. The arrival `production-order-completed` adds one from PRO-7270 upward, from two templates in turn, within tolerance. `get_completion_variance` gives the whole case in one call; `get_variance_rules` gives FV-1 to FV-5, `list_material_issues` and `list_labour_bookings` list the records.

| Rule | What is worked out |
|---|---|
| FV-1 | Each component against quantity per times order quantity; within 5 per cent either way, exactly 5 included; nothing issued is missing. |
| FV-2 | Each operation against setup plus run hours times order quantity; within 10 per cent either way; no hours booked is missing. |
| FV-3 | Completed and scrapped account for the order quantity; scrap up to 2 per cent is within. |
| FV-4 | A bill of materials or routing not held cannot be told. |
| FV-5 | The proposal: confirmations missing; otherwise variances to explain; otherwise cannot tell; otherwise ready to close within tolerance. |

Table heading `Draft completion variance check. For the production manager. Order not closed.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `within`, `outside tolerance`, `missing`, `cannot tell`. Proposals, the first that applies: `for the production manager, confirmations missing before closing`; `for the production manager, variances to explain before closing`; `for the production manager, cannot tell: records missing`; `for the production manager, ready to close within tolerance`. Saved with `save_completion_variance` (draft); `list_completion_variances` lists the drafts; `get_completed_order` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| PRO-7231 | every component, operation and the yield within tolerance | 5 rows. Every row within | for the production manager, ready to close within tolerance |
| PRO-7232 | a component over its tolerance and scrap above the allowance | 4 rows. material ITM-2453 (FV-1) outside tolerance: ITM-2453 Guard mesh panel: standard 30, issued 33, a variance of 10 per cent against a tolerance of 5 per cent.; yield (FV-3) outside tolerance: 29 completed and 1 scrapped of 30: scrap of 3.33 per cent against 2 per cent allowed. | for the production manager, variances to explain before closing |
| PRO-7233 | an operation with no hours booked | 5 rows. operation OP-20 (FV-2) missing: OP-20 fit the studs: standard 1 hour; no hours booked, so the operation is not confirmed. | for the production manager, confirmations missing before closing |
| PRO-7234 | variances exactly on their tolerances are within | 4 rows. Every row within | for the production manager, ready to close within tolerance |
| PRO-7235 | a component never issued and a unit not accounted for | 4 rows. material ITM-2460 (FV-1) missing: ITM-2460 Anchor bolt set, M20: standard 4; nothing issued to PRO-7235.; yield (FV-3) missing: 3 completed and 0 scrapped of 4: 1 not accounted for. | for the production manager, confirmations missing before closing |
| PRO-7236 | the routing revision the order names is not held | 4 rows. labour (FV-4) cannot tell: The routing ITM-2405/B is not held, so the standard hours cannot be told. | for the production manager, cannot tell: records missing |
| PRO-7299 | not held | `get_completion_variance` answers 404: "No completed production order with id PRO-7299. The ERP holds no completed production order with that id. Nothing else was looked up and nothing was saved." | nothing saved |
