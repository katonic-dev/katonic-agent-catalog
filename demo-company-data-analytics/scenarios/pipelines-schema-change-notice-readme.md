# Note for README.md: Schema Change Notice

Things to know

- `get_change_notice_review` gives one change notice whole, with the change, each consumer that breaks and the migration. `save_change_notice` saves a draft for the change owner and changes nothing else. `POST /admin/simulate/change-notice` adds a notice to draft from DTCN-901.
