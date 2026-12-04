# Note for README.md: Attack Technique Coverage Map

Things to know

- `get_coverage_review_map` gives one review whole with each technique of its threat profile measured: not covered, untested or covered, the gaps first. A test exactly 200 days before counts. `save_coverage_map` saves a draft for the detection engineer and changes nothing else. `POST /admin/simulate/coverage-review` adds a review from SECV-9591.
