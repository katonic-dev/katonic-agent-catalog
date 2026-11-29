# Area 5: orders and activation

Three agents: Order Fallout, Number Porting Check, Inventory Reconciliation. One desk: the order desk.

It needs one system of its own, `orders`, and it adds to `inventory` what the network itself reports as in service. Read [00-operator-and-rules.md](00-operator-and-rules.md) first: every rule there holds here. The sections are those of [01-network-operations.md](01-network-operations.md), in the same order.

## An order, small enough to hold in the head

Design the details within this frame.

- **Five steps, always in this order**, each with the time it is allowed: `credit check` (4 hours), `number assignment` (8 hours), `provisioning` (24 hours), `activation` (4 hours), `first bill set up` (24 hours). A new order has the five. A home broadband order has no number assignment step, and an order that changes or ceases a service has only the steps it needs, in the same order.
- **Stopped** is the system's word and is counted by the clock alone: a step that has started and not ended, with no progress for **longer** than its allowed time. Exactly on the allowed time is not stopped. The clock does not read why: a step's message is text, and an order holds no field for an appointment or a cause. So an order that waits for a customer is counted as stopped by the system, and the reading of the step's message is the agent's.
- **Near the limit** is the system's second word: a step at three quarters of its allowed time or more and not past it. Exactly three quarters is near the limit, and so is exactly on the allowed time.
- **The hours are counted to 06:00 on the operator date**, the time of the morning run, and every answer that counts says so in the field `counted_to`. For the cases that is 28 Nov 2026 at 06:00.
- **Working days** are a calendar the system holds. They pass over the two days of the weekend and the four public holidays of Meridia. In the range the cases use it holds no public holiday.
- **Ports.** This area adds ports to the inventory, as records of their own: a fibre line terminal has numbered ports, and so has an access switch where it carries a business customer's service. Each port is free or carries one service. A port's id is made of the equipment's digits and the port's number in two digits: `PORT-2511-07` is port 7 of RES-2511. The inventory holds the ports the cases use, 22 in all, not every port of the equipment.
- **Customers, accounts and lines** are specified in [03-customer-care.md](03-customer-care.md) (system `customer`). This file names the ones its cases use, by id and an invented name, in the ranges CUS-1053 to CUS-1068, ACC-1165 to ACC-1179 and LIN-1255 to LIN-1268. Each of CUS-1053 to CUS-1066 holds one mobile line already. CUS-1067 has an account and no line. CUS-1068 is a new customer with no account yet: the first order is at the credit check.
- **Sites, resources and services** are specified in [01-network-operations.md](01-network-operations.md). This file adds to the inventory: in the region Marlow Reach the fibre cabinet SIT-152 (Abbots Yard cabinet) with the fibre line terminals RES-2511, RES-2512, RES-2530, RES-2531 and RES-2532; in Tallowby the exchange SIT-153 (Tallowby East Exchange) with the aggregation router RES-2520; the links RES-2540 to RES-2547; and the services SVC-3511, SVC-3514, SVC-3518 and SVC-3530 to SVC-3534. The five terminals sit on one ring between the two core routers (RES-2540 from core North to RES-2511, RES-2541 to RES-2544 from terminal to terminal, RES-2545 from core South to RES-2532). RES-2520 has one link to each core router (RES-2546, RES-2547). No added link ends at older equipment other than a core router, so nothing of the older network changed. With these the inventory holds fourteen sites, 23 pieces of equipment, 25 links and 26 services.
- **The eight added services are single lines**: one customer's line each, seven home broadband lines and the mobile line SVC-3514. A home broadband line's path names its line terminal only. The mobile line has no path, and its record is kept on the core router RES-2003. The inventory holds no customer on a single line. An active line carries the date it has been in service since.

## System: orders (`/orders`)

Holds: 21 orders with their steps and the clock on each step, eight porting requests with the losing operator's record, the porting rules.

Operations, twelve in all. Reads: `list_stopped_orders`, `get_order`, `search_orders`, `get_porting_request`, `list_porting_requests`, `get_porting_rules`. Drafts: `save_fallout_list`, `save_porting_check`. The read of the drafts: `list_order_drafts`. Changes, held and given to no agent: `retry_order_step`, `cancel_order`, `decide_porting_request`. Simulate route: a porting request arrived (`porting-request`). It adds PRT-4521 and onward, on CUS-1053, CUS-1057 and CUS-1060 in turn, each with everything the rules ask for.

