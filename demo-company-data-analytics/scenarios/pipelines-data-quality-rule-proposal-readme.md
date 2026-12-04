# Note for README.md: Data Quality Rule Proposal

Things to know

- `get_column_profile_review` gives one column profile whole with a check proposed for each critical column: unique for the key, accepted values for a column that held six values or fewer, and a limit on empty values of twice the highest daily share for the others, each with the history behind it; a column a monitor already watches, one with too short a history and one whose history is unsettled are marked. `save_check_proposal` saves a draft for the data owner and changes nothing else. `POST /admin/simulate/column-profile` makes a new profile from DTQ-901.
