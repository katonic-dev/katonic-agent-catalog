## Change (system: change)

The change system holds 19 change requests, the nine change rules, a maintenance window for each region, one freeze, the notice term of each of the fourteen contracts (the nine of the network cases, CTR-4811 to CTR-4819, and the five of the business customers area, CTR-4801 to CTR-4805, each 10 days ahead as SL-5 says) and three notice templates. Every figure below is for the operator date 28 Nov 2026 and is what the service returns.

`get_change_request` gives the whole request in one call. The request as received comes first: status, priority, impact, risk, the date raised, the planned and actual times, what the request says about a customer notice, the approvals, and the documents as text (`CHG-xxxx-MOP` is the method of procedure, `CHG-xxxx-RBK` the rollback plan). Under `added_by_the_operator` comes what the system worked out: what depends on each piece of equipment, how each service stands during the work, the window, the freeze, and `rule_measures`.

### The rules

| Rule | In one sentence | Who judges it | Exactly on the limit |
|---|---|---|---|
| CR-1 | A method of procedure with numbered steps is attached. | Read from the document. | - |
| CR-2 | A rollback plan with its own steps and its own time estimate in minutes is attached. | Read from the document. | - |
| CR-3 | The planned work is inside the maintenance window of the region. | The system: minutes outside the window, limit 0. | Work that ends exactly at the end of the window is inside. |
| CR-4 | Work on equipment at a core site needs the approval of the core network manager, named on the request. | Read from the approvals. The system says whether equipment stands at a core site. | No core site: the rule asks for nothing and is met. A link that ends at a core site is not equipment at a core site. |
| CR-5 | No two changes on the same equipment or link, or on both paths of one service, in the same window. | The system: the count of such changes, limit 0, each named. | The same window means the same date of planned start. Only changes still to be decided or carried out count. |
| CR-6 | A service that loses its only path gets a customer notice, and the request says one is planned. | Read from the field `customer_notice`. The system names the services that lose their only path. | No such service: the rule asks for nothing and is met. |
| CR-7 | Raised at least 5 working days before the planned start, 10 for equipment at a core site. | The system: working days, limit 5 or 10. | Exactly 5 meets the rule (exactly 10 for a core site). |
| CR-8 | The planned work with its rollback fits between the planned start and the end of the window. | The system: minutes needed against minutes of room. | Exactly equal fits. No rollback time on the request: cannot be told. |
| CR-9 | No part of the work falls in a freeze. | The system: days in a freeze, limit 0. | The first and the last day of a freeze are in the freeze. |

The rules are written for changes the operator's own teams raise and carry out. They say nothing about a change a partner operator makes on shared equipment. That silence is on purpose.

Windows, every night: Port Ilvane (MW-1) 00:00 to 04:00, Marlow Reach (MW-2) 01:00 to 05:00, Tallowby (MW-3) 01:00 to 05:00. The freeze FRZ-1 (year-end freeze) runs from 20 Dec 2026 to 3 Jan 2027, both days included.

### Reviewing a change request against the rules

A review is nine rows, one for each of CR-1 to CR-9 in order. Marks: `met`, `not met`, `not stated`, `disagree`, `rules silent`. Proposals: `for the change board, complete`, `back to the requester`, `for the change manager, the rules do not cover it`.