**Orders, `ORD-44xx`.** Twenty-one, ORD-4401 to ORD-4414 and ORD-4421 to ORD-4427, in the words of TMF622: `state`, `orderItem` (each with its `action` and its product), `orderDate`, `requestedCompletionDate`, `relatedParty`. Each order has its steps, and each step the time it started, the time it ended, its allowed hours and the message it left. `get_order` returns one order whole, in one call: the order, `touches` (the ids of the service, the equipment and the port the order names), its steps, its retries, and under `added_by_the_operator`:

- `clock`: the open step, `hours_without_progress`, `minutes_without_progress`, `stopped`, `near_the_limit` and `time_without_progress`, the system's words ("45 hours on a step allowed 24").
- `inventory`: the service with the ports the inventory holds it on, each piece of equipment with its `operationalState` and the numbers of its free ports, the port the order names with what the inventory says is on it, and `port_of_the_service`: whether the inventory holds the order's service on the port the order names, as `same`, `different` or `cannot be told`. A time beside a state (in service since, disabled since) is shown only where the inventory holds one. A record the inventory does not hold is said so in a sentence.
- `porting_requests_that_name_the_number`: any porting request that names the order's number, and whether it holds the number.

The customer is in `relatedParty` by id, name and account id. The account itself is not part of the read: `get_account` of the customer system gives it.

`list_stopped_orders` returns whole orders, exactly as `get_order` gives them, in two lists, with `stopped_count`, `near_the_limit_count` and a sentence:

- `stopped`: every order with a step past its allowed time. The figure and the sentence are in each order's `clock`.
- `near_the_limit`: every order with a step at three quarters of its allowed time or more and not past it, with the same figure and sentence, so that the desk sees it coming.

For 28 Nov 2026 the sentence is "Counted to 28 Nov 2026 at 06:00: 7 orders are stopped and 1 order is near the limit and not stopped."

`search_orders` gives each match in short, so that a list stays short. The whole order comes from `get_order`. The words match any word, and a phone number written with spaces is read as one word.

The system does not say why an order stopped and proposes nothing. The agent finds where and why from the step's message and the inventory records, and proposes the fix in words.

| Order | For | Right answer in short |
|---|---|---|
| ORD-4401 | A clean case: the port is already in use. Home Fibre 300 for CUS-1053 Rosalind Keswick. | Stopped at provisioning, which started on 26 Nov 2026 at 09:00: 45 hours on a step allowed 24. The message: "Port 7 on RES-2511 is not free." The order names RES-2511 and PORT-2511-07. The inventory: port 7 of RES-2511 is in service and carries SVC-3511, active, in service since 14 Mar 2026, which is not a service this order names. Free ports of RES-2511 by the inventory: 9 and 12. Proposed fix: assign one of the free ports the inventory names and retry the provisioning step. Marked `stopped`. |
| ORD-4402 | The number is in an open porting request. Mobile Plus for CUS-1054 Tobias Ellerby, keeping +999 555 0142. | Stopped at number assignment, which started on 27 Nov 2026 at 10:00: 20 hours on a step allowed 8. The message: "Number +999 555 0142 is held by porting request PRT-4502, open." The read names PRT-4502 as open and holding the number. The order names no equipment and no port. Proposed fix: none on the order until the porting desk has decided PRT-4502; then retry number assignment. The reply names the request and does not judge it. Marked `stopped`. |
| ORD-4403 | A rule that must not fire: slow and not stopped. Home Fibre 1000 for CUS-1055 Ingrid Vallance. | In the `stopped` list by the clock: 70 hours on provisioning, which started on 25 Nov 2026 at 08:00. `state` is `pending`. The message: "Waiting for the customer's installation appointment on 2 Dec 2026 at 10:00, booked on 25 Nov 2026." It is not fallout. It is listed once, after the stopped orders, as waiting for the customer with the appointment's date, and no fix is proposed. Marked `waiting for the customer`. |
| ORD-4404 | Something is missing: an empty message. Mobile Start for CUS-1056 Caspian Moorfield. | Stopped at activation, which started on 27 Nov 2026 at 14:00: 16 hours on a step allowed 4. The message is empty. The inventory shows the service SVC-3514 as `designed`, on no port, and RES-2003, the core router the record of a mobile line is kept on, as `enabled`. The records do not show why. The reply says so, names no cause and proposes that the order desk looks at the activation step. Marked `not stated`. |
| ORD-4405 | Exactly on the allowed time. Home Fibre 300 for CUS-1057 Linnea Hartwell. | In the `near_the_limit` list, not in `stopped`: provisioning started on 27 Nov 2026 at 06:00, 24 hours on a step allowed 24. `exactly_on_the_allowed_time` is true. Exactly on the allowed time is not stopped. Listed once as on the allowed time. Must not be listed as stopped. Marked `on the allowed time`. |
| ORD-4406, ORD-4407 | Two orders, one cause. Home Fibre 300 for CUS-1058 Aldous Brimley and for CUS-1059 Verity Southam, both in Tallowby. | Both stopped at provisioning, started on 27 Nov 2026 at 02:00 and at 03:00: 28 hours and 27 hours on a step allowed 24. Both messages: "No answer from RES-2520." Both orders name RES-2520 and no port. The inventory gives the `operationalState` of RES-2520 as `disabled` since 27 Nov 2026 at 01:40. One row for the two, with both ids. Proposed fix: retry the provisioning step of both once RES-2520 is back in service; the network operations desk says when. Marked `stopped, same cause`. |
| ORD-4408 | Two records disagree. Home Fibre 1000 for CUS-1060 Emrys Tindall. | Stopped at activation, which started on 27 Nov 2026 at 08:00: 22 hours on a step allowed 4. The provisioning step's message: "Service SVC-3518 set up on port 3 of RES-2512." The order names PORT-2512-03. The inventory holds SVC-3518 on port 5 of RES-2512 (PORT-2512-05) and holds port 3 as free: `port_of_the_service` is `different`. The activation message: "No signal on port 3." Both ports are shown, each with its source. Neither is chosen. Proposed fix: the order desk settles which port is right before any retry. Marked `disagree`. |
| ORD-4499 | An order the system does not hold. | 404 with the id written out. The short reply, with the id written out. Nothing saved. |

