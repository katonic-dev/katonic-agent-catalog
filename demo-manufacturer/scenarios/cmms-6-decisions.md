### Rules for changes in the CMMS

A change is made in the name of a member of staff, given by employee id, and is refused with 409 when a rule forbids it. The refusal gives the reason and the rule, and nothing is changed. `get_cmms_decision_rules` gives the rules.

| Rule | What it asks |
|---|---|
| DR-1 | A decision names the person who makes it by employee id. The person holds the role the decision belongs to and, where a plant is named, works at that plant. |
| DR-2 | A decision is recorded once. A second one on the same record is refused, not written over. |
| DR-3 | A decision that rests on a saved draft names its version. The facts are read again on the day. Where the rules give another proposal than the draft holds, a new draft is saved first. |
| DR-9 | A permit is issued by the safety manager, once, for an open work order, with a validity that begins on the company date or later and holds the planned day. |
| DR-10 | An open work order is scheduled only when the job pack for the day chosen is ready, on the company date or later. A repeat failure needs a word from the planner. The technician named holds the maintenance skill. |
| DR-11 | A request is accepted only with every detail recorded and no possible duplicate open, at the priority MX-5 gives, with a planned day, a failure code of the list and its hazards stated. A decline gives its reason; a decline as duplicate names the open work order or request. |

| Change | What it does | Who makes it |
|---|---|---|
| `issue_permit_to_work` | Issues a requested permit with its validity. The job pack of the work order reads it. | the safety manager, EMP-411 |
| `schedule_work_order` | Writes the planned day, the technician and the planner's note. The order stays open and no part is reserved. | the maintenance planner, EMP-409 |
| `decide_maintenance_request` | Accept raises an open work order from MWO-5201 and one requested permit, from PTW-5311, for each hazard. Decline records the reason. | the maintenance planner, EMP-409 |

No agent holds these three. `list_permits_to_work` gives the permits as held, PTW-5304 and PTW-5307 of them requested and not issued. PP-9 also lets a person the safety manager names issue a permit; the company holds no record that anyone is named, so here only EMP-411 can. Once a job is scheduled or a request is decided, `decides` in its check gives what was recorded, by whom and on which day. The arrival `permit-requested` adds one from PTW-5370 for the first open work order with a hazard no permit is held for; when there is none, a work order from MWO-5170 arrives with it.

| Case | What is sent | The right answer |
|---|---|---|
| PTW-5304 | EMP-411 issues it from 30 Nov 2026 to 3 Dec 2026 | issued: 3 Dec 2026 is the planned day of MWO-5103, whose job pack turns to ready to schedule |
| PTW-5304 | the same, to 2 Dec 2026 | refused (DR-9): the validity does not hold the planned day |
| PTW-5304 | issued by EMP-409 | refused (DR-1): EMP-409 is the maintenance planner |
| PTW-5301 | EMP-411 issues it again | refused (DR-2): already issued |
| PTW-5307 | EMP-411 issues it | refused (DR-9): its work order, MWO-5111, is closed |
| MWO-5101 | 1 Dec 2026 or 3 Dec 2026, technician EMP-410 | scheduled: the permit runs to 3 Dec 2026, which counts |
| MWO-5101 | 4 Dec 2026 | refused (DR-10): the permit has run out |
| MWO-5101 | technician EMP-420 | refused (DR-10): no maintenance skill |
| MWO-5102 | any day | refused (DR-10): SPR-5203 is short by 1 |
| MWO-5103 | 3 Dec 2026, before PTW-5304 is issued | refused (DR-10): the hot work permit is not issued |
| MWO-5103 | 3 Dec 2026, after PTW-5304 is issued, on a job pack saved before | refused (DR-3): that job pack says not ready. With the job pack saved again, scheduled |
| MWO-5104 | 1 Dec 2026, with a note on the repeat failure | scheduled |
| MWO-5104 | 1 Dec 2026 with no note, or 2 Dec 2026 | refused (DR-10): a repeat failure without a word from the planner; the permit runs to 1 Dec 2026 |
| MWO-5105 | any day | refused (DR-10): AST-5007 has no isolation point recorded, although its isolation permit PTW-5306 is issued |
| MWO-5111 | any day | refused (DR-10): closed |
| MNR-5401 | accept at priority 2 | accepted: a work order on AST-5002 |
| MNR-5406 | accept at priority 1 with electrical isolation and work at height | accepted: a work order on AST-5011 and two requested permits |
| MNR-5406 | accept at priority 2 | refused (DR-11): MX-5 gives priority 1 |
| MNR-5402 | accept | refused (DR-11): MWO-5104 is open on the same asset |
| MNR-5402 | decline as a duplicate of MWO-5104, with a reason | declined |
| MNR-5404, MNR-5405 | accept | refused (DR-11): the production impact is not recorded; no asset is named |
| MNR-5403 | decline as a duplicate of MNR-5411 | declined. The review of MNR-5411 then says ready to accept, and a review saved before is refused (DR-3) |

The way of MNR-5406 from the request to a scheduled job is under [Work that crosses the systems](#work-that-crosses-the-systems).
