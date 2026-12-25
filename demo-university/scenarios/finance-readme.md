# Note for README.md: the finance system

| System | Path | What it holds | Operations |
|---|---|---|---|
| finance | /finance | The fee schedule and the fee rules FE-1 to FE-6; each student's fee account for the year with the charges, credits, awards notified, payments posted, bank lines and balance; the research grants with the grant rules GB-1 to GB-6, their budgets by heading and the transactions charged; the finance enquiries with the topics FET-1 to FET-4; the grant proposals with the staff rates and the costing rules RPR-1 to RPR-4; the withdrawals with the withdrawal fee rules WFR-1 to WFR-3; and the decision rules FDR-1 to FDR-6 | 0 |

Things to know

- `get_fee_account_review` gives one fee account whole with each rule measured; every amount is written out in its sentence as USD with two decimal places.
- Where the account and the register disagree on the fee status, the standing is records disagree and the system does not say which is right. A change of mode partway through the year is rules silent.
- Every save is a draft with earlier versions kept: nothing charges, credits, refunds or posts.
- `get_grant_budget_review` gives one research grant whole with each rule measured. Exactly 10% over a heading is within the funder's tolerance; a cost of a category the terms say nothing of is rules silent, and one with no category cannot be told.
