# Note for README.md: the finance system

| System | Path | What it holds | Operations |
|---|---|---|---|
| finance | /finance | The fee schedule and the fee rules FE-1 to FE-6; each student's fee account for the year with the charges, credits, awards notified, payments posted, bank lines and balance | 0 |

Things to know

- `get_fee_account_review` gives one fee account whole with each rule measured; every amount is written out in its sentence as USD with two decimal places.
- Where the account and the register disagree on the fee status, the standing is records disagree and the system does not say which is right. A change of mode partway through the year is rules silent.
- Every save is a draft with earlier versions kept: nothing charges, credits, refunds or posts.
