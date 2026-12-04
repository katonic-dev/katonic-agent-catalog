# Note for README.md: Sensitive Data Access Recertification

Things to know

- `get_recertification_review` gives one access recertification whole, with each grant on the owner's restricted and personal tables. `save_recertification_list` saves a draft for the data owner and changes nothing else. `POST /admin/simulate/access-recertification` opens a new recertification from DTRT-901.
