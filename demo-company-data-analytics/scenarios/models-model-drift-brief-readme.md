# Note for README.md: Model Drift Brief

Things to know

- `get_monitoring_week_review` gives one monitoring week whole with its drift brief worked out: the index of each input against the training baseline, the week's performance against its baseline and the tolerance, and the retrain-or-hold note. `save_drift_brief` saves a draft for the model owner and changes nothing else. `POST /admin/simulate/monitoring-week` closes a new week from DTO-901.
