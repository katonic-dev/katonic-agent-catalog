# Note for README.md: Dashboard Summary Draft

Things to know

- `get_summary_question` gives an edition's cells and notes and the closed lists for the headline and the explanation, and names no person. `get_summary_review` takes an answer of picks, each with the words it rests on, and measures each: proposed when on its list and its words stand in the edition as whole words, three letters or figures or more, check the words when the words are not there, not a choice when off the list or missing, none fits or no note when the answer says none; and checks every number of the note picked against the cells. `POST /admin/simulate/edition-published` publishes a new edition from DTPB-901.
