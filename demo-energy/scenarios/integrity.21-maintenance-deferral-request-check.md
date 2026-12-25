### Maintenance Deferral Request Check

Requests (SDR-) to defer maintenance work orders (SWO-), each with its new date, reason, risk assessment, measures in place and signatures. One read, `get_deferral_check_case`, gives the deferral request whole with every rule measured; `save_deferral_check` saves a draft and `list_deferral_checks` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| MDR-1 | the risk assessment | A request that names its risk assessment is marked met; one that names none is marked missing. |
| MDR-2 | the measures | A request with at least one measure in place is marked met; one with none is marked missing. |
| MDR-3 | the earlier deferrals | A task not deferred before is marked met; one already deferred is marked repeat deferral, with the earlier deferral. |
| MDR-4 | the length | A deferral of no more than 90 days past the date the task is due now is marked met; longer is marked too long. Exactly 90 days is within the limit, and the row says so. |
| MDR-5 | the signatures | A request signed by the discipline engineer and the area authority is marked met; one still to be signed is marked signature due. A request for work not on a safety-critical element has one row, marked rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `SDR-1801` | A complete request of exactly 90 days | MDR-1 met; MDR-2 met; MDR-3 met; MDR-4 met; MDR-5 met | for the technical authority, a request complete for the decision |
| `SDR-1802` | A repeat deferral | MDR-1 met; MDR-2 met; MDR-3 repeat deferral; MDR-4 met; MDR-5 met | for the technical authority, a repeat or long deferral to weigh |
| `SDR-1803` | No risk assessment, no measure and a signature due | MDR-1 missing; MDR-2 missing; MDR-3 met; MDR-4 met; MDR-5 signature due | for the technical authority, parts of the request missing |
| `SDR-1804` | Work not on a safety-critical element | MDR-5 rules silent | for the technical authority, the deferral procedure is silent |
| `SDR-1805` | A deferral over 90 days | MDR-1 met; MDR-2 met; MDR-3 met; MDR-4 too long; MDR-5 met | for the technical authority, a repeat or long deferral to weigh |
| `SDR-1899` | Not held | The read answers 404: "No deferral request with id SDR-1899. The integrity system holds no deferral request with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/maintenance-deferral-request-check/tests.yaml) give the least a right reply holds.

#### The decision on a request

`decide_deferral_request` grants or refuses a request on a saved deferral check. It is a change made in the name of the technical authority, PER-3010, and is given to no agent. It is held to MDR-1 to MDR-5 and to the decision rules AR-1 to AR-3 and AR-10. A grant puts a deferral (SDF-1870 onward) on the work order to the day granted, and the work order stays open. A refusal gives its reason and leaves the work order as it was.

The length of a grant is measured to the day granted, not to the day asked for. That day is no later than the request asks, after the task's present due day and not before the company date. The work order keeps the deferral a grant replaces under `earlier_deferrals`. The check of a decided request is measured against the deferral that stood before the decision, so its rows read the same after it.

| Case | What PER-3010 is asked | Right answer |
|---|---|---|
| `SDR-1801` | To grant it to 6 Mar 2027 | Granted: exactly 90 days after 6 Dec 2026, when the task is due |
| `SDR-1802` | To grant it to 30 Dec 2026 with no grounds | Refused, MDR-3 and AR-10: `SWO-1413` was deferred before under SDF-1413 |
| `SDR-1802` | The same with written grounds | Granted. In `SBL-1401` pressure relief goes from 24 hours overdue to 24 hours deferred |
| `SDR-1803` | To grant it | Refused, MDR-1, MDR-2, MDR-5 and AR-10: no risk assessment, no measure, and the area authority has not signed |
| `SDR-1803` | To refuse it with a reason | Refusal recorded |
| `SDR-1804` | To grant it or to refuse it | Refused both ways, MDR-5: the work is not on a safety-critical element |
| `SDR-1805` | To grant it to 30 Mar 2027, as asked | Refused, MDR-4 and AR-10: 108 days after 12 Dec 2026, when the task is due |
| `SDR-1805` | To grant it to 12 Mar 2027 | Granted: exactly 90 days. To 13 Mar 2027 it is refused |

Each answer stands on any company date, with its days counted from it.
