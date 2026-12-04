# Note for README.md: Security Incident Timeline

Things to know

- `get_incident_timeline` gives one incident whole with every entry of its scope in time order: alert for an alert whose rule is tagged with a technique, alert with no technique where the rule has none, event for a sign-in, process or network event, case note for a note of the case. The first and the last minute of the window are inside it, and entries up to 60 minutes outside it are named as left out. `save_incident_timeline` saves a draft for the incident lead and changes nothing else. `POST /admin/simulate/incident-opened` adds an incident from SEIN-7901.
