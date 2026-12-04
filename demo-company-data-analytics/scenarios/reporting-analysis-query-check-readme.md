# Note for README.md: Analysis Query Check

Things to know

- `get_analysis_review` gives one drafted analysis whole with its query check worked out: the tables against certification, the metric against its definition, each join against the unique key of the table it joins to, the standard filters, and the stated total against the certified figure. `save_query_check` saves a draft for the analyst and changes nothing else. `POST /admin/simulate/analysis-drafted` puts a new analysis forward from DTAN-901.
