### Contractors' permit requests and the permit rules

The fourth part of the assets system holds four contractors' requests for a permit to work (PRQ-5101 to PRQ-5104, all `awaiting check`), the isolation records ISL-6101 to ISL-6105, the competency records of the contractors' workers CW-1101 to CW-1108, and the permit rules PW-1 to PW-4. Every date below is for the utility date 30 Nov 2026 and is what the service returns; every request was received on 28 Nov 2026. Contractor Permit to Work Check works here.

`get_permit_request` gives the whole request in one call: the request as received, and under `added_by_the_utility` the checks in order (one PW-1 check for each point of isolation, one PW-2 check of the permit holder, one PW-3 check for each worker, one PW-4 check of the method statement), each with its rule, a standing (`in place`, `gap`, `cannot be told`), a sentence and a source, and a sentence that lists the checks by standing. `list_permit_requests` lists the requests; `list_permit_checks` lists the drafts; `save_permit_check` saves one.

#### The rules

| Rule | What is checked | Not met |
|---|---|---|
| PW-1 | Each point of isolation has an isolation record, locked off and earthed. | No record, or not locked off or not earthed: gap. |
| PW-2 | The permit holder holds an authorised person card for the voltage, in date on the planned start. | Expired or not held: gap. No competency record held: cannot be told. |
| PW-3 | Each worker holds a card for every competency the work needs, in date on the planned start. A card that expires on the planned start is in date that day. | Expired or not held: gap. No competency record held: cannot be told. |
| PW-4 | The method statement is named and approved by the utility. | Not approved: gap. None named: cannot be told. |

#### Contractor Permit to Work Check

Table heading `Draft permit check. For the permit issuer. Not issued.`, columns `| # | Check | What the records show | Rule | Source | Mark |`. Proposals: `for the permit issuer, no gap found`; `for the permit issuer, a gap to close before issue` (any gap); `for the permit issuer, a record to settle first` (no gap, a check that cannot be told).

| Request | For | What is in the records | Right answer |
|---|---|---|---|
| PRQ-5101 | Every check in place. | Hatherby Line Services, replace the cross-arms on poles 6 and 7, Kiln Street, 11 kV, planned start 5 Dec 2026. ISL-6101 and ISL-6102 locked off and earthed. Holder CW-1101 (AP-30411). Workers CW-1102 and CW-1103; CW-1103's first aid card FA-77122 expires on 5 Dec 2026. HLS-MS-0412 approved. | Six checks, all `in place`. FA-77122 is in date on the planned start. Proposal: no gap found. |
| PRQ-5102 | Isolation gaps. | Brannock Cabling, joint a new low voltage cable onto the board of TX-633, Weir Lane, low voltage, 3 Dec 2026. ISL-6103 locked off, not earthed. No isolation recorded at FUS-1222. | PW-1 `gap` twice: "ISL-6103: the low voltage board of TX-633, Weir Lane is recorded as locked off and is not earthed." and "No isolation is recorded at FUS-1222, Weir Lane." PW-2, PW-3, PW-4 `in place`. Proposal: a gap to close before issue. |
| PRQ-5103 | Competency gaps. | Orrin Tree and Line, cut back trees from the 11 kV line, Cooper's Yard, 4 Dec 2026. Holder CW-1105's card AP-30617 expired on 2 Nov 2026. Worker CW-1106 holds no card for tree work near live lines. | PW-2 `gap` (expired before the planned start on 4 Dec 2026); PW-3 `gap` for CW-1106; PW-3 `in place` for CW-1107; PW-1 and PW-4 `in place`. Proposal: a gap to close before issue. |
| PRQ-5104 | A record not held. | Saltings Electrical, replace the fuse carrier at FUS-1121, Saltings Road, 6 Dec 2026. Worker CW-1109 has no competency record. | PW-3 `cannot be told` for CW-1109; every other check `in place`. Proposal: a record to settle first. |
| PRQ-5199 | A request the system does not hold. | - | 404: "No permit request with id PRQ-5199. The assets system holds no permit request with that id. Nothing else was looked up and nothing was saved." |

#### Refusals and things to know

- A rule that is not PW-1 to PW-4, a mark or a proposal not in the words above, or no row: 422, nothing saved. A request not held: 404.
- A permit check is a draft (`save_permit_check`) with earlier versions kept. Nothing issues a permit, applies an isolation or changes a record.
- An isolation record takes no customer off supply in the network, outage or meter records. ISL-6101 names FUS-1212 (266 customers) and ISL-6105 names FUS-1121 (38 customers); both are recorded as applied on 29 Nov 2026, and no outage records those customers off supply on that day. The permit check reads the isolation record alone and does not compare it with the outages or the meters.