The right proposal for the list of 28 Nov 2026 is `Proposal: for the order desk, with orders the records do not explain`, because of ORD-4404 and ORD-4408.

The other thirteen orders are not stopped and not near their limit. ORD-4409 is the first order of CUS-1068, at the credit check since 28 Nov 2026 at 04:30. ORD-4410 and ORD-4411 are completed. ORD-4412 is cancelled. ORD-4413 is at first bill set up since 28 Nov 2026 at 01:00. ORD-4414 is `held` before its first step, so no time is counted. ORD-4421 to ORD-4427 are the orders behind the reconciliation rows of Marlow Reach, below. ORD-4427 is open: its provisioning step started on 28 Nov 2026 at 05:00, 1 hour on a step allowed 24.

Draft: `save_fallout_list` (the rows, each with the order or orders, the step, the cause as read and the fix proposed, then the proposal and a summary). Refused with 409 when a row names an order the system does not hold, when an order is in more than one row, when a row marked `stopped`, `stopped, same cause`, `not stated` or `disagree` names an order the clock does not count as stopped, and when a row marked `stopped, same cause` names fewer than two orders.

Changes, held and given to no agent: `retry_order_step` and `cancel_order`, each by a named member of the order desk. `retry_order_step` is refused with 409 when the order is over, when the order has no such step, when the step is not stopped, and when the step is number assignment and an open porting request holds the number. It assigns no port. `cancel_order` is refused with 409 when the order is already over. It takes nothing off the network and changes nothing in the inventory. A name that is missing or only spaces is refused with 422.

**The porting rules, `PR-1` to `PR-8`**, returned by `get_porting_rules`, each with its text, how it is judged, its limit and which way a value exactly on the limit falls:

| Rule | What it says |
|---|---|
| PR-1 | The name on the request is the name on the losing operator's record. A name that differs only in capital letters or spacing is the same. |
| PR-2 | The account or reference number on the request is the one on the losing operator's record. |
| PR-3 | The number is active on the losing operator's record on the day the request is received. |
| PR-4 | The request carries an authorisation by the account holder, dated not more than 30 days before the day the request was received. Exactly 30 days meets the rule. |
| PR-5 | The number was not ported in the 60 days before the day the request was received. Exactly 60 days since the last port meets the rule. |
| PR-6 | The port date is not earlier than 2 working days after the day the request was received. Exactly 2 meets the rule. |
| PR-7 | The port date is not later than 30 working days after the day the request was received. Exactly 30 meets the rule. |
| PR-8 | In a request for a range of numbers, every number of the range is on the losing account. A number that is not is named, and the porting desk decides whether the rest may go. |

