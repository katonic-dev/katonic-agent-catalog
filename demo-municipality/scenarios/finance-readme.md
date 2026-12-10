## Table row

| finance | /finance | Budget bids of the budget round (BBD-) with their lines and their parts as written (BBP-), the bid rules BB-1 to BB-6, the pay scale, the budget guidance (BGS-), the services' budgets and outturn (BSV-) and earlier bids (BBE-) | 12 |

## Things to know

- `get_budget_bid_review` gives one whole bid in one call: each line measured by BB-2 (evidence) or BB-3 (the pay scale), and the rules BB-1, BB-4, BB-5 and BB-6. `get_budget_bid` gives the bid as submitted.
- On a limit: a line of USD 10,000.00 exactly needs evidence; an uplift of 3% exactly is met; a bid submitted on the day the round closes is in time.
- A staff line at a point the pay scale does not hold stands as cannot tell. The save is a draft; nothing approves, cuts or ranks a bid.
- A bid's words are kept as parts (BBP-), read raw with `get_budget_bid_file`, `get_budget_bid_part`, `get_budget_guidance`, `get_service_budget_history` and `list_earlier_budget_bids`. `work_out_budget_bid_figures` works out the sums from what a reader found and saves nothing. A review row's quotes must stand in the part, section or earlier bid they name.
