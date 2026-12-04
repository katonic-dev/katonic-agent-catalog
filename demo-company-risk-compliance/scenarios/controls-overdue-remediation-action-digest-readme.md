# Note for README.md: Overdue Remediation Action Digest

Things to know

- `get_action_digest_review` gives one action digest whole, one line for each open action of the function. An action past its due date gets a reminder drafted for its owner, not sent, or for the head of function where the owner is not in the register; it meets the escalation rule when more than 30 days past due or moved twice or more. `POST /admin/simulate/action-digest` adds a digest from RXOD-6901.
