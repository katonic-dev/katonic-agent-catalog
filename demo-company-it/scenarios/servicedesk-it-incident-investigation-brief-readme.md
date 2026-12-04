# Note for README.md: IT Incident Investigation Brief

Things to know

- `get_investigation_question` gives an incident's own words and its reports R1 onwards, and names no person. `get_investigation_review` takes an answer with one pick for each of the symptom, the start, the reach and the change, each a report and the words it rests on, and measures each: proposed when it is one of the reports and its words stand in that report, check the words when they are not, not a choice when it is not a report or is missing, none fits when the answer says none. IT-IB-5 counts the time to the first response on the incident's clock against the target of its priority. The incidents SDT-4501 to SDT-4505 are under investigation, hold no configuration item and sit with support groups no queue scan reads. `POST /admin/simulate/investigation-started` puts a new incident under investigation from SDT-5961.
