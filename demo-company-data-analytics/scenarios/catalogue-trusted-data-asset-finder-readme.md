# Note for README.md: Trusted Data Asset Finder

Things to know

- `get_find_request_review` gives one find request whole with every table and dashboard tagged with its topic, each with its owner, last refresh, certification and use, marked trusted, not certified, stale or owner missing. `save_asset_list` saves a draft for the requester and changes nothing else. `POST /admin/simulate/find-request` records a new request from DTA-901.
