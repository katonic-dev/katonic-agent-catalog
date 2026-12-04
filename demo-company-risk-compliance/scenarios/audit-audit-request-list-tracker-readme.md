# Note for README.md: Audit Request List Tracker

Things to know

- `get_request_list_review` gives one open request list whole with the tracker worked out, one line for each item of the prior year's list. An item whose topic is not in this year's scope is left off. An item is received when the receipts log holds a file for it given for this engagement; a file given for the prior year's does not count. An item due on the day of the review is not yet overdue; past its due date, the line gives a chaser drafted for the area's owner, not sent. `POST /admin/simulate/request-list` adds a list from RXL-5901.
