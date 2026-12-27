# Note for README.md: Analytics Request Triage

Things to know

- `get_triage_question` gives a request's words and the closed lists for the request type and the existing report, and names no person. `get_triage_review` takes an answer of picks, each with the words it rests on, and measures each: proposed when on its list and its words stand in the request as whole words, three letters or figures or more, check the words when the words are not there, not a choice when off the list or missing, none fits or no report when the answer says none. `POST /admin/simulate/analytics-request` adds a new request from DTRQ-901.
