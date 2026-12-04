# Note for README.md: Control Test Workpaper Preparation

Things to know

- `get_workpaper_question` gives a workpaper's invoice and the passages of its evidence F1 onwards, and names no person. `get_workpaper_review` takes an answer with one pick for each of approval, receipt, price and release, each a passage and the words it rests on, and measures each: filled when it is a passage, its words stand in it and its file is dated within the test period; outside the period when the file is not; check the words, not a choice, or possible exception when the answer says none. `POST /admin/simulate/workpaper` opens a workpaper from RXP-6901.
