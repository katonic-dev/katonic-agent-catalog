### Smart meter rollout batches and the rollout rules

The third part of the meter data system holds four weekly batches of the smart meter rollout (SMB-7101 to SMB-7104), each of the week 22 Nov 2026 to 28 Nov 2026 and installed by Fenwick Metering, with each failed installation as the installer recorded it, and the rollout rules SM-1 to SM-5. Every figure below is for the utility date 30 Nov 2026 and is what the service returns. Smart Meter Rollout Exception Review works here.

`get_rollout_batch` gives the whole batch in one call: the batch as closed, and under `added_by_the_utility` a sentence on the installations completed and failed, one measure for each failed installation grouped by cause in the order of the rules (each with its rule, a standing of `revisit`, `no revisit` or `cannot be told`, what a revisit needs and a sentence), a sentence that groups them by cause, a sentence on the revisits needed and a sentence on the causes not recorded. `list_rollout_batches` lists the batches; `list_rollout_exception_reviews` lists the drafts; `save_rollout_exception_review` saves one.

#### The rules

| Rule | Cause as recorded | Standing | What a revisit needs |
|---|---|---|---|
| SM-1 | no access | revisit | an appointment booked with the customer |
| SM-2 | unsafe meter position | revisit | the meter position made safe by an electrician first |
| SM-3 | no signal | revisit | an external aerial kit |
| SM-4 | customer refused | no revisit | the customer stays on the existing meter and is referred to the customer team |
| SM-5 | cause not recorded | cannot be told | the cause to be recorded by the installer before a revisit can be planned |

#### Smart Meter Rollout Exception Review

Table heading `Draft rollout exception review. For the rollout manager. Not issued.`, columns `| # | Installation | What the records show | Rule | Source | Mark |`. Where no installation failed, one row for the batch with a Rule of `-` and the mark `no revisit`. Proposals: `for the rollout manager, no revisit needed`; `for the rollout manager, revisits to book`; `for the rollout manager, a record to settle first` (a cause not recorded, which comes first).

| Batch | For | What is in the records | Right answer |
|---|---|---|---|
| SMB-7101 | No failure. | Orchard Gate and Tallowby Down, Tallowby: 36 planned, 36 completed. | "All 36 planned installations of SMB-7101 were completed; no installation failed." No failed installation to group. No revisit is needed. Proposal: no revisit needed. |
| SMB-7102 | Revisits. | Mill Cross, Marlow Reach: 40 planned, 37 completed. | No access (SM-1): SMJ-71021 and SMJ-71022. No signal (SM-3): SMJ-71023. Revisits needed: SMJ-71021 and SMJ-71022, with an appointment booked with the customer; SMJ-71023, with an external aerial kit. Proposal: revisits to book. |
| SMB-7103 | Safety work and a refusal. | Quay Terrace and Saltings Road, Port Ilvane: 30 planned, 28 completed. | Unsafe meter position (SM-2): SMJ-71031. Customer refused (SM-4): SMJ-71032. Revisits needed: SMJ-71031, with the meter position made safe by an electrician first. SMJ-71032 no revisit. Proposal: revisits to book. |
| SMB-7104 | A cause not recorded. | Tanner Row, Marlow Reach: 25 planned, 23 completed. | No access (SM-1): SMJ-71041. Cause not recorded (SM-5): SMJ-71042. Revisits needed: SMJ-71041, with an appointment booked with the customer. SMJ-71042 cannot be told. Proposal: a record to settle first. |
| SMB-7199 | A batch the system does not hold. | - | 404: "No rollout batch with id SMB-7199. The meter data system holds no smart meter rollout batch with that id. Nothing else was looked up and nothing was saved." |

#### Refusals and things to know

- A mark or a proposal not in the words above, no row, a row that names an installation that is not one of the batch's failed installations, or a rule that is not SM-1 to SM-5: 422, nothing saved. A hyphen stands as the rule only on the batch's own row. Ids sent in small letters are read as the ids. A batch not held: 404.
- An exception review is a draft (`save_rollout_exception_review`) with earlier versions kept. Nothing books a revisit, changes a meter or contacts a customer.