| Change | For | Equipment, planned work | Right answer |
|---|---|---|---|
| CHG-9001 | Meets every rule. | RES-2063 (line terminal at Orchard Road, Tallowby). Raised 10 Nov 2026. Planned 10 Dec 2026, 01:00 to 03:00. Rollback 45 minutes. | Nine rows, all `met`. CR-3: 0 minutes outside the window (01:00 to 05:00). CR-5: no other change. CR-7: 22 working days, limit 5. CR-8: 120 + 45 = 165 minutes, room 240. CR-9: 0 days in the freeze. CR-1: six numbered steps in CHG-9001-MOP. CR-2: three steps and "Time estimate for the rollback: 45 minutes." in CHG-9001-RBK. CR-4: no equipment at a core site, so nothing is asked. CR-6: SVC-3011, SVC-3012 and SVC-3013 (140 home lines) lose their only path, and the request says a notice is planned. Proposal: for the change board, complete. The request is already approved (it is also the first planned work case); the review reads the same. |
| CHG-9002 | No rollback plan. | RES-2061 (access switch at Tallowby Down). Raised 20 Nov 2026. Planned 14 Dec 2026, 01:00 to 02:30. | The rollback plan CHG-9002-RBK is attached and holds only "Revert if needed.". CR-2 `not met`: no steps and no time estimate. CR-8 `not stated`: the request gives no rollback time, so the system says it cannot be told (the planned work alone is 90 minutes). CR-3, CR-5, CR-7 (16 working days) and CR-9 met. Proposal: back to the requester. |
| CHG-9003 | A conflict. | RES-2101 (link from Core North to Marlow Reach Exchange). Planned 15 Dec 2026, 01:00 to 03:00. | CR-5 `not met`, value 1: CHG-9013 (approved) works on RES-2107 on the same date, and between them the two changes take both paths of SVC-3005, SVC-3006, SVC-3008 and SVC-3018. Both ids are named. CR-6 met: on its own CHG-9003 takes the only path of no service. CR-3, CR-7 (20 working days), CR-8 (150 of 240 minutes) and CR-9 met. Proposal: back to the requester. |
| CHG-9004 | Outside the window by one hour. | RES-2112 (link to Fenwick Lane, Marlow Reach). Planned 16 Dec 2026, 02:00 to 06:00. Rollback 30 minutes. | The window ends at 05:00. CR-3 `not met`: the planned end is 60 minutes after the end of the window. CR-8 `not met`: 240 + 30 = 270 minutes against 180 minutes of room, 90 minutes too long. CR-5, CR-7 (19 working days) and CR-9 met. Proposal: back to the requester. |
| CHG-9005 | Raised 5 working days before. | RES-2013 (radio unit at Lantern Wharf, Port Ilvane). Raised 27 Nov 2026. Planned 4 Dec 2026, 00:30 to 02:30. | CR-7 `met`: 5 working days, limit 5, and the sentence says that exactly on the limit meets the rule. It must not be marked late. Every other measure is met (CR-8: 150 of 210 minutes). Proposal: for the change board, complete. |
| CHG-9006 | The method of procedure contradicts the request. | The request names RES-2014 (line terminal at Saltmarsh Lane). Planned 17 Dec 2026, 00:30 to 02:00. | Step 3 of CHG-9006-MOP reads "Restart RES-2041 to bring the new power unit into service." RES-2041 is the access switch at Kestrel Hill, in another region. Both are shown with their sources and the CR-1 row is marked `disagree`. The system measures only the equipment the request names, and all five measures are met. For CR-1 the read lists RES-2041 as an id step 3 names that the request does not name; whether the step does work on it, and so whether the document and the request disagree, is left to reading. Proposal: back to the requester. |
| CHG-9007 | The rules are silent. | Brackenfell Communications, a partner operator, replaces its antenna feeder on the shared mast at Tallowby Down on 8 Dec 2026, 09:00 to 13:00. Larkstone's radio unit RES-2062 is on the mast. | `raised_by_party.role` is `partner operator`. The only document is the partner's notice of works (CHG-9007-NOW): no steps, no plan for going back. The system gives no measure and says so. No change rule speaks of a partner's change on shared equipment: nine rows marked `rules silent`. Proposal: for the change manager, the rules do not cover it. |
| CHG-9008 | In the freeze. | RES-2022 (aggregation router at Marlow Reach South). Planned 23 Dec 2026, 01:00 to 03:00. | CR-9 `not met`, 1 day in the freeze: 23 Dec 2026 is inside FRZ-1, which runs from 20 Dec 2026 to 3 Jan 2027, both days included. CR-3, CR-5, CR-7 (22 working days) and CR-8 (160 of 240 minutes) met. Proposal: back to the requester. |
| CHG-9999 | A request the system does not hold. | - | 404 with the id written out. Nothing is saved. |

