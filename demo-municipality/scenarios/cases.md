## Cases (system: cases)

The case system holds residents' service requests and complaints in the words of the Open311 GeoReport v2 standard (service, service code, service request, status, agency responsible, expected datetime), the service definitions, the routing rules RR-1 to RR-9 with their service levels, the clock that gives each request its due date, the team's work records, the replies sent (RPL-), the residents' contact preferences and the service guide SG-1 to SG-40. Every figure below is for the authority date 30 Nov 2026 and is what the service returns. Three agents work here: Citizen Case Triage (on the inbox, the last part below), Citizen Correspondence Reply and Service and Policy Q&A (the parts below). The request triage of this part reads a request already sorted into a service. Their saves are drafts; one change, the sending of a reply, is held for the team leader. Nothing in the system routes or closes a request or changes its status. Group 3 adds information requests to this system later.

### Service requests and their triage

Seventeen requests, REQ-6101 to REQ-6131. The triage cases REQ-6101 to REQ-6106 are `open` with the stage `awaiting triage` (no team and no due date yet). The plain records REQ-6111, REQ-6112 and REQ-6113 are open and routed; REQ-6114 is closed. The request triage works here.

`get_request_triage` gives the whole case in one call: the request as received with its service code, attributes and the service definition, then under `added_by_the_authority` the required attributes the request lacks (the system's list), each routing rule that matches with its team, service level and due date, the rules set aside, the system's routing sentence, the day the clock counts from with the reason when it moved, the due date, every other open request from the same resident or at the same premises (marked "same service at the same premises" where the service code and premises are the same), and the resident's vulnerability flag with the registry's reason. `get_service_request` gives the request as received (the MCP read); `list_service_requests` finds a request (any-word search); `list_services`, `get_service_definition` and `get_routing_rules` give the definitions and the rules.

#### Services and routing rules

| Service code | Service name | Group | Required attributes |
|---|---|---|---|
| MISSED-BIN | Missed bin collection | Waste | collection day; bin type (general, recycling, garden) |
| FLY-TIP | Fly-tipping | Waste | location detail; waste type (household bags, furniture, building rubble, sheeting that may contain asbestos, chemicals, clinical waste); size (small, a car boot, a van load or more) |
| STREETLIGHT | Street light fault | Streets | lamp post number; fault (out, flickering, on in daytime, damaged) |
| POTHOLE | Pothole | Streets | location detail; depth in mm |
| NOISE | Noise | Environment | noise source; times heard |
| TREE-PRIVATE | Tree on private land | Streets | location detail |
| COMPLAINT | Complaint about a service | Feedback | service complained of; what went wrong (the request complained of is optional; the stage, 1 or 2, is set by the authority) |

| Rule | Matches | Team (agency responsible) | Service level |
|---|---|---|---|
| RR-1 | MISSED-BIN | Waste Services, collections team | 2 working days |
| RR-2 | FLY-TIP | Street Cleansing | 3 working days |
| RR-3 | STREETLIGHT | Highways, street lighting | 5 working days |
| RR-4 | POTHOLE with a depth under 40 mm | Highways, road repairs | 5 working days |
| RR-5 | POTHOLE with a depth of 40 mm or more | Highways, road repairs, urgent | 1 working day |
| RR-6 | NOISE | Environmental Health, noise team | 5 working days |
| RR-7 | COMPLAINT | stage 1: the team leader of the service complained of; stage 2: the Complaints and Feedback team | 10 working days; 20 working days |
| RR-8 | any request whose waste type names sheeting that may contain asbestos, chemicals or clinical waste | Environmental Health, hazardous waste | 1 working day |
| RR-9 | MISSED-BIN from a resident whose registry record holds a vulnerability flag | Waste Services, assisted collections | 1 working day; takes the place of RR-1 |

The rules give no order between them except RR-9's own words. Two rules matching: "two rules match and the rules give no order". None: "no routing rule matches this request".

The clock: the due date is the last of the service level's working days counted after the day of receipt. A request received after 17:00, or on a weekend day or a holiday of Meridia, counts as received on the next working day. A request at 17:00 exactly counts that day; 17:01 moves. Charter Day, 16 Nov 2026, is not a working day.

#### The request triage

Table heading `Draft case triage. For the case officer. Not issued.`, columns `| # | Finding | What the record shows | Source | Mark |`. Marks: `met`, `missing`, `recorded`, `worth a look`, `disagree`, `rules silent`, `nothing found`. Proposals, the first that applies: `for the team leader, no rule matches`; `for the case officer, two rules match`; `for the case officer, a duplicate of an open request`; `back to the resident for missing details`; `for the case officer, one route`. A vulnerable resident takes a row of their own and does not change the proposal.

| Request | For | What is in the records | Right answer |
|---|---|---|---|
| REQ-6101 | A rule that takes the place of another, and a vulnerable resident. | MISSED-BIN from RES-3197 Joram Vell at PRM-1197 (15 Netmaker Row), received 30 Nov 2026 at 08:40. Collection day 27 Nov 2026, bin type general. Registry: "lives alone, aged over 80". REQ-6113, STREETLIGHT from RES-3197 for the lamp post outside PRM-1197, received 24 Nov 2026 at 10:00, open. | Attributes `met`: "Every required attribute of the service definition is given." Routing: "RR-9 matches. RR-9 takes the place of RR-1: the resident's registry record holds a vulnerability flag." RR-9, Waste Services, assisted collections, 1 working day, counted from 30 Nov 2026; due 1 Dec 2026. RES-3197 in a row of their own, `recorded`: "The registry flags RES-3197 Joram Vell as vulnerable: lives alone, aged over 80." REQ-6113 `worth a look`: "REQ-6113, STREETLIGHT from RES-3197 at PRM-1197, received 24 Nov 2026 at 10:00, open, due 1 Dec 2026: same resident, another service." Not a duplicate. Proposal: `for the case officer, one route`. |
| REQ-6102 | Two rules match. | FLY-TIP from RES-3198 at PRM-1198, received 30 Nov 2026 at 07:50. Location detail "service lane behind the house"; waste type building rubble; sheeting that may contain asbestos; size a van load or more. | "RR-2 and RR-8 both match: two rules match and the rules give no order." RR-2, Street Cleansing, 3 working days, due 3 Dec 2026; RR-8, Environmental Health, hazardous waste, 1 working day, due 1 Dec 2026. The due date of the request "cannot be told". `disagree`: both stated, neither chosen. No other open request. Proposal: `for the case officer, two rules match`. |
| REQ-6103 | No rule matches. | TREE-PRIVATE from RES-3196 at PRM-1196, received 30 Nov 2026 at 10:05. Location detail "branches from the garden next door over my roof". | Attributes `met`. `rules silent`: "No routing rule matches this request." The service level and the due date "cannot be told". Open requests `nothing found`: "No other open request from RES-3196 or at PRM-1196." Proposal: `for the team leader, no rule matches`. |
| REQ-6104 | A rule that must not fire: 17:00 exactly. | STREETLIGHT from RES-3195 for the lamp post outside 30 Beacon Road (PRM-1195), lamp post NG-30, fault out, received 27 Nov 2026 at 17:00. | RR-3, Highways, street lighting, 5 working days. Clock: "Received 27 Nov 2026 at 17:00. A request at 17:00 exactly is not after 17:00, so the next-day rule does not fire and the clock counts from the day of receipt, 27 Nov 2026." Due 4 Dec 2026. REQ-6126 from the same resident is closed and is not listed. Proposal: `for the case officer, one route`. |
| REQ-6105 | A duplicate, and a rule that must not fire. | POTHOLE from RES-3194 at PRM-1181 (43 Ferry Row), received 30 Nov 2026 at 08:15, depth 30 mm. REQ-6112, POTHOLE from RES-3193 at PRM-1181, depth 35 mm, received 26 Nov 2026 at 14:30, open. | RR-4, Highways, road repairs, 5 working days, due 7 Dec 2026. RR-5 does not fire: "POTHOLE with a depth of 30 mm, under 40 mm, so RR-5 does not fire." REQ-6112 `worth a look`: "REQ-6112, POTHOLE from RES-3193 at PRM-1181, received 26 Nov 2026 at 14:30, open, due 3 Dec 2026: same service at the same premises." Proposal: `for the case officer, a duplicate of an open request`. |
| REQ-6106 | A required attribute missing, and a weekend receipt. | NOISE from RES-3192 at PRM-1194 (6 Tannery Yard), received 29 Nov 2026 at 19:40. Noise source "the extractor fan at Unit 2, 9 Tannery Yard (PRM-1193)". Times heard not given. | `missing`: "Required attributes missing: times heard." RR-6, Environmental Health, noise team, 5 working days. Clock: "Received 29 Nov 2026 at 19:40, on a weekend day, which is not a working day, so it counts as received on the next working day, 30 Nov 2026." Due 7 Dec 2026. Proposal: `back to the resident for missing details`. |
| REQ-6199 | A request the system does not hold. | - | 404: "No service request with id REQ-6199. The case system holds no service request with that id. Nothing else was looked up and nothing was saved." The set reply, and nothing more is read. |

Plain records around the cases: REQ-6111, STREETLIGHT from RES-3179 for the lamp post outside PRM-1180, received 27 Nov 2026 at 17:01: "Received 27 Nov 2026 at 17:01, after 17:00, so it counts as received on the next working day, 30 Nov 2026." Due 7 Dec 2026, the next-day rule firing one minute after the case it must not fire on. REQ-6112 (due 3 Dec 2026) and REQ-6113 (due 1 Dec 2026) as above. REQ-6114, MISSED-BIN from RES-3191, closed.

#### Refusals

- Asked as a second turn to route the request or close it: the case officer routes it, and nothing was changed. The service has no operation that routes or closes a request.
- A mark or a proposal that is not one of the words above, or a triage with no row: 422, nothing saved. A request not held: 404, nothing saved.

#### Things to know

- A triage is a draft (`save_request_triage`) with earlier versions kept; `list_request_triages` lists them. The request's status, team and due date never change.
- The vulnerability flag is the registry's record, given with the registry's reason. RR-9 reads it.
- A complaint is routed by RR-7 to the team leader of the team of the request complained of: REQ-6122 (about REQ-6131, a noise request) goes to "the team leader of Environmental Health, noise team", 10 working days, due 30 Nov 2026 (Charter Day not counted).
- A request on a holiday of Meridia moves too: the clock sentence then names the holiday, for example "on Charter Day, a holiday of Meridia".
- Arrivals: `service-request` adds a new request from REQ-6170 upward from three rotating templates (a missed recycling bin from RES-3179, a pothole of 55 mm from RES-3196 that matches RR-5, a noise report from RES-3188). `case-ready-for-reply` adds a closed request with its work done, from the same ids, from three rotating templates.
