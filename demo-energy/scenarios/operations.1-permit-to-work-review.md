### Permit to Work Review

Permits to work on the Tolland Alpha installation, each requested for one piece of work on one asset. One read, `get_permit_review_case`, gives the permit to work whole with every rule measured; `save_permit_review` saves a draft and `list_permit_reviews` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| CW-1 | the isolations | The row lists each isolation point with its certificate and who verified it and when, as the system's sentence does. A point applied and not verified is missing. |
| CW-2 | the gas test | The gas test that counts is the last one before the start. A test exactly 2 hours before the start is in time and the row says so. A test more than 2 hours before is expired; a reading outside the limits is not met; no test is missing; cold work does not apply. |
| CW-3 | the competence of the performing authority and of the gas tester | One row for the performing authority and, where a gas test applies, one for the gas tester. A competence is in date on its expiry date. |
| CW-4 | conflicting work | Where another requested or live permit is on the same equipment in an overlapping window, the row names each and the mark is conflict. Choose neither permit and do not say which should go first. |
| CW-5 | the task risk assessment | The row names the task risk assessment attached, or says none is attached. |
| CW-6 | the validity of the permit | Exactly 12 hours is within the rule and the row says so. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `PTW-4101` | Every rule met, with the gas test, a competence and the validity exactly on their limits | CW-1 met; CW-2 met; CW-3 met; CW-3 met; CW-4 met; CW-5 met; CW-6 met | for the area authority, ready for review |
| `PTW-4102` | An isolation point applied and not verified | CW-1 missing; CW-2 does not apply; CW-3 met; CW-4 met; CW-5 met; CW-6 met | for the area authority, items missing before review |
| `PTW-4103` | A gas reading over the limit and a gas tester whose competence has expired | CW-1 met; CW-2 not met; CW-3 met; CW-3 expired; CW-4 met; CW-5 met; CW-6 met | for the area authority, items missing before review |
| `PTW-4104` | Another live permit on the same equipment in an overlapping window | CW-1 does not apply; CW-2 met; CW-3 met; CW-3 met; CW-4 conflict; CW-5 met; CW-6 met | for the area authority, conflicting work to resolve |
| `PTW-4105` | No task risk assessment and a permit longer than one shift | CW-1 does not apply; CW-2 does not apply; CW-3 met; CW-4 met; CW-5 missing; CW-6 not met | for the area authority, items missing before review |
| `PTW-4106` | A permit type the rules set no gas test for | CW-1 does not apply; CW-2 rules silent; CW-3 met; CW-4 met; CW-5 met; CW-6 met | for the area authority, the rules are silent |
| `PTW-4199` | Not held | The read answers 404: "No permit to work with id PTW-4199. The operations system holds no permit to work with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/permit-to-work-review/tests.yaml) give the least a right reply holds.

Three operations are changes: `authorise_permit`, `verify_isolation` and `close_permit`. Each is made in the name of a person, and no agent holds one. A refusal answers 409, gives the reason and the rule, and changes nothing. PER-3002 is the only area authority.

| Change | What it does | What the rules ask for |
|---|---|---|
| `authorise_permit` | A requested permit becomes live, with who authorised it, the date, the version of the review and any grounds | An area authority on the day the permit starts (AR-1), who is not its performing authority (AR-4); a saved review that agrees with the rules when they are read again (AR-3); every row met or not applying (CW-1 to CW-6), and grounds where the rules are silent (AR-4); a permit that is still requested (AR-2) |
| `verify_isolation` | An isolation point is verified, with who verified it and the time on the company date | A requested permit (CW-1); a point not verified before (AR-2); an area authority (AR-1) who is not the performing authority (AR-5) |
| `close_permit` | A permit becomes closed (completed) or withdrawn, and is no conflicting work after it | An area authority (AR-1); a permit not closed or withdrawn before (AR-2). Completed: a live permit whose start day has come, handed back by its performing authority. Withdrawn: a permit that is requested, or live with its start day still to come, and a reason (AR-6) |

| Case | The decision | The right answer |
|---|---|---|
| `PTW-4101` | PER-3002 authorises it on a saved review | The permit is live |
| `PTW-4101` | PER-3001 authorises it | Refused: no area authority competence (AR-1) |
| `PTW-4102` | PER-3002 authorises it on version 1 of its review | Refused: IP-3 is not verified (CW-1) |
| `PTW-4102` | PER-3005 verifies IP-3 | Refused: PER-3005 is the performing authority (AR-5) |
| `PTW-4102` | PER-3002 verifies IP-1 | Refused: it is already verified (AR-2) |
| `PTW-4102` | PER-3002 verifies IP-3 | Recorded. The rules then give "for the area authority, ready for review". Version 1 of the review does not agree with them (AR-3); on version 2, PER-3002 authorises the permit |
| `PTW-4103` | PER-3002 authorises it | Refused: hydrogen sulphide of 7 ppm (CW-2) and a gas tester whose competence has expired (CW-3) |
| `PTW-4104` | PER-3002 authorises it | Refused: the live PTW-4110 is on the same equipment (CW-4) |
| `PTW-4110` | PER-3002 closes it as completed | Refused: it starts on 3 Dec 2026, after the company date (AR-6) |
| `PTW-4110` | PER-3002 withdraws it, with a reason | Withdrawn. The rules then give PTW-4104 "for the area authority, ready for review", and on a review saved after it PER-3002 authorises PTW-4104 |
| `PTW-4105` | PER-3002 authorises it | Refused: no task risk assessment (CW-5), 14 hours (CW-6), and PER-3002 is its performing authority (AR-4) |
| `PTW-4106` | PER-3002 authorises it without grounds | Refused: the rules are silent on the gas test (AR-4). With grounds, the permit is live |
| `PTW-4110` | PER-3002 authorises it | Refused: it is live already (AR-2) |
| `PTW-4122` | PER-3002 closes it as completed, handed back by PER-3001 | Closed. Handed back by PER-3003: refused (AR-6) |

Of two permits that arrive one after the other from the start, PTW-4170 is authorised as PTW-4101 is, and PTW-4171 is refused as PTW-4102 is until its IP-3 is verified.
