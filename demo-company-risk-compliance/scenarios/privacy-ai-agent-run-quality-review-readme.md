# Note for README.md: AI Agent Run Quality Review

Things to know

- `get_run_review_question` gives the agent's entry (purpose, limits, approved tools) and the five runs of a sample as recorded: the request, the steps with each tool's result, the reply and the feedback. `get_run_review_measured` takes an answer with a pick for each of run 1 to run 5 (no failure, one of nine causes, words aimed at a model, or none) and measures each: on the list, its words in that run; it measures the sample against the sampling rule and each run's end, tools and time against the agent's entry. `POST /admin/simulate/run-sample-drawn` adds a review from RXRV-9901.
