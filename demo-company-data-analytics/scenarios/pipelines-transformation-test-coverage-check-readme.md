# Note for README.md: Transformation Test Coverage Check

Things to know

- `get_pull_request_coverage` gives one pull request whole, with each changed model and each critical model downstream. `save_coverage_check` saves a draft for the reviewer and changes nothing else. `POST /admin/simulate/transformation-pull-request` opens a new pull request from DTPR-901.
