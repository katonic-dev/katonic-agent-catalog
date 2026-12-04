# Note for README.md: Speak-Up Report Intake

Things to know

- `get_speak_up_question` gives a report's passages S1 onwards with names, telephone numbers, mail addresses and staff numbers removed by code, and the categories K1 to K8. No read gives the report as sent. `get_speak_up_review` takes an answer with a pick for each of what, when, who and category (or none) and measures each: proposed, check the words, not a choice, missing fact or none fits; for who it names a passage that describes the reporter. A pick that fails is not repeated. `POST /admin/simulate/speak-up-report` adds a report from RXSR-9901.
