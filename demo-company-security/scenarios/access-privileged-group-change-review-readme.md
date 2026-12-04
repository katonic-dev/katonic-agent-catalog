# Note for README.md: Privileged Group Change Review

Things to know

- `get_group_change_review_changes` gives one review whole with each change to an administrator group matched to its ticket: no ticket, ticket does not match (another group, member or action, not approved, outside the 7 days, or approved by the person whose account is added) or matched. Exactly 7 days counts. `save_group_change_list` saves a draft for the identity security engineer and changes nothing else. `POST /admin/simulate/group-change-review` adds a review from SEGR-8901.
