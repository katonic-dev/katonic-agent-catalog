# Note for README.md: Data Quality Incident Brief

Things to know

- `get_quality_incident_review` gives one quality incident whole with its brief worked out: the first bad run from the monitor's readings, a reading exactly on the limit counting as within it; the likely cause from the change log between the last good run and the first bad run; and the tables built from the monitored table by the lineage and the dashboards that read any of them, each with its owner or with no owner on file. `save_quality_incident_brief` saves a draft for the data engineer and changes nothing else. `POST /admin/simulate/quality-incident` opens a new incident from DTI-901.
