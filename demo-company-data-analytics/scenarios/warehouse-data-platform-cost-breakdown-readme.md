# Note for README.md: Data Platform Cost Breakdown

Things to know

- `get_billing_month_review` gives one billing month whole with its cost breakdown worked out: spend by team and by workload, the three costliest lines, the change from the month before with every line that rose by more than 25 percent and by more than USD 250, and the savings options with their savings. `save_cost_breakdown` saves a draft for the data platform owner and changes nothing else. `POST /admin/simulate/cost-review` opens a new billing month from DTC-901.
