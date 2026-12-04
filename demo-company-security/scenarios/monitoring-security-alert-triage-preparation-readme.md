# Note for README.md: Security Alert Triage Preparation

Things to know

- `get_alert_triage_question` gives an alert's words, the words of the events on the same host or account within 60 minutes, and the closed lists for the activity and a known task. `get_alert_triage_review` takes an answer of picks, each with the words it rests on, and measures each: proposed when on its list and its words stand in the alert or its events, check the words when the words are not there, not a choice when off the list or missing, none fits when the answer says none. It gives the host's context, the related events within 60 minutes, the similar cases within 90 days, the verdict by rule SE-AT-6 and the severity by rule SE-AT-7. The new alerts SEA-7251 to SEA-7256 sit on hosts no incident names, so no timeline counts them. `POST /admin/simulate/alert-raised` raises an alert from SEA-7901.
