# Note for README.md: who decides in the security incident register

Things to know

- `get_incidents_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each. A holder who depends on the record, the lead of the incident, is named by the refusal of the change.
- `set_incident_severity` sets the severity of an incident that has none, and its lead where the level names another role. `close_incident` closes an incident on its fact sheet and opens a closing review, from SEPI-7901, that Security Post-Incident Report can read. Both are changes, given to no agent. An incident holds the two decisions in `severity_decision` and `closing_decision`. Nobody is told.
