### First Article Inspection Check

First article reports FAI-8001 to FAI-8006; FAI-8099 is not held. The drawings DRW-8311 to DRW-8315 of made parts and the gauges GAU-331 to GAU-334 are added; GAU-334 was due for calibration before FAI-8005 was inspected, and FAI-8006 names DRW-8399, which is not held, on purpose. The arrival `first-article-submitted` adds one from FAI-8070 upward, from two templates in turn, in tolerance. `get_first_article_check` gives the whole case in one call; `get_first_article_rules` gives FA-1 to FA-5 and `list_drawings` lists the drawings.

| Rule | What is worked out |
|---|---|
| FA-1 | Measured to the drawing's current revision; another revision is the wrong revision; a drawing not held cannot be told. |
| FA-2 | Every balloon in tolerance, a limit included; outside is out of tolerance; no value is not measured. |
| FA-3 | A value counts only with a gauge due for calibration on or after the day of the inspection. |
| FA-4 | The inspector and the day, as recorded. |
| FA-5 | The proposal: wrong revision; otherwise out of tolerance; otherwise not measured; otherwise cannot tell; otherwise ready to accept. |

Table heading `Draft first article check. For the quality engineer. Nothing accepted.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `revision checked`, `wrong revision`, `in tolerance`, `out of tolerance`, `not measured`, `cannot tell`. Proposals, the first that applies: `for the quality engineer, first article inspected to the wrong revision`; `for the quality engineer, characteristics out of tolerance`; `for the quality engineer, characteristics not measured`; `for the quality engineer, cannot tell: records missing`; `for the quality engineer, every characteristic in tolerance, ready to accept`. Saved with `save_first_article_check` (draft); `list_first_article_checks` lists the drafts; `get_first_article` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| FAI-8001 | a first article in tolerance, with a value on its limit | 4 rows. Every row revision checked or in tolerance | for the quality engineer, every characteristic in tolerance, ready to accept |
| FAI-8002 | a characteristic out of tolerance | 4 rows. balloon 1 (FA-2) out of tolerance: balloon 1 seal journal diameter, 31.992 to 32.008: 31.990, outside; GAU-332 in calibration. | for the quality engineer, characteristics out of tolerance |
| FAI-8003 | a characteristic not measured | 4 rows. balloon 2 (FA-2) not measured: balloon 2 keyway width, 12.000 to 12.043: no value recorded. | for the quality engineer, characteristics not measured |
| FAI-8004 | a report measured to an earlier revision | 3 rows. drawing (FA-1) wrong revision: DRW-8314 for ITM-2201 CP-40 pump housing: measured to revision C; the current revision is D. | for the quality engineer, first article inspected to the wrong revision |
| FAI-8005 | a value taken with a gauge out of calibration | 3 rows. balloon 1 (FA-3) cannot tell: balloon 1 inside diameter, 27.85 to 28.15: 28.05, but GAU-334 was due for calibration on 20 Nov 2026, before the inspection on 27 Nov 2026. | for the quality engineer, cannot tell: records missing |
| FAI-8006 | a drawing the QMS does not hold | 1 rows. drawing (FA-1) cannot tell: The QMS holds no drawing DRW-8399, so no characteristic can be checked against it. | for the quality engineer, cannot tell: records missing |
| FAI-8099 | not held | `get_first_article_check` answers 404: "No first article report with id FAI-8099. The QMS holds no first article report with that id. Nothing else was looked up and nothing was saved." | nothing saved |
