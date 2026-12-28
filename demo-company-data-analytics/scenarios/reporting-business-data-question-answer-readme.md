# Note for README.md: Business Data Question Answer

Things to know

- `get_question_answer_question` gives a business question's own words and the closed lists for the metric, the breakdown and the period, and names no person. `get_question_answer_review` takes an answer of picks, each with the words it rests on, and measures each: proposed when on its list and its words stand in the question as whole words, three letters or figures or more, check the words when the words are not there, not a choice when off the list or missing, none fits when the answer says none, not a breakdown when the metric has no such breakdown. From proposed picks the system writes the query from the metric's definition, checks that it reads only certified mart tables classified internal, and only then runs it. `POST /admin/simulate/question-asked` asks a new question from DTJ-901.
