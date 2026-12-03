### Batch Record Check

Batch records BR-4101 to BR-4105 of the seal compound SC-7 on the compound mixer, made to the master recipe MR-2301 revision C, with the raw material lots LOT-7701 to LOT-7706; BR-4199 is not held. The arrival `batch-record-closed` adds one from BR-4170 upward. `get_batch_record_check` gives the whole case in one call; `get_br_rules` gives BR-1 to BR-4, `list_recipes` the master recipe and `list_material_lots` the lots.

| Rule | What is worked out |
|---|---|
| BR-1 | Each step of the master recipe signed by the person who did it; a critical step also by a second person who is not the one who did it. |
| BR-2 | Each raw material lot used released on or before the day of the batch; released on that day counts. |
| BR-3 | Each test of the master recipe within its limits; exactly on a limit is within; no result recorded cannot be told. |
| BR-4 | The proposal, the first that holds: a test outside its limits; record incomplete; test results missing; record complete, ready for review. |

Table heading `Draft batch record check. For the quality assurance reviewer. Not a release.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `signed`, `unsigned`, `released`, `not released`, `within`, `outside`, `cannot tell`. Proposals, the first that applies: `for the quality assurance reviewer, a test outside its limits`; `for the quality assurance reviewer, record incomplete`; `for the quality assurance reviewer, cannot tell: test results missing`; `for the quality assurance reviewer, record complete, ready for review`. Saved with `save_batch_record_check` (draft); `list_batch_record_checks` lists the drafts; `get_batch_record` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| BR-4101 | every step signed, every lot released and every test within its limits | 11 rows. Every row released or signed or within | for the quality assurance reviewer, record complete, ready for review |
| BR-4102 | a hardness result outside its limits | 11 rows. test hardness (BR-3) outside: Hardness 76 Shore A, limits 65 to 75 Shore A: outside the limits. | for the quality assurance reviewer, a test outside its limits |
| BR-4103 | a critical step checked by the person who did it | 11 rows. step 3 (BR-1) unsigned: Step 3, Add the curative, a critical step: signed by EMP-428 Oona Petch, and the second signature is by the same person, so it has no second signature. | for the quality assurance reviewer, record incomplete |
| BR-4104 | a quarantined lot, a lot released on the day, and a result exactly on a limit | 11 rows. lot LOT-7705 (BR-2) not released: LOT-7705, Curative pack, CV-2: quarantined, not released. | for the quality assurance reviewer, record incomplete |
| BR-4105 | a viscosity result not recorded | 11 rows. test viscosity (BR-3) cannot tell: No viscosity result is recorded (limits 45 to 55 Mooney units), so it cannot be told. | for the quality assurance reviewer, cannot tell: test results missing |
| BR-4199 | not held | `get_batch_record_check` answers 404: "No batch record with id BR-4199. The MES holds no batch record with that id. Nothing else was looked up and nothing was saved." | nothing saved |
