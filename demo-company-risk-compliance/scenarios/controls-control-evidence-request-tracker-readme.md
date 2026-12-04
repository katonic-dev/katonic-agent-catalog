# Note for README.md: Control Evidence Request Tracker

Things to know

- `get_evidence_round_review` gives one evidence round whole with the tracker worked out, one line for each test. An item has arrived when the store holds a file for it given for this test; a file given for another test does not count. An item due on the day of the review is not yet overdue; past its due date, the line gives a reminder drafted for the owner, not sent. A test that lists no item is a case the rules hold nothing for. `POST /admin/simulate/evidence-round` adds a round from RXQ-1901.
