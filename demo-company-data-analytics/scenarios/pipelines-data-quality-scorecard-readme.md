# Note for README.md: Data Quality Scorecard

Things to know

- `get_quality_scorecard_review` gives one quality scorecard whole, with each quality dimension of its domain's month and each open incident, oldest first. `save_quality_scorecard` saves a draft for the domain owner and the chief data officer and changes nothing else. `POST /admin/simulate/quality-scorecard` opens a new scorecard from DTSC-901.
