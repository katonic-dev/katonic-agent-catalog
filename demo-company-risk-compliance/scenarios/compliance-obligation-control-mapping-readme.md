# Note for README.md: Obligation Control Mapping

Things to know

- `get_mapping_review` gives one review whole, one line for each obligation of the business line (or of the whole group): the controls linked to it, a retired obligation still linked, or, for a live obligation with none, the controls sharing its topic, proposed. The facts list the controls linked to no live obligation. `POST /admin/simulate/mapping-review` adds a review from RXMR-9901.
