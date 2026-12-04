# Note for README.md: IT Post-Incident Review Draft

Things to know

- `get_incident_review_question` gives a post-incident review's own words and its meeting notes V1 onwards. `get_incident_review` takes an answer with one pick for each of strength, weakness and action, each a note and the words it rests on, and measures each: proposed when it is one of the notes, its words stand in that note and they name no person the note names; names a person when they do; check the words when the words are not in the note; not a choice when it is not a note or is missing; none fits when the answer says none. IT-PR-4 counts the working days from the day the incident was resolved to the company date. The reviews PIR-4201 to PIR-4205 are in a set of their own. `POST /admin/simulate/review-meeting-held` adds a review to write from PIR-5941.
