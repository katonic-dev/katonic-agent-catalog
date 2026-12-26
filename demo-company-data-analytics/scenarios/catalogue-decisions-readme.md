# Note for README.md: who decides in the data catalogue system

Things to know

- `get_catalogue_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each. A holder who depends on the record is named by the refusal of the change.
- Two operations of the data catalogue are changes, and no agent holds one. `publish_table_description` writes the description of a queued table in the name of its data steward, from a saved draft. `certify_table` marks a table certified in the name of the data governance lead, once the table is described, a quality check covers it and no scanned column is left to classify. The documentation request DTDR-405 and the tables DTT-24 and DTT-25 are there to try them on.
