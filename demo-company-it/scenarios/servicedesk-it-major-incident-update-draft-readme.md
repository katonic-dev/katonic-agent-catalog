# Note for README.md: IT Major Incident Update Draft

Things to know

- `get_major_incident_update_question` gives an open major incident's own words and the log of its call L1 onwards, and names no person. `get_major_incident_update_review` takes an answer with one pick for each of status, impact, step and workaround, each a log entry and the words it rests on, and measures each: proposed when it is one of the entries and its words stand in that entry, check the words when they are not, not a choice when it is not an entry or is missing, none fits when the answer says none. IT-MU-5 counts the minutes from the last update to when this one was asked for. The major incidents MJI-4801 to MJI-4805 are in a set of their own. `POST /admin/simulate/update-due` asks for the next update of a new major incident from MJI-5931.
