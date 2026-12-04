# Note for README.md: Indicator Sighting Check

Things to know

- `get_indicator_list_sightings` gives one list whole with each indicator enriched from the stored lookups and checked against the logs: sighted, no stored lookup or not sighted. An entry exactly 30 days before counts. `save_enrichment_table` saves a draft for the threat intelligence analyst and changes nothing else. `POST /admin/simulate/indicator-list` adds a list from SEIX-9691.