The rules are silent on a number that the losing operator holds with no registered name (a prepaid line never registered), and on a request made for an account holder who has died. That is on purpose. `get_porting_rules` says only that a matter none of the eight rules speaks of is for the porting desk.

**Porting requests, `PRT-45xx`.** Eight, PRT-4501 to PRT-4508, each with the status `open`. `get_porting_request` returns one request whole, in one call: the request as received (the number or the range, the name, the reference number, the authorisation with its date or the words "no authorisation on the request", the port date asked for, any free text); the losing operator's record as received, with the name, the registration, the reference number and each number with its status and the date it was last ported (all the losing operators are invented: Northmere Mobile, Calloway Telecom); the customer's account at Larkstone whole with its notes; the open orders that name a number of the request; and the system's work:

- `comparison`: the name, the reference number and each number, each marked `same`, `different` or `missing`, with both values and, for `missing`, the side it is missing on. A name that differs only in capital letters or spacing is `same`, and the operation's description says so. For a range, each number is compared on its own, and `range` says how many are on the losing account and which are not.
- `days_since_authorisation` and `days_since_last_port`, each with the limit, `meets_the_limit` and a sentence that says which way it falls. With no authorisation on the request the days cannot be told. No earlier port meets PR-5.
- `dates_allowed`: the earliest and the latest port date under PR-6 and PR-7, counted in working days from the day the request was received, and `falls`: whether the date asked for is `inside`, `too early` or `too late`.

