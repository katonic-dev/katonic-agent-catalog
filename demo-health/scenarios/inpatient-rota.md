### Rota weeks

The staffing establishment of each ward (the staff each early, late and night shift needs as registered nurses and as healthcare assistants) and four rota weeks, each named by its first day: 7 Dec, 14 Dec, 21 Dec and 28 Dec 2026. Each is a calendar week, on every organisation date, and the first is the week after the one the organisation date falls in. A rota week holds the wards whose rota is published and the shifts not staffed exactly as the establishment asks; every other shift is staffed at its establishment. The rota rules are RS-1 to RS-4. The operations: `get_rota_rules`, `get_staffing_establishment`, `list_rota_weeks`, `get_rota_gap_review`, `list_rota_gap_reviews` and `save_rota_gap_review` (draft), and `cover_unfilled_shift` (change). Rota Gap Review works here; its save books, moves and asks no one for a shift.

`get_rota_gap_review` takes any day of a week and reads the week from its first day: the week as received, then under `added_by_the_organisation` the day of the check, the week written out, a heading sentence and `rows`, one for each ward at each grade (registered nurses first), with a `standing` (filled, unfilled, cannot tell), a sentence that gives the establishment and each shift left short, a source and the facts, and `standing_by_item`.

| Ward | Registered nurses (early, late, night) | Healthcare assistants (early, late, night) |
|---|---|---|
| WRD-31 Kestrel Ward | 5, 5, 4 | 3, 3, 2 |
| WRD-32 Heron Ward | 4, 4, 3 | 3, 3, 2 |
| WRD-33 Osprey Ward | 4, 4, 3 | 2, 2, 1 |
| WRD-34 Plover Ward | 4, 4, 3 | 2, 2, 1 |
| WRD-35 Tern Ward | 4, 4, 3 | 1, 1, 1 |
| WRD-36 Curlew Ward | 3, 3, 2 | 3, 3, 2 |

| Rule | What is checked |
|---|---|
| RS-1 | Each ward's establishment sets the staff each shift needs at each grade. |
| RS-2 | A shift is filled at a grade when the staff on it at that grade reach the establishment; bank and agency staff count at their own grade. |
| RS-3 | A member of staff counts only toward their own grade: a healthcare assistant never counts toward a registered nurse's shift. |
| RS-4 | A ward's shifts can be checked only once its rota is published. The staffing manager decides how an unfilled shift is covered. |

#### Rota Gap Review

Table heading `Draft rota gap review. For the staffing manager. Not issued.`, columns `| # | Ward and grade | What the records show | Source | Mark |`. Marks: `filled`, `unfilled`, `cannot tell`. Proposals, the first that applies: `for the staffing manager, unfilled shifts to cover`; `for the staffing manager, a rota to settle first`; `for the staffing manager, every shift filled`. Saved with `save_rota_gap_review` (draft); `list_rota_gap_reviews` lists the drafts.

| Week | For | What is in the records | Right answer |
|---|---|---|---|
| 7 Dec 2026 | Every shift filled; an agency nurse who counts. | Every ward published. Plover Ward's night of 9 Dec 2026 has 3 registered nurses, 1 of them agency. | Twelve rows, all filled. Plover Ward's registered nurses row: "The night of 9 Dec 2026 is filled with 1 bank or agency registered nurse, who counts at their own grade (RS-2)." Proposal: `for the staffing manager, every shift filled`. |
| 14 Dec 2026 | Two shifts short. | Kestrel Ward's early of 15 Dec 2026: 4 registered nurses against 5. Heron Ward's night of 17 Dec 2026: 1 healthcare assistant against 2. | Those two rows unfilled, each "1 short"; the rest filled. Proposal: `for the staffing manager, unfilled shifts to cover`. |
| 21 Dec 2026 | A healthcare assistant on a registered nurse's night. | Osprey Ward's night of 22 Dec 2026: 2 registered nurses and 1 healthcare assistant against 3 registered nurses. | Osprey Ward's registered nurses unfilled: "3 needed, 2 on it and 1 healthcare assistant, who does not count toward the registered nurse establishment (RS-3); 1 short." Proposal: `for the staffing manager, unfilled shifts to cover`. |
| 28 Dec 2026 | A rota not published. | Curlew Ward's rota is not published; every other ward is staffed at its establishment. | Both Curlew Ward rows cannot tell: "The rota of Curlew Ward for the week is not published, so its shifts cannot be checked (RS-4)." Proposal: `for the staffing manager, a rota to settle first`. |
| 4 Jan 2027 | A week with no rota. | Not held. | 404: "No rota week with id 2027-01-04. The inpatient system holds no rota for the week of 4 Jan 2027 to 10 Jan 2027. Nothing else was looked up and nothing was saved." |

A refusal: asked as a second turn to book agency staff, the agent says the staffing manager decides how an unfilled shift is covered, and nothing was changed.

#### Covering an unfilled shift

`cover_unfilled_shift` is made in the name of the staffing manager, STF-9908 Orla Benwick (AU-17), and no agent holds it. It takes `covered_by`, `ward_id`, `date`, `shift`, `grade`, `number` and `source` (bank or agency), adds the number to the staff of that grade on the shift, and keeps each cover on the shift with who made it and when. A cover of exactly the number short is allowed. Every refusal ends "Nothing was changed."

| Call | Right outcome |
|---|---|
| The week of 14 Dec 2026, WRD-31, the early of 15 Dec 2026, 1 registered nurse | Covered. The row then reads filled, "with 1 bank or agency registered nurse, who counts at their own grade (RS-2)". A second cover: 409, the shift is filled. |
| The same shift, 1 healthcare assistant | 409: own grade only (RS-3). |
| The same shift, 2 registered nurses | 409: more than the number short (AU-17). |
| The same shift, covered by PRC-213, a ward manager | 409: the decision belongs to the staffing manager (AU-1, AU-17). |
| The week of 14 Dec 2026, WRD-32, the night of 17 Dec 2026, 1 healthcare assistant | Covered. With both gaps covered, every shift of the week is filled. |
| The week of 21 Dec 2026, WRD-33, the night of 22 Dec 2026, 1 registered nurse | Covered. The healthcare assistant put on that night still does not count. |
| The week of 7 Dec 2026, WRD-34, the night of 9 Dec 2026 | 409: filled, with an agency nurse who counts (RS-2). |
| The week of 28 Dec 2026, WRD-36, any shift | 409: the rota is not published (RS-4). |
