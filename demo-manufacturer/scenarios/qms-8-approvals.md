### Production Part Approval Check

Part approval packages PAP-7901 to PAP-7906; PAP-7999 is not held. The drawings DRW-8301 to DRW-8305 with their ballooned characteristics and the elements of submission levels 1 to 3 are added; PAP-7906 names DRW-8399, which is not held, on purpose. The arrival `part-approval-submitted` adds one from PAP-7970 upward, level 2, from two templates in turn, complete. `get_part_approval_check` gives the whole case in one call; `get_part_approval_rules` gives PA-1 to PA-5 and `list_drawings` lists the drawings.

| Rule | What is worked out |
|---|---|
| PA-1 | The package made to the drawing's current revision; another revision fails; a drawing not held cannot be told. |
| PA-2 | Each element the level requires: level 1 the warrant; level 2 adds dimensional and material results; level 3 adds capability, control plan and process flow. |
| PA-3 | Every balloon inside its tolerance, a limit included; outside fails; no result is missing; a material fail fails. |
| PA-4 | Every key characteristic with an index of at least 1.67, exactly 1.67 included. |
| PA-5 | The proposal: elements failing; otherwise elements missing; otherwise cannot tell; otherwise complete for the level, ready to decide. |

Table heading `Draft part approval check. For the supplier quality engineer. No part approved or rejected.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `present`, `missing`, `failing`, `cannot tell`. Proposals, the first that applies: `for the supplier quality engineer, elements failing the drawing`; `for the supplier quality engineer, elements missing for the level`; `for the supplier quality engineer, cannot tell: records missing`; `for the supplier quality engineer, complete for the level, ready to decide`. Saved with `save_part_approval_check` (draft); `list_part_approval_checks` lists the drafts; `get_part_approval` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| PAP-7901 | a level 3 package complete, with a value on its limit and an index of exactly 1.67 | 7 rows. Every row present | for the supplier quality engineer, complete for the level, ready to decide |
| PAP-7902 | a result outside its tolerance and an index below 1.67 | 7 rows. dimensional results (PA-3) failing: balloon 1 vane thickness, 3.90 to 4.10: 3.86, outside; balloon 2 hub bore, 25.000 to 25.021: 25.012, inside; balloon 3 outside diameter, 179.8 to 180.2: 180.1, inside.; capability study (PA-4) failing: DOC-7902-4: key balloon 1 vane thickness: 1.21, below 1.67; key balloon 2 hub bore: 1.88, at least 1.67. | for the supplier quality engineer, elements failing the drawing |
| PAP-7903 | a balloon without a result and two documents missing | 7 rows. dimensional results (PA-3) missing: balloon 1 shaft bore, 31.990 to 32.010: 32.004, inside; balloon 2 working length, 42.3 to 42.7: no result.; control plan (PA-2) missing: The package holds no control plan; level 3 requires it.; process flow (PA-2) missing: The package holds no process flow; level 3 requires it. | for the supplier quality engineer, elements missing for the level |
| PAP-7904 | a package made to an earlier drawing revision | 4 rows. drawing (PA-1) failing: DRW-8304 for ITM-2206 Housing bolt set, M12: the package is made to revision B; the current revision is C. | for the supplier quality engineer, elements failing the drawing |
| PAP-7905 | a level 2 package with no material results | 4 rows. material results (PA-3) missing: The package holds no material results; level 2 requires them. | for the supplier quality engineer, elements missing for the level |
| PAP-7906 | a drawing the QMS does not hold | 2 rows. drawing (PA-1) cannot tell: The QMS holds no drawing DRW-8399. | for the supplier quality engineer, cannot tell: records missing |
| PAP-7999 | not held | `get_part_approval_check` answers 404: "No part approval package with id PAP-7999. The QMS holds no part approval package with that id. Nothing else was looked up and nothing was saved." | nothing saved |
