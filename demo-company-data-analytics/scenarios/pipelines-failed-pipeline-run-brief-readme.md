# Note for README.md: Failed Pipeline Run Brief

Things to know

- `get_failed_run_review` gives one failed run whole with its brief worked out: the failing step with its error, the code changes and the source schema changes the change log holds between the last good run and the failed run, and the fix the known errors list gives for the error. A run that did not fail answers 404 as a failed run. `save_failed_run_brief` saves a draft for the data engineer and changes nothing else. `POST /admin/simulate/failed-run` records a new failed run from DTR-901.
