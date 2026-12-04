# Note for README.md: Report Figure Reconciliation

Things to know

- `get_reconciliation_review` gives one reconciliation request whole, with the gap split into the parts made by filters, timing, date basis, source table and definition, and what is left. `save_reconciliation` saves a draft for the analyst and changes nothing else. `POST /admin/simulate/figures-differ` raises a new request from DTRC-901.
