# Note for README.md: Ticket Resolution Notes Draft

Things to know

- `get_resolution_question` gives a resolved ticket's own words and its work notes N1 onwards, and names no person. `get_resolution_review` takes an answer with one pick for each of the cause, the fix and the confirmation, each a note and the words it rests on, and measures each: proposed when it is one of the notes and its words stand in that note, check the words when they are not, not a choice when it is not a note or is missing, none fits when the answer says none. IT-RS-4 counts the time to resolve on the ticket's clock against the target of its priority. The tickets SDT-4611 to SDT-4615 are resolved, hold no configuration item and are in no queue scan. `POST /admin/simulate/ticket-resolved` resolves a new ticket from SDT-5981.
