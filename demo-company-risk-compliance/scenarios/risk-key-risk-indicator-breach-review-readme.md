# Note for README.md: Key Risk Indicator Breach Review

Things to know

- `get_breach_review` gives one breach review whole, one line for each indicator of the unit at the month-end reading. An indicator over its threshold gets the trend of its last three readings, the incidents against its risk in the 90 days to the reading, the open issues against the risk's controls and the risk owner. `POST /admin/simulate/indicator-readings` adds a review from RXKB-5901.
