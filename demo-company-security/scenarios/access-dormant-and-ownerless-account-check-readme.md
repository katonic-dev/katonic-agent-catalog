# Note for README.md: Dormant and Ownerless Account Check

Things to know

- `get_account_check_accounts` gives one check whole with each account measured: holder has left, no owner, dormant, already disabled or active. Exactly 60 days counts for a person's account and exactly 90 for a service account. `save_account_check_list` saves a draft for the identity security engineer and changes nothing else. `POST /admin/simulate/account-check` adds a check from SEAK-8901.
