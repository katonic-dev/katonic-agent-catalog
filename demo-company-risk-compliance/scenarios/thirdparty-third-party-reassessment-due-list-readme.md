# Note for README.md: Third-Party Reassessment Due List

Things to know

- `get_reassessment_list_review` gives one due list whole, one line for each third party of the owner. The cycle is 365, 730 or 1,095 days by tier from the last assessment; a high-severity incident or a change of scope after it triggers a reassessment now. `POST /admin/simulate/reassessment-list` adds a list from RXDL-7901.
