# Note for README.md: Data Loss Alert Triage

Things to know

- `get_data_loss_alert_question` gives a data loss alert's question. `get_data_loss_alert_review` takes an answer of picks, each with the sender's words it rests on, and gives one measure for each rule SE-DL-1 to SE-DL-4: the reason matched or none, the sender's description beside the label, the policy line and the proposed disposition. `POST /admin/simulate/data-loss-alert` adds an alert from SEDA-9491.
