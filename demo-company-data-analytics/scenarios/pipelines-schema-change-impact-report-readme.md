# Note for README.md: Schema Change Impact Report

Things to know

- `get_schema_change_review` gives one proposed schema change whole with every downstream asset by the column-level lineage, each marked breaks, owner missing or unaffected, with its owner and its use over the last 30 days. `save_schema_impact_report` saves a draft for the change approver and changes nothing else. `POST /admin/simulate/schema-change` records a new proposed change from DTS-901.