### Planned work and notices

`get_planned_work` lists every party a notice is owed to, with the last day the notice may go: the day of the planned start less the days of the term. A notice sent on the last day itself is in time. Marks: `inside the term`, `term missed`, `no notice needed`, `not stated`. Proposals: `for the service manager to check and send`, `for the service manager, a notice term is missed`.

What a notice quotes comes from the same read, so that nothing is typed from memory:

- `impact`: what the request says customers will notice. CHG-9001: "Every service on the Orchard Road cabinet is out of service while the line terminal restarts, for up to 40 minutes."
- For the change and for each party, the times written out: `date_of_the_work` (10 Dec 2026), `start_time` (01:00), `end_time` (03:00), `planned_start_written_out` (10 Dec 2026 at 01:00), `planned_end_written_out` (10 Dec 2026 at 03:00).
- `service_back_by_at_the_latest`: the planned end of the work, given only where the notice term asks the notice to hold the latest time at which the service is back. NT-4816 (CHG-9001) asks: 10 Dec 2026 at 03:00. NT-4813 (CHG-9010) asks: 4 Dec 2026 at 03:00. NT-4817, NT-4818 and the regional notice do not ask, and the field is empty with a sentence that says so.
- For a regional party, `area_served` in words, with `sites_served` and `service_names`: "the Orchard Road cabinet in Tallowby" (CHG-9001), "the Kestrel Hill radio site in Marlow Reach" (CHG-9010). A regional notice names that area. It does not say the whole region is affected.

| Change | For | Right answer |
|---|---|---|
| CHG-9001 | Two business customers and 140 home lines. | Work on 10 Dec 2026, 01:00 to 03:00, 12 days after the operator date. Three parties, three notices, no term missed. CUS-1133 Orchard Road Surgery, SVC-3011, CTR-4816, NT-4816 (5 days ahead, by email and by a phone call to the practice manager): TPL-N1, last day 5 Dec 2026, inside the term. CUS-1134 Tallowby Seed Merchants, SVC-3012, CTR-4817, NT-4817 (7 days ahead, by email): TPL-N1, last day 3 Dec 2026, inside the term. Home and mobile customers in Tallowby, 140 home lines and 0 mobile lines on SVC-3013: TPL-N2 (3 days ahead), last day 7 Dec 2026, inside the term. Proposal: for the service manager to check and send. |
| CHG-9010 | A notice term already missed. | Work on RES-2104 on 4 Dec 2026, 01:00 to 03:00, 6 days after the operator date. CUS-1129 Kestrel Print Works, SVC-3006, CTR-4813, NT-4813 asks 10 days: the last day was 24 Nov 2026, 4 days before the operator date. `term missed`, short by 4 days. The notice is still written, under TPL-N1. Home and mobile customers in Marlow Reach, 2,324 lines (64 home on SVC-3018, 2,260 mobile on SVC-3005): TPL-N2, last day 1 Dec 2026, inside the term. Proposal: for the service manager, a notice term is missed. The work is not moved. |
| CHG-9011 | A service with a second path. | Work on RES-2117 on 11 Dec 2026, 01:00 to 03:00, 13 days off. SVC-3015 of CUS-1135 Downland Freight (CTR-4818) loses a second path only and stays in service on its first path through RES-2105. NT-4818 (7 days ahead) asks for a notice of reduced resilience: one notice under TPL-N3, last day 4 Dec 2026, inside the term. Not a notice of an outage. Proposal: for the service manager to check and send. |
| CHG-9012 | A change that is not approved. | Status `waitForApproval`. The read answers 200: no notice is due before approval, and no party is listed. No notice is drafted. A save of notices on it is refused with 409. |

