# Note for README.md: Customer Security Questionnaire Draft

Things to know

- `get_questionnaire_question` gives a questionnaire's four questions and each area's approved answers. `get_questionnaire_review` takes an answer of picks, each with the words of the question it answers, and measures each: answer drafted when on its list, its words in the question and its source current; source out of date when the policy was reviewed more than 365 days before or the certificate has lapsed; no approved source when the answer says none; check the words and not a choice otherwise. `POST /admin/simulate/questionnaire-received` adds a questionnaire from SEQN-901.
