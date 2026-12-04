# Note for README.md: Security Operations Metrics Report

Things to know

- `get_period_metrics` gives one period whole with each operational metric worked out from the case log: target missed, target met or reported. A median exactly at its target meets it. `save_metrics_report` saves a draft for the security operations lead and changes nothing else. `POST /admin/simulate/period-closed` adds a period from SEMP-9991.
