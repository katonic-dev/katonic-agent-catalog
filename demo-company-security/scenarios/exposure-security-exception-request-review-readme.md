# Note for README.md: Security Exception Request Review

Things to know

- `get_exception_request_review` gives one request whole with each exception rule checked, met or not met, and an expiry proposed. Exactly the limit of days is allowed, and a known-exploited finding gets no exception. `save_exception_review_memo` saves a draft for the head of information security and changes nothing else. `POST /admin/simulate/exception-requested` adds a request from SEXR-9491.
