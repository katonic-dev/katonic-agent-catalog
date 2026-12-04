# Note for README.md: Lineage Gap Check

Things to know

- `get_lineage_check_review` gives one lineage check whole, with each critical table of its domain and each dashboard that reads one traced back to source. `save_lineage_gap_list` saves a draft for the data steward and changes nothing else. `POST /admin/simulate/lineage-check` opens a new check from DTLC-901.
