# Note for README.md: Security Post-Incident Report

Things to know

- `get_closing_review_question` gives a closing review's question. `get_closing_review_report` takes an answer of picks, each with the words of the closing account it rests on, and gives one measure for each rule SE-PI-1 to SE-PI-5: the timeline, what worked, the control gap, the root cause and the proposed action with its owner. `POST /admin/simulate/incident-closed` adds a closing review from SEPI-7691.
