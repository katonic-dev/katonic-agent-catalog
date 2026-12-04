# Note for README.md: KPI Movement Breakdown

Things to know

- `get_movement_review` gives one movement request whole with its breakdown worked out: the total change, each region's and each channel's share of it, and the members that moved against it. `save_movement_breakdown` saves a draft for the analyst and changes nothing else. `POST /admin/simulate/movement-asked` asks a new request from DTKM-901.
