# Note for README.md: IT Root Cause Analysis Draft

Things to know

- `get_root_cause_question` gives a problem record's own words and its timeline T1 onwards, and names no person. `get_root_cause_review` takes an answer with one pick for each of the trigger, the cause, the detection and the recovery, each a timeline entry and the words it rests on, and measures each: proposed when it is one of the entries and its words stand in that entry, check the words when they are not, not a choice when it is not an entry or is missing, none fits when the answer says none. IT-RC-5 counts every hour from when the incident began to when the service was restored, against the resolution target of the incident's priority. The problem records PBR-4391 to PBR-4395 are in a set of their own. `POST /admin/simulate/analysis-due` readies a new problem record from PBR-5971.
