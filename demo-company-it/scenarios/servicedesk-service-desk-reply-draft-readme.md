# Note for README.md: Service Desk Reply Draft

Things to know

- `get_reply_question` gives a question's own words (title, description) and the closed list of IT help pages HOW-1 to HOW-8, and names no person. `get_reply_review` takes an answer with one pick for the page and the words it rests on, and measures it: proposed when on the list and its words stand in the ticket, check the words when they are not, not a choice when off the list or missing, none fits when the answer says none. A proposed page's words are the reply; HD-1 holds ITP-3 and HOW-3 as disagreeing; an id of one person's own record in the question is look it up. The questions SDT-4801 to SDT-4806 hold no configuration item and sit with the service desk group, so no other part counts them. `POST /admin/simulate/question-raised` raises a new question from SDT-5951.
