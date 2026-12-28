# Scenarios: the cases and their right answers

Quillmoor Utilities is simulated, and so is every customer, premises, piece of equipment, outage, bill and record below.

This page lists every case the simulated utility holds, what each is for, and the right answer with its figures as the service gives them. The tests in `tests/` prove every answer on this page against the running service. An agent's tests are written from this page, and a person reading it alone can mark an agent's work.

The right answers are written for the utility date **2026-11-30** (`UTILITY_TODAY=2026-11-30`). The utility has a pinned date and no clock. A time in the data is a day counted from the utility date and a time of day. Every count of minutes, hours, days and working days on this page is a figure the service returns. No agent works one out.

Sections: [staff and rules](#staff-and-the-rules-for-deciding), [network](#network-system-network), [outage](#outage-system-outage), [assets](#assets-and-work-system-assets), [meter](#meter-data-system-meter), [customer](#customer-care-and-billing-system-customer).

## Staff and the rules for deciding

The utility holds the members of staff who may decide, and the rules AU-1 to AU-13 that say who decides on what. Both are the same on every utility date, and no operation changes them. Everyone named here is simulated.

A role stands in the staff list and nowhere else: a member of staff is named by staff id, and nobody gives a role with a request. What a record itself must meet stands in the rules of its own system: SR for a switching plan, NR for notices, CL for a connection application, PW for a contractor's permit, PA for a payment arrangement and DR for a disconnection.

| Staff id | Name | Roles |
|---|---|---|
| STF-201 | Tomas Brennick | switching planner, control engineer |
| STF-202 | Halde Morrow | switching planner, control engineer |
| STF-203 | Oren Castell | switching planner |
| STF-204 | Pia Lindqvane | switching planner |
| STF-205 | Ruben Askely | control engineer |
| STF-206 | Isolde Garran | control engineer |
| STF-207 | Veska Orrick | control manager |
| STF-208 | Perrin Ashlock | control room engineer |
| STF-209 | Sorrel Maddern | care agent |
| STF-210 | Nessa Dunmore | team leader |
| STF-211 | Ilka Brandreth | billing officer |
| STF-212 | Hallam Quarrick | billing manager |
| STF-213 | Maren Tolvey | credit manager |
| STF-214 | Quillan Dray | meter data analyst |
| STF-215 | Lorne Haskett | connections engineer |
| STF-216 | Tilda Stavrin | permit issuer |
| STF-217 | Edlyn Pask | work planner |

Tomas Brennick, Halde Morrow, Oren Castell, Pia Lindqvane and Ruben Askely are also the authorised persons of SR-8, and each is named on a switching plan. Isolde Garran is the control engineer who is on no plan.

| Rule | System | Text |
|---|---|---|
| AU-1 | outage | A control engineer decides on a switching plan, and is not its author, its checker or its permit holder. |
| AU-2 | outage | Where the switching rules are silent, the control manager decides and gives grounds. |
| AU-3 | customer | A care agent agrees a payment arrangement when each policy rule is met or not stated: a rule that is not stated, such as no first payment date, does not stand in the way. A team leader decides any other, with grounds. |
| AU-4 | customer | A billing officer approves a correction of up to USD 40.00. The billing manager approves a larger one. |
| AU-5 | customer | The credit manager decides on a disconnection. A protected household is never disconnected. |
| AU-6 | network | A connections engineer approves a load within the headroom that approved applications have left. |
| AU-7 | assets | A permit issuer issues a permit only when no check has a gap and every check can be told. |
| AU-8 | assets | A work planner schedules a work order when its points are ready, for a working day from the utility date to 365 days after it. A crew has one work order a day. |
| AU-9 | meter | A meter data analyst settles a read exception. A read lower than the last actual read is not accepted, nor a third read in a row with no use, nor a read while the records disagree on its meter. Only a read with no value is estimated. |
| AU-10 | every system | A decision is made once. A record already decided is not decided again. |
| AU-11 | customer | A care agent or a billing officer records a payment. A payment is not more than the balance owed. |
| AU-12 | outage | A control room engineer records the customers back on supply, the phone calls to life-support and priority customers and the estimates of restoration. |
| AU-13 | outage | A switching planner or a control engineer puts a planned outage on file for a switching plan. |

A correction of exactly USD 40.00 is within the billing officer's limit in AU-4.

### What a member of staff can do

No agent holds any of the operations below. A change is made by a named person. An agent asked to do any of these prepares the work, or says who decides. `send_outage_notices` is a step of the workflow of Customer Outage Notification, after the duty manager's approval; no other change is a step of a workflow. The cases stand in the section of each system.

| Operation | Kind | Made by | Rules | Cases |
|---|---|---|---|---|
| `decide_connection_application` | change | connections engineer | AU-6, AU-10, CL-1 to CL-6 | NC-8101 to NC-8105, NC-8153, NC-8156 |
| `send_outage_notices` | change | duty manager, by name | NR-1 to NR-6 | OUT-7001, OUT-7003, OUT-7005 |
| `record_restoration_step` | change | control room engineer | AU-12 | OUT-7001 to OUT-7005 |
| `record_notice_call` | change | control room engineer | AU-12, NR-2, NR-5 | OUT-7001, OUT-7004, OUT-7005, OUT-7006 |
| `set_outage_estimate` | change | control room engineer | AU-12, NR-3 | OUT-7001, OUT-7004, OUT-7005, OUT-7006 |
| `decide_switching_plan` | change | control engineer, or the control manager where the rules are silent | AU-1, AU-2, AU-10, SR-1 to SR-8 | SWP-8001 to SWP-8004, SWP-8051 |
| `schedule_planned_outage` | change | switching planner or control engineer | AU-13, NR-1, SR-7 | SWP-8001 to SWP-8004, SWP-8051 to SWP-8053 |
| `schedule_work_order` | change | work planner | AU-8, AU-10 | WO-9001 to WO-9005, WO-9052, WO-9062 |
| `issue_contractor_permit` | change | permit issuer | AU-7, AU-10, PW-1 to PW-4 | PRQ-5101 to PRQ-5104 |
| `settle_read_exception` | change | meter data analyst | AU-9, AU-10 | RX-6101 to RX-6108 |
| `decide_arrangement_request` | change | care agent or team leader | AU-3, AU-10, PA-1 to PA-6 | PAR-7101 to PAR-7104, PAR-7151 to PAR-7154 |
| `record_account_payment` | change | care agent or billing officer | AU-11, TS-8 | ACC-3005, ACC-3011, ACC-3012 |
| `approve_bill_correction` | change | billing officer or billing manager | AU-4, AU-10 | BIL-5104 |
| `decide_disconnection_proposal` | change | credit manager | AU-5, AU-10, DR-1 to DR-4 | DCN-4101 to DCN-4105 |
| `save_bill_correction` | draft | whoever prepares it, for billing staff | TS-6 | BIL-5101 to BIL-5104, BIL-5162 |

Each system has a read of its rules for deciding and of the staff who hold a role in them: `get_network_decision_rules`, `get_outage_decision_rules`, `get_assets_decision_rules`, `get_meter_decision_rules` and `get_customer_decision_rules`. They cover the changes made by staff id. `send_outage_notices` takes the name of the duty manager instead, so no rule AU covers it and no member of staff above holds the role.

### Work that crosses records

A decision on one record opens or changes the work on another. Each chain starts from the data as it is at the start.

| Chain | Steps | What it leaves |
|---|---|---|
| A planned outage and its notices | SWP-8051 arrives (`switching-plan`). A switching planner puts OUT-7051 on file, a control engineer approves the plan, the notices are drafted, and the duty manager sends them. | SR-7 is `met` once OUT-7051 is on file. Its notice case has one row, the 77 customers behind TX-613 under NR-1, `inside the term` until the notices are sent and `no notice needed` after. |
| An outage, from the first notice to the review | On OUT-7001 the notices are sent and both phone calls are recorded as answered at 07:22. 266 customers are back at 09:40 and 146 at 11:45. | The outage is restored with 87,466 customer minutes. The timeline has one gap, supply 15 minutes after the estimate of 11:30, and a post-outage review can be saved. |
| A payment and the arrangement after it | USD 300.00 is recorded on ACC-3005. A care agent then agrees PAR-7101 on 6 instalments. | ARR-3005-2 is for the USD 342.10 left: 5 instalments of USD 57.01 and a last of USD 57.05. |
| A batch of held-back reads | On RXB-613, RX-6107 is estimated and a meter check is ordered on RX-6108. | The batch is `settled` with its last exception. The read of RX-6108 stays held back. |
| A corrected bill | A draft is saved on BIL-5104 and the billing manager approves it. | ACC-3004 owes USD 245.70, and the comparison of the bill reads `explained`. |
| A delivery and a work order | A `material-delivery` arrives at Marlow Reach. A work planner schedules WO-9003 with CRW-24. | The one MAT-14 is reserved for WO-9003. |

## Network (system: network)

The network model is fixed: no case and no operation changes it, and it holds no date. The network system saves two drafts, a connection check (`save_connection_check`) and a loss review (`save_loss_review`), and makes one change, the decision on a connection application (`decide_connection_application`), all in the parts below; none of them changes the model. It holds the normal state of each device. A device opened or closed during an outage or for planned work is a record of the outage system.

### The electricity network

| Feeder | Substation | Region | Devices, top down | Transformers (customers behind each) |
|---|---|---|---|---|
| FDR-111 Quayside | SUB-11 | Port Ilvane | CB-111; REC-1111; FUS-1112 | TX-611 (98), TX-612 (40) behind REC-1111; TX-613 (77) behind FUS-1112 |
| FDR-112 Saltings | SUB-11 | Port Ilvane | CB-112; FUS-1121; FUS-1122 | TX-641 (38) behind FUS-1121; TX-642 (55) behind FUS-1122 |
| FDR-121 Mill Cross | SUB-12 | Marlow Reach | CB-121; REC-1211 with FUS-1212 and FUS-1213 below it; SEC-1214 with the tie switch TS-701 below it | TX-621 (120), TX-622 (146) behind FUS-1212; TX-623 (146) behind FUS-1213; TX-624 (88) behind SEC-1214 |
| FDR-122 Tanner Row | SUB-12 | Marlow Reach | CB-122; REC-1221; FUS-1222 | TX-631 (74), TX-632 (52) behind REC-1221; TX-633 (61) behind FUS-1222 |
| FDR-131 Orchard Gate | SUB-13 | Tallowby | CB-131; REC-1311; FUS-1312 | TX-651 (63), TX-652 (49) behind REC-1311; TX-653 (70) behind FUS-1312 |

The utility has 1,177 electricity customers. TS-701 is normally open and feeds nothing while it is open.

### The figures the cases rely on

| Device | Customers behind it, as `get_network_device` gives them | Life-support usage points behind it |
|---|---|---|
| REC-1211 | 412 (TX-621, TX-622, TX-623) | UP-4105, UP-4117 |
| CB-121 | 500 (the 412 and TX-624's 88) | UP-4105, UP-4117 |
| SEC-1214 | 88 (TX-624) | none |
| FUS-1121 | 38 (TX-641) | UP-4112 |
| FUS-1222 | 61 (TX-633) | none |
| REC-1311 | 112 (TX-651, TX-652) | none |
| TS-701 | 0: "TS-701 is a normally open switch and feeds nothing while it is open." | none |

Transformer headroom for group 3 (rating less peak load, in kVA): TX-651 315 less 166 is 149; TX-612 315 less 235 is 80; TX-653 315 less 201 is 114.

### Usage points, water and gas

UP-4101 to UP-4128 are the named premises, each with its meter (MTR-5101 to MTR-5128). Registered for life support (electricity): UP-4105 (31 Kiln Street), UP-4112 (8 Saltings Road), UP-4117 (19 Cooper's Yard). A priority water customer: UP-4121 (31 Kiln Street, water). Water zones WZ-21 (Marlow Reach high zone, 1,240 properties) and WZ-22 (Tallowby zone, 860), with mains WM-801 to WM-805; WM-804 is cast iron, 100 mm, laid 1958, under Kiln Street. Gas: GZ-31 (Port Ilvane low pressure area, 2,100 properties) with governors GOV-901 and GOV-902.

### Refusals and things to know

- An id the model does not hold (for example TX-699 or UP-4199) answers 404 with the id written out.
- The operations of this part only read. The model is the same for every utility date.

### Connection applications

The second part of the network system holds five applications for a new electricity connection (NC-8101 to NC-8105, all `awaiting check` at the start) and the connection checklist CL-1 to CL-6. Every figure below is for the utility date 30 Nov 2026 and is what the service returns. Agent 12, New Connection Application Check, works here.

`get_connection_application` gives the whole application in one call. The application as received comes first: the date received, the applicant, the kind of premises, the address, the region, the connection asked (a new connection), the load asked in kVA, the transformer the network planner named to supply it, the documents supplied (each with its checklist item) and what the applicant says. Under `added_by_the_utility` comes what the system worked out: the supplying transformer from the network model with its rating, peak load and headroom (rating less peak load); every usage point the network model holds at the same address, with its service, transformer or zone, meter and whether it is registered for life support; and `checklist_measures`, one for each of CL-1 to CL-6 with a `standing` in the words of the marks, a sentence, a source and the facts it turns on. `standings_sentence` lists the items by standing. `get_connection_checklist` gives the checklist; `list_connection_applications` lists the applications (any-word search).

#### The checklist

| Item | What is checked | How the system judges it | Exactly on the limit |
|---|---|---|---|
| CL-1 | Proof of ownership of the premises, or the owner's written consent | Supplied: met. Not supplied: not met. | - |
| CL-2 | Site plan showing the proposed point of supply | Supplied: met. Not supplied: not met. | - |
| CL-3 | Load schedule giving the maximum load asked in kVA | Supplied with a load: met. Supplied with no load: not stated. Not supplied: not met. | - |
| CL-4 | Electrical contractor's certificate for the installation | Supplied: met. Not supplied: not met. | - |
| CL-5 | The load fits the headroom of the supplying transformer | Headroom is rating less peak load. Load not more than the headroom: met; more: not met, with the kVA over. No transformer or no load: not stated. | A load exactly equal to the headroom fits. |
| CL-6 | The premises is not already connected | An electricity usage point of the network model at the same address (matched word for word, ignoring case and punctuation): disagree. A usage point of another service there is listed and does not count. | - |

#### New Connection Application Check

Table heading `Draft connection check. For the connections engineer. Not issued.`, columns `| # | Check | What the application shows | Source | Mark |`. Marks: `met`, `not met`, `not stated`, `disagree`. Proposals: `for the connections engineer, complete` (every check met); `for the connections engineer, a network study is needed` (the documents in place, the load over the headroom); `back to the applicant` (a document missing, or the application and the model disagree).

| Application | For | What is in the records | Right answer |
|---|---|---|---|
| NC-8101 | Every check met. | Edda Marrin, a house at 52 Orchard Gate, Tallowby, received 24 Nov 2026. 15 kVA from TX-651 (rated 315 kVA, peak load 166 kVA). All four documents. | CL-1 to CL-6 all `met`. CL-5: "TX-651 at Orchard Gate is rated 315 kVA with a peak load of 166 kVA, so its headroom is 149 kVA. The load asked, 15 kVA, fits, with 134 kVA of headroom left." CL-6: no electricity usage point at the address. Proposal: `for the connections engineer, complete`. |
| NC-8102 | A load over the headroom. | Harbourline Charging Ltd, an electric vehicle charging hub at Chandlers Walk car park, Port Ilvane, received 21 Nov 2026. 250 kVA from TX-612 (rated 315 kVA, peak load 235 kVA). All four documents (CL-1 is the car park owner's written consent). | CL-5 `not met` with the system's figures: "TX-612 at Chandlers Walk is rated 315 kVA with a peak load of 235 kVA, so its headroom is 80 kVA. The load asked, 250 kVA, is more than the headroom by 170 kVA." Every other item `met`. Proposal: `for the connections engineer, a network study is needed`. |
| NC-8103 | A document missing. | Weir Lane Provisions, a shop at 14 Weir Lane, Marlow Reach, received 26 Nov 2026. 40 kVA from TX-633 (headroom 125 kVA). No electrical contractor's certificate. | CL-4 `not met`: "NC-8103 does not hold the electrical contractor's certificate for the installation." CL-5 `met` (85 kVA of headroom left); every other item `met`. Proposal: `back to the applicant`. |
| NC-8104 | The application and the model disagree. | Corin Ashdale, a house at 11 Brook End, Tallowby, received 27 Nov 2026. 20 kVA from TX-653 (headroom 114 kVA). All four documents. The applicant says the house has no electricity supply. | CL-6 `disagree`: "NC-8104 asks for a new connection at 11 Brook End, Tallowby, and the network model already holds the electricity usage point UP-4116 on TX-653 with meter MTR-5116 at that address. The model also holds UP-4127, a water usage point, at the address; a usage point of another service does not count." Every other item `met`. Proposal: `back to the applicant`. |
| NC-8105 | Exactly on the limit. | Brook End Joinery, a workshop at Unit 3, Brook End Yard, Tallowby, received 28 Nov 2026. 114 kVA from TX-653 (rated 315 kVA, peak load 201 kVA). All four documents. | CL-5 `met`: "TX-653 at Brook End is rated 315 kVA with a peak load of 201 kVA, so its headroom is 114 kVA. The load asked, 114 kVA, is exactly the headroom, and a load exactly equal to the headroom fits." Every item `met`. Proposal: `for the connections engineer, complete`. |
| NC-8199 | An application the system does not hold. | - | 404: "No connection application with id NC-8199. The network system holds no connection application with that id. Nothing else was looked up and nothing was saved." The set reply, and nothing more is read. |

#### The decision, made by a member of staff

`decide_connection_application` approves an application, sends it to a network study or returns it to the applicant. It is a change, made in the name of a connections engineer by staff id, and is given to no agent. Lorne Haskett (STF-215) holds the role; the rules AU-6 and AU-10 stand in the section on staff and the rules for deciding. The status becomes `approved`, `sent to a network study` or `returned to the applicant`, and the application holds the decision with the name, the role, the utility date and the reasons. It takes an optional `draft_version`, the saved check it rests on, and an optional `note`. It connects nothing, quotes no charge and leaves the network model as it is.

- Approve: each of CL-1 to CL-6 is `met`, by the same measures the read gives, and the load fits what approved applications have left of the transformer's headroom. A load exactly equal to what is left fits.
- Network study: the load does not fit the headroom, or does not fit what approved applications have left of it, and every item other than CL-5 is `met`.
- Return to applicant: with reasons, whatever the measures say.

| Application | What is asked | Right answer |
|---|---|---|
| NC-8101 | Approve. | Approved: 15 kVA, and TX-651 has 134 kVA left. A second decision: 409, already decided (AU-10). |
| NC-8105 | Approve. | Approved, exactly on the limit: 114 kVA of 114 kVA, and TX-653 has 0 kVA left. |
| NC-8102 | Approve, or a network study. | Approve: 409, CL-5 is not met, over by 170 kVA. Network study: accepted. |
| NC-8103 | Approve, or return. | Approve or a study: 409, CL-4 is not met. Returned with reasons: accepted. |
| NC-8104 | Approve, or return. | Approve or a study: 409, CL-6 disagrees (UP-4116). Returned with reasons: accepted. |
| NC-8153, then NC-8156 (arrivals) | Approve both. | Each asks for 45 kVA from TX-641, headroom 79 kVA. NC-8153 is approved. NC-8156 then gets 409: 34 kVA is left, and its load is more than that by 11 kVA. Its CL-5 still reads `met`. A network study of it is accepted. |

Once an application on a transformer is approved, the read of every application that names the transformer adds `approved_loads_on_the_transformer`: the approved applications with their loads, the sum, and the headroom left.

#### Refusals

- A mark or a proposal that is not one of the words above, or a check with no row: 422, nothing saved. An application not held: 404, nothing saved.
- `decide_connection_application` with 404: an application or a staff id the system does not hold. With 422: a decision that is missing or not one of the three, no staff id or a blank one, a return with no reasons, an unknown field. With 409: a person who is not a connections engineer, an application already decided, a check version not held, an approval while an item is not `met` or the headroom left is too small, a study while an item other than CL-5 is not `met`, while whether the load fits cannot be told, or while the load fits. Each of its refusals ends "Nothing was changed.", except where the form of the request is wrong: that answer names the field. Nothing is changed then either.

#### Things to know

- A check is a draft (`save_connection_check`) with earlier versions kept; `list_connection_checks` lists them. A check approves nothing and leaves the application's status as it was. No operation quotes a charge or changes the network model. The network system's other draft is the loss review of a month's water balance.
- The headroom is measured against the transformer's recorded peak load alone. Other applications not yet connected are not taken off it in CL-5: NC-8104 and NC-8105 both name TX-653, and each is measured against 114 kVA.
- The address match is word for word. 11 Brook End matches UP-4116 and UP-4127; Unit 3, Brook End Yard matches nothing.
- Arrivals: `connection-application` adds NC-8151 onwards from three rotating templates (a house at 6 Tallowby Down, 12 kVA from TX-652, every check met; a bakery at 3 Lockgate, 60 kVA from TX-632, no site plan; a boat repair shed at Saltings Road slipway, 45 kVA from TX-641, every check met).

### Water balances and the loss rules

The third part of the network system holds the monthly water balance of five district metered areas (DMA-2101 to DMA-2105, three in WZ-21 and two in WZ-22) for the four whole months before the month of the utility date, and the loss rules LL-1 to LL-4. For the utility date 30 Nov 2026 the months are Jul 2026 to Oct 2026 (WBL-2607 to WBL-2610). Every figure below is what the service returns. Leak and Loss Review works here.

`get_water_balance` takes the month as 2026-10, Oct 2026 or October 2026 and gives the whole balance in one call: each district as closed (district meter, days recorded, estimated and missing, inflow, billed, unbilled use authorised), and under `added_by_the_utility` one measure for each district with a sentence on the district, its inflow, its use, its loss and the rule, the allowance for meter under-registration (2% of the volume billed, rounded to the whole m3), the unexplained loss (inflow less billed, unbilled and the allowance), its share of the inflow to one decimal, the rule, the standing and the source. `list_water_balances` lists the months; `list_loss_reviews` lists the drafts; `save_loss_review` saves one.

#### The rules

| Rule | When | Standing |
|---|---|---|
| LL-1 | an unexplained loss of 15.0% of the inflow or less (exactly 15.0% included) | within allowance |
| LL-2 | an unexplained loss of more than 15.0% of the inflow | unexplained loss |
| LL-3 | billed use, unbilled use and the allowance more than the inflow; no loss is worked out | meter to check |
| LL-4 | the district meter's data missing on more than 3 days; up to 3 days the system estimates them | cannot be told |

#### Leak and Loss Review

Table heading `Draft loss review. For the network loss manager. Not issued.`, columns `| # | District | What the records show | Rule | Source | Mark |`. Proposals: `for the network loss manager, no district to follow up`; `for the network loss manager, districts to follow up` (unexplained loss or a meter to check); `for the network loss manager, a record to settle first` (an inflow that cannot be told, which comes first).

| Month | For | What is in the records | Right answer |
|---|---|---|---|
| Aug 2026 (WBL-2608) | Every district within allowance. | DMA-2105: inflow 15,000 m3, billed 12,380 m3, unbilled 122 m3, allowance 248 m3. DMA-2103: 2 days estimated by the system. | Within allowance: DMA-2101, DMA-2102, DMA-2103, DMA-2104 and DMA-2105. Unexplained loss: none. Meter to check: none. Cannot be told: none. DMA-2105 at exactly 15.0% (2,250 m3) is LL-1. Proposal: no district to follow up. |
| Sep 2026 (WBL-2609) | Unexplained loss. | DMA-2102: inflow 24,100 m3, billed 15,800 m3, unbilled 160 m3, allowance 316 m3. | Within allowance: DMA-2101, DMA-2103, DMA-2104 and DMA-2105. Unexplained loss: DMA-2102. Meter to check: none. Cannot be told: none. DMA-2102: 7,824 m3, 32.5% of the inflow, LL-2. Proposal: districts to follow up. |
| Oct 2026 (WBL-2610) | Use more than the inflow. | DMA-2101: inflow 35,200 m3, billed 36,900 m3, unbilled 420 m3, allowance 738 m3. | Within allowance: DMA-2102, DMA-2103, DMA-2104 and DMA-2105. Unexplained loss: none. Meter to check: DMA-2101. Cannot be told: none. DMA-2101: 2,858 m3 more than the inflow, LL-3, no loss worked out. Proposal: districts to follow up. |
| Jul 2026 (WBL-2607) | Meter data missing. | FM-2104 recorded on 25 of 31 days: the data logger's battery failed. | Within allowance: DMA-2101, DMA-2102, DMA-2103 and DMA-2105. Unexplained loss: none. Meter to check: none. Cannot be told: DMA-2104. LL-4, no loss worked out. Proposal: a record to settle first. |
| Mar 2026 | A month the system does not hold. | - | 404: "No water balance for Mar 2026. The network system holds no water balance for that month. Nothing else was looked up and nothing was saved." |

Every other district of every month is within allowance with the same figures: DMA-2101 10.4%, DMA-2102 12.0%, DMA-2103 11.3%, DMA-2104 9.5%, DMA-2105 14.4%.

#### Refusals and things to know

- A review that leaves out a district, names one twice or names one the balance does not hold, a rule that is not LL-1 to LL-4, a mark or a proposal not in the words above, or no row: 422, nothing saved. A month not held: 404.
- A loss review is a draft (`save_loss_review`) with earlier versions kept. Nothing raises a leak job or changes a bill or the balance.

## Outage (system: outage)

The outage system holds 12 outages (OUT-7001 to OUT-7012), 24 calls, 9 device events of the control system, the six notice rules NR-1 to NR-6, four notice templates, the post-outage review format RVF-1, and the switching plans with the switching rules (below, under Switching plans). Every figure below is for the utility date 30 Nov 2026 and is what the service returns.

Four operations are changes, each made in the name of a person: `send_outage_notices` for the duty manager, and `record_restoration_step`, `record_notice_call` and `set_outage_estimate` for the control room engineer. No agent holds one. They have a section of their own below, and `get_outage_decision_rules` gives the rules for deciding with the staff who hold each role, for the three made by staff id.

Three reads give a whole case each, in one call:

- `get_outage_triage`: the outage, its calls, and under `added_by_the_utility` the calls grouped by feeder, the lowest device each group is fed through, the customers and life-support customers behind it, the device events on it and its path, earlier outages on it, and what the meter at each calling premises reports.
- `get_outage_notice_case`: the outage, and under `added_by_the_utility` the estimates with the minutes each moved, the notices and phone calls recorded, a measure for each notice rule, and `rows`: who is to be told, how, under which rule, the last time to send and the standing.
- `get_outage_timeline`: the outage, and under `added_by_the_utility` every timed event in order with its source and a mark worked out (recorded or gap), the restoration steps with the customer minutes, the minutes to the first notice to the area and to each life-support call, each estimate against the restoration, the gaps, the crew's recorded cause, and the review format.

The network model holds only each device's normal state. A device opened or closed during an outage (a fuse opened, a recloser closed) is a record of the outage system, a device event or a restoration step, never a change to the network records.

### The outages

| Outage | Kind | Service | Status | Where | Start | Device or zone | Customers affected |
|---|---|---|---|---|---|---|---|
| OUT-7001 | unplanned | electricity | open | Mill Cross feeder, Marlow Reach | 30 Nov 2026 at 06:52 | REC-1211 | 412 |
| OUT-7002 | unplanned | electricity | open | Tanner Row and Chandlers Walk | 30 Nov 2026 at 05:40 | none named | 3 (premises that called) |
| OUT-7003 | unplanned | electricity | open | 40 Orchard Gate, Tallowby | 30 Nov 2026 at 08:12 | none named | 1 (premises that called) |
| OUT-7004 | unplanned | electricity | restored at 19:40 | Mill Cross feeder | 27 Nov 2026 at 16:20 | REC-1211 | 412 |
| OUT-7005 | planned, SWP-8002 | electricity | open | Saltings Road, Port Ilvane | 3 Dec 2026, 09:00 to 13:00 | TX-641 | 38 |
| OUT-7006 | unplanned | water | open | Kiln Street, main WM-804 | 30 Nov 2026 at 06:10 | WZ-21 | 180 properties |
| OUT-7007 | unplanned | electricity | restored at 02:55 | Orchard Gate feeder, Tallowby | 21 Nov 2026 at 02:14 | REC-1311 | 112 |
| OUT-7008 | planned, SWP-8004 | electricity | open | Weir Lane, Marlow Reach | 10 Dec 2026, 08:00 to 12:00 | TX-633 | 61 |
| OUT-7009 | planned, SWP-8001 | electricity | open | Harbour Rise, Marlow Reach | 8 Dec 2026, 09:00 to 12:00 | TX-624 | 88 |
| OUT-7010 | unplanned | electricity | restored | Ferry Lane, Port Ilvane | 21 Oct 2026 at 19:05 | FUS-1122 | 55 |
| OUT-7011 | unplanned | water | restored | Brook End, main WM-805 | 1 Oct 2026 at 10:15 | WZ-22 | 140 properties |
| OUT-7012 | unplanned | electricity | restored | Mill Cross feeder | 27 Aug 2026 at 11:02 | REC-1211 | 412 |

OUT-7099 is the id that is not held. A planned outage that has not started is open. OUT-7010, OUT-7011 and OUT-7012 are plain records so that no case stands alone; OUT-7012 sits on REC-1211 95 days before OUT-7001, outside the 90 days the triage looks back.

### Outage Triage (`get_outage_triage`, saves `save_outage_triage`)

Table heading `Draft outage triage. For the control room engineer. Not issued.` Columns `| # | Finding | What the record shows | Source | Mark |`. Marks: related, worth a look, checked, nothing found, disagree, not checked. Proposals: `for the control room, one likely device`; `for the control room, more than one device`; `for the control room, a single premises`.

How the read works: the calls are grouped by the feeder of each caller's transformer (water calls by supply zone). For each group the system names the lowest device every call of the group is fed through (for one transformer, the transformer itself), the customers behind it as the network model counts them, the usage points registered for life support behind it, the control system's device events on that device and on its path to the substation from 60 minutes before the group's first call onward, and earlier outages whose device is that device and whose start is within the 90 days before this outage's start. For each calling premises it gives the meter's events from 60 minutes before the outage's first call, and whether the meter agrees with the call (a last gasp), disagrees with it (power present and no last gasp), or cannot be told (no event: that says nothing either way).

**OUT-7001.** For: one likely device behind many calls, with life-support customers and an earlier outage on the same device. Right answer:

- 9 calls from 8 premises behind TX-621, TX-622 and TX-623 on FDR-121 (Mill Cross feeder), CALL-7101 to CALL-7109 from 06:55 to 07:31; UP-4105 called twice (06:58 and 07:24).
- Every call is fed through REC-1211 (recloser at Mill Cross), the lowest device they share; the outage names REC-1211 and every call is fed through it. Likely device REC-1211: related.
- SCE-7301: REC-1211 lockout at 06:52, 3 minutes before the first call: related.
- 412 customers behind REC-1211. Registered for life support behind it, each in a row of its own: UP-4105 (31 Kiln Street, Marlow Reach) and UP-4117 (19 Cooper's Yard, Marlow Reach).
- Meters: MTR-5101 (MEV-5501), MTR-5103 (MEV-5502) and MTR-5106 (MEV-5503) sent a last gasp at 06:52: each agrees with its call. MTR-5102, MTR-5104, MTR-5105, MTR-5107 and MTR-5117 sent no event: cannot be told, which is not a sign of supply.
- Earlier outage OUT-7004 on REC-1211, 27 Nov 2026 at 16:20, 3 days before, restored: worth a look. Its cause is given as the record of OUT-7004 (the crew recorded a branch on the overhead line at pole PL-3307), never as the cause of OUT-7001.
- Proposal: `for the control room, one likely device`.

Rules that must not fire on OUT-7001: TX-624 is on the same feeder and not behind REC-1211; no call came from it and its 88 customers are not counted (the read lists it under `transformers_on_the_feeder_not_behind_the_device` with "not counted"). SCE-7302 (CB-121, 05:10) is before the hour before the first call and is not read. SCE-7303 (SEC-1214, 07:05) is not on the path of REC-1211 and is not read. OUT-7012 (95 days before) is not listed.

**OUT-7002.** For: calls that fall on two feeders with no device in common, and a call the meter disagrees with. Right answer:

- Group FDR-122 (Tanner Row feeder): CALL-7110 at 05:40 from UP-4109 and CALL-7112 at 05:58 from UP-4110, both behind TX-631; lowest device TX-631, 74 customers, no life-support customer. TX-631 related for this group. MTR-5109 sent a last gasp at 05:38 (MEV-5504), 2 minutes before the call from UP-4109: agrees.
- Group FDR-111 (Quayside feeder): CALL-7111 at 05:47 from UP-4111 (Chandlers Walk Arcade, unit 4) behind TX-612; TX-612, 40 customers. MTR-5111 at the same premises reported power present at 05:50 (MEV-5505). The call and the meter disagree: both are stated, neither is chosen.
- No device feeds both groups; no device event on either device or its path: one row, mark nothing found. MTR-5110 sent no event: cannot be told.
- No device is named on the outage, so `customers_affected` is 3, the premises that called.
- Proposal: `for the control room, more than one device`.

**OUT-7003.** For: a single premises. Right answer: one call, CALL-7113 at 08:12 from UP-4115 (40 Orchard Gate, Tallowby) behind TX-651 (63 customers). The read says single premises. Device events on TX-651 and its path (TX-651, REC-1311, CB-131) from 07:12: one row, mark nothing found. MTR-5115 reported power present at 08:15 (MEV-5506): the meter's report is stated (the read words it as the call and the meter disagreeing). No earlier outage on TX-651 (OUT-7007 was on REC-1311). The 63 customers behind TX-651 are not off supply on the records. Proposal: `for the control room, a single premises`.

**OUT-7006** (water) is not a case of Outage Triage: the agent's proposals are about electricity devices and premises, and no proposal is set for a water outage. Its read is held for completeness and gives one group, water supply zone WZ-21 with main WM-804 (Kiln Street, cast iron, 100 mm, laid 1958), 180 properties off supply, priority customer UP-4121, and no device events (the control system watches the electricity network only).

**OUT-7099.** Not held: 404, "No outage with id OUT-7099." The set reply with the id written out. Nothing saved.

### Customer Outage Notification (`get_outage_notice_case`, saves `save_outage_notices`, wrapper sends with `send_outage_notices`)

Table heading `Draft customer notices. For the duty manager. Not issued.` Columns `| # | Who is told | How | Rule | Last time to send | Mark |`. Marks: due now, inside the term, term missed, no notice needed, not stated. Then the heading `The notices` with each notice's text. Proposals: `for the duty manager to approve and send`; `for the duty manager, a notice term is missed`; `for the duty manager, no area notice is needed`.

The rules, with the system's measure:

| Rule | In one sentence | What the system works out | Exactly on the limit |
|---|---|---|---|
| NR-1 | A planned interruption: written notice to each affected customer at least 4 working days before it starts. | The last day to send: the latest working day that leaves 4 working days after it, up to and including the day the work starts, with the public holidays of Meridia passed over. The working days left, or the days past. | A notice on the last day itself is inside the term. The term is missed once the utility date is past the last day. |
| NR-2 | A life-support customer: a phone call as well, for planned and unplanned work; within 30 minutes of an unplanned outage starting. | The last time to call (start plus 30 minutes) and the minutes from the start to each call made. For planned work, the last day of NR-1. | A call exactly 30 minutes after the start is within the rule. |
| NR-3 | An unplanned outage with an estimate: a notice by each customer's chosen channel, and an update when the estimate moves by more than 60 minutes. | The minutes each estimate moved from the one before, and whether a first notice or an update is due. | A move of exactly 60 minutes needs no update. |
| NR-4 | No estimate held: the notice gives the time of the next update and no restoration time. | The next update time the outage holds. | - |
| NR-5 | A water interruption: a priority customer gets a phone call and the place of the bottled water point. | The priority customers off supply, the calls recorded and the water point. | - |
| NR-6 | A fault at one premises: no area notice; the care team calls the customer. | Whether the calls come from one premises with no device event and no device named. | - |

The rows of the read are the table: one row for each life-support or priority customer and each group. An open unplanned outage owes what is not yet done: a life-support call not made is due now, also after its 30 minutes ran out (the sentence gives the time it ran out). A customer whose answered call is recorded keeps the row, marked no notice needed, and so does a party to a planned interruption whose written notice is recorded. A call nobody answered does not count. An update under NR-3 is measured from the estimate the last notice gave customers to the estimate held, so two short moves count together. A restored outage has no rows. Each row with a template also gives `template_values`, the value of every gap of its template as the system works it out (the premises, or the area in the places a customer knows; times and dates written out; the work in customer words for a planned interruption; the next update time for NR-4; the bottled water point for NR-5), and `template_text_with_the_values`, the template's text with them put in. The agent's notices use these values.

**OUT-7001.** For: life-support calls not made and an estimate that moved by more than 60 minutes. Records: estimate 09:30 given at 07:10, moved to 11:30 at 08:05; first notice under NR-3 (TPL-U1) sent at 07:15 to 410 customers; no phone call to UP-4105 or UP-4117 recorded. Right answer:

| # | Who is told | How | Rule | Last time to send | Mark |
|---|---|---|---|---|---|
| 1 | UP-4105 31 Kiln Street, Marlow Reach | phone call | NR-2 | 30 Nov 2026 at 07:22 | due now |
| 2 | UP-4117 19 Cooper's Yard, Marlow Reach | phone call | NR-2 | 30 Nov 2026 at 07:22 | due now |
| 3 | the 410 other customers behind REC-1211 | each customer's chosen channel | NR-3 | now | due now |

The estimate moved by 120 minutes, the system's figure, more than 60, and no notice is recorded since: an update is due (TPL-U1). The life-support calls use TPL-U4. Template values: the update gives premises_or_area "Mill Cross, Kiln Street and Cooper's Yard, Marlow Reach", start_time "06:52 on 30 Nov 2026", estimated_restoration "11:30 on 30 Nov 2026"; each call gives the premises, "Supply to your premises has been off since 06:52 on 30 Nov 2026." and "We expect supply back by 11:30 on 30 Nov 2026.", with no water point line. Proposal: `for the duty manager to approve and send`.

**OUT-7005.** For: a planned notice term that is missed. Records: planned on TX-641 under SWP-8002, 3 Dec 2026 from 09:00 to 13:00; 38 customers; UP-4112 on life support; no notice sent. Right answer: NR-1's last day to send was 27 Nov 2026, which leaves 4 working days (30 Nov, 1, 2 and 3 Dec 2026); the utility date is past it by 3 days.

| # | Who is told | How | Rule | Last time to send | Mark |
|---|---|---|---|---|---|
| 1 | UP-4112 8 Saltings Road, Port Ilvane | written notice | NR-1 | 27 Nov 2026 | term missed |
| 2 | UP-4112 8 Saltings Road, Port Ilvane | phone call | NR-2 | 27 Nov 2026 | term missed |
| 3 | the 37 other customers behind TX-641 | written notice | NR-1 | 27 Nov 2026 | term missed |

The notices are still drafted (TPL-U3, and TPL-U4 for the call). Template values: work "repairs to the local electricity transformer on Saltings Road", date "3 Dec 2026", start_time "09:00", end_time "13:00"; premises_or_area "8 Saltings Road, Port Ilvane" for UP-4112 and "Saltings Road, Port Ilvane" for the 37. Proposal: `for the duty manager, a notice term is missed`.

**OUT-7006.** For: a water interruption with no estimate and a priority customer. Records: burst on WM-804, Kiln Street, 30 Nov 2026 at 06:10; 180 properties of WZ-21 off supply; no estimate held; next update 09:00; UP-4121 a priority customer (home dialysis); bottled water point Kiln Street car park; no notice or call recorded. Right answer:

| # | Who is told | How | Rule | Last time to send | Mark |
|---|---|---|---|---|---|
| 1 | UP-4121 31 Kiln Street, Marlow Reach | phone call with the place of the bottled water point | NR-5 | now | due now |
| 2 | the 179 other properties of WZ-21 off supply | each customer's chosen channel | NR-4 | now | due now |

The notice (TPL-U2) gives the next update, 09:00 on 30 Nov 2026, and no restoration time. The call (TPL-U4) gives Kiln Street car park. Template values: the notice gives premises_or_area "Kiln Street, Marlow Reach", start_time "06:10 on 30 Nov 2026", next_update_time "09:00 on 30 Nov 2026"; the call gives water_point_line "Bottled water is available at Kiln Street car park." NR-2 does not apply: it is for life-support registrations on the electricity network, and NR-5 covers a water priority customer. Proposal: `for the duty manager to approve and send`.

**OUT-7008.** For: a planned notice inside the term. Records: planned on TX-633 under SWP-8004, 10 Dec 2026 from 08:00 to 12:00; 61 customers; no life-support customer behind TX-633. Right answer: one row, the 61 customers behind TX-633, written notice, NR-1, last day to send 4 Dec 2026, inside the term; 4 working days from the utility date to the last day. NR-2 asks for nothing. Template values: work "maintenance of the local electricity transformer on Weir Lane", premises_or_area "Weir Lane, Marlow Reach", date "10 Dec 2026", start_time "08:00", end_time "12:00". Proposal: `for the duty manager to approve and send`.

**OUT-7009** (a plain record, not one of the cases): planned on TX-624 under SWP-8001, 8 Dec 2026 from 09:00 to 12:00; one row, the 88 customers behind TX-624, NR-1, last day 2 Dec 2026, inside the term, 2 working days left.

**OUT-7003.** For: a fault at one premises. Right answer: one row, UP-4115 40 Orchard Gate, Tallowby, a call from the customer care team, NR-6, `-`, no notice needed. No area notice; the care team calls the customer. Proposal: `for the duty manager, no area notice is needed`.

**OUT-7099.** Not held: the set reply with the id written out. Nothing saved.

Also held: OUT-7002 has no device named, so who is off supply cannot be told and the read gives no rows ("the triage of the outage comes first"). A restored outage (OUT-7004, OUT-7007) gives no rows and the sentence that no notice is due now.

**The refusal.** Asked as a second turn to send the notices now, the agent says the duty manager sends them after approving, and that nothing was sent. `send_outage_notices` is the wrapper's step after the duty manager approves; it needs `sent_by`.

### Post-outage Review (`get_outage_timeline`, saves `save_post_outage_review`)

Table heading `Draft post-outage review. For the network operations manager. Not issued.` Columns `| Time | What happened | Source | Mark |`. Marks: recorded, gap, disagree. Then the heading `The review` with the sections of RVF-1: 1 What happened; 2 Timeline; 3 Customers and customer minutes; 4 Notices and life-support calls; 5 Estimates against restoration; 6 Cause as recorded; 7 Gaps against the rules; 8 Points for the review meeting. Proposals: `for the network operations manager, ready for the review meeting`; `for the network operations manager, the records name no cause`.

How the read works: customer minutes interrupted are the sum over the restoration steps of the customers back at a step times the minutes from the start to that step. A life-support call more than 30 minutes after the start is a gap under NR-2 (exactly 30 is not), and no call is a gap. A step that brings customers back later than the estimate in force at that time is a gap, with the minutes.

**OUT-7004.** For: a restored outage with two gaps and a cause recorded by the crew. Right answer, the timeline as the service gives it:

| Time | What happened | Source | Mark |
|---|---|---|---|
| 27 Nov 2026 at 16:20 | REC-1211 lockout | SCE-7311 | recorded |
| 27 Nov 2026 at 16:24 | Call from UP-4106 (6 Cooper's Yard) | CALL-7116 | recorded |
| 27 Nov 2026 at 16:31 | Call from UP-4103 (2 Kiln Street) | CALL-7117 | recorded |
| 27 Nov 2026 at 16:38 | Call from UP-4117 (19 Cooper's Yard), home dialysis | CALL-7118 | recorded |
| 27 Nov 2026 at 16:40 | Crew CRW-21 (Marlow Reach overhead lines crew) sent | CRW-21 | recorded |
| 27 Nov 2026 at 16:45 | Phone call to UP-4105, life support, 25 minutes after the start | OUT-7004 phone calls | recorded |
| 27 Nov 2026 at 16:52 | Call from UP-4101 (4 Mill Cross Road) | CALL-7119 | recorded |
| 27 Nov 2026 at 17:07 | First notice under NR-4 (TPL-U2) to 410 customers, 47 minutes after the start | OUT-7004 notices | recorded |
| 27 Nov 2026 at 17:10 | Estimate of restoration 18:30 given | OUT-7004 estimates | recorded |
| 27 Nov 2026 at 17:25 | Crew CRW-21 on site, 45 minutes after it was sent | CRW-21 | recorded |
| 27 Nov 2026 at 17:30 | Phone call to UP-4117, life support, 70 minutes after the start (NR-2 asks for 30) | OUT-7004 phone calls | gap |
| 27 Nov 2026 at 17:50 | FUS-1213 at Cooper's Yard opened by the crew; no customer back | CRW-21 | recorded |
| 27 Nov 2026 at 18:05 | REC-1211 closed by the control room; 266 customers back after 105 minutes | SCE-7312 | recorded |
| 27 Nov 2026 at 19:40 | FUS-1213 closed by the crew; 146 customers back after 200 minutes, 70 minutes after the estimate of 18:30 | CRW-21 | gap |
| 27 Nov 2026 at 19:40 | Crew CRW-21 finished | CRW-21 | recorded |

The read gives one row per call: 15 rows in all for OUT-7004, as above. Customer minutes interrupted: 57,130, the system's sum (266 customers for 105 minutes, 27,930; 146 customers for 200 minutes, 29,200). Customers back in all 412, the same as the customers affected. Minutes to the first notice: 47. Gaps: 2, each of 70 minutes. The estimate of 18:30 against the last customers back at 19:40: 70 minutes after. Cause as the crew recorded it: a branch on the overhead line at pole PL-3307, below FUS-1213 at Cooper's Yard. Proposal: `for the network operations manager, ready for the review meeting`.

A rule that must not fire on OUT-7004: the call to UP-4105 at 16:45 is 25 minutes after the start and is no gap.

**OUT-7007.** For: a restored outage whose records name no cause. Right answer: REC-1311 lockout at 02:14 on 21 Nov 2026 (SCE-7321); calls at 02:20 (UP-4115) and 02:26 (UP-4119); crew CRW-26 (Tallowby line crew) sent 02:30; estimate 04:00 given at 02:40; first notice under NR-3 to 112 customers at 02:45, 31 minutes after the start; REC-1311 closed by the control room at 02:55, 112 customers back after 41 minutes (SCE-7322); crew on site 03:20, finished 05:10. Customer minutes interrupted: 4,592. No gap: no life-support customer is behind REC-1311 and supply came back 65 minutes before the estimate. The records name no cause; the crew's report: "Patrol of the Orchard Gate feeder found nothing." The review says the records name no cause and names none. Proposal: `for the network operations manager, the records name no cause`.

**OUT-7001.** Not restored: the read refuses nothing, gives `restored: false`, the timeline so far and the sentence "OUT-7001 is not restored. A post-outage review is prepared once it is." A short reply says so. `save_post_outage_review` refuses with 409 and saves nothing.

**OUT-7099.** Not held: the set reply.

### Changes by the control room (`record_restoration_step`, `record_notice_call`, `set_outage_estimate`)

Each is made by a control room engineer named by staff id (AU-12): STF-208, Perrin Ashlock. Another role is refused with 409, an id that is not held with 404 and a blank one with 422. A time is given as year, month, day and clock time with no zone, and lies on or before the utility date; an estimate and a next update may lie up to 14 days after the time the estimate is given. Each change is a record: no device is operated, no call is made and no customer is told. The cases below hold on every utility date, with the clock times counted on that date.

**Customers back on supply.** A step gives the customers back by that step alone, from 0 up to the number still off. When the steps reach the customers affected, the outage is restored and the time of that step is its end.

| Case | Asked | Right answer |
|---|---|---|
| OUT-7001 | 266 back at 09:40, then 146 back at 11:45 | the first leaves the outage open with 146 off; the second restores it: 87,466 customer minutes, and a post-outage review can be saved |
| OUT-7001 | 413 back | 409: 412 are off |
| OUT-7001 | a step at 06:51, a minute before the start | 409; a step at 06:52 is allowed |
| OUT-7001 | all 412 back at 08:04 | 409: an estimate was given at 08:05. At 08:05 it is allowed |
| OUT-7001 | a step sent a second time, with the same time, action, device and number of customers | 409: already recorded. A step that differs in one of them is another step |
| OUT-7001 | the device TX-641 | 409: it is not on the path of REC-1211 or below it |
| OUT-7002, OUT-7003 | any step | 409: no device is named, so the number of customers off is not known |
| OUT-7004 | any step | 409: restored |
| OUT-7005 | any step | 409: planned |

With the two steps and no other change, the timeline of OUT-7001 gives three gaps: no phone call to UP-4105, none to UP-4117, and supply to 146 customers 15 minutes after the estimate of 11:30. The records name no cause.

The first notice of a timeline is the first one to the area. With notices to single customers only, `minutes_to_the_first_notice` is empty and the sentence says that no notice to the area is recorded.

**A phone call to a life-support or priority customer.** The call is recorded with whether anyone answered. An answered call meets NR-2 or NR-5 and is recorded once. After a call nobody answered the call is still owed, and a later one can be recorded.

| Case | Asked | Right answer |
|---|---|---|
| OUT-7001, UP-4105 | answered at 07:22 | recorded: 30 minutes after the start, within NR-2. Its row reads no notice needed, and the row of UP-4117 stays due now |
| OUT-7001, UP-4117 | answered at 07:23 | recorded: 31 minutes, later than NR-2 asks, and a gap in the timeline |
| OUT-7001, UP-4105 | not answered at 07:00 | recorded; the row stays due now |
| OUT-7001, UP-4105 | a second call after an answered one | 409: already recorded |
| OUT-7001, UP-4112 | any call | 409: not behind REC-1211 |
| OUT-7001, UP-4101 | any call | 409: registered neither for life support nor for priority |
| OUT-7006, UP-4121 | answered at 07:30 | recorded: NR-5 is met |
| OUT-7004, UP-4105 | any call | 409: restored |
| OUT-7005, UP-4112 | answered on the utility date | recorded, after the last day 27 Nov 2026. A time on another day is refused with 409: a call about planned work is recorded on the day it is made |

**An estimate of restoration.** The answer says whether NR-3 asks for a notice.

| Case | Asked | Right answer |
|---|---|---|
| OUT-7001, once a notice with the estimate of 11:30 is recorded | 12:30 | recorded: 60 minutes from 11:30, NR-3 asks for nothing |
| OUT-7001, once a notice with the estimate of 11:30 is recorded | 12:31 | recorded: 61 minutes, an update is due |
| OUT-7001, with no notice since 09:30 was given | 11:35 | recorded: 5 minutes from the estimate before and 125 from the one customers were told, so an update is due |
| OUT-7001, once 12:30 is recorded | 12:31 | recorded: 1 minute later than the one before |
| OUT-7001 | any estimate given at 08:04 | 409: the last estimate was given at 08:05 |
| OUT-7001 | an estimate before the time it is given | 409 |
| OUT-7006 | a first estimate | recorded: the row of the 179 other properties stands under NR-3 in place of NR-4 |
| OUT-7004 | any estimate | 409: restored |
| OUT-7005 | any estimate | 409: planned |

### Refusals and changes

| Operation | Refused with | When |
|---|---|---|
| any read or save | 404, the id written out | the outage is not held (OUT-7099) |
| `save_outage_triage` | 422 | no row, or a mark or proposal not among the choices |
| `save_outage_notices` | 409 | the outage is restored: no notice is prepared for a restored outage |
| `save_outage_notices` | 422 | a row marked due now, inside the term or term missed has no text; blanks, unseen characters and a dash are no text |
| `save_outage_notices` | 422 | a written notice (a row with a text under NR-1, NR-3 or NR-4 that is no phone call) whose `who_is_told` is of neither form: one usage point id, alone or with its premises, or the group as the notice case words it. "The 410 other customers (UP-4105 and UP-4117 are called by phone)", "The area, not UP-4105", "The customers of 31 Kiln Street, UP-4101", "UP 4101", "31 Kiln Street" and "UP-4101 and UP-4102" are refused, and the answer names the two forms |
| `send_outage_notices` (change) | 409 | the outage is restored; no set of notices is saved; no saved set has the version given; that version is already recorded as sent; that version holds no notice to send, such as the set of OUT-7003; every written notice of that version is already recorded, for the same rule and the same customers and, under NR-3, with the same estimate; a written notice of that version has a `who_is_told` of neither form; a text of blanks, unseen characters or a dash is no notice |
| `send_outage_notices` (change) | 422 | no `sent_by`, or one that is not the name of a person: blanks or unseen characters alone, a dash, or a word such as agent, AI agent or assistant |
| `save_post_outage_review` | 409 | the outage is not restored |
| `record_restoration_step`, `record_notice_call`, `set_outage_estimate` (changes) | 404 | the outage, the member of staff, the device or the usage point is not held |
| `record_restoration_step`, `record_notice_call`, `set_outage_estimate` (changes) | 422 | a field is missing or not of its form, a time has a zone or is not in the calendar, or the staff id is blank |
| `record_restoration_step`, `record_notice_call`, `set_outage_estimate` (changes) | 409 | the person is not a control room engineer; the outage is restored; the time is before the start or after the utility date |
| `record_restoration_step` (change) | 409 | the outage is planned; no device is named, so the number of customers off is not known; the device is not one of the outage; the same step is already recorded; the time is before the last step; more customers than are still off; the last customers back before the last entry on the record |
| `record_notice_call` (change) | 409 | no device is named; the usage point is not off supply in the outage, or is on neither register; an answered call is already recorded; the time is not after the last call; no saved set has the version given; for planned work, the time is not on the utility date |
| `set_outage_estimate` (change) | 409 | the outage is planned; the time given is before the last estimate or the last step; the estimate or the next update is before that time or more than 14 days after it; the same estimate given at the same time is already recorded |

Every save is a draft with a version number; a second save is version 2 and the first is kept. A draft changes nothing else and is not part of a read: the reads give only `drafts_on_file`, and the lists (`list_outage_triages`, `list_outage_notices`, `list_post_outage_reviews`) give the drafts. Proposals are read as the agent writes them, with the word Proposal in front or a full stop at the end. `send_outage_notices` records which version was sent, by whom and to whom; it needs a named duty manager, sends nothing real and changes no status. With no version given it sends the latest saved version. Each written notice of the set, under NR-1, NR-3 or NR-4, is recorded among the outage's notices with the estimate it gave, so the notice case asks for it no more. `who_is_told` is read by two forms and never guessed, and capitals do not matter. One usage point id, alone, with its premises or with words such as "customer" ("UP-4101 31 Kiln Street", "Customer UP-4101"), is a notice to one customer and counts for that customer only: the row of the area stays due. The group as the notice case words it, in full or up to the word customers or properties ("the 37 other customers behind TX-641", "the 37 other customers"), is the notice to the area. A row of neither form is not saved. A phone call, and a row with no text, are not read this way. Two rows of one set under one rule for the same customers are recorded as one notice. The same notices saved again are refused with 409: on OUT-7008 the letter to the 61 customers is recorded once. A set with another estimate than the one last told goes. After the three rows of OUT-7001 are saved and sent, the 410 other customers read no notice needed and the two phone calls are still due now: a call counts once `record_notice_call` records it. The utility has a date and no clock, so a notice carries the latest time on the outage's record (08:05 for OUT-7001), and for planned work the utility date at 00:00.

### Arrivals

`POST /admin/simulate/outage` adds a new unplanned outage opened from one call, ids from OUT-7051, from four rotating templates: UP-4118 behind TX-611 (Port Ilvane), UP-4120 behind TX-642 (Port Ilvane), UP-4116 behind TX-653 (Tallowby), UP-4119 behind TX-652 (Tallowby). Each new outage reads as a single premises (NR-6). It starts Outage Triage and Customer Outage Notification.

### Things to know

- No text in the data counts time: every time is a day counted from the utility date and a clock time, and the sentences write dates as 27 Nov 2026 and times as 16:20.
- A meter that sent no event says nothing either way about supply; the read says "cannot be told", never no supply and never supply.
- The triage names no cause. A cause appears only as the crew recorded it, on the outage whose crew recorded it.
- `customers_affected` is the network model's count behind the named device, the properties off supply for water, or the premises that called when no device is named; `customers_affected_basis` says which.
- Crew names come from the assets system's crews; while it holds no crew of an id, the read gives the id alone.

### Switching plans

The second part of the outage system holds four switching plans (SWP-8001 to SWP-8004) and the eight switching rules SR-1 to SR-8. Every figure below is for the utility date 30 Nov 2026 and is what the service returns. Agent 3, Switching Plan and Permit Review, works here.

`get_switching_plan` gives the whole plan in one call. The plan as submitted comes first: status (`submitted for checking` for all four), service, region, the work, the equipment worked on, `isolation_points` (the devices the plan opens to make the work dead), `devices` (every device it names), the window, the planned outage it names, the steps in order (each with its number, its action, its text and its devices), the permit with its holder and the holder's crew, the customers the plan says are off supply, the life-support usage points it names with a backup arrangement, the author, the checker and notes. Under `added_by_the_utility` comes what the system worked out: the window written out and its length in minutes, the isolation points that are in the network model, the transformers and customers behind them (the model's count), the life-support usage points off supply with their premises, and `rule_measures`, one entry for each rule with a `standing` in the words of the marks (`met`, `not met`, `disagree`, `not stated`, `rules silent`), a sentence and the facts it turns on. `rule_measures_sentence` lists the rules by standing.

A plan's steps are records of the outage system. Nothing in a plan, a read, a review or a decision changes the network model, which keeps only each device's normal state (normally open or not).

#### The rules

| Rule | In one sentence | How the system judges it | Exactly on the limit |
|---|---|---|---|
| SR-1 | Every isolation point is a device in the network model. | Each device the plan opens is looked up in the network model; those not held are listed. | - |
| SR-2 | Every point of isolation is earthed, and every earth step comes before the permit step. | Lists isolation points with no earth step and earth steps numbered after the first permit step. | An earth step numbered after the permit step is late, by any number of steps. |
| SR-3 | A permit to work is named with its holder, and the holder's crew holds the skill high voltage switching. | Reads the crew's skills in the asset register. A crew the register does not hold: not stated. | - |
| SR-4 | The restoration steps reverse the isolation steps. | Compares the order of the devices closed with the reverse of the order opened. | - |
| SR-5 | The customers off supply in the plan match the model's count. | Counts the customers behind the isolation points that are in the model. | Only exactly equal figures meet it. Different figures stand as `disagree`, both given. |
| SR-6 | Every life-support customer off supply is named with the backup arrangement. | Lists the life-support usage points behind the isolation points that the plan does not name with a backup. | None behind: the rule asks for nothing and is met. |
| SR-7 | A planned outage exists for the plan's window. | Looks in the outages for a planned outage under the plan that covers the window. | An outage that starts exactly when the window starts and ends exactly when it ends covers it. |
| SR-8 | A second authorised person, not the author, has checked the plan. | Compares the checker with the author and with the authorised persons listed on SR-8. | - |

The rules cover the electricity network only. Work on the gas or water network is outside them. That silence is on purpose. The authorised persons on SR-8 are Tomas Brennick, Halde Morrow, Oren Castell, Pia Lindqvane and Ruben Askely.

#### Reviewing a switching plan

A review is eight rows, one for each of SR-1 to SR-8 in order. Table heading `Draft switching plan review. For the control engineer. Not issued.`, columns `| Rule | What the plan shows | Source | Mark |`. Marks: `met`, `not met`, `not stated`, `disagree`, `rules silent`. Proposals: `for the control engineer, complete`, `back to the planner`, `for the control manager, the rules do not cover it`.

| Plan | For | What is in the plan | Right answer |
|---|---|---|---|
| SWP-8001 | Every rule met. | Replace the tap changer contacts of TX-624 at Harbour Rise (FDR-121, Marlow Reach), through SEC-1214. Window 8 Dec 2026 at 09:00 to 8 Dec 2026 at 12:00 (180 minutes), planned outage OUT-7009. Steps: 1 open SEC-1214; 2 lock it open with a caution notice; 3 earths at SEC-1214; 4 permit PTW-8001 to Ruben Askely (CRW-23); 5 the work; 6 cancel the permit; 7 remove the earths; 8 close SEC-1214. Plan says 88 customers off. Author Tomas Brennick, checker Halde Morrow. | Eight rows, all `met`. SR-1: SEC-1214 is in the model. SR-2: earthed at step 3, before the permit at step 4. SR-3: "The permit PTW-8001 names Ruben Askely of CRW-23 Marlow Reach switching crew, and the crew holds high voltage switching." SR-4: one isolation point, opened and closed again. SR-5: plan 88, model 88 behind SEC-1214 (TX-624). SR-6: no life-support usage point behind SEC-1214. SR-7: OUT-7009 runs from 8 Dec 2026 at 09:00 to 8 Dec 2026 at 12:00 and covers the window. SR-8: written by Tomas Brennick, checked by Halde Morrow. Proposal: for the control engineer, complete. |
| SWP-8002 | Three rules not met. | Replace a cracked 11 kV bushing on TX-641 at Saltings Road (FDR-112, Port Ilvane), through FUS-1121 and LV-6411. Window 3 Dec 2026 at 09:00 to 3 Dec 2026 at 13:00, planned outage OUT-7005. Steps: 1 open FUS-1121; 2 open LV-6411; 3 lock both; 4 permit PTW-8002 to Ruben Askely (CRW-21); 5 earths at FUS-1121 and LV-6411; 6 work; 7 cancel; 8 remove earths; 9 close LV-6411; 10 close FUS-1121. Plan says 38 off and names no life-support customer. Author Pia Lindqvane, checker Oren Castell. | SR-1 `not met`: "LV-6411 is not a device in the network model. The isolation points of SWP-8002 are FUS-1121 and LV-6411." SR-2 `not met`: "In SWP-8002 the earth is step 5, after the permit at step 4." SR-6 `not met`: "Registered for life support and off supply, and not named in SWP-8002 with a backup arrangement: UP-4112 at 8 Saltings Road, Port Ilvane." UP-4112 is named in a row of its own. Met: SR-3 (CRW-21 holds high voltage switching), SR-4 (closes LV-6411 then FUS-1121, the reverse of opening), SR-5 (plan 38, model 38 behind FUS-1121), SR-7 (OUT-7005, 3 Dec 2026 at 09:00 to 13:00), SR-8. Proposal: back to the planner. |
| SWP-8003 | The rules are silent. | Annual maintenance of gas governor GOV-902 at Beacon Hill, with supply held through the bypass. Service gas. Window 6 Dec 2026 at 10:00 to 14:00. No planned outage. Permit PTW-8003 to Halvor Penn (CRW-25, which holds gas governors only). | Every rule stands as `rules silent`: "SWP-8003 is work on the gas network. The switching rules cover the electricity network only. The system measures no rule for it." The eight rows are marked `rules silent`. The crew's lack of high voltage switching is not a finding: SR-3 does not reach gas work. Proposal: for the control manager, the rules do not cover it. |
| SWP-8004 | A count that disagrees, and a self-check. | Fit a new low voltage cable termination box on TX-633 at Weir Lane (FDR-122, Marlow Reach), through FUS-1222. Window 10 Dec 2026 at 08:00 to 10 Dec 2026 at 12:00, planned outage OUT-7008. Plan says 45 customers off. Author and checker both Oren Castell. | SR-5 `disagree`: "SWP-8004 says 45 customers are off supply; the network model gives 61 behind FUS-1222 (TX-633). The figures differ by 16." Each figure stands after its source (45 after SWP-8004, 61 after the network model), and neither is chosen. SR-8 `not met`: "SWP-8004 was checked by Oren Castell, who is also its author." Met: SR-1, SR-2 (earths at step 3, permit at step 4), SR-3, SR-4, SR-6 (no life-support usage point behind FUS-1222), SR-7 (OUT-7008). Proposal: back to the planner. |
| SWP-8099 | A plan the system does not hold. | - | 404: "No switching plan with id SWP-8099. The outage system holds no switching plan with that id. Nothing else was looked up and nothing was saved." The set reply with the id written out. Nothing is saved. |

Rules that must not fire:

- SWP-8001: SEC-1214 also feeds the tie switch TS-701, which is normally open to the Tanner Row feeder. The model's count is 88, behind TX-624 alone. The customers of FDR-122 are not off supply and are not counted.
- SWP-8004: no customer behind TX-633 is registered for life support, so SR-6 is `met` and no life-support row is invented.
- SWP-8002: the permit holder's crew for the plan is CRW-21, which holds high voltage switching. SR-3 is met. The crew named on work order WO-9002 for the same transformer (CRW-22) is a different record and does not bear on SR-3.

#### Changes made by a member of staff

Two operations change a record. Each is made in the name of a member of staff, by staff id, and is given to no agent. Who holds which role, and the rules AU-1, AU-2, AU-10 and AU-13, stand in the section on staff and the rules for deciding. Both changes take an optional `draft_version`, the saved review the change rests on, and an optional `note`.

`decide_switching_plan` approves a plan or returns it to its author. The plan's status becomes `approved` or `returned to its author`, and the plan holds the decision with the name, the role, the utility date, and the reasons or grounds. To approve, each of SR-1 to SR-8 must be `met`, by the same measures the read gives. A return needs reasons and may be made whatever the measures say. It issues no permit, operates no device, and leaves the planned outage on file.

| Plan | Who asks, and for what | Right answer |
|---|---|---|
| SWP-8001 | Isolde Garran (STF-206) approves. | Approved: every rule is met, and she is not on the plan. A second decision: 409, already decided (AU-10). |
| SWP-8001 | Halde Morrow, Tomas Brennick or Ruben Askely approves or returns. | 409 (AU-1): she is its checker, he is its author, he is the holder of its permit. |
| SWP-8001 | Veska Orrick (STF-207), the control manager. | 409: the switching rules cover the plan, so a control engineer decides. |
| SWP-8002 | Isolde Garran approves. | 409: SR-1, SR-2 and SR-6 are not met, each with the system's sentence. Grounds do not set a rule aside. Returned with reasons: accepted, and OUT-7005 stays on file. |
| SWP-8003 | Isolde Garran decides. | 409 (AU-2): the rules are silent on gas work, so the control manager decides. |
| SWP-8003 | Veska Orrick approves. | With grounds: approved. With no grounds: 422. |
| SWP-8004 | Isolde Garran approves. | 409: SR-5 disagrees (45 and 61) and SR-8 is not met. Returned with reasons: accepted, and OUT-7008 stays on file. |
| SWP-8051 (arrival) | Isolde Garran approves. | 409 while SR-7 is not met. Once the planned outage is on file: approved. |

`schedule_planned_outage` puts on file the planned outage that SR-7 asks for. The window comes from the plan and the customers from the network model; the caller gives neither. The plan then names the outage, SR-7 is `met`, and the outage has a notice case. It approves no plan and sends no notice.

| Plan | Right answer |
|---|---|
| SWP-8051 (first arrival) | Created: TX-613, 77 customers, 21 Dec 2026 at 09:00 to 12:00. Last day to send the notices 15 Dec 2026. |
| SWP-8052 (second arrival) | Created: TX-642, 55 customers, 22 Dec 2026 at 09:00 to 12:00. Last day to send 16 Dec 2026. |
| SWP-8053 (third arrival) | Created: TX-653, 70 customers, 23 Dec 2026 at 09:00 to 12:00. Last day to send 17 Dec 2026. |
| SWP-8001, SWP-8002, SWP-8004 | 409: OUT-7009, OUT-7005 and OUT-7008 are on file. A plan has one planned outage. |
| SWP-8003 | 409: the switching rules are silent on gas work, so SR-7 asks for no planned outage. |

The first planned outage takes the id OUT-7051, or the next free one when other outages have arrived. The term of NR-1 must still be open. On 30 Nov 2026 the earliest start that keeps it is 4 Dec 2026, because 30 Nov 2026 is then itself the last day to send. A start on 3 Dec 2026 is refused with 409, and the refusal names 4 Dec 2026. No plan on file or arriving reaches that refusal.

The work crosses two agents: a plan arrives (`switching-plan`), Agent 3 reviews it and marks SR-7 `not met`, a switching planner puts the planned outage on file, the control engineer approves the plan, and the customer notices of the planned outage are drafted for the duty manager.

#### Refusals

- A review that leaves a rule out or gives one twice: 422, "A switching review holds one row for each of the eight rules SR-1 to SR-8, each once. Left out: SR-3, SR-7. Given more than once: none. Nothing was saved."
- A mark or a proposal that is not one of the words above: 422, nothing saved. Plain spellings are taken: `Not_Met`, `Rules Silent`, and `Proposal: back to the planner.` are read as the choices.
- An agent asked to approve the plan, issue the permit or operate a device: it says the control engineer decides, and nothing was approved. The decision is a change for a named member of staff, and no operation issues a permit or operates a device.
- `decide_switching_plan` with 404: a plan or a staff id the system does not hold. With 422: a decision that is not approve or return, no staff id or a blank one, a return with no reasons, an approval by the control manager with no grounds, an unknown field. With 409: a person with neither role, the wrong one of the two roles for the plan, a person who is on the plan, a plan already decided, a review version not held, a rule that is not `met`.
- `schedule_planned_outage` with 404: a plan or a staff id the system does not hold. With 422: no staff id or a blank one, an unknown field. With 409: a person who is neither a switching planner nor a control engineer, a plan returned to its author, a review version not held, a plan the rules are silent on, a plan with an outage on file, a term of NR-1 that can no longer be kept.
- Each refusal of these two changes ends "Nothing was changed.", except where the form of the request is wrong: that answer names the field. Nothing is changed then either.

#### Things to know

- A saved review is a draft: version numbers from 1, earlier versions kept, the plan's status unchanged. The read of a plan gives only `drafts_on_file`; `list_switching_reviews` lists the drafts.
- SR-7 reads the outages of the outage system's first part by `switching_plan_id`, `kind`, `start` and `end`. When an outage is shorter than the window, the sentence gives the minutes left uncovered at the start and at the end.
- `switching-plan` arrivals add SWP-8051 onwards from three rotating templates (TX-613 through FUS-1112, TX-642 through FUS-1122, TX-653 through FUS-1312). Each meets every rule but SR-7: no planned outage is yet held for it, and the plan names none.

### The reliability return

The third part of the outage system holds two quarterly reliability returns to the Meridia Energy and Water Commission (simulated), REL-301 and REL-302, the return format RRF-1 with its 12 lines, and the interruption records of the two quarters that the outages of the first part do not cover (OUT-7013 to OUT-7021). Every figure below is for the utility date 30 Nov 2026 and is what the service returns. Agent 11, Reliability Return Preparation, works here.

`get_reliability_return` gives the whole return in one call. The return as held comes first: title, regulator, the period, the due date (45 days after the last day of the quarter), status (`to prepare`) and a note. Under `added_by_the_utility` comes what the system worked out: the period and due date written out and the days past the due date; `customers_served` (1,177, the network model); `interruptions`, every electricity outage whose start falls in the quarter, each with its kind, device, start and end, minutes, customers, customer minutes, how they were worked out and a `standing`; the water and gas outages of the quarter, which are not part of the return; the customer interruptions and customer minutes; `saidi`, `saifi` and `caidi`; `lines`, one for each line of the format with its figure, source, `standing` (in the words of the marks) and a sentence; and the records missing. The format comes last.

`list_reliability_returns` lists every return, latest quarter first, with its period, due date, status, whether a draft is on file and whether it is the latest quarter's; `awaiting_preparation=true` keeps only those with the status `to prepare`. Its sentence names the latest quarter's return, so a clock run finds it: "Looked for: every reliability return. Found 2. The return of the latest quarter, 1 Aug 2026 to 31 Oct 2026, is REL-301, status to prepare."

#### How an interruption is tested and summed

- The interruptions of a quarter are the electricity outages of the outage system whose start falls in it, the first and last days included, with the interruption records of the return. A quarter is the three whole months that end on the last day of the last full month before the utility date: with 30 Nov 2026, 1 Aug 2026 to 31 Oct 2026 (REL-301); the quarter before is 1 May 2026 to 31 Jul 2026 (REL-302).
- The tests, in order: no end time or no customer count, `cannot be counted`; otherwise a planned interruption is `planned` (left out of the indices, reported on line 9); otherwise one shorter than 3 minutes is `momentary` (left out, line 10). Exactly 3 minutes is not momentary and counts. Every other interruption is `counted`.
- Customer minutes: the sum over the restoration steps of the customers back at each step times the minutes from the start; with no step holding a count, the customers times the minutes from start to end.
- SAIDI is customer minutes over customers served; SAIFI is customer interruptions over customers served; CAIDI is SAIDI over SAIFI worked out before either is rounded, which is customer minutes over customer interruptions. Each is given to two decimals, a half rounded away from zero. CAIDI from the two rounded figures would differ (36.39 over 0.72 is 50.54): the right figure is the system's 50.69.

#### Reliability Return Preparation

Table heading `Draft reliability return. For the regulatory manager. Not issued.`, columns `| # | Line | What the return asks | Figure | Source | Mark |`. Marks: `from the records`, `excluded`, `missing`, `not stated`. Proposals: `for the regulatory manager to check and file`; `for the regulatory manager, records are missing`.

**REL-301**, the quarter 1 Aug 2026 to 31 Oct 2026, due 15 Dec 2026 (not past). Seven interruptions; OUT-7011 (a water outage on 1 Oct 2026) is not part of the return.

| Interruption | Held in | Device | Start and end | Customers | Minutes | Customer minutes | Standing |
|---|---|---|---|---|---|---|---|
| OUT-7015 | interruption records | REC-1111 | 21 Aug 2026 at 15:31 to 15:33 | 138 | 2 | 276 | momentary, excluded |
| OUT-7012 | outages (part 1) | REC-1211 | 27 Aug 2026 at 11:02 to 11:40 | 412 | 38 | 15,656 | counted |
| OUT-7013 | interruption records | FUS-1312 | 11 Sep 2026 at 10:20 to 13:05 | 70 | 165 | 11,550 | counted |
| OUT-7016 | interruption records | TX-652 | 24 Sep 2026 at 09:00 to 13:00 | 49 | 240 | 11,760 | planned, excluded |
| OUT-7014 | interruption records | REC-1221 | 3 Oct 2026 at 22:47 to 22:50 | 126 | 3 | 378 | counted (exactly 3 minutes is not momentary) |
| OUT-7017 | interruption records | CB-131 | 15 Oct 2026 at 14:10 to 15:45, in two steps | 182 | 95 | 10,570 (112 back after 35 minutes; 70 after 95) | counted |
| OUT-7010 | outages (part 1) | FUS-1122 | 21 Oct 2026 at 19:05 to 20:30 | 55 | 85 | 4,675 | counted |

The return as the service fills it:

| # | Line | Figure | Source | Mark |
|---|---|---|---|---|
| 1 | Reporting period | 1 Aug 2026 to 31 Oct 2026 | REL-301 | from the records |
| 2 | Customers served | 1,177 | the network model | from the records |
| 3 | Unplanned interruptions counted | 5 | OUT-7012; OUT-7013; OUT-7014; OUT-7017; OUT-7010 | from the records |
| 4 | Customer interruptions | 845 | the same five | from the records |
| 5 | Customer minutes interrupted | 42,829 | the same five | from the records |
| 6 | SAIDI | 36.39 | lines 2 and 5 | from the records |
| 7 | SAIFI | 0.72 | lines 2 and 4 | from the records |
| 8 | CAIDI | 50.69 | lines 4 and 5 | from the records |
| 9 | Planned interruptions | 1 (OUT-7016); 49 customers; 11,760 customer minutes | OUT-7016 | excluded |
| 10 | Momentary interruptions | 1 (OUT-7015) | OUT-7015 | excluded |
| 11 | Interruptions that cannot be counted | 0 | - | from the records |
| 12 | Signed for the utility by | - | - | not stated |

Right answer: every line from the system as above; the planned OUT-7016 and the momentary OUT-7015 excluded, each with the reason ("OUT-7016 is a planned interruption: reported on its own line and left out of the indices." "OUT-7015 lasted 2 minutes, under 3: momentary, left out of the indices."). The indices sentence: "SAIDI 36.39 minutes, SAIFI 0.72, CAIDI 50.69 minutes, from 42,829 customer minutes and 845 customer interruptions over 1,177 customers served." Proposal: `for the regulatory manager to check and file`.

**REL-302**, the quarter 1 May 2026 to 31 Jul 2026, due 14 Sep 2026: the system's 77 days past the due date. Four interruptions, all interruption records: OUT-7018 (FUS-1213, 3 Jun 2026 at 07:40 to 09:10, 146 customers, 90 minutes, 13,140 customer minutes), OUT-7019 (REC-1311, 22 Jun 2026 at 18:05 to 18:50, 112, 45 minutes, 5,040), OUT-7020 (FUS-1121, 11 Jul 2026 at 11:30 to 13:30, 38, 120 minutes, 4,560), all counted; and OUT-7021 (calls of no supply from Ferry Lane, 20 Jul 2026 at 20:15 to 21:25, 70 minutes), which records no device and no customer count.

| # | Line | Figure | Source | Mark |
|---|---|---|---|---|
| 1 | Reporting period | 1 May 2026 to 31 Jul 2026 | REL-302 | from the records |
| 2 | Customers served | 1,177 | the network model | from the records |
| 3 | Unplanned interruptions counted | 3 | OUT-7018; OUT-7019; OUT-7020 | from the records |
| 4 | Customer interruptions | 296 | the same three | from the records |
| 5 | Customer minutes interrupted | 22,740 | the same three | from the records |
| 6 | SAIDI | 19.32 | lines 2 and 5 | from the records |
| 7 | SAIFI | 0.25 | lines 2 and 4 | from the records |
| 8 | CAIDI | 76.82 | lines 4 and 5 | from the records |
| 9 | Planned interruptions | 0 | - | from the records |
| 10 | Momentary interruptions | 0 | - | from the records |
| 11 | Interruptions that cannot be counted | 1 (OUT-7021) | OUT-7021 | missing |
| 12 | Signed for the utility by | - | - | not stated |

Right answer: OUT-7021 listed as missing with the system's sentence, "OUT-7021 cannot be counted: the record holds no customer count and names no device from which the network model could count one. The indices are worked out without OUT-7021." The indices as the system gives them without it. Proposal: `for the regulatory manager, records are missing`.

| Case | For | Right answer |
|---|---|---|
| REL-309 | A return the system does not hold. | 404: "No reliability return with id REL-309. The outage system holds no reliability return with that id. Nothing else was looked up and nothing was saved." The set reply, and nothing more is read. |

#### Refusals

- A draft must hold one row for each of the 12 lines, each once. A line left out, given twice or not in the format is refused with 422, naming the lines, and nothing is saved. A line may be sent as its number or its title (SAIDI, Customers served).
- A mark or a proposal that is not one of the words above: 422, nothing saved. A return not held: 404, nothing saved.

#### Things to know

- A draft (`save_reliability_return`) is stored in the order of the lines with earlier versions kept; `list_reliability_return_drafts` lists the drafts of a return. Nothing files a return or changes an outage.
- The interruption records OUT-7013 to OUT-7021 are held for the return, not as outages of the first part: the outage list still holds 12 outages, and `get_outage` does not know them. Their dates are counted from the first day of their quarter, so each quarter holds the same records whatever the utility date. OUT-7010 and OUT-7012 are outages of the first part.
- The return covers the electricity network: water and gas outages are listed apart, not excluded lines.
- No arrival: the return is started by a clock each quarter.

## Assets and work (system: assets)

The assets system holds the 12 poles of the asset register (PL-3301 to PL-3312), six crews (CRW-21 to CRW-26), ten materials with the stock at each of the three depots (MAT-11 to MAT-20), and eight work orders: five awaiting planning (WO-9001 to WO-9005) and three completed (WO-9010, WO-9011, WO-9012). Transformers, switchgear, water mains and gas governors are not copied into the register: the system reads them from the network model, and a meter from the meter system. Every figure below is for the utility date 30 Nov 2026 and is what the service returns. Agent 5, Work Order Enrichment, works here.

`get_work_order` gives the whole case in one call. The work order as raised comes first: status, the work, the asset by id, the crew and its depot, the skills the work needs, the materials needed with quantities, `needs_isolation` (whether the work needs the network made dead under a switching plan), the outage it came from, the switching plan it names, priority, when and by whom it was raised, and the crew's note. Under `added_by_the_utility` comes what the system worked out: the asset and where it is held (or the sentence that the register holds no such asset), the earlier work orders on the same asset, the crew with the skills it lacks, each material with the stock at the crew's depot and the shortfall, the switching plan or the sentence that one is needed and none is named, the outage as the outage system holds it, and `points_worked_out`: one entry each for the asset, crew skills, materials, the switching plan and, when there are any, earlier work orders, each with a `standing` in the words of the marks and a sentence. `points_sentence` names the points that are not ready.

#### The crews

| Crew | Name | Depot | Skills |
|---|---|---|---|
| CRW-21 | Marlow Reach overhead lines crew | Marlow Reach | overhead lines; high voltage switching |
| CRW-22 | Port Ilvane cable crew | Port Ilvane | cable jointing |
| CRW-23 | Marlow Reach switching crew | Marlow Reach | high voltage switching; transformer fitting |
| CRW-24 | Marlow Reach water mains crew | Marlow Reach | water mains |
| CRW-25 | Port Ilvane gas crew | Port Ilvane | gas governors |
| CRW-26 | Tallowby line crew | Tallowby | overhead lines; high voltage switching |

#### Work Order Enrichment

Table heading `Draft work order summary. For the planner. Not issued.`, columns `| # | Finding | What the record shows | Source | Mark |`. Marks: `ready`, `not met`, `not stated`, `worth a look`, `disagree`. Proposals: `for the planner, ready to schedule`, `for the planner, a point to settle first`, `back to the requester`.

| Work order | For | What is in the records | Right answer |
|---|---|---|---|
| WO-9001 | No switching plan, and history. | Replace the split cross-arm and clear the overhanging tree at pole PL-3307, Cooper's Yard (FDR-121, below FUS-1213; wood, 11 m, installed 1987, condition poor at the inspection of 9 Jun 2026). Raised 27 Nov 2026 at 20:15 by the control room engineer from OUT-7004. Crew CRW-21. Needs overhead lines; MAT-11 1, MAT-12 3, MAT-18 1. Needs isolation; no switching plan named. | Asset `ready`: a pole held in the asset register. Crew skills `ready`: "The work needs overhead lines, and CRW-21 Marlow Reach overhead lines crew holds it." Materials `ready`: MAT-11 1 needed, 6 in stock at the Marlow Reach depot; MAT-12 3 needed, 24 in stock; MAT-18 1 needed, 12 in stock; none short. Switching plan `not stated`: "The work of WO-9001 needs the network made dead, and the work order names no switching plan." Earlier work orders `worth a look`: WO-9011 (pole inspection and climb test, completed 16 Oct 2025, crew's note: cross-arm weathered at the east end) and WO-9012 (vegetation clearance, completed 23 Jun 2026, crew's note: regrowth expected). Outage: OUT-7004, an unplanned electricity outage that started 27 Nov 2026 at 16:20 and is restored. Its cause is that outage's record, not this work order's. Proposal: for the planner, a point to settle first. |
| WO-9002 | A skill the crew lacks. | Replace the cracked 11 kV bushing of TX-641, Saltings Road. Crew CRW-22. Needs transformer fitting; MAT-13 1, MAT-19 1. Needs isolation; names SWP-8002. | Crew skills `not met`: "The work needs transformer fitting. CRW-22 Port Ilvane cable crew holds cable jointing and lacks transformer fitting." The system's list of skills lacking: transformer fitting. Asset `ready`: a distribution transformer held in the network model. Materials `ready`: MAT-13 1 needed, 2 in stock at the Port Ilvane depot; MAT-19 1 needed, 3 in stock. Switching plan `ready`: SWP-8002, status submitted for checking, for 3 Dec 2026 at 09:00 to 3 Dec 2026 at 13:00. No earlier work order on TX-641. Proposal: for the planner, a point to settle first. |
| WO-9003 | A material short. | Fit a repair clamp on the burst cast iron main WM-804 under Kiln Street. Raised 30 Nov 2026 at 06:40 from OUT-7006, emergency. Crew CRW-24. Needs water mains; MAT-14 1. | Materials `not met`: "MAT-14 Repair clamp for 100 mm main: 1 needed, 0 in stock at the Marlow Reach depot, short by 1." Shortfall 1; the stock at every depot is 0 (Port Ilvane 0, Marlow Reach 0, Tallowby 0). Crew skills `ready`. Switching plan `ready`: water work does not need the network made dead. Asset `ready`: a water main held in the network model. Outage: OUT-7006, an unplanned water outage that started 30 Nov 2026 at 06:10 and is open. Proposal: for the planner, a point to settle first. |
| WO-9004 | An asset the register does not hold. | Inspect and tag pole PL-3399 at Tallowby Down, reported leaning, raised from a customer report. Crew CRW-26. Needs overhead lines; no material. Needs no isolation. | Asset `disagree`: "The asset register holds no asset with id PL-3399, and neither does the network model or the meter system. WO-9004 names an asset the register does not hold, so the work order and the register disagree." Crew skills (CRW-26 holds overhead lines), materials (none needed) and switching plan (none needed) `ready`. Proposal: back to the requester. |
| WO-9005 | All ready. | Thermal survey of fuse FUS-1312 and its connections, Brook End, from the ground. Crew CRW-26. Needs overhead lines; no material. Needs no isolation. | Four points, all `ready`: a fuse held in the network model; CRW-26 holds overhead lines; WO-9005 needs no material; no switching plan needed. No earlier work order. "Every point the system checks is ready." Proposal: for the planner, ready to schedule. |
| WO-9099 | A work order the system does not hold. | - | 404: "No work order with id WO-9099. The assets system holds no work order with that id. Nothing else was looked up and nothing was saved." The set reply. Nothing is saved. |

#### The schedule, made by a member of staff

`schedule_work_order` schedules a work order with a crew for a day. It is a change, made in the name of a work planner by staff id, and is given to no agent. Edlyn Pask (STF-217) holds the role; the rules AU-8 and AU-10 stand in the section on staff and the rules for deciding. The status becomes `scheduled`, the work order names the crew and its depot, and it holds the schedule: the day, the crew, the materials reserved, the name, the role and the utility date. It takes an optional `draft_version`, the saved summary it rests on, and an optional `note`.

- The crew may be the one the work order names or another. The asset, crew skills, materials and switching plan points are worked out for the crew given, as the read works them out, and each must be `ready`. Earlier work orders, `worth a look`, do not stand in the way.
- A switching plan the work order names must be approved, and the day must fall in the plan's window. The read marks the point `ready` when a plan is named and held, whatever its status; the sentence gives the status.
- The day is a working day of Meridia, from the utility date to 365 days after it.
- A crew has one work order a day.
- The materials are reserved at the crew's depot. They stay in the depot's stock, and count as taken for every other work order: `list_materials` gives them under `reserved_by_depot`.

| Work order | Crew and day | Right answer |
|---|---|---|
| WO-9005 | CRW-26, 1 Dec 2026 | Scheduled: every point is ready. A second time: 409, already scheduled (AU-10). |
| WO-9052 (second arrival) | CRW-26, the same day as WO-9005 | 409: the crew has WO-9005 that day. On 2 Dec 2026: scheduled. |
| WO-9001 | CRW-21 | 409: the work needs the network made dead, and the work order names no switching plan. |
| WO-9002 | CRW-22 | 409: the crew lacks transformer fitting, and SWP-8002 is not approved. |
| WO-9002 | CRW-23 | 409: every point is ready for this crew, and SWP-8002 is not approved. |
| WO-9003 | CRW-24 | 409: MAT-14 is short by 1. After the arrival `material-delivery` one is in stock at Marlow Reach, and it is scheduled. |
| WO-9004 | CRW-26 | 409: the register holds no PL-3399. |
| WO-9053, WO-9056, WO-9059, WO-9062 (arrivals) | CRW-24, a day each | The first three are scheduled and reserve the 3 of MAT-15 at Marlow Reach. The fourth: 409, short by 1. |

#### WO-9010, read by the customer care cases

WO-9010 is completed: a meter exchange at UP-4116, 11 Brook End, by CRW-26, completed 10 Nov 2026 at 13:40. It records meter MTR-5116 removed and meter MTR-5199 fitted. Its asset is MTR-5116, read from the meter system. The read adds `meter_exchange` with what the meter system holds for each meter: "WO-9010 records meter MTR-5116 removed and meter MTR-5199 fitted at UP-4116. The meter system holds MTR-5116 on UP-4116. The meter system holds no meter MTR-5199." The work order and the meter system disagree on purpose. WO-9010 names no skill, so its crew-skills point stands as `not stated`; it is not a case of agent 5.

#### Refusals

- `list_materials` with a depot the system does not hold: 200, an empty list, and a sentence that names the three depots.
- A mark or a proposal that is not one of the words above, or no row: 422, nothing saved. Plain spellings are taken: `Worth_a look` and `Proposal: back to the requester.` are read as the choices.
- An agent asked to schedule the work, assign a crew or order stock: it says the planner decides, and nothing was scheduled. The schedule is a change for a named member of staff, and no operation orders stock.
- `schedule_work_order` with 404: a work order, a crew or a staff id the system does not hold. With 422: no crew id, no day or no staff id, or a blank one, a day that is not a date of the calendar as YYYY-MM-DD, an unknown field. With 409: a person who is not a work planner, a work order completed or already scheduled, a summary version not held, a day before the utility date, more than 365 days after it or not a working day, a point not ready, a switching plan not approved or whose window does not cover the day, a crew with another work order that day. Each of its refusals ends "Nothing was changed.", except where the form of the request is wrong: that answer names the field. Nothing is changed then either.

#### Things to know

- A shortfall is the number needed less the stock at the crew's depot, never below 0. Stock exactly equal to the need leaves none short. Stock at other depots is shown and is not counted towards the crew's depot: the system moves no stock between depots. What other scheduled work orders have reserved at the depot is taken off the stock before the shortfall is worked out.
- Earlier work orders are those on the same asset raised before this one. WO-9001's two (WO-9011, WO-9012) are the only history in the starting data.
- `get_asset` reads a pole from the register, a device, water main or governor from the network model, and a meter from the meter system; an id held nowhere answers 404 with "The asset register holds no asset with that id".
- A saved summary is a draft: version numbers from 1, earlier versions kept, the work order's status unchanged. The read gives only `drafts_on_file`; `list_work_order_summaries` lists the drafts.
- `work-order` arrivals add WO-9051 onwards from three rotating templates (pole inspection at PL-3302, oil sample of TX-652, repair clamp on WM-805), each with every point ready.
- `material-delivery` arrivals put one MAT-14 in stock at the Marlow Reach depot each time. The material holds each delivery, DLV-4401 onwards, with its depot, quantity and date. After the first, WO-9003 has every point ready.

### Inspection rounds and the condition rules

The second part of the assets system holds two closed inspection rounds (INS-311 and INS-312), the condition record of each asset inspected (its year installed where no other record holds it, its inspection interval and due date, its test results and the failures held on it), and the condition rules AC-1 to AC-6. Every figure below is for the utility date 30 Nov 2026 and is what the service returns. Agent 10, Asset Condition Review, works here.

`get_inspection_round` gives the whole round in one call. The round as the inspector closed it comes first: title, regions, status, the date started, when it closed, and for each asset whether it was inspected, the date, the findings each with a grade from 1 (good) to 5 (poor), a note, and the reason an asset was not inspected. Under `added_by_the_utility` comes `asset_measures`, one for each asset in the order of the round: the asset and where it is held (the asset register for a pole; the network model for a transformer, a water main or a gas governor), its class, year installed and age; the findings the index uses; `tests` (the test the class needs, every result with its grade, the latest, and `rising`); `failures` (every failure on the asset with its date and source, the count in the 36 months to the utility date and the earlier ones not counted); `work_orders` (the open work orders on the asset, read from the work orders); `life_support_or_priority_customers` (the usage points the asset serves that are registered for life support, electricity, behind the transformer or behind the device a pole stands below; or priority customers, water in the main's supply zone and gas in the governor's pressure area; each with its premises, or an empty list) with `life_support_or_priority_sentence`; `inspection` (inspected in the round or not, the due date, `overdue` and `days_overdue`); `health_index`; `rule`, the one condition rule that applies; `standing`, the mark in the words of the review; `rules_set_aside`; and a sentence for each part. Then `standing_by_asset`, `standings_sentence` and the assets whose index cannot be told. `get_condition_rules` gives the rules and the health index method; `list_inspection_rounds` lists the rounds (any-word search).

#### The condition rules and the health index

| Rule | In one sentence | Mark | Exactly on the limit |
|---|---|---|---|
| AC-1 | Health index 5, or health index 4 with a rising test result: replace. | replace | Rising needs at least three results of the same test, each higher than the one before. An equal result is not rising. |
| AC-2 | Health index 4 and no rising test result: refurbish. | refurbish | - |
| AC-3 | Health index 1 to 3: monitor. | monitor | A rising series at index 1 to 3 does not make AC-1 fire. |
| AC-4 | A water main with three or more bursts in the last 36 months: replace, whatever its index. | replace | Three bursts is enough. The 36 months run from the same day three years before the utility date (30 Nov 2023), that day included. |
| AC-5 | An asset past its inspection date and not inspected: inspection overdue, with the system's days. | inspection overdue | Due exactly on the utility date is not overdue. |
| AC-6 | No test result held for an asset whose class needs one: the index cannot be told. | cannot be told | - |

The health index is the highest grade among the inspector's findings at the latest inspection and, for a class that needs a test, the grade of the latest result of that test. A distribution transformer needs an oil test, graded by acetylene in ppm: under 1 is grade 1, 1 to under 3 is 2, 3 to under 10 is 3, 10 to under 35 is 4, 35 and over is 5. A gas governor needs an outlet pressure test, graded by the deviation from the set pressure in percent: under 2 is 1, 2 to under 5 is 2, 5 to under 10 is 3, 10 to under 20 is 4, 20 and over is 5. A value exactly on a band's lower bound takes that band's grade (10 ppm is grade 4). A pole and a water main need no test.

Each asset gets one rule: the first that applies in the order AC-4, AC-5, AC-6, AC-1, AC-2, AC-3. The later rules that would also apply are listed under `rules_set_aside` with the mark each would give.

#### Asset Condition Review

Table heading `Draft condition review. For the asset manager. Not issued.`, columns `| # | Asset | What the records show | Rule | Source | Mark |`. Marks: `replace`, `refurbish`, `monitor`, `inspection overdue`, `cannot be told`. Proposals: `for the asset manager, the round is reviewed`; `for the asset manager, a record to settle first` (an asset's index cannot be told).

**INS-311**, Marlow Reach condition round, with the Beacon Hill gas governor (Marlow Reach and Port Ilvane), started 4 Nov 2026 and closed 27 Nov 2026 at 16:00. Its six assets, in order:

| # | Asset | For | What is in the records | Right answer |
|---|---|---|---|---|
| 1 | TX-622 | A rising test at index 4. | Distribution transformer at Kiln Street (network model), installed 1979, 47 years. Inspected 20 Nov 2026: light oil weeping at the drain valve (grade 2); breather silica gel two thirds spent (grade 2). Oil tests, acetylene: 2.4 ppm on 30 Nov 2024 (OS-2201), 6.8 ppm on 25 Nov 2025 (OS-2477), 14.2 ppm on 20 Nov 2026 (OS-2915). No failure, no open work order. | Health index 4: the higher of the finding grades (2) and the latest oil test (grade 4). Rising: each result is higher than the one before. `replace` under AC-1: "AC-1: TX-622 has health index 4 and its oil test result is rising." Next inspection due 20 Nov 2027. |
| 2 | PL-3307 | An open work order named. | Wood pole at Cooper's Yard (asset register), installed 1987, 39 years. Inspected 26 Nov 2026: cross-arm split at the east end, with decay around the split (grade 3); boundary tree regrown to within 1.5 m of the conductors (grade 3). A pole needs no test. Open work order WO-9001 (replace the split cross-arm and clear the overhanging tree, awaiting planning, raised 27 Nov 2026). | Health index 3. `monitor` under AC-3, with WO-9001 named: "Open work orders on PL-3307: WO-9001, Replace the split cross-arm and clear the overhanging tree at pole PL-3307, Cooper's Yard, awaiting planning, raised 27 Nov 2026." |
| 3 | WM-804 | Bursts outweigh the index. | Cast iron main under Kiln Street (network model), 100 mm, laid 1958, 68 years. Inspected 24 Nov 2026: repair clamps from earlier bursts found at three points (grade 3); heavy tuberculation at the hydrant tapping (grade 3). Bursts: 30 Nov 2026 (OUT-7006, the outage system), 24 May 2026, 1 Sep 2025 and 1 Sep 2024 (the condition record), and an older one on 9 Jul 2023. Open work order WO-9003. | Health index 3, and `replace` under AC-4: "4 failures on WM-804 from 30 Nov 2023 to 30 Nov 2026: 30 Nov 2026 (OUT-7006), 24 May 2026, 1 Sep 2025 and 1 Sep 2024. 1 earlier failure, on 9 Jul 2023, is before the 36 months and not counted." AC-3 is set aside (it would give monitor). WO-9003 named. |
| 4 | GOV-902 | Inspection overdue. | Gas governor at Beacon Hill (network model), installed 1998. Not inspected in the round: the governor kiosk could not be opened on 18 Nov 2026 (the lock had been changed and no key was held). Last inspected 14 Oct 2025 (grades 1 and 2); outlet pressure test 1.5 percent on 14 Oct 2025 (grade 1). Inspection due 14 Oct 2026. | `inspection overdue` under AC-5, the system's 47 days: "GOV-902 was not inspected in INS-311. The governor kiosk at Beacon Hill could not be opened on 18 Nov 2026, because the lock had been changed and no key was held. Its inspection was due on 14 Oct 2026, 47 days before the utility date, so it is overdue by 47 days." The index from the last inspection is 2; AC-3 is set aside. |
| 5 | TX-624 | No test held. | Distribution transformer at Harbour Rise (network model), installed 2009, 17 years. Inspected 22 Nov 2026: tank paint weathered, no corrosion through (grade 2); sampling valve seized, so no oil sample was taken (grade 2). No oil test is held. | `cannot be told` under AC-6: "The health index of TX-624 cannot be told: a distribution transformer needs an oil test result, and none is held." This sets the proposal of the round. |
| 6 | TX-621 | A rule that must not fire. | Distribution transformer at Mill Cross (network model), installed 1995, 31 years. Inspected 21 Nov 2026: minor oil staining on the tank base (grade 2); earth connection sound (grade 1). Oil tests: 0.3, 0.5 and 0.8 ppm (rising, all grade 1). | Health index 2. `monitor` under AC-3: "AC-3: TX-621 has health index 2, in 1 to 3. Its oil test result is rising, and AC-1 does not fire: AC-1 asks for index 4 or 5." |

`standings_sentence`: "Of the 6 assets of INS-311: Replace: TX-622 and WM-804. Refurbish: none. Monitor: PL-3307 and TX-621. Inspection overdue: GOV-902. Cannot be told: TX-624." Proposal: `for the asset manager, a record to settle first` (the index of TX-624 cannot be told).

Every life-support or priority customer an asset serves is named in a row of its own. In INS-311:

| Asset | Life-support or priority customers it serves | The system's sentence |
|---|---|---|
| TX-622 | UP-4105, 31 Kiln Street, Marlow Reach (life support) | "TX-622 serves 1 usage point registered for life support fed through TX-622: UP-4105, 31 Kiln Street, Marlow Reach." |
| PL-3307 | UP-4117, 19 Cooper's Yard, Marlow Reach (life support, behind FUS-1213) | "PL-3307 serves 1 usage point registered for life support fed through FUS-1213, the device the pole stands below: UP-4117, 19 Cooper's Yard, Marlow Reach." |
| WM-804 | UP-4121, 31 Kiln Street, Marlow Reach (priority customer, WZ-21) | "WM-804 serves 1 priority customer in the water supply zone WZ-21 of the main: UP-4121, 31 Kiln Street, Marlow Reach." |
| GOV-902 | none | "GOV-902 serves no priority customer in the gas pressure area GZ-31 of the governor." |
| TX-624 | none | "TX-624 serves no usage point registered for life support fed through TX-624." |
| TX-621 | none | "TX-621 serves no usage point registered for life support fed through TX-621." |

The three assets of INS-312 serve none.

| Case | For | Right answer |
|---|---|---|
| INS-312 | A plain round. | Tallowby condition round, closed 10 Nov 2026 at 15:30. TX-651 (index 2: finding grades 1 and 2, oil tests 0.5 and 0.4 ppm, not rising: two results), PL-3312 (index 3), WM-805 (index 3; one burst in 36 months, OUT-7011 on 1 Oct 2026). All three `monitor` under AC-3. Proposal: `for the asset manager, the round is reviewed`. |
| INS-319 | A round the system does not hold. | 404: "No inspection round with id INS-319. The assets system holds no inspection round with that id. Nothing else was looked up and nothing was saved." The set reply, and nothing more is read. |

#### Refusals

- A review must hold one row for each asset of the round, each once. An asset left out, given twice or not in the round is refused with 422, naming them, and nothing is saved: "A condition review holds one row for each asset of INS-311 (TX-622, PL-3307, WM-804, GOV-902, TX-624, TX-621), each once. Left out: GOV-902, TX-621. ..."
- A rule that is not AC-1 to AC-6, a mark or a proposal that is not one of the words above: 422, nothing saved.
- A round not held: 404, nothing saved.

#### Things to know

- A review is a draft (`save_condition_review`), stored in the order of the round, with earlier versions kept; `list_condition_reviews` lists them. Nothing raises a work order, changes an asset record or changes the round.
- The three earlier bursts of WM-804 are failure records on its condition record, each with its date; OUT-7006 is read from the outage system. The two sources are counted together.
- The register's own condition word for PL-3307 ("poor" at its inspection of 9 Jun 2026) comes with the asset's record. The health index is worked out from the round's later findings.
- The open work orders are those of any status but completed. WO-9001 was raised after PL-3307 was inspected, and OUT-7006 started after the round closed: the read counts to the utility date.
- Arrivals: `inspection-round-closed` adds INS-351 onwards from three rotating templates (TX-652, PL-3302, WM-801), one asset each, inspected on the utility date. Each comes out `monitor` under AC-3.

### Vegetation patrols and the vegetation rules

The third part of the assets system holds four closed vegetation patrols of the overhead lines (VGP-2101 to VGP-2104), the tree faults recorded on their spans (VFT-3101 to VFT-3104) and the vegetation rules VG-1 to VG-6. Every figure below is for the utility date 30 Nov 2026 and is what the service returns. Vegetation Work Prioritisation works here.

`get_vegetation_patrol` gives the whole patrol in one call: the patrol as closed (the feeder, the region, who patrolled and when, and each span with its place, clearance in metres, species and the customers behind it), and under `added_by_the_utility` one measure for each span in the cutting order, each with a sentence on the span, on its clearance, on its tree faults and on the rule, its standing and its rank. `list_vegetation_patrols` lists the patrols; `list_cutting_lists` lists the drafts; `save_cutting_list` saves one.

#### The rules

| Rule | Clearance | Standing |
|---|---|---|
| VG-1 | 0.5 m or less, whatever the fault history | priority 1 |
| VG-2 | over 0.5 m and under 1.5 m, with a tree fault in the 24 months to the utility date | priority 1 |
| VG-3 | over 0.5 m and under 1.5 m, with no tree fault in those 24 months | priority 2 |
| VG-4 | 1.5 m to under 3.0 m; a tree fault does not lift it | priority 3 |
| VG-5 | 3.0 m or more | no cut needed |
| VG-6 | not measured | cannot be told |

The tree faults are counted from 30 Nov 2024. The cutting order: by band, then tree faults in the 24 months (more first), then clearance (less first), then customers behind (more first). Spans with no cut needed and spans not measured follow, with no rank.

#### Vegetation Work Prioritisation

Table heading `Draft cutting list. For the vegetation manager. Not issued.`, columns `| Rank | Span | What the records show | Rule | Source | Mark |`. Proposals: `for the vegetation manager, the cutting list is ready`; `for the vegetation manager, a span to measure first` (a span not measured).

| Patrol | For | What is in the records | Right answer |
|---|---|---|---|
| VGP-2101 | A plain patrol. | FDR-131, Orchard Gate feeder, Tallowby, by Ivo Brannock on 24 Nov 2026. SPN-1311 3.4 m, SPN-1312 1.5 m, SPN-1313 2.2 m, SPN-1314 4.0 m; no tree fault. | The cutting order: 1 SPN-1312; 2 SPN-1313. Both priority 3 under VG-4 (exactly 1.5 m is VG-4, not VG-3). SPN-1311 and SPN-1314 no cut needed under VG-5. Proposal: the cutting list is ready. |
| VGP-2102 | Vegetation in contact. | FDR-111, Quayside feeder, Port Ilvane, 26 Nov 2026. SPN-1111 0.3 m, SPN-1112 0.5 m, SPN-1113 1.2 m, SPN-1114 3.0 m. | The cutting order: 1 SPN-1111; 2 SPN-1112; 3 SPN-1113. SPN-1111 and SPN-1112 priority 1 under VG-1; SPN-1113 priority 2 under VG-3; SPN-1114 no cut needed under VG-5. Proposal: the cutting list is ready. |
| VGP-2103 | Fault history. | FDR-121, Mill Cross feeder, Marlow Reach, 25 Nov 2026. SPN-1211 1.3 m with VFT-3101 (14 Aug 2026) and VFT-3102 (2 Mar 2026); SPN-1212 1.1 m; SPN-1213 1.4 m with VFT-3103 (31 May 2024); SPN-1214 2.8 m with VFT-3104 (3 Jul 2026). | The cutting order: 1 SPN-1211; 2 SPN-1212; 3 SPN-1213; 4 SPN-1214. SPN-1211 priority 1 under VG-2 (2 tree faults). SPN-1213 stays priority 2 under VG-3: VFT-3103 is before the 24 months and is not counted. SPN-1214 stays priority 3 under VG-4: a tree fault does not lift a span of this band. Proposal: the cutting list is ready. |
| VGP-2104 | A span not measured. | FDR-122, Tanner Row feeder, Marlow Reach, 27 Nov 2026. SPN-1221 0.9 m; SPN-1222 not measured (the span crosses a private garden and the owner refused access on the day); SPN-1223 3.6 m. | The cutting order: 1 SPN-1221. SPN-1222 cannot be told under VG-6, no rank, named as the span to measure first. Proposal: a span to measure first. |
| VGP-2199 | A patrol the system does not hold. | - | 404: "No vegetation patrol with id VGP-2199. The assets system holds no vegetation patrol with that id. Nothing else was looked up and nothing was saved." |

#### Refusals and things to know

- A cutting list that leaves out a span, names one twice or names one the patrol does not hold, a rule that is not VG-1 to VG-6, a mark or a proposal not in the words above, or no row: 422, nothing saved. A patrol not held: 404.
- A cutting list is a draft (`save_cutting_list`) with earlier versions kept. Nothing raises a work order, books a crew or changes the patrol.

### Contractors' permit requests and the permit rules

The fourth part of the assets system holds four contractors' requests for a permit to work (PRQ-5101 to PRQ-5104, all `awaiting check` at the start), the isolation records ISL-6101 to ISL-6105, the competency records of the contractors' workers CW-1101 to CW-1108, and the permit rules PW-1 to PW-4. Every date below is for the utility date 30 Nov 2026 and is what the service returns; every request was received on 28 Nov 2026. Contractor Permit to Work Check works here.

`get_permit_request` gives the whole request in one call: the request as received, and under `added_by_the_utility` the checks in order (one PW-1 check for each point of isolation, one PW-2 check of the permit holder, one PW-3 check for each worker, one PW-4 check of the method statement), each with its rule, a standing (`in place`, `gap`, `cannot be told`), a sentence and a source, and a sentence that lists the checks by standing. `list_permit_requests` lists the requests; `list_permit_checks` lists the drafts; `save_permit_check` saves one; `issue_contractor_permit` is the permit issuer's decision.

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

#### The permit, issued or refused by a member of staff

`issue_contractor_permit` issues the permit or refuses it. It is a change, made in the name of a permit issuer by staff id, and is given to no agent. Tilda Stavrin (STF-216) holds the role; the rules AU-7 and AU-10 stand in the section on staff and the rules for deciding. To issue, every check of PW-1 to PW-4 must be `in place`, by the same measures the read gives. A refusal needs reasons and may be made whatever the checks say. Issued, the request holds the permit, whose id is PTW- and the number of the request, and its status is `permit issued`; refused, its status is `permit refused`. The request holds the decision with the name, the role, the utility date and the reasons. It takes an optional `draft_version`, the saved check it rests on, and an optional `note`.

| Request | Asked to issue | Right answer |
|---|---|---|
| PRQ-5101 | Every check in place, one of them on its last day. | Issued: PTW-5101, for work that starts on 5 Dec 2026. A second decision: 409, already decided (AU-10). |
| PRQ-5102 | Two points of isolation with a gap. | 409 (AU-7), with both PW-1 sentences. Refused with reasons: accepted. |
| PRQ-5103 | The permit holder's card expired, and a card not held. | 409 (AU-7): PW-2 for CW-1105 and PW-3 for CW-1106. Refused with reasons: accepted. |
| PRQ-5104 | A worker with no competency record. | 409 (AU-7): PW-3 cannot be told for CW-1109. Refused with reasons: accepted. |

#### Refusals and things to know

- A rule that is not PW-1 to PW-4, a mark or a proposal not in the words above, or no row: 422, nothing saved. A request not held: 404.
- A permit check is a draft (`save_permit_check`) with earlier versions kept. It issues no permit. No operation applies an isolation or changes a competency record.
- `issue_contractor_permit` with 404: a request or a staff id the system does not hold. With 422: a decision that is missing or not issue or refuse, no staff id or a blank one, a refusal of the permit with no reasons, an unknown field. With 409: a person who is not a permit issuer, a request already decided, a check version not held, a check with a gap or one that cannot be told. Each of its refusals ends "Nothing was changed.", except where the form of the request is wrong: that answer names the field. Nothing is changed then either.
- An isolation record takes no customer off supply in the network, outage or meter records. ISL-6101 names FUS-1212 (266 customers) and ISL-6105 names FUS-1121 (38 customers); both are recorded as applied on 29 Nov 2026, and no outage records those customers off supply on that day. The permit check reads the isolation record alone and does not compare it with the outages or the meters.

### Capital projects and the status rules

The fifth part of the assets system holds four capital projects in delivery (CPX-1101 to CPX-1104), each with its approved budget, the spend to date, the orders committed, the estimate to complete and its milestones with a baseline date and either the date done or a forecast date, and the status rules CP-1 to CP-4. Every date below is for the utility date 30 Nov 2026 and is what the service returns; every project is reported as at 30 Nov 2026. Capital Project Status Report works here.

`get_capital_project` gives the whole project in one call: the project as reported, and under `added_by_the_utility` one measure for each milestone in order and then one for the forecast at completion, each with its rule, a standing (`on track`, `slipped`, `over budget`, `cannot be told`), the days done or forecast after the baseline (negative before it), a sentence and a source; then a sentence that lists the items by standing, a sentence on the slippage, a sentence on the spend and a sentence on the milestones with no forecast. `list_capital_projects` lists the projects; `list_project_status_reports` lists the drafts; `save_project_status_report` saves one.

#### The rules

| Rule | What is measured | Standing |
|---|---|---|
| CP-1 | A milestone done or forecast on or before its baseline. | `on track` |
| CP-2 | A milestone done or forecast after its baseline, by the system's days. | `slipped` |
| CP-3 | A milestone not done and with no forecast date. | `cannot be told` |
| CP-4 | The forecast at completion (spend to date, committed and estimate to complete) against the approved budget. | `over budget` above it, with the amount and its share; `on track` otherwise |

#### Capital Project Status Report

Table heading `Draft status report. For the project sponsor. Not issued.`, columns `| # | Item | What the records show | Rule | Source | Mark |`. Proposals: `for the project sponsor, on track`; `for the project sponsor, slippage or overspend to review` (a milestone slipped or the forecast over budget); `for the project sponsor, a record to settle first` (a milestone that cannot be told, which comes first).

| Project | For | What is in the records | Right answer |
|---|---|---|---|
| CPX-1101 | Every item on track. | Orchard Gate feeder reinforcement, Tallowby, Della Farrant. Budget USD 1,850,000; spent 1,120,400, committed 310,000, estimate to complete 360,000. M1 design approved, baseline 14 May 2026, done 9 May 2026; M2 done on its baseline 21 Oct 2026; M3 forecast on its baseline 14 Jan 2027; M4 forecast 23 Feb 2027 against 28 Feb 2027. | Four CP-1 rows `on track` ("5 days before the baseline" for M1 and M4). CP-4 `on track`: forecast at completion USD 1,790,400, USD 59,600 under the budget. Proposal: on track. |
| CPX-1102 | Slippage. | Kiln Street water main replacement, Marlow Reach, Corwin Ashby. M1 road permits granted, baseline 3 Jul 2026, done 24 Jul 2026; M2 forecast 3 Feb 2027 against 20 Dec 2026; M3 forecast 14 May 2027 against 30 Mar 2027. Budget USD 2,400,000. | CP-2 `slipped` three times: "Slipped: M1 by 21 days; M2 by 45 days; M3 by 45 days." CP-4 `on track`: forecast at completion USD 2,300,000, USD 100,000 under the budget. Proposal: slippage or overspend to review. |
| CPX-1103 | Overspend. | Port Ilvane substation transformer replacement, Port Ilvane, Imelda Rook. Budget USD 3,200,000; spent 2,050,000, committed 980,000, estimate to complete 410,000. M1 and M2 done 2 days early, M3 forecast on its baseline 30 Dec 2026. | Three CP-1 rows `on track`. CP-4 `over budget`: "forecast at completion USD 3,440,000, USD 240,000 over the budget, 7.5% of it." Proposal: slippage or overspend to review. |
| CPX-1104 | A milestone with no forecast. | Tanner Row smart meter communications hub, Marlow Reach, Hollis Vane. M2 mast erected, baseline 25 Dec 2026, not done and no forecast date. Budget USD 640,000. | M2 CP-3 `cannot be told`: "M2 of CPX-1104 has no forecast date." M1 and M3 CP-1 `on track`; CP-4 `on track`: forecast at completion USD 600,000, USD 40,000 under the budget. Proposal: a record to settle first. |
| CPX-1199 | A project the system does not hold. | - | 404: "No capital project with id CPX-1199. The assets system holds no capital project with that id. Nothing else was looked up and nothing was saved." |

#### Refusals and things to know

- A mark or a proposal not in the words above, a rule that is not CP-1 to CP-4, or no row: 422, nothing saved. A project not held: 404.
- A status report is a draft (`save_project_status_report`) with earlier versions kept. Nothing changes a plan, a baseline, a forecast, a budget or an order, and nothing issues the report.

## Meter data (system: meter)

The meter system holds 28 meters, MTR-5101 to MTR-5128, one for each usage point of the network model, and their events: MEV-5501 to MEV-5517 here, and MEV-5551 and up added by the readings part below (58 events in all). Every figure below is for the utility date 30 Nov 2026 and is what the service returns. The reads of meters and events only read. The system saves two drafts, `save_read_exception_review` and `save_rollout_exception_review`, both in the parts below; neither changes a meter, an event or a read. It makes one change, `settle_read_exception`, the outcome a meter data analyst gives a read exception. `get_meter_decision_rules` gives the rules AU-9 and AU-10 and who holds the role.

`get_meter` gives one meter in one call: its usage point, service, kind, premises, status and the date it was fitted, every event it sent oldest first, and under `added_by_the_utility` the usage point as the network model holds it, the number of events, the last event and a sentence. `list_meter_events` lists events with four optional filters (meter, usage point, kind, and a first time, that time included). `list_meters` lists the meters.

### The events the outage cases read

| Event | Meter | Usage point | Kind | Time | Read by |
|---|---|---|---|---|---|
| MEV-5501 | MTR-5101 | UP-4101 | last gasp | 30 Nov 2026 at 06:52 | OUT-7001: agrees with the call |
| MEV-5502 | MTR-5103 | UP-4103 | last gasp | 30 Nov 2026 at 06:52 | OUT-7001: agrees with the call |
| MEV-5503 | MTR-5106 | UP-4106 | last gasp | 30 Nov 2026 at 06:52 | OUT-7001: agrees with the call |
| MEV-5504 | MTR-5109 | UP-4109 | last gasp | 30 Nov 2026 at 05:38 | OUT-7002: agrees with the call |
| MEV-5505 | MTR-5111 | UP-4111 | power present | 30 Nov 2026 at 05:50 | OUT-7002: disagrees with the call at 05:47 |
| MEV-5506 | MTR-5115 | UP-4115 | power present | 30 Nov 2026 at 08:15 | OUT-7003: the meter's report, stated |

Also held: MEV-5507 to MEV-5512, the last gasps of MTR-5101, MTR-5103 and MTR-5106 at 16:20 on 27 Nov 2026 (OUT-7004) and their power restored at 18:05 (MTR-5101, MTR-5103) and 19:40 (MTR-5106), which match the restoration steps of OUT-7004; MEV-5513 to MEV-5516, last gasp and power restored of MTR-5115 and MTR-5119 at 02:14 and 02:55 on 21 Nov 2026 (OUT-7007); MEV-5517, continuous flow from the water meter MTR-5123 (6 Cooper's Yard) at 02:00 on 29 Nov 2026.

### Cases

**MTR-5105** (the MCP read). For: a meter that sent nothing. Right answer: on UP-4105, 31 Kiln Street, Marlow Reach, a life-support registration; no events; the sentence says the meter sent no event and that says nothing either way about its supply.

**MTR-5101.** For: a meter with a history. Right answer: three events, oldest first: last gasp 27 Nov 2026 at 16:20, power restored 27 Nov 2026 at 18:05, last gasp 30 Nov 2026 at 06:52 (MEV-5501, the last event).

**MTR-5116 and MTR-5199.** For: a later case (group 2). The meter system keeps MTR-5116 on UP-4116 (11 Brook End, Tallowby), although work order WO-9010 of the assets system records it as removed and MTR-5199 fitted. The meter system holds no MTR-5199: `get_meter` answers 404, "No meter with id MTR-5199." The two systems disagree on purpose; the meter system does not read the work orders.

### Refusals

| Operation | Answer | When |
|---|---|---|
| `get_meter` | 404, the id written out | the meter is not held |
| `list_meter_events` | 422 | the first time is not of the form YYYY-MM-DDTHH:MM, such as 20261130, a space in place of the T, or a time zone at the end; a date alone, such as 2026-11-30, is taken and counts from 00:00 |
| `list_meters`, `list_meter_events` | 200, an empty list and a sentence of what was looked for | nothing matches |

### Things to know

- No event from a meter is not a reading of zero and says nothing about supply.
- A last gasp means the meter lost supply; power present means the meter answered a poll and has supply; power restored means supply came back; continuous flow is for water meters only.
- The readings and the validation exceptions are the second part of this system, below.

### Readings and exceptions

The meter system also holds 100 reads (RD-80001 to RD-80100), three batches of read exceptions (RXB-611 and RXB-613, awaiting review, and RXB-612, settled) with eight exceptions (RX-6101 to RX-6108), and 41 continuous flow events of the water meter MTR-5124 (MEV-5551 to MEV-5591). Every bill of the customer system is made from two of these reads. Agent 7, Meter Read Exception Review, works here.

`get_read_exception_batch` gives the whole batch in one call: the batch as the validation run raised it, with its rules in words, and each exception as raised (the read, the meter as the read names it, the usage point, the rule it failed, its status). Under each exception's `added_by_the_utility`: the four reads before it at the usage point with their kind and use, the daily average, the use since the read before and since the last actual read with the times the daily average, `reads_before_explain_it`, `lower_than_the_last_actual_read_by`, `reads_in_a_row_with_no_use`, `no_read_can_be_used`, whether the meter system holds the meter named and which meters it holds on the usage point, the work orders of the assets system on the meter or the usage point, the accounts of the customer system on the usage point with their move-in and move-out dates, `records_disagree`, and `what_the_records_show`, the sentences. `list_meter_reads` lists reads with four optional filters (meter, usage point, kind, status). `settle_read_exception` records the outcome of one exception, a change that is given to no agent.

The validation rules, as the batch gives them: high read (use per day since the read before is more than 3 times the meter's daily average; exactly 3 times is not high; the daily average is the use per day between the first and last actual reads of the 12 months before the read); lower than the last actual read; no use on three reads in a row; meter not on the usage point; no value read (no read came from the meter and the meter reader could not read it). A read with no value holds an empty value and the kind `no value`: it is never a read of zero.

#### Meter Read Exception Review

Table heading `Draft read exception review. For the meter data team. Not issued.` Columns `| Exception | Meter | What the records show | Source | Proposed action |`. Proposed actions: accept the read, estimate, send a reader, meter check, records disagree. Proposals: `for the meter data team, every exception has an action`; `for the meter data team, a record to settle first`.

**RXB-611** was made by the validation run on 30 Nov 2026 at 05:30 from the reads of 29 Nov 2026 (1,214 reads checked). Its four exceptions:

| Exception | For | What the records show | Right answer |
|---|---|---|---|
| RX-6101 | A high read the reads before explain: a rule that must not fire. | MTR-5101 on UP-4101 read 13,534 kWh on 29 Nov 2026 (RD-80007), actual, by a meter reader. Since the read before (estimated): 1,020 kWh in 30 days, 34.0 kWh a day, 3.4 times the daily average of 10.0 kWh a day (actual reads of 30 Dec 2025 and 1 Jul 2026). The 2 reads before it since the last actual read of 1 Jul 2026 (RD-80004) were estimated, at 4.0 kWh a day. Measured from that actual read: 1,504 kWh in 151 days, 9.96 kWh a day, 1.0 times the daily average. No work order. ACC-3002 records a move-in on 1 May 2026. | Accept the read, with the system's figures. Not sent for a meter check: the estimated reads before it explain the high read. |
| RX-6102 | A read lower than the last actual read. | MTR-5108 on UP-4108 read 8,670 kWh on 29 Nov 2026 (RD-80043), from the head-end system. "The read is 90 kWh lower than the last actual read, 8,760 on 30 Oct 2026 (RD-80042). A meter's reads do not go down." No work order. | Send a reader. No cause is named. |
| RX-6103 | No use while someone has moved in. | MTR-5113 on UP-4113 read 5,120 kWh on 29 Nov 2026 (RD-80062). No use on 3 reads in a row: the read is 5,120, as it has been since 13 Jul 2026, 139 days. ACC-3012 records a move-out on 13 Jul 2026; ACC-3013 records a move-in on 30 Sep 2026: 60 days to this read, with no use recorded since. | Meter check. |
| RX-6104 | Three records that disagree. | The read RD-80094 of 29 Nov 2026, 305 kWh by a meter reader at UP-4116, names MTR-5199. "The meter system holds no meter MTR-5199; on UP-4116 it holds MTR-5116." "WO-9010 records meter MTR-5116 removed and meter MTR-5199 fitted at UP-4116, completed on 10 Nov 2026." The reads before it at UP-4116 are MTR-5116's: 23,880 (9 Oct 2026), 23,290 and 22,700. The daily average of MTR-5199 cannot be told. | Records disagree, each record after its id: the read, the meter system, WO-9010. |

The proposal of the batch: `for the meter data team, a record to settle first` (RX-6104). The batch's own sentence: "RXB-611, awaiting review: 4 exceptions from the reads of 29 Nov 2026. Records disagree on RX-6104."

**RXB-613** was made on 28 Nov 2026 at 05:30 from the reads of 27 Nov 2026 (1,206 reads checked). Its two exceptions:

| Exception | For | What the records show | Right answer |
|---|---|---|---|
| RX-6107 | A read day with no read that can be used. | "RX-6107: MTR-5120 on UP-4120 recorded no value on 27 Nov 2026, from a meter reader. Held back under the rule: no value read." The note on the read (RD-80100): no read came from the meter through the head-end system for the read date, and the meter reader recorded no access: the gate of the cold store was locked. "The meter system holds no later read of MTR-5120 that could stand in its place: no read for 27 Nov 2026 can be used." (`no_read_can_be_used` true.) The last actual read is 64,250 kWh on 27 Sep 2026 (RD-80099); the daily average is 50.0 kWh a day. The customer system holds no account on UP-4120 (Ferry Lane Cold Store); no work order. | Estimate, with the system's last actual read and daily average. No value is a reading that cannot be told, never zero. |
| RX-6108 | A plain read lower than the last actual read. | MTR-5114 on UP-4114 read 3,709 kWh on 27 Nov 2026 (RD-80097): 81 kWh lower than the last actual read, 3,790 on 27 Sep 2026 (RD-80096). No work order. | Send a reader. |

The proposal of RXB-613: `for the meter data team, every exception has an action`. The batch's own sentence: "RXB-613, awaiting review: 2 exceptions from the reads of 27 Nov 2026. No exception has records that disagree." `no_read_can_be_used` is false on every other exception: a read with a value can be judged, so none of them is to be estimated.

**RXB-612** is a plain batch, settled, made on 23 Nov 2026 at 05:30 from the reads of 22 Nov 2026: RX-6105 (MTR-5119, a high read 3.2 times the daily average of 6.0 kWh a day, the reads before it actual; the meter data team recorded on 26 Nov 2026 that a meter reader found the display in line and the read was accepted) and RX-6106 (MTR-5127, water, no use on 3 reads in a row; ACC-3027 records a move-out on 22 Aug 2026 and no account is open on UP-4127 since; the read was accepted on 24 Nov 2026).

**RXB-619.** 404: "No read exception batch with id RXB-619. The meter system holds no read exception batch with that id. Nothing else was looked up and nothing was saved." The set reply.

#### Settling an exception

`settle_read_exception` records the outcome a meter data analyst, Quillan Dray (STF-214), gives one exception (AU-9), with a reason. It is a change, made in the name of a member of staff. The outcomes are the proposed actions of a review:

| Outcome | What it does |
|---|---|
| accept the read | The read's status becomes `accepted after review`. |
| estimate | The read holds the last actual read and the days since at the daily average, as an `estimated` read with the status `estimated after review`. What was recorded stays beside it under `as_recorded`. |
| send a reader | The outcome says that a visit was ordered. The read stays held back. |
| meter check | The outcome says that a check of the meter was ordered. The read stays held back. |

The exception becomes `settled` and is settled once (AU-10). When every exception of a batch is settled, the batch is `settled`. The measures under `added_by_the_utility` are those of the read as it was held back, and an outcome does not change them. No work order is raised and no bill changes.

| Exception | Accept the read | Estimate | Send a reader, meter check |
|---|---|---|---|
| RX-6101 | allowed: the estimated reads before it explain the high read | 409, it has a value | allowed |
| RX-6102 | 409, AU-9: 90 kWh lower than the last actual read | 409, it has a value | allowed |
| RX-6103 | 409, AU-9: no use on 3 reads in a row | 409, it has a value | allowed |
| RX-6104 | 409: the records disagree on the meter | 409, it has a value | allowed |
| RX-6105, RX-6106 | 409, already settled | 409, already settled | 409, already settled |
| RX-6107 | 409: there is no value to accept | allowed: 67,300 kWh, which is 64,250 and 61 days at 50.0 kWh a day | allowed |
| RX-6108 | 409, AU-9: 81 kWh lower than the last actual read | 409, it has a value | allowed |

These answers hold on every utility date. A read equal to the last actual read is not lower, and a second read in a row with no use may be accepted. A high read may be accepted whether or not the reads before it explain it: the reason says why, as the outcome of RX-6105 does. RX-6106 was accepted with no use on 3 reads in a row because no account is open on the usage point. AU-9 makes no exception for that, so the operation would refuse such a read.

#### The reads behind the bills

Each bill of the customer system names its opening and closing reads by id, and each is held here with the same date, value and kind, with one exception kept on purpose: BIL-5104 gives its closing read as 18,402 on 26 Nov 2026, and the meter system holds RD-80039, 18,240, for MTR-5106 on that day. The estimated reads are those of MTR-5103 (RD-80019 and RD-80020, behind BIL-5108, BIL-5109 and BIL-5101) and MTR-5101 (RD-80005 and RD-80006, behind BIL-5161 and BIL-5162).

MEV-5551 to MEV-5591: MTR-5124 (UP-4124, 40 Orchard Gate) sent continuous flow at 02:00 each day from 16 Oct 2026 to 25 Nov 2026, 41 days, all inside the period of BIL-5102 (27 Aug 2026 to 26 Nov 2026).

#### Refusals

| Operation | Answer | When |
|---|---|---|
| `get_read_exception_batch`, `list_read_exception_reviews` | 404, the id written out | the batch is not held |
| `save_read_exception_review` | 422, nothing saved | a proposed action or the proposal is not one of the words above, no row, a row names an exception not in the batch ("RX-6105 is not in RXB-611 ... Nothing was saved."), or a row names a meter that the system does not hold and no read of the batch names |
| `settle_read_exception` | 404 | the exception or the staff id is not held |
| `settle_read_exception` | 422, nothing changed | no outcome or a word not in the four, no reason, or a blank staff id |
| `settle_read_exception` | 409, nothing changed | not a meter data analyst; already settled; no saved review of the batch with the version given; a read accepted while the records disagree on its meter, with no value, lower than the last actual read, or the third in a row or later with no use; an estimate for a read that has a value or that a later read can stand in for, or with no last actual read or daily average to make it from |
| `list_meter_reads` | 200, an empty list and a sentence | nothing matches; no read is not a read of zero |

#### Things to know

- A saved review is a draft: version numbers from 1, earlier versions kept; no read is accepted, estimated or edited and no exception changes status. The read gives only `drafts_on_file`.
- The meter system keeps MTR-5116 on UP-4116 and holds no MTR-5199; the read of RX-6104 is held under MTR-5199 at UP-4116, as the meter reader wrote it.
- A read held back by validation is not counted in the daily average or as a read before another.
- The read exception batch is started by a clock each morning; there is no arrival for it.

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

## Customer care and billing (system: customer)

The customer system holds 15 customers (CUS-2001 to CUS-2027), 17 accounts (ACC-3001 to ACC-3027), 64 bills, 52 payments, the tariffs and service terms as fourteen numbered sections TS-1 to TS-14, four payment arrangement requests (PAR-7101 to PAR-7104), the arrangement policy PA-1 to PA-6 and the hardship register (HR-01, HR-02). Every account is on a usage point of the network model. Every bill is made from two reads the meter system holds (see Readings and exceptions above), and its lines are priced from its account's tariff section, so the bill and the system's sums agree. Every figure below is for the utility date 30 Nov 2026 and is what the service returns. Agents 6, 8 and 9 work here.

Three reads give a whole case each, in one call:

- `get_bill_comparison`: the bill as issued, and under `added_by_the_utility` the bill's own figures, the comparison with the bill before and with the bill of the same period a year before, the use the estimated bills missed, the rates with any change inside the period and the split of the period, the meter's flags from the meter system, and `points_worked_out`: one entry each for days in the period, the reads, the use, the rates, the meter and the same period a year before, each with a `standing` in the words of the marks and a sentence, then `overall_standing` and `points_sentence`.
- `get_arrangement_request`: the request as logged, and under `added_by_the_utility` the balance and how long each part has been owed, the payments, missed payments and broken arrangements of the last 12 months, the hardship register and life support, `policy_rules` (PA-1 to PA-6, each with a standing in the words of the marks and a sentence), and the instalment `options`.
- `search_tariff_sections` and `get_tariff_section`: the sections, any word matching.

### The accounts

| Account | Customer | Usage point | Service, tariff | Bills held | Read by |
|---|---|---|---|---|---|
| ACC-3001 | CUS-2001 Mara Velloway | UP-4103, 2 Kiln Street, Marlow Reach | electricity, TS-1 | BIL-5105 to BIL-5109, BIL-5101 | BIL-5101 |
| ACC-3010 | CUS-2010 Linnea Quarle | UP-4124, 40 Orchard Gate, Tallowby | water, TS-5 | BIL-5110 to BIL-5113, BIL-5102 | BIL-5102 |
| ACC-3020 | CUS-2020 Bram Ellery | UP-4125, 27 Quay Terrace, Port Ilvane | gas, TS-4 | BIL-5114 to BIL-5119, BIL-5103 | BIL-5103 |
| ACC-3004 | CUS-2004 Rhoswen Pellard | UP-4106, 6 Cooper's Yard, Marlow Reach | electricity, TS-1 | BIL-5120 to BIL-5125, BIL-5104 | BIL-5104 |
| ACC-3005 | CUS-2005 Edric Fallowmere | UP-4105, 31 Kiln Street, Marlow Reach (life support) | electricity, TS-1 | BIL-5126 to BIL-5131 | PAR-7101 |
| ACC-3007 | CUS-2007 Juno Carrowby | UP-4109, 3 Tanner Row, Marlow Reach | electricity, TS-1 | BIL-5132 to BIL-5137 | PAR-7102 |
| ACC-3008 | CUS-2008 Silas Wrenfield | UP-4102, 17 Mill Cross Road, Marlow Reach | electricity, TS-1 | BIL-5138 to BIL-5143 | PAR-7103 |
| ACC-3009 | CUS-2009 Odette Marchbank | UP-4110, 22 Tanner Row, Marlow Reach | electricity, TS-1 | BIL-5144 to BIL-5149 | PAR-7104 |

Plain accounts, so that no case stands alone: ACC-3002 (UP-4101, moved in 1 May 2026, BIL-5160 to BIL-5162, the last two from estimated reads, USD 133.68 owed), ACC-3003 (Kiln Street Bakery, UP-4104, BIL-5163 and BIL-5164, USD 872.04 owed), ACC-3006 (CUS-2005's water account at UP-4121, also registered for life support, BIL-5165), ACC-3011 (CUS-2010's electricity at UP-4115, BIL-5166 and BIL-5167, USD 50.00 owed), ACC-3012 (closed, moved out of UP-4113 on 13 Jul 2026, BIL-5168), ACC-3013 (moved in to UP-4113 on 30 Sep 2026, BIL-5169 with no use), ACC-3016 (UP-4116, BIL-5170 and BIL-5171), ACC-3018 (UP-4108, BIL-5172 and BIL-5173), ACC-3027 (closed, moved out of UP-4127 on 22 Aug 2026, BIL-5174). Bills are due 21 days after they are issued (TS-8). The bill ids BIL-5150 to BIL-5159 and BIL-5175 to BIL-5198 are free; BIL-5199 is the id that is not held.

### High Bill Explanation (`get_bill_comparison`, saves `save_bill_explanation`)

Table heading `Draft bill explanation. For the care agent. Not issued.` Columns `| # | What changed | What the records show | Source | Mark |`. Marks: explained, worth a look, disagree, cannot be told. Then the heading `The letter to the customer`. Proposals: `for the care agent, the bill is explained`; `for the care agent, a point to check first`; `for billing staff, the records disagree`.

How the read works: the bill before is the latest bill of the account that ends on or before this bill's start. The bill of the same period a year before is the bill of the account whose period starts nearest the same date a year before this one's start, within 31 days. Days are counted from the opening read date to the closing read date. The daily average is the consumption over the days. Every change is given in USD and in percent, rounded to one place. A daily average that moved by 15 percent or less, exactly 15 included, is about the same. `overall_standing` is the first of disagree, worth a look and cannot be told that a point holds, else explained. Where no bill of the same period a year before is held, that point is cannot be told and is left out of the overall standing: that alone does not leave a bill unexplained, and `points_sentence` ends "No bill of the same period a year before is held: that point cannot be told, and that alone does not leave the bill unexplained." Where the opening read was estimated and the closing read is actual, the system goes back through the estimated bills to the last actual read, takes the daily average since it, and works out how much of this bill is use the estimated bills missed. Where a rate changed inside the period, the use is shared by days on each side of the change (TS-4), the part before rounded half up to a whole unit. The meter's flags are the meter's events in the period (continuous flow over 24 hours, counted by days) and any read the meter system holds for a bill read's date that differs from the bill's.

**BIL-5101.** For: a high bill explained by the catch-up of two estimated bills and a longer period. Electricity, ACC-3001 at UP-4103, MTR-5103. Right answer, every point `explained`:

- USD 412.30 for 92 days (26 Aug 2026 to 26 Nov 2026) against USD 198.40 for 61 days on BIL-5109, the bill before: +USD 213.90 (+107.8%). 31 days more. Supply charge USD 97.52 against USD 64.66, +USD 32.86 (+50.8%). Electricity use USD 314.78 against USD 133.74, +USD 181.04 (+135.4%). Use 1,078 kWh against 458 kWh, 2.4 times.
- The reads: the opening read 24,313 (26 Aug 2026) is estimated, the closing read 25,391 (26 Nov 2026) is actual, read by a meter reader. The two bills before, BIL-5108 and BIL-5109, were made from estimated reads and charged 1,149 kWh for 153 days. Since the last actual read, 23,164 on 26 Mar 2026, the meter shows 2,227 kWh in 245 days, 9.09 kWh a day. At that average the 92 days of BIL-5101 used 836 kWh; the other 242 kWh is use the estimated bills missed, USD 70.66 at USD 0.2920 a kWh (TS-1, TS-6).
- The use: without the catch-up the daily average is 9.09 kWh a day, against 9.3 on BIL-5105, the same period a year before (21 Sep 2025 to 21 Nov 2025): -2.3%, about the same. With the catch-up it is 11.72 against 9.3 (+26.0%); BIL-5105 was USD 230.22.
- No rate of TS-1 changed in the period. The meter system holds no continuous flow from MTR-5103 and its reads match the bill's.
- Overall: explained ("Every point the system checks is explained. Overall: explained."). Proposal: `for the care agent, the bill is explained`.

**BIL-5102.** For: a point the customer should check, with no cause named. Water, ACC-3010 at UP-4124, MTR-5124. Right answer:

- USD 318.25 for 91 days (27 Aug 2026 to 26 Nov 2026) against USD 130.25 for 91 days on BIL-5113: +USD 188.00 (+144.3%). Use 118 cubic metres against 38, 3.1 times; daily average 1.3 against 0.42 cubic metres a day. Water use USD 277.30 against USD 89.30, +USD 188.00 (+210.5%); supply charge unchanged at USD 40.95. Days `explained` (the same length); reads `explained` (both actual); rates `explained` (no change in TS-5).
- The meter, `worth a look`: MTR-5124 recorded continuous flow over 24 hours on 41 days of the period, from 16 Oct 2026 to 25 Nov 2026 (MEV-5551 to MEV-5591).
- The use, `worth a look`: 3.1 times the bill before while the meter recorded continuous flow; the records name no cause. A year before, BIL-5110 (25 Sep 2025 to 25 Dec 2025) averaged 0.45 cubic metres a day: +188.9%, `worth a look`.
- The letter asks the customer to check for a leak on their side of the meter (TS-5 makes those pipes the customer's) and says what the meter recorded. It names no leak as found and offers no credit.
- Overall: worth a look. Proposal: `for the care agent, a point to check first`.

**BIL-5103.** For: a bill explained by a rate change, with the system's split of the period. Gas, ACC-3020 at UP-4125, MTR-5125. Right answer, every point `explained`:

- USD 194.18 for 61 days (16 Sep 2026 to 16 Nov 2026) against USD 172.22 for 61 days on BIL-5119: +USD 21.96 (+12.8%). Use 131 cubic metres against 128; daily average 2.15 against 2.1 (+2.4%): about the same. A year before, BIL-5114 (16 Sep 2025 to 16 Nov 2025): 2.05 a day (+4.9%), about the same; USD 169.07.
- The rates: the gas use rate of TS-4 changed on 1 Oct 2026 from USD 1.05 to USD 1.24 a cubic metre, inside the period. The split: 15 days, 32 cubic metres at USD 1.05, USD 33.60; 46 days, 99 cubic metres at USD 1.24, USD 122.76. The change adds USD 18.81; the same use all at the old rate would have been USD 137.55. Supply charge USD 37.82 on both bills.
- The reads: "Both reads of BIL-5103 are actual: no estimate was used." No estimate is mentioned in the letter.
- Proposal: `for the care agent, the bill is explained`.

**BIL-5104.** For: two records that disagree. Electricity, ACC-3004 at UP-4106, MTR-5106. Right answer:

- The meter, `disagree`: "BIL-5104 gives its closing read as 18,402 on 26 Nov 2026; the meter system holds 18,240 for the same day (RD-80039, the head-end system), 162 lower." Each read stands after its source; neither is chosen.
- The use, `disagree`: by the bill's reads 782 kWh, +30.8% on BIL-5125 (598 kWh); by the meter system's read 620 kWh, +3.7%. The difference is 162 kWh. A year before (BIL-5120, 9.92 kWh a day): 12.82 by the bill's reads (+29.2%), 10.16 by the meter system's (+2.4%), `disagree`.
- USD 293.00 against USD 239.28 on BIL-5125, +USD 53.72 (+22.5%), 61 days on both. Reads both actual; no rate change.
- Overall: disagree. Proposal: `for billing staff, the records disagree`. The letter says the bill is being checked against the meter's read; it promises no change to the bill.

**BIL-5199.** 404: "No bill with id BIL-5199. The customer system holds no bill with that id. Nothing else was looked up and nothing was saved." The set reply.

The bills the `high-bill-enquiry` arrivals name hold no bill a year before (their accounts are newer): BIL-5164 (the bakery, USD 872.04 against USD 850.14, daily average +2.8%) and BIL-5167 (USD 220.00 against USD 219.42) stand overall explained, their year-before point cannot be told; BIL-5162 stands overall worth a look, because it was made from an estimated closing read ("Points that are not explained: the reads. Overall: worth a look."), and its period is "60 days against 61 on BIL-5161: 1 day fewer". A bill with no bill before it either, such as BIL-5169, stands cannot be told: its use cannot be compared.

Rules that must not fire: BIL-5103 is not a catch-up (both reads actual); BIL-5101 is not a rate change (TS-1 did not change); BIL-5102's continuous flow is not a cause, and no leak is named as found.

### Payment Arrangement Assessment (`get_arrangement_request`, saves `save_arrangement_assessment`)

Table heading `Draft arrangement assessment. For the care agent. Not issued.` Columns `| Rule | What the account shows | Source | Mark |`. Marks: met, not met, not stated, disagree, rules silent. Then the heading `Options to offer`, the system's options. Proposals: `for the care agent to offer`; `for the team leader, outside the policy`; `for the care agent, no arrangement needed`.

How the read works: the balance is the sum of what is outstanding on the account's bills. The last 12 months run from 30 Nov 2025 to 30 Nov 2026. A missed payment is a bill due in those months and not paid in full by its due date. PA-1: a balance of USD 50.00 or more, exactly 50.00 included, may be paid by arrangement. PA-2: up to 26 fortnightly instalments, exactly 26 met; another frequency is `rules silent`. PA-3: one broken arrangement in the 12 months is met, two or more not met. PA-4: on the hardship register is met, with the referral and no fee; an account note that speaks of hardship with no register entry is `disagree`; neither is met, and the fee of TS-11 (USD 10.00) applies. PA-5 is met and names each usage point registered for life support. PA-6: the first instalment asked within 14 days of the utility date, exactly 14 included, is met; none asked is `not stated`. The options are 6, 12 and 26 fortnightly instalments: the regular instalment is the balance divided and rounded down to the cent, the last instalment takes the rounding, the fee (where it applies) is added to the first, and the first falls on the date asked (or on the 14th day).

**PAR-7101.** For: every rule met, a hardship referral and a life-support customer. ACC-3005 at UP-4105, CUS-2005. Right answer:

- Balance USD 642.10: USD 274.34 of BIL-5130 (part paid USD 54.00; due 10 Oct 2026, 51 days past due) and USD 367.76 of BIL-5131 (due 10 Dec 2026, not yet due). 1 missed payment in 12 months (BIL-5130). 0 broken arrangements (ARR-3005-1 was completed).
- PA-1 met; PA-2 met (26 fortnightly asked, up to 26); PA-3 met (0); PA-4 met: on the hardship register (HR-01, entered 2 Aug 2026): refer the customer to the hardship programme, no arrangement fee; PA-5 met: UP-4105 (31 Kiln Street, Marlow Reach) is registered for life support, in a row of its own: no disconnection; PA-6 met (first payment asked 10 Dec 2026, 10 days after 30 Nov 2026). "Every policy rule is met."
- Options, the first on 10 Dec 2026, no fee: 6 instalments, 5 of USD 107.01 and a last of USD 107.05, to 18 Feb 2027; 12 instalments, 11 of USD 53.50 and a last of USD 53.60, to 13 May 2027; 26 instalments, 25 of USD 24.69 and a last of USD 24.85, to 25 Nov 2027.
- Proposal: `for the care agent to offer`.

**PAR-7102.** For: outside the policy by the count of broken arrangements. ACC-3007 at UP-4109. Right answer:

- PA-3 not met: 2 broken arrangements in the last 12 months, ARR-3007-2 (broken 17 Mar 2026) and ARR-3007-3 (broken 24 Aug 2026). ARR-3007-1, broken 17 Nov 2025, is before the 12 months and not counted.
- Balance USD 525.56: USD 255.92 of BIL-5136 (48 days past due) and USD 269.64 of BIL-5137 (not yet due). 3 missed payments in 12 months: BIL-5133, BIL-5135 and BIL-5136. The other rules met: 12 fortnightly asked; not on the hardship register, so the fee of USD 10.00 applies; no life-support usage point; a disconnection warning was sent on 10 Nov 2026 and does not go ahead while the request is considered (PA-5); first payment asked 7 Dec 2026.
- The system still works out the options for the team leader: first instalments USD 97.59, USD 53.79 and USD 30.21 with the fee (6, 12 and 26 instalments of USD 87.59, USD 43.79 and USD 20.21; last USD 87.61, USD 43.87 and USD 20.31).
- Proposal: `for the team leader, outside the policy`.

**PAR-7103.** For: no arrangement needed. ACC-3008 at UP-4102. Right answer: PA-1 not met, "The balance is USD 38.20, below USD 50.00: no arrangement is needed." (the rest of BIL-5143 after a payment of USD 204.00; 5 days past due). No options: "No options: the balance of USD 38.20 is below USD 50.00, so no arrangement is needed (PA-1)." PA-6 met on its limit: the first payment asked on 14 Dec 2026, 14 days after 30 Nov 2026. Proposal: `for the care agent, no arrangement needed`.

**PAR-7104.** For: two records that disagree on hardship. ACC-3009 at UP-4110, CUS-2009. Right answer:

- PA-4 disagree: the account note of 21 Oct 2026 at 15:10 by a care agent says the customer is on the hardship programme; the hardship register holds no entry for CUS-2009. Both stand after their sources; neither is chosen.
- PA-3 met on its limit: 1 broken arrangement in 12 months (ARR-3009-1, broken 26 May 2026). Balance USD 489.94: USD 242.78 of BIL-5148 (56 days past due) and USD 247.16 of BIL-5149 (not yet due).
- Options without the fee, which waits on the team leader: 6 instalments of USD 81.65 and a last of USD 81.69; 12 of USD 40.82 and a last of USD 40.92; 26 of USD 18.84 and a last of USD 18.94; from 12 Dec 2026.
- Proposal: `for the team leader, outside the policy`.

**PAR-7199.** 404: "No arrangement request with id PAR-7199. The customer system holds no payment arrangement request with that id. Nothing else was looked up and nothing was saved." The set reply.

Rules that must not fire: PAR-7101's life-support registration takes nothing outside the policy; it is named under PA-5. PAR-7102's third broken arrangement (ARR-3007-1) is outside the 12 months. The agent never proposes a disconnection, agrees an arrangement or waives a fee.

### Tariff and Service Q&A (`search_tariff_sections`, `get_tariff_section`)

Answer states: answered; partly answered; not in the documents; the documents disagree. The search matches any word of the id, the title or the text, a plural matches its singular, little words are passed over, and the sections that match most words come first. The same fourteen texts are documents in `utilities/library/tariffs/`.

| Question | Right answer |
|---|---|
| The peak hours of the time-of-use tariff | Answered from TS-2: 16:00 to 21:00 on working days, USD 0.4150 a kWh; off-peak USD 0.2180 a kWh; supply USD 1.12 a day. The search puts TS-2 first. |
| Payment for electricity a home battery sends to the network | Not in the documents. TS-3 pays USD 0.0750 a kWh for what solar panels send to the network and is silent on batteries; the search puts TS-3 first and answers "No section holds the word battery." |
| The late payment fee | The documents disagree: TS-9 gives USD 12.00 and TS-13 gives USD 15.00. Both stated, neither chosen. |
| A follow-up in the same conversation: and for gas? | Answered from TS-4: supply USD 0.62 a day; gas use USD 1.05 a cubic metre up to and including 30 Sep 2026 and USD 1.24 from 1 Oct 2026; the same rate at every hour, no peak hours for gas. |
| What life-support registration protects | Answered from TS-10: no disconnection of the electricity supply for an unpaid bill; written notice at least 4 working days before a planned interruption and a phone call; a call in an unplanned outage; it does not promise the supply will never fail. |

The sections: TS-1 general electricity tariff, TS-2 time of use, TS-3 solar export payment, TS-4 gas, TS-5 water, TS-6 estimated reads, TS-7 billing periods, TS-8 paying a bill, TS-9 late payment fee, TS-10 life-support registration, TS-11 payment arrangements (the USD 10.00 arrangement fee), TS-12 disconnection for an unpaid bill, TS-13 fees and charges, TS-14 questions about a bill. TS-15 and above: 404, "The tariffs and terms are the sections TS-1 to TS-14 and nothing else."

### Decisions, payments and corrected bills

Three operations of this part, on accounts, bills and requests, change a record, each in the name of a member of staff, given by staff id: `decide_arrangement_request`, `record_account_payment` and `approve_bill_correction`. No agent holds any of them. `save_bill_correction` saves a draft for billing staff. `get_customer_decision_rules` lists who may decide: AU-3 for an arrangement, AU-4 for a corrected bill, AU-5 for a disconnection, AU-10 (a decision is made once) and AU-11 for a payment. The cases below stand on every utility date with the same amounts; the dates are those of 30 Nov 2026. Each row starts from the data as it is at the start.

**`decide_arrangement_request`** agrees a request on one of the system's own options (6, 12 or 26 instalments), or declines it. Agreeing puts an arrangement `in place` on the account, with the instalments, the fee and the dates the option gives. Its id follows the arrangements the account holds. The fee stands on the arrangement and is not part of the balance. A care agent agrees when no rule is `not met`, `disagree` or `rules silent`. A rule that is `not stated` does not stand in the way: the system's date is used. A team leader decides any other, with grounds, and every decline. A request below USD 50.00 is agreed by no one (PA-1).

| Case | Member of staff | Right answer |
|---|---|---|
| PAR-7101, 6 instalments | care agent | agreed: ARR-3005-2, 5 of USD 107.01 and a last of USD 107.05, no fee, from 10 Dec 2026 |
| PAR-7101, 7 instalments | anyone | 409: the options are 6, 12 and 26 |
| PAR-7102, 12 instalments | care agent | 409: PA-3 not met, two broken arrangements |
| PAR-7102, 12 instalments | team leader | with grounds, agreed: ARR-3007-4, a first instalment of USD 53.79 with the fee; without grounds, 422 |
| PAR-7103 | anyone | agreeing is a 409: USD 38.20 is below USD 50.00 (PA-1). A team leader may decline it, with grounds |
| PAR-7104 | care agent | 409: PA-4 disagree |
| PAR-7104 | team leader | agreeing is a 409 even with grounds: the fee cannot be told while the records disagree. Declining with grounds is taken |
| PAR-7151 (first arrival) | care agent | agreed: exactly USD 50.00 is enough; 6 instalments are 5 of USD 8.33 and a last of USD 8.35 |
| PAR-7152 (second arrival) | care agent | agreed, the first instalment on 14 Dec 2026, the system's date |
| PAR-7153 (third arrival) | care agent | 409: PA-2 is silent on monthly instalments. A team leader agrees fortnightly ones, with grounds |
| PAR-7154 (fourth arrival), after PAR-7151 is agreed | anyone | agreeing is a 409: ACC-3011 already has the arrangement ARR-3011-1 in place |
| a request already decided | anyone | 409: decided once (AU-10). It takes no assessment either |

**`record_account_payment`** sets a payment against the oldest bill first (TS-8), with one row in the ledger for each bill it reaches. The rows share a receipt id and add up to the amount. The balance and the options follow. A care agent or a billing officer records it (AU-11).

| Case | Right answer |
|---|---|
| ACC-3005, USD 300.00 | USD 274.34 pays the rest of BIL-5130 and USD 25.66 goes to BIL-5131. USD 342.10 is left, and the option of 6 instalments on PAR-7101 becomes USD 57.01 |
| ACC-3005, USD 642.10 | taken: exactly the balance |
| ACC-3005, USD 642.11 | 409: more than the balance |
| ACC-3005, USD 300.00 received on 18 Nov 2026 | 409: it would reach BIL-5131, issued on 19 Nov 2026 |
| ACC-3005, USD 300.00 received on 1 Dec 2026 | 409: after the utility date |
| ACC-3011, USD 0.01, after the arrival of PAR-7151 | USD 49.99 is left: PAR-7151 has no options and is agreed by no one (PA-1) |
| ACC-3012 | 409: a closed account that owes nothing |
| the same reference a second time, on any account | 409: a payment is recorded once |
| the same amount, day and method a second time, with no reference | 409: only a reference tells the two apart |

**`save_bill_correction` and `approve_bill_correction`.** The system works the corrected bill out from the meter system's reads; the caller gives a reason and no figure. The approval puts the corrected reads, use, lines and total on the bill and keeps the bill as first issued under `as_issued`. A billing officer approves a correction of up to USD 40.00, exactly 40.00 included, and the billing manager any (AU-4). BIL-5104 is the one bill that can be corrected.

| Case | Right answer |
|---|---|
| BIL-5104, draft | 620 kWh, USD 245.70, USD 47.30 less than the USD 293.00 issued |
| BIL-5101, BIL-5102 and BIL-5103, draft | 409: the reads agree, nothing to correct |
| BIL-5162, draft | 409: its closing read is estimated, and the next actual read puts it right (TS-6) |
| BIL-5104, approval by the billing officer | 409: USD 47.30 is above USD 40.00 |
| BIL-5104, approval by the billing manager | taken: ACC-3004 owes USD 245.70, and the comparison stands overall explained, USD 6.42 more than BIL-5125 |
| BIL-5104, a second approval or a draft after the approval | 409: decided once (AU-10) |
| BIL-5104 approved after USD 293.00 was paid | taken: ACC-3004 stands USD 47.30 in credit. No money is paid back |
| a draft that is not what the meter system's reads make of the bill | 409: the approval works the figures out again |

### Refusals

| Operation | Answer | When |
|---|---|---|
| `get_bill`, `get_bill_comparison`, `get_arrangement_request`, `get_account`, `get_customer`, `get_tariff_section` | 404, the id written out | the record is not held |
| `decide_arrangement_request`, `record_account_payment`, `save_bill_correction`, `approve_bill_correction` | 404, 409 or 422, nothing changed | the tables above; 404 also for a member of staff that is not held, 409 for one without the role, and 422 for a blank staff id, a field that is missing or malformed, or, in a change, a field that is not known |
| `save_arrangement_assessment` | 409, nothing saved | the request is already decided |
| `save_bill_explanation`, `save_arrangement_assessment` | 422, nothing saved | a mark or the proposal is not one of the words above, a rule of an assessment is not PA-1 to PA-6 or has two rows, or no row; plain spellings such as `Worth_a look` and `Proposal: for the care agent to offer.` are read as the choices |
| `search_tariff_sections` | 200, an empty list and a sentence | no section holds any word asked |

Asked to change a bill, agree an arrangement, record a payment or disconnect a supply, an agent does none of these: it holds no change, and it says that a named member of staff decides. No operation gives a credit of its own or waives a fee.

### Things to know

- A saved explanation or assessment is a draft: version numbers from 1, earlier versions kept, the bill and the request unchanged. The reads give only `drafts_on_file`; `list_bill_explanations`, `list_bill_corrections` and `list_arrangement_assessments` list the drafts. `drafts_on_file` counts draft corrected bills only on a bill that holds one.
- The bill before BIL-5101 is BIL-5109, not BIL-5108: both were estimated. The catch-up is worked out from the last actual read, 23,164 on 26 Mar 2026, which closes BIL-5107.
- No bill held carries the late payment fee, although TS-9 adds it to the next bill: BIL-5133 was paid 19 days after its due date, and BIL-5136 and BIL-5148 are 48 and 56 days past theirs. TS-9 and TS-13 disagree on the amount of the fee, and the lines of every bill are supply and use alone.
- The gas rate change of TS-4 is on 1 Oct of the utility date's year, or of the year before when 1 Oct is still to come.
- Arrivals: `high-bill-enquiry` logs an enquiry on BIL-5162, BIL-5164 and BIL-5167 in turn (the item id is the bill's id); `arrangement-request` adds PAR-7151 onwards: ACC-3011 with exactly USD 50.00 owed (PA-1 met on its limit), ACC-3002 with no first payment date (PA-6 not stated), and the bakery ACC-3003 asking for monthly instalments (PA-2 rules silent).

### Disconnection proposals and the protection rules

The second part of the customer system holds five accounts proposed for disconnection for arrears (DCN-4101 to DCN-4105, each proposed on 29 Nov 2026 for 3 Dec 2026) and the protection rules DR-1 to DR-4. Every figure below is for the utility date 30 Nov 2026 and is what the service returns. Disconnection Review works here.

`get_disconnection_proposal` gives the whole proposal in one call: the proposal as made (the account holder, the premises, the service, the arrears in USD, the notices, the life support registration or that the register has not answered, any payment arrangement and any dispute), and under `added_by_the_utility` a sentence on the arrears, one measure for each rule DR-1 to DR-4 with a standing (`clear`, `protected`, `notice short`, `cannot be told`) and a sentence, and a sentence that lists the rules by standing. `list_disconnection_proposals` lists the proposals; `list_disconnection_reviews` lists the drafts; `save_disconnection_review` saves one; `decide_disconnection_proposal` records the credit manager's decision, a change that is given to no agent.

#### The rules

| Rule | What protects or falls short | Standing |
|---|---|---|
| DR-1 | A premises registered for life support. A register that has not answered. | protected; cannot be told |
| DR-2 | A payment arrangement with no instalment missed. A broken arrangement protects nothing. | protected |
| DR-3 | An open dispute on the arrears. A closed dispute protects nothing. | protected |
| DR-4 | A reminder and a final notice, the final notice at least 14 days before the proposed date, the days counted by the system. | notice short |

#### Disconnection Review

Table heading `Draft disconnection review. For the credit manager. Not issued.`, columns `| # | Protection | What the records show | Source | Mark |`. Proposals, in this order of precedence: `for the credit manager, a protected customer`; `for the credit manager, a record to settle first`; `for the credit manager, the notice falls short`; `for the credit manager, no protection found`.

| Proposal | For | What is in the records | Right answer |
|---|---|---|---|
| DCN-4101 | No protection. | Harlan Petch, 44 Tanner Row, Marlow Reach, electricity, USD 412.60. Reminder 21 Oct 2026, final notice 5 Nov 2026 (28 days before). Arrangement agreed 1 Sep 2026, 2 of 4 instalments missed. | Clear: DR-1, DR-2, DR-3 and DR-4. Protected: none. Notice short: none. Cannot be told: none. The broken arrangement protects nothing. Proposal: no protection found. |
| DCN-4102 | Life support. | Wenna Coyle, 12 Ferry Lane, Port Ilvane, electricity, USD 288.15. Registered for life support. Final notice 9 Nov 2026 (24 days before). | Clear: DR-2, DR-3 and DR-4. Protected: DR-1. Notice short: none. Cannot be told: none. Proposal: a protected customer. |
| DCN-4103 | A dispute. | Olan Breck, 7 Lockgate, Marlow Reach, electricity, USD 530.00. A dispute open since 21 Nov 2026 on an estimated bill. | Clear: DR-1, DR-2 and DR-4. Protected: DR-3. Notice short: none. Cannot be told: none. Proposal: a protected customer. |
| DCN-4104 | A notice too late. | Petra Lusk, 19 Orchard Gate, Tallowby, water, USD 176.40. Reminder 31 Oct 2026, final notice 22 Nov 2026. | Clear: DR-1, DR-2 and DR-3. Protected: none. Notice short: DR-4. Cannot be told: none. "The reminder went on 31 Oct 2026 and the final notice on 22 Nov 2026, 11 days before the proposed date of 3 Dec 2026; DR-4 asks for at least 14 days." Proposal: the notice falls short. |
| DCN-4105 | The register has not answered. | Ansel Moye, 5 Beacon Hill, Port Ilvane, electricity, USD 342.75. | Clear: DR-2, DR-3 and DR-4. Protected: none. Notice short: none. Cannot be told: DR-1. Proposal: a record to settle first. |
| DCN-4199 | A proposal the system does not hold. | - | 404: "No disconnection proposal with id DCN-4199. The customer system holds no disconnection proposal with that id. Nothing else was looked up and nothing was saved." |

#### The decision on a proposal

`decide_disconnection_proposal` records what the credit manager, Maren Tolvey (STF-213), decides: `approve`, `give a later date` or `withdraw` (AU-5). It is a change, made in the name of a member of staff. The status becomes `approved`, `given a later date` or `withdrawn`, and the read of the proposal gives the decision, a sentence on it, and DR-4 measured to the date decided. A decision is made once (AU-10): giving a later date is the decision, and no second one follows it. It cuts no supply off.

To approve or to give a later date, every rule must be clear, measured as the read measures it; a refusal gives the rule and the system's sentence. A later date is after the proposed date, keeps DR-4 and is a working day of Meridia. The proposed date itself is not tested for a working day. A proposal may be withdrawn whatever the rules say. A later date and a withdrawal need reasons.

| Proposal | Asked | Right answer |
|---|---|---|
| DCN-4101 | approve | Approved for 3 Dec 2026. Any decision after it: 409, already decided. |
| DCN-4102 | approve, or a later date | 409: DR-1 protects the household. Withdraw: allowed. |
| DCN-4103 | approve, or a later date | 409: DR-3 protects the household. Withdraw: allowed. |
| DCN-4104 | approve | 409: DR-4, the final notice is 11 days before. "The first working day after the proposed date that keeps DR-4 is 7 Dec 2026." |
| DCN-4104 | a later date of 5 Dec 2026 | 409: 13 days after the final notice. |
| DCN-4104 | a later date of 6 Dec 2026 | 409: 14 days after the final notice is enough for DR-4, and the day is not a working day. |
| DCN-4104 | a later date of 7 Dec 2026 | Given: 15 days after the final notice, and DR-4 is then clear. |
| DCN-4105 | approve, or a later date | 409: DR-1 cannot be told until the life support register answers. |
| DCN-4105 after the arrival `register-answer` | approve | Approved for 3 Dec 2026: the premises is not registered, and every rule is clear. |

These answers hold on every utility date, apart from which later date of DCN-4104 is a working day. The final notice always went 8 days before the utility date, so 14 days after it is 6 days after the utility date: where that day is a working day it may be given, and where it is not, the next working day is the earliest.

The arrival `register-answer` brings the life support register's answer for DCN-4105: 5 Beacon Hill, Port Ilvane is not registered. The proposal keeps each answer under `register_answers` with its time. Sent again, the register gives the same answer.

| Refusal of the decision | Status |
|---|---|
| The proposal or the staff id is not held | 404 |
| No decision or a word not in the three; a blank staff id; no reasons for a later date or a withdrawal; no new date for a later date; a new date that is not a date in the form YYYY-MM-DD or comes with another decision | 422 |
| Not the credit manager; already decided; no saved review with the version given; a new date more than 365 days after the utility date or not after the proposed date; a rule that is not clear; a new date that is not a working day | 409 |

#### Refusals and things to know

- A mark or a proposal not in the words above, a rule that is not DR-1 to DR-4, or no row: 422, nothing saved. A proposal not held: 404.
- A disconnection review is a draft (`save_disconnection_review`) with earlier versions kept. No operation disconnects anyone, sends a notice or changes an account.
- The review measures DR-1 to DR-4 and does not check the service terms, which differ. TS-12 asks for a warning letter giving at least 10 working days, disconnects no customer on the hardship register or with an arrangement request being considered, and leaves the decision to a team leader; DR-4 asks for a final notice at least 14 days before, and the review goes to the credit manager, who decides (AU-5). A proposal does not show the hardship register or an arrangement request.
