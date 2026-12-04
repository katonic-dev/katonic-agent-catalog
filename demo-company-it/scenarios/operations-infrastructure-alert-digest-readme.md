# Note for README.md: Infrastructure Alert Digest

Things to know

- `get_alert_report_review` gives one alert report whole with its alerts grouped and each group measured. Alerts on one configuration item are one group where each began within 30 minutes of the one before; a group that began inside a maintenance window of its item's service and cleared before the window ended is set aside; a group on an item with an open incident is added to that incident; a critical alert, a warning of 30 minutes or longer and an alert still on when the period ended call for a ticket, and the read gives the suggested ticket; an alert on an item the configuration records do not hold is a case the rules hold nothing for.
