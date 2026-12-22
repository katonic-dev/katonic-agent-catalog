## Things to know

- `get_visit` gives a visit's cover and every turn of its transcript, timed and speaker-labelled, as the recorder heard it; `get_visit_turn` gives one turn. `get_case_note_standard` gives the case note standard CNS-1 to CNS-11 with the service level of each kind of action, and `list_case_notes` the notes signed on a case before. None of them drafts or marks anything.
- `work_out_visit_note_figures` takes the dates a reader found, each with its turn and the words as spoken, the people named, the amounts and every turn cited, and gives each date read against the day of the visit, the working days after it and the service level of its action, each person and amount as the case record holds them or not, the turns no part cites, and every id not held. It reads only.
- The save is a draft; it refuses a turn the visit does not hold and a quote that is not in the turn the row cites. Nothing is filed.
- The right answers of the eleven visits are kept with the seed (`seed_cases_visits.right_answers`) and served by no operation.
- Arrival: `visit-transcript` (VIS-7370 onwards, three rotating templates).
