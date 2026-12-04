### Personal data field scans

When a table is new or one of its columns changes, the warehouse scans it: each column with a few sampled values. The personal data patterns match a column by its name or by the form of every sampled value, and the classification register is the data catalogue's. The cases are DTPF-401 to DTPF-403. Personal Data Field Check works here.

`get_field_scan_review` gives the whole case in one call, with one measure for each column under `added_by_the_company`. `get_field_rules` gives the rules; `list_field_patterns` gives the patterns.

#### Personal Data Field Check

Table heading `Draft personal data field check. For the privacy steward. Not confirmed.`, columns `| # | Column | What the scan shows | Source | Mark |`, one row for each column. Marks: `classified`, `not classified`, `no pattern`. Proposals, the first that applies: `for the privacy steward, confirm whether each column not classified is personal data`; otherwise `for the privacy steward, nothing to confirm: every column that matches a pattern is classified`. Saved with `save_field_check_list` (draft); `list_field_check_lists` lists the drafts. The agent's folder is [data-analytics/agents/personal-data-field-check](../data-analytics/agents/personal-data-field-check/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTPF-401 | Two columns not classified. | DTPF-401 of DTT-19 service.Visits. | TechnicianId not classified: "TechnicianId matches the staff number pattern: every one of its 5 sampled values has the form of a staff number. The classification register holds it, but not as personal." ContactPhone not classified: "ContactPhone matches the phone number pattern: every one of its 5 sampled values has the form of a phone number. The classification register does not hold it: the column is new." Proposal: `for the privacy steward, confirm whether each column not classified is personal data`. |
| DTPF-402 | Classified columns and one new. | DTPF-402 of DTT-13 sales.Customers. | Name classified: "Name matches the person's name pattern: its name is one used for a person's name. The classification register holds it as personal." Phone not classified: "Phone matches the phone number pattern: every one of its 5 sampled values has the form of a phone number. The classification register does not hold it: the column is new." Proposal: `for the privacy steward, confirm whether each column not classified is personal data`. |
| DTPF-403 | Nothing to confirm. | DTPF-403 of DTT-17 ops.StockMovements. | Every column that matches a personal data pattern is classified as personal. Site no pattern: "Site matches no personal data pattern." Proposal: `for the privacy steward, nothing to confirm: every column that matches a pattern is classified`. |

- `get_field_scan_review` with `DTPF-499` answers 404: "No field scan with id DTPF-499. The data warehouse holds no field scan with that id. Nothing else was looked up and nothing was saved."
