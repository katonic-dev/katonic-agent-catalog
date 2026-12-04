# Note for README.md: Board Security Report

Things to know

- `get_quarter_pack_question` gives a quarter pack's question. `get_quarter_pack_review` takes an answer of picks, one for each risk with the owner's words it rests on, and gives one measure for each rule SE-BD-1 to SE-BD-6: the incidents, the operational figures, each risk's direction and the points for the board. `POST /admin/simulate/quarter-pack-closed` adds a quarter pack from SEBQ-9491.
