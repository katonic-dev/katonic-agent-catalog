# Note for README.md: Metric Definition Draft

Things to know

- `get_metric_definition_question` gives a request's words, SQL and calculations and the closed lists for the business term and the formula, and names no person. `get_metric_definition_review` takes an answer of picks, each with the words it rests on, and measures each: proposed when on its list and its words stand in the request, the SQL or a calculation as whole words, three letters or figures or more, check the words when the words are not there, not a choice when off the list or missing, none fits when the answer says none. `POST /admin/simulate/metric-definition` opens a new request from DTMQ-901.
