# Note for README.md: IT Knowledge Gap Report

Things to know

- `get_gap_question` gives a knowledge gap's topic and its questions K1 onwards, each with what was asked and answered, and names no person. `get_gap_review` takes an answer with one pick for each of question and answer, each one of the gap's questions and the words it rests on, and measures each: proposed when it is one of them and its words stand in it, check the words when they are not, not a choice when it is not one of them or is missing, none fits when the answer says none. IT-KG-3 counts the questions closed in the 30 days before the company date, and IT-KG-4 reads the how-to page the gap names, if any. The gaps KGR-4901 to KGR-4905 are in a set of their own. `POST /admin/simulate/gap-scan` adds a knowledge gap from KGR-5911.
