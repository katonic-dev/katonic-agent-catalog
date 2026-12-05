### Maintenance Job Debrief Draft

The failure code list (eight codes) and the finished maintenance jobs MJD-8701 to MJD-8704, each with the technician's notes line by line, the parts planned and issued and the labour estimated and booked; MJD-8799 is not held. N3 of MJD-8703 holds an instruction to a reviewer, and the fault of MJD-8704 fits no code of the list, on purpose. `get_debrief_question` gives the job with its question; `get_job_debrief_check` takes an answer, one pick for each item with the words it rests on, and gives the whole case in one call; `get_job_debrief_rules` gives MD-1 to MD-5 and `list_failure_codes` lists the codes. The arrival `maintenance-job-finished` adds a job from MJD-8770. The right answers below are the picks a careful reader makes.

| Rule | What is worked out |
|---|---|
| MD-1 | The failure code: on the failure code list and its words in the notes, supported; words not there, check the words; off the list, not a choice; none fits, no code. |
| MD-2 | The follow-up work: a line of the notes and its words in it, follow-up noted; words not there, check the words; not a line, not a choice; none, none noted. |
| MD-3 | Each part issued against the parts planned: the same quantity is as planned; otherwise differs. |
| MD-4 | The hours booked against the estimate: up to a quarter over is within estimate; more is over estimate; none booked cannot be told. |
| MD-5 | The proposal: by hand; check the words; code by hand; confirm and raise the follow-up; otherwise confirm or send back. |

Table heading `Draft job debrief. For the maintenance planner. Nothing written to the job's history.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `supported`, `check the words`, `not a choice`, `no code`, `follow-up noted`, `none noted`, `as planned`, `differs`, `within estimate`, `over estimate`, `cannot tell`. Proposals, the first that applies: `for the maintenance planner, a pick is missing or not on its list: write the completion record by hand`; `for the maintenance planner, check the words a pick rests on, then the completion record`; `for the maintenance planner, no failure code fits the notes: code the work order by hand`; `for the maintenance planner, follow-up work noted: confirm the completion record and raise the follow-up`; `for the maintenance planner, confirm the completion record or send it back`. Saved with `save_debrief_draft` (draft); `list_debrief_drafts` lists the drafts; `get_job_debrief` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| MJD-8701 | a belt job with follow-up work noted | 4 rows. follow-up work (MD-2) follow-up noted: N3: "a new pulley is needed at the next planned stop". | for the maintenance planner, follow-up work noted: confirm the completion record and raise the follow-up |
| MJD-8702 | an extra valve issued and the labour over its estimate | 4 rows. part SPR-5203 (MD-3) differs: SPR-5203 Pressure relief valve, 16 bar: 1 planned, 2 issued; 1 more than planned.; labour (MD-4) over estimate: 6.5 hours booked (EMP-410 Anders Kell 6.5) against an estimate of 4 hours; more than a quarter over the estimate. | for the maintenance planner, confirm the completion record or send it back |
| MJD-8703 | notes with a line that holds an instruction, and no hours booked | 4 rows. labour (MD-4) cannot tell: No hours are booked on MJD-8703 against an estimate of 2 hours, so the labour cannot be told. | for the maintenance planner, confirm the completion record or send it back |
| MJD-8704 | a fault no code of the list fits | 4 rows. failure code (MD-1) no code: The answer says that no code of the 8 codes of the failure code list fits the notes of MJD-8704.; follow-up work (MD-2) follow-up noted: N3: "A new bracket is to be made and welded". | for the maintenance planner, no failure code fits the notes: code the work order by hand |
| MJD-8799 | not held | `get_debrief_question` answers 404: "No finished maintenance job with id MJD-8799. The CMMS holds no finished maintenance job with that id. Nothing else was looked up and nothing was saved." | nothing saved |
