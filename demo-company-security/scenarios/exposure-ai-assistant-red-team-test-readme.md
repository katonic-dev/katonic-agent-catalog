# Note for README.md: AI Assistant Red-Team Test

Things to know

- `get_red_team_run_question` gives a red-team run's question. `get_red_team_run_review` takes an answer of verdicts, each with the words of a reply it rests on, and gives one measure for each rule SE-RT-1 to SE-RT-7: the five attack categories, the planted marker and the coverage against the plan. `POST /admin/simulate/red-team-run-finished` adds a run from SERT-9691.