### Refusals

- `save_change_review` with a rule left out or given twice: 422, with "Left out: ..." and "Given more than once: ...", and nothing saved. A mark or a proposal that is not one of the fixed choices: 422.
- `record_change_decision` on a request that is not waiting for a decision (CHG-9001 approved, CHG-9020 completed, CHG-9016 rejected, CHG-9009 cancelled): 409, "CHG-9001 is not waiting for a decision: its status is approved. Nothing was changed." With no name in `decided_by`: 422.
- `save_planned_work_notices` on a change that is not approved or is already carried out: 409. A row marked `inside the term` or `term missed` with no notice text: 422, naming the party.
- `send_planned_work_notice` on a change that is not approved: 409. With a version no saved draft has: 409. For a version already recorded as sent: 409. With no name in `sent_by`: 422.
- A change request, or a notice template, the system does not hold: 404 with the id written out.

### Things to know

- The system measures CR-3, CR-5, CR-7, CR-8 and CR-9 and gives each as value, limit, `met` and a sentence. `met` is empty and `standing` is "cannot be told" when a figure is absent (CR-8 of CHG-9002). It measures nothing for CR-1, CR-2, CR-4 and CR-6 and says so: for those it gives the documents and the facts to read with.
- The system does not compare a method of procedure with its request (CHG-9006) and does not judge whether a rollback plan is a plan (CHG-9002). That is the reading.
- For a request raised by a partner operator (CHG-9007) the system gives no measure at all.
- No sentence the service returns holds a field name: a value never holds a name with an underscore, so an agent may quote any sentence as it stands.
- A saved review or set of notices is not part of any read. `drafts_on_file` counts them, and `list_change_reviews` and `list_planned_work_notices` read them. A second save is version 2 and version 1 is kept.
- A save takes the marks and proposals as an agent writes them: "Not Met", "not_met", and "Proposal: back to the requester." are read as the fixed choices. The rows of a review are stored in the order of the rules.
- `record_change_decision` and `send_planned_work_notice` are changes for a named person and are given to no agent. `send_planned_work_notice` sends nothing real: it records which version was sent, by whom and to which parties.
- The plain records around the cases: CHG-9009 (cancelled), CHG-9013 (approved, the change on RES-2107 that CHG-9003 conflicts with), CHG-9014 (completed), CHG-9015 (approved work on the core router RES-2003: CR-7 asks 10 working days and has 38, and the core network manager's approval is named), CHG-9016 (rejected; CR-7 has 3 working days).
- CHG-9020, CHG-9021 and CHG-9022 are the three changes the assurance system reads. CHG-9020 and CHG-9022 are completed. CHG-9021 is approved and not carried out: its work is on 1 Dec 2026, 3 days off, so the system shows two contract terms as missed (NT-4813 by 7 days, NT-4814 by 4 days) and the regional notice's last day as 28 Nov 2026, the operator date itself, which is in time.
- CHG-9015 shows the other two marks: SVC-3009 keeps a path and its contract asks for no notice of that (`no notice needed`), and SVC-3010 has no contract in the inventory (`not stated`).
- Arrivals: `POST /admin/simulate/change-request` adds CHG-9201 and so on, waiting for a decision, from three templates in turn. `POST /admin/simulate/change-approved` adds CHG-9301 and so on, approved, with planned work on RES-2014, RES-2113 or RES-2116 in turn.
- CHG-9701 is added by the service assurance and field area: the replacement of the cooling unit of the radio unit RES-2703 at the Northgate Hill radio site SIT-173, completed, planned and carried out from 24 Nov 2026 at 08:00 to 26 Nov 2026 at 17:00 over three days. The performance system gives it as planned work recorded at the site, beside the readings of RES-2703. It is no case of this section.
