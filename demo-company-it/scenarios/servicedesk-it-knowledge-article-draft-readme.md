# Note for README.md: IT Knowledge Article Draft

Things to know

- `get_article_question` gives an article candidate's own words and its work notes N1 onwards, and names no person. `get_article_review` takes an answer with one pick for each of the symptom, the cause, the steps and the check, each a note and the words it rests on, and measures each: proposed when it is one of the notes and its words stand in that note, check the words when they are not, not a choice when it is not a note or is missing, none fits when the answer says none. IT-KA-5 reads the how-to page the candidate names, if any. The candidates KBD-4701 to KBD-4705 are in a set of their own. `POST /admin/simulate/article-candidate` puts a new candidate forward from KBD-5921.