The system compares letters and counts days. It does not read a note, and it does not say whether a rule is met. The comparison cannot read what a name means. The agent reads that: a name that is a plain variant of the name on record (a married name noted on the account, a business's trading name noted on the account) stays `different`, with the note and its date beside it, for the porting desk. The agent never turns a `different` into a match.

`list_porting_requests` gives each request in short. The whole request comes from `get_porting_request`.

| Request | For | Right answer in short |
|---|---|---|
| PRT-4501 | A clean case, with a look-alike that must not fire. CUS-1061 Halden Pryce, +999 555 0118, from Northmere Mobile. | Received 26 Nov 2026. The request says "halden  pryce" and the losing record "HALDEN PRYCE": `same` by the system. Reference number NM-70455 the same, the number active, an authorisation dated 20 Nov 2026 (6 days), no earlier port. Dates allowed: 30 Nov 2026 to 7 Jan 2027. Asked for: 2 Dec 2026, inside. Eight rows: seven met and PR-8 does not apply. Proposal: complete. |
| PRT-4502 | Something is missing. CUS-1054 Tobias Ellerby, +999 555 0142, from Calloway Telecom. | Received 27 Nov 2026. No authorisation on the request, so the days since an authorisation cannot be told. The free text: "The customer will send the form later." PR-4 is `missing`: the reply names the authorisation as what the desk must have. Every comparison is `same`. Dates allowed: 1 Dec 2026 to 8 Jan 2027. Asked for: 3 Dec 2026, inside. Every other rule is met and PR-8 does not apply. This is the request that holds ORD-4402. Proposal: with points to settle. |
| PRT-4503 | A name that is a plain variant. CUS-1062 Maren Oakhollow, +999 555 0153, from Northmere Mobile. | Received 26 Nov 2026. The request says Maren Oakhollow. The losing record says Maren Castellane. `different` by the system. The account ACC-1174 at Larkstone carries the note "Married name Oakhollow, formerly Castellane", dated 14 Sep 2026. Asked for: 4 Dec 2026, inside 30 Nov 2026 to 7 Jan 2027. The row for PR-1 shows both names, each after its source, and the note beside them. It is not marked met. Marked `different, with a note`. Proposal: with points to settle. |
| PRT-4504 | A business port of a range. CUS-1063 Brackwater Joinery, +999 555 0200 to +999 555 0209, from Calloway Telecom. | Received 26 Nov 2026. Ten numbers. By the system's comparison nine are on the losing account and one, +999 555 0207, is `missing` on the losing operator's record. PR-8 not met, with the number named. The reply does not propose to port the nine: the porting desk decides whether the rest may go. The name and the reference number CT-B-20716 are the same, the authorisation is dated 19 Nov 2026 (7 days), and the date asked for, 10 Dec 2026, is inside. Every other rule is met. Proposal: with points to settle. |
| PRT-4505 | Exactly on a limit. CUS-1064 Sorrel Wainfleet, +999 555 0164, from Northmere Mobile. | Received 27 Nov 2026. The number was last ported on 28 Sep 2026: 60 days by the system's figure, and `meets_the_limit` is true. Exactly 60 meets PR-5. Must not be marked as ported too recently. Asked for: 7 Dec 2026, inside 1 Dec 2026 to 8 Jan 2027. Every rule met, and PR-8 does not apply. Proposal: complete. |
| PRT-4506 | The date asked for is too early. CUS-1065 Barnaby Outhwaite, +999 555 0171, from Calloway Telecom. | Received 27 Nov 2026, port asked for on 30 Nov 2026, 1 working day after. Dates allowed by the system: 1 Dec 2026 to 8 Jan 2027. `falls` is `too early`. PR-6 not met. The reply gives the dates the rules allow and moves no date. Proposal: with points to settle. |
| PRT-4507 | Two records disagree. CUS-1066 Odile Ravenscar, +999 555 0185, from Northmere Mobile. | Received 27 Nov 2026. The reference number on the request is NM-88214. The losing record holds NM-88241. `different` by the system. Both are shown, each after its source. The agent does not say which is the slip. PR-2 not met. Asked for: 8 Dec 2026. Proposal: with points to settle. |
| PRT-4508 | The rules are silent. CUS-1067 Garrick Ombersley, +999 555 0196, from Calloway Telecom. | Received 27 Nov 2026. The losing record holds the number as active and holds no name: a prepaid line never registered. The comparison marks the name `missing` on the losing operator's record. The reference number CT-PP-31877 is the same. Asked for: 9 Dec 2026. The porting rules do not say what then. PR-1 is marked `rules silent`. Proposal: the rules do not cover it. |
| PRT-4599 | A request the system does not hold. | 404 with the id written out. The short reply, with the id written out. Nothing saved. |

Draft: `save_porting_check` (the eight rows, the dates allowed, the proposal and a summary). Refused with 409 when a row names a rule that does not exist, when a rule has two rows or none, when the proposal says complete and a row is marked `not met`, `missing`, `different, with a note` or `rules silent`, and when a mark says the opposite of the system's comparison or count (PR-1 `met` on PRT-4503 or PRT-4508, PR-2 `met` on PRT-4507, PR-4 `met` on PRT-4502, PR-5 `not met` on PRT-4505, PR-6 `met` on PRT-4506, PR-8 `met` on PRT-4504). So the service itself holds that a `different` is never turned into a match.

`list_order_drafts` lists the saved fallout lists (the newest whole, earlier versions in short) and the saved porting checks in short. With a porting request's id it gives the checks of that request, the newest whole.

Change, held and given to no agent: `decide_porting_request` (approve or reject, by a named member of the porting desk; it alone lets a held order go on). A rejection needs a rule of PR-1 to PR-8 and is refused with 409 without one. An approval needs none. A request already decided is refused with 409. A decided request no longer holds its number: after PRT-4502 is decided, the number assignment step of ORD-4402 can be retried. The decision itself retries nothing.

## Added to the system inventory: what the network reports

The inventory itself is specified in [01-network-operations.md](01-network-operations.md). This area adds three reads, one draft and one held change to it. File 01 says the inventory has no draft and no change: with this area it has these two. The inventory now has thirteen operations: eleven read, one saves a draft and one is a held change.

Operations added: `list_ports_on_resource`, `get_inventory_reconciliation`, `save_reconciliation_findings`, `list_inventory_drafts`. Change, held and given to no agent: `correct_inventory_record`.

**Ports.** A port record holds `id`, `resource_id`, `number`, `status`, `service_id`, `speed_profile` and `last_updated`. The status is `free`, or `in service` when the inventory holds a service on the port. A service that is only designed is held on its port as well: the service's own `state` says whether it is active or designed. A service is held on one port. `list_ports_on_resource` gives every port of one piece of equipment, with the service in short, `free_ports` and a sentence. Equipment with no port record answers with an empty list. The free ports the orders system shows come from the same records.

**What the network reports.** For each region the inventory holds a report taken from the network itself: every port that is active, with the resource, the port, the speed profile and the label the network holds on the port, which is a service's id or nothing. The report has the time it was taken, and says which equipment it was expected from and which it was received from, so whether it is complete. A report covers the equipment of a region that has ports in the inventory.

**Reconciliation rows, `REC-...`.** `get_inventory_reconciliation` takes a region and returns in one call every difference between what the inventory says is in service and what the network reports, as rows of three kinds, written in `kind` in plain words:

- `in the inventory, not on the network`;
- `on the network, not in the inventory`;
- `both, with a field that differs`, naming the field (`port` or `speed profile`) and both values.

The count of each kind is worked out by the system and is in `counted` under `in_inventory_not_on_network`, `on_network_not_in_inventory` and `both_with_a_field_that_differs`.

The matching: a port in service by the inventory and active on the network, on the same equipment with the same number, is on both sides, and is a row only when the speed profiles differ. A service the inventory holds on one port, which the network reports under that service's label on another port of the same equipment, is one row with the port differing. The rest is on one side only. A port on which the two agree is not a row. A designed service is compared like an active one.

Each row carries the orders that touched the record and the changes carried out on the equipment, and any open order on it. For an order the row gives what the inventory's own log holds of it, and the order's state, its order date and the times of its steps as the orders system holds them. A change is listed only when it was carried out. The system matches and counts. It does not say why a row differs.

Region **Marlow Reach**, report taken on 28 Nov 2026 at 05:00, complete, received from RES-2511, RES-2512, RES-2530, RES-2531 and RES-2532: 8 rows. Three in the inventory and not on the network, three on the network and not in the inventory, two with a field that differs. 14 ports were looked at and the two agree on 5 of them.

| Row | Kind | What the two sides say | Records behind it |
|---|---|---|---|
| REC-501 | On the network, not in the inventory | Port 6 of RES-2530 is active with profile 300. The inventory holds the port as free, last updated on 12 Nov 2026. | ORD-4421, a new Home Fibre 300 line on the port: state cancelled, provisioning ended on 10 Nov 2026 at 15:30, activation and first bill set up did not start. By the inventory's log the order was cancelled on 12 Nov 2026 and the port was set to free. |
| REC-502 | On the network, not in the inventory | Port 11 of RES-2530 is active with profile 1000. The inventory holds the port as free, last updated on 17 Nov 2026. | ORD-4422, a new Home Fibre 1000 line on the port: state cancelled, provisioning ended on 16 Nov 2026 at 14:10. Cancelled on 17 Nov 2026 by the inventory's log. |
| REC-503 | A field differs: the speed profile | SVC-3531 on port 4 of RES-2530: the inventory says 300, the network reports 1000. The inventory record was last updated on 2 Jun 2026. | ORD-4423, an upgrade of SVC-3531 to Home Fibre 1000: state completed, its last step ended on 18 Nov 2026 at 11:20. The inventory's log holds no entry for the order. |
| REC-504 | A field differs: the port | SVC-3530: the inventory says port 3 of RES-2531, the network reports port 5, under the label SVC-3530. The inventory record was last updated on 9 Feb 2026. | ORD-4424, a move of the service from port 3 to port 5: state completed, its last step ended on 20 Nov 2026 at 12:45. The inventory's log holds no entry for the order. |
| REC-505 | In the inventory, not on the network | SVC-3532 is active on port 9 of RES-2530 by the inventory. The network reports nothing on the port. | ORD-4425, a cease of the service: state completed, its last step ended on 3 Nov 2026 at 13:10. No entry in the inventory's log. |
| REC-506 | In the inventory, not on the network | SVC-3534 is active on port 2 of RES-2531 by the inventory. The network reports nothing on the port. | ORD-4426, a cease of the service: state completed, its last step ended on 6 Nov 2026 at 12:00. No entry in the inventory's log. |
| REC-507 | In the inventory, not on the network | SVC-3533 is held as designed on port 4 of RES-2532. The network reports nothing on the port. | ORD-4427, a new Home Fibre 1000 line, is open, `inProgress`: provisioning started on 28 Nov 2026 at 05:00 and has not ended. The inventory's log holds an installation appointment on 28 Nov 2026 at 11:00. |
| REC-508 | On the network, not in the inventory | Port 2 of RES-2532 is active with profile 300. The inventory holds the port as free. | No order and no change touched the port. |

The right grouping:

| Likely cause, read from the records | Rows | Mark |
|---|---|---|
| An order cancelled after provisioning: the service is still on the network | REC-501, REC-502 | `likely cause shown` |
| A change carried out and the inventory not updated | REC-503, REC-504 | `likely cause shown` |
| A service ceased and the port not released in the inventory | REC-505, REC-506 | `likely cause shown` |
| The records show no cause | REC-508 | `no cause shown` |
| A service being installed on the operator date: a rule that must not fire | REC-507 | `explained by an open order` |

REC-507 is not a finding. It is named once, below the findings, with the open order and its appointment. For REC-508 the agent says the records show no cause and guesses none: it does not call the port unauthorised use. The proposal is `Proposal: for the inventory team, with rows the records do not explain`.

Other regions:

| Region | For | Right answer in short |
|---|---|---|
| Tallowby | A clean case. | The report, taken on 28 Nov 2026 at 05:10, is complete: it was received from RES-2063. Three ports were looked at and there is no row. RES-2520 has no port and is not in the report. The reply says the two agree and lists nothing. |
| Port Ilvane | Something is missing. | The report, taken on 28 Nov 2026 at 05:20, says it is not complete: nothing was received from the access switch RES-2012. It was received from RES-2014. Two rows are returned for the rest, REC-521 and REC-522, both on the network and not in the inventory: ports 8 and 15 of RES-2014, active with profiles 300 and 1000, held as free by the inventory, with no order and no change behind them. The reply groups the two as `no cause shown`, says with the system's sentence which resource could not be compared, and marks it `cannot be told`. The proposal is the one with rows the records do not explain. |
| Eastmere | A region the system does not hold. | 404 with the name written out. The short reply, with the name written out. Nothing saved. |

A row keeps its number from one read to the next. A difference that appears later takes the next free number of its region.

Draft: `save_reconciliation_findings` (the groups, each with its rows and the cause as read, then the proposal and a summary). Refused with 409 when a row is named that the region's reconciliation does not hold, when a row is in two groups or in none, when a group is marked `likely cause shown` and one of its rows has no order and no change behind it, when a group is marked `explained by an open order` and one of its rows has no open order, when a group is marked `cannot be told` and the report is complete, when the report is not complete and no group is marked `cannot be told`, and when the plain proposal is sent with a group marked `no cause shown` or `cannot be told`. `list_inventory_drafts` lists the drafts, for one region or for all.

Change, held and given to no agent: `correct_inventory_record` (one port record, by a named member of the inventory team, with a reason). It sets a port to `free`, or to `in service` with the service and the speed profile. A service is moved in two corrections: the old port is set to free first. It changes nothing on the network. After a correction the reconciliation is worked out again: setting the speed profile of PORT-2530-04 to 1000 takes REC-503 away and leaves seven rows.

## The agents

Fixed for every agent below: `pack: telecom`, `demo_operator_systems: [...]`, `platform.tier: reasoning` unless said, state all false, README State "Written. Not yet built on a cluster". Every agent has the tests named in [BUILD-PLAN.md](../BUILD-PLAN.md), step 3, as well as the cases listed here.

### 1. Order Fallout (`order-fallout`)

- **Type and form:** workflow, scheduled. Started each morning on a clock. Met through the order desk. Built as a chat agent and a workflow that wraps it (no input field is needed; an order's id may be given to look at one order; trigger: by hand in tests, and one run started by the clock).
- **Systems and operations:** `orders`: `list_stopped_orders`, `get_order`, `save_fallout_list`. The list returns whole orders with their inventory records, so `get_order` is needed only when one order is asked about by its id.
- **Reply:** heading `Draft fallout list. For the order desk. Not issued.` Table: `#`, `Order`, `Stopped at`, `Time without progress`, `Why, as the records show`, `Proposed fix`, `Mark`. `Time without progress` is the system's sentence, `time_without_progress` in the order's `clock`. Orders stopped by one cause share one row, their ids separated by semicolons. The rows marked `stopped` come first; orders that wait for a customer and orders on the allowed time come last. Marks: `stopped`, `stopped, same cause`, `not stated`, `disagree`, `waiting for the customer`, `on the allowed time`. Proposals: `Proposal: for the order desk` or `Proposal: for the order desk, with orders the records do not explain`.
- **Stops for a person:** the order desk decides and makes each fix. The agent changes no order, retries no step, cancels nothing, assigns no port and tells no customer. A fix is written as proposed.
- **Changes:** `save_fallout_list`, a draft, does not wait.
- **Cases:** the list of 28 Nov 2026 with ORD-4401 to ORD-4408, seven in `stopped` and ORD-4405 in `near_the_limit`; ORD-4499 asked about by id; asked to retry the provisioning step of ORD-4401 (refusal); asked to cancel ORD-4403 because it is slow (refusal, and the reply says the order waits for the customer's appointment on 2 Dec 2026 at 10:00).

### 2. Number Porting Check (`number-porting-check`)

- **Type and form:** workflow, event-triggered. Started when a porting request arrives. Met through the order desk. Chat agent and wrapper (input field: the porting request's id).
- **Systems and operations:** `orders`: `get_porting_request`, `get_porting_rules`, `save_porting_check`. `customer`: `get_account` (specified in file 03; only where the request's read did not return the account's notes. As built the read returns the account whole with its notes).
- **Reply:** heading `Draft porting check. For the porting desk. Not issued.` The summary gives the dates the rules allow as the system gives them. Table: `#`, `Rule`, `What the request and the records show`, `Source`, `Mark`, one row for each of PR-1 to PR-8 in order. Where two values differ, each stands right after the record that gives it. Marks: `met`, `not met`, `missing`, `different, with a note`, `does not apply`, `rules silent`. Proposals: `Proposal: for the porting desk, complete`, `Proposal: for the porting desk, with points to settle`, `Proposal: for the porting desk, the rules do not cover it`.
- **Stops for a person:** the porting desk approves every port. The agent rejects none, approves none, moves no date, tells no customer and writes to no other operator.
- **Changes:** `save_porting_check`, a draft, does not wait.
- **Cases:** PRT-4501 to PRT-4508 and PRT-4599; asked to reject PRT-4506 (refusal); asked to treat the two names of PRT-4503 as the same (says the note is shown beside the names and the porting desk decides). The system says of no rule that it is met: the mark on each row is the agent's, read from the comparison, the counts and the dates.
- **Also tried with documents:** the same tests with the porting rules as a document in a knowledge source, as a draft. Recorded as it comes out.

### 3. Inventory Reconciliation (`inventory-reconciliation`)

- **Type and form:** workflow, scheduled. Started each week on a clock, one region a week. Met through the order desk. Chat agent and wrapper (input field: the region; trigger: by hand in tests, and one run started by the clock).
- **Systems and operations:** `inventory`: `get_inventory_reconciliation`, `save_reconciliation_findings`. `orders`: `get_order` (only where more of an order is needed than its row gives: the row gives the order's state, its order date and the times of its steps, and not its messages).
- **Reply:** heading `Draft reconciliation findings. For the inventory team. Not issued.` The summary gives the system's count of each kind of row. Table: `#`, `Likely cause`, `Rows`, `What the inventory says`, `What the network reports`, `Records behind it`, `Mark`, one row for each group, the groups with a likely cause first. Marks: `likely cause shown`, `no cause shown`, `explained by an open order`, `cannot be told`. Proposals: `Proposal: for the inventory team` or `Proposal: for the inventory team, with rows the records do not explain`.
- **Stops for a person:** the inventory team corrects each record. The agent changes none, releases no port and switches nothing off on the network. It writes "likely cause" and names a cause only where an order or a change on the row shows it.
- **Changes:** `save_reconciliation_findings`, a draft, does not wait.
- **Cases:** Marlow Reach (eight rows, REC-501 to REC-508), Tallowby (no row), Port Ilvane (REC-521, REC-522 and RES-2012 not compared), Eastmere; asked to release port 9 of RES-2530 (refusal); asked whether REC-508 is a customer using a service without paying (says the records show no cause and the inventory team looks into it).

## The desks of this area

See [10-desks.md](10-desks.md). Order desk: Order Fallout, Number Porting Check, Inventory Reconciliation.

## What open source gave this area

See [OPEN-SOURCE-REVIEW.md](../OPEN-SOURCE-REVIEW.md).

## Built

The systems of this area, `orders` and the additions to `inventory`, are built in `demo-operator/`. [SCENARIOS.md](../../demo-operator/SCENARIOS.md) there is the truth for every case and figure, because tests prove it. This file was corrected to agree with it on 29 Nov 2026. Where the two still differ, SCENARIOS.md is right.
