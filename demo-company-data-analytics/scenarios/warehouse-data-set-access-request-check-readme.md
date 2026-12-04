# Note for README.md: Data Set Access Request Check

Things to know

- `get_access_request_review` gives one access request whole with its check worked out: whether the policy allows it, the least access that meets the purpose, whether the days are within the policy, and the approvals required. `save_access_check` saves a draft for the data owner and changes nothing else. `POST /admin/simulate/access-request` records a new request from DTY-901.
