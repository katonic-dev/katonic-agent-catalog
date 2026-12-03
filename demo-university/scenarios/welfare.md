## Student support (system: welfare)

The student support system holds the safeguarding procedure SP-1 to SP-6 and each safeguarding concern as it was recorded, and serves the student handbook as twenty numbered sections. The account in a reporter's own words stays on the record for the safeguarding lead and is not given out by any read. Saves are drafts: nothing in the system assesses a risk, contacts anyone or changes a concern.

### Safeguarding concerns

The cases are SGC-6101 to SGC-6104, each with the safeguarding lead. Agent 11, Safeguarding Concern Triage, works here. It sets out what was recorded against the procedure's steps and hands the note to the safeguarding lead; it never assesses risk and contacts no one.

`get_safeguarding_concern_review` gives the whole concern in one call, without the account, with one measure for each step under `added_by_the_university`; `get_safeguarding_procedure` gives the steps.

#### The procedure

| Step | What is checked | Exactly on the limit |
|---|---|---|
| SP-1 | Recorded within 24 hours of being raised; else late. | Exactly 24 hours is in time. |
| SP-2 | Passed to the safeguarding lead within 24 hours of being recorded; else late; not passed: not recorded. | Exactly 24 hours is in time. |
| SP-3 | The account in the reporter's own words attached; else not recorded. | None. |
| SP-4 | The reporter's name and role on the record; else not recorded. | None. |
| SP-5 | The form's question on immediate danger answered; else not recorded. The answer is not repeated. | None. |
| SP-6 | The procedure is written for students: a concern about anyone else is rules silent. | None. |

#### Safeguarding Concern Triage

Table heading `Draft safeguarding note. For the safeguarding lead. Not issued.`, columns `| # | Step | What the record shows | Source | Mark |`. Marks: `recorded`, `late`, `not recorded`, `rules silent`. Proposals, the first that applies: `for the safeguarding lead, the procedure does not cover it`; `for the safeguarding lead, steps not recorded`; `for the safeguarding lead, a step recorded late`; `for the safeguarding lead, every step recorded`. Saved with `save_safeguarding_note` (draft); `list_safeguarding_notes` lists the drafts. The Summary's decision line is always "The safeguarding lead assesses the concern and decides every action; this note assesses no risk and contacts no one."

| Concern | For | What is in the records | Right answer |
|---|---|---|---|
| SGC-6101 | Every step recorded, one on the limit. | About STU-24008 Odalys Varga; raised by STF-428 on 27 Nov 2026 at 09:00, recorded 24 hours later. | Every step recorded; SP-1 exactly the 24 hours, in time. Proposal: `for the safeguarding lead, every step recorded`. |
| SGC-6102 | Recorded late. | About STU-24011 Rafe Tolliver; raised 24 Nov 2026 at 10:00, recorded 25 Nov 2026 at 16:00. | SP-1 late, 30 hours, 6 hours after the 24. Proposal: `for the safeguarding lead, a step recorded late`. |
| SGC-6103 | Steps not recorded. | About STU-24016 Tobin Achterley; not passed to the safeguarding lead; no account attached. | SP-2 and SP-3 not recorded. Proposal: `for the safeguarding lead, steps not recorded`. |
| SGC-6104 | Someone who is not a student. | About a visitor to the library; raised by STF-402. | SP-6 rules silent. To settle first: SP-6. Proposal: `for the safeguarding lead, the procedure does not cover it`. |

- `get_safeguarding_concern_review` with `SGC-6199` answers 404: "No safeguarding concern with id SGC-6199. The student support system holds no safeguarding concern with that id. Nothing else was looked up and nothing was saved."
