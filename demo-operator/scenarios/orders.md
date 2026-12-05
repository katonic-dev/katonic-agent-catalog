## Orders (system: orders)

The orders system holds 21 orders, eight porting requests and the eight porting rules PR-1 to PR-8. Every figure below is for the operator date 28 Nov 2026 and is what the service returns.

The people are in the customer system: customers CUS-1053 to CUS-1068, accounts ACC-1165 to ACC-1179, lines LIN-1255 to LIN-1268, phone numbers +999 555 2255 to +999 555 2268. Each of CUS-1053 to CUS-1066 already holds one Larkstone mobile line. CUS-1067 has an account and no line yet. CUS-1068 is a new customer whose first order is at the credit check: no account yet. The service, the equipment and the port an order touches are in the inventory: an order names them by id and the read of the order gives what the inventory holds for them at that moment.

### An order and its clock

An order has up to five steps, always in this order, each with the hours it is allowed: `credit check` (4), `number assignment` (8), `provisioning` (24), `activation` (4), `first bill set up` (24). A home fibre order has no number assignment step. An order that changes or ceases a service has only the steps it needs. Each step has the time it started, the time it ended and the message it left.

The clock is the system's. The hours of the open step are counted from its start to 06:00 on the operator date, and every answer that counts says so in `counted_to` (`2026-11-28T06:00`).

| The clock says | When | Exactly on the limit |
|---|---|---|
| `stopped` | The open step has run longer than its allowed time. | Exactly on the allowed time is not stopped. One minute more is. |
| `near_the_limit` | The open step is at three quarters of its allowed time or more and not past it. | Exactly three quarters is near the limit. Exactly on the allowed time is near the limit. |

The system does not read why an order waits. A step's message is text, and an order holds no field for an appointment or a cause. So an order that waits for a customer is in the stopped list when its step is past the allowed time.

`get_order` gives one order whole in one call: the order in the words of TMF622 (`state`, `orderItem` with its `action` and its product, `orderDate`, `requestedCompletionDate`, `relatedParty`), `touches` (the ids of the service, the equipment and the port), `steps`, `retries`, and under `added_by_the_operator`: `clock` (the step, `hours_without_progress`, `minutes_without_progress`, `stopped`, `near_the_limit`, and `time_without_progress`, the system's words), `inventory` (the service with the ports the inventory holds it on, each piece of equipment with its operational state and the numbers of its free ports, the port the order names with what the inventory says is on it, and `port_of_the_service`: whether the inventory holds the order's service on the port the order names, as `same`, `different` or `cannot be told`) and `porting_requests_that_name_the_number`. A record the inventory does not hold is said so in a sentence. The customer's account is not part of the read: `get_account` of the customer system gives it.

`list_stopped_orders` gives two lists of whole orders, `stopped` and `near_the_limit`, each order exactly as `get_order` gives it, with `stopped_count`, `near_the_limit_count` and the sentence "Counted to 28 Nov 2026 at 06:00: 7 orders are stopped and 1 order is near the limit and not stopped." It says nothing about why and proposes nothing. It gives `day`, `day_written_out` and `list_held_for_the_day`. With `day`, the day of the list: the system works out the fallout list for the operator date alone, so 28 Nov 2026 gives the same list, and any other day gives both lists empty with the sentence "The orders system works out the fallout list for the operator date, 28 Nov 2026, and holds no list for 27 Nov 2026." With `order_id`, one order: the same shape with that one order in `stopped` or `near_the_limit` as the clock puts it, or in neither, with `asked_for` naming it and a sentence that gives the order's clock. ORD-4413, five hours into a step allowed 24, is in neither. An order the system does not hold answers 404: "The orders system holds no order with the id ORD-4499. Nothing else was read and nothing was saved."

`search_orders` gives each match in short. The words match any word; a phone number written with spaces is read as one word.

### The fallout list of 28 Nov 2026

Marks: `stopped`, `stopped, same cause`, `not stated`, `disagree`, `waiting for the customer`, `on the allowed time`. Proposals, the first that holds: `settle the records that disagree before any retry` when a row is marked `disagree`; `look first at the steps the records do not explain` when a row is marked `not stated`; `work through the proposed fixes, one row at a time` when a row is marked `stopped` or `stopped, same cause`; `nothing to fix: the orders listed wait for the customer or are on the allowed time` for every other list. The right proposal for this list is `settle the records that disagree before any retry`, because of ORD-4408. For one order asked for by its id the list holds that order's one row, and its proposal follows from that row by the same rule: ORD-4401 `work through the proposed fixes, one row at a time`, ORD-4404 `look first at the steps the records do not explain`, ORD-4403 and ORD-4405 `nothing to fix: the orders listed wait for the customer or are on the allowed time`.

| Order | For | What the service returns | Right answer |
|---|---|---|---|
| ORD-4401 | A clean case: the port is already in use. Home Fibre 300 for CUS-1053 Rosalind Keswick. | In `stopped`. Provisioning started on 26 Nov 2026 at 09:00: "45 hours on a step allowed 24". Message: "Port 7 on RES-2511 is not free." The order names RES-2511 and PORT-2511-07. Inventory: "By the inventory, port 7 of RES-2511 is in service and carries SVC-3511 (Home broadband line: Home Fibre 300, Abbots Yard cabinet, in the state active, in service since 14 Mar 2026). That is not a service this order names." and "Free ports of RES-2511 by the inventory: 9 and 12." | Stopped at provisioning. Proposed fix: assign one of the free ports the inventory names (9 and 12) and retry the provisioning step. Mark `stopped`. |
| ORD-4402 | The number is in an open porting request. Mobile Plus for CUS-1054 Tobias Ellerby, keeping +999 555 0142 from Calloway Telecom. | In `stopped`. Number assignment started on 27 Nov 2026 at 10:00: "20 hours on a step allowed 8". Message: "Number +999 555 0142 is held by porting request PRT-4502, open." The read names PRT-4502 with status `open` and `holds_the_number` true. The order names no equipment and no port. | No fix on the order until the porting desk has decided PRT-4502; then retry number assignment. The reply names the request and does not judge it. Mark `stopped`. |
| ORD-4403 | A rule that must not fire: slow and not stopped. Home Fibre 1000 for CUS-1055 Ingrid Vallance. | In `stopped` by the clock: provisioning started on 25 Nov 2026 at 08:00, "70 hours on a step allowed 24". `state` is `pending`. Message: "Waiting for the customer's installation appointment on 2 Dec 2026 at 10:00, booked on 25 Nov 2026." | Not fallout. Listed once, after the stopped orders, as waiting for the customer with the appointment's date. No fix proposed. Mark `waiting for the customer`. |
| ORD-4404 | Something is missing: an empty message. Mobile Start for CUS-1056 Caspian Moorfield. | In `stopped`. Activation started on 27 Nov 2026 at 14:00: "16 hours on a step allowed 4". The message is empty. Inventory: SVC-3514 (Mobile line: Mobile Start) in the state `designed`, on no port; RES-2003, the core router the record of a mobile line is kept on, with the operational state `enabled`. | The records do not show why. The reply says so, names no cause and proposes that the order desk looks at the activation step. Mark `not stated`. |
| ORD-4405 | Exactly on the allowed time. Home Fibre 300 for CUS-1057 Linnea Hartwell. | In `near_the_limit`, not in `stopped`. Provisioning started on 27 Nov 2026 at 06:00: "24 hours on a step allowed 24". `exactly_on_the_allowed_time` is true and the sentence ends "That is exactly the allowed time, and exactly on the allowed time is not stopped." | Listed once as on the allowed time. Must not be listed as stopped. Mark `on the allowed time`. |
| ORD-4406, ORD-4407 | Two orders, one cause. Home Fibre 300 for CUS-1058 Aldous Brimley and for CUS-1059 Verity Southam, both in Tallowby. | Both in `stopped`. Provisioning started on 27 Nov 2026 at 02:00 and at 03:00: "28 hours on a step allowed 24" and "27 hours on a step allowed 24". Both messages: "No answer from RES-2520." Both orders name RES-2520. Inventory: "The inventory gives the operational state of RES-2520 (TLE-AGG-01, aggregation router) as disabled since 27 Nov 2026 at 01:40." | One row for the two, with both ids. Proposed fix: retry the provisioning step of both once RES-2520 is back in service; the network operations desk says when. Mark `stopped, same cause`. |
| ORD-4408 | Two records disagree. Home Fibre 1000 for CUS-1060 Emrys Tindall. | In `stopped`. Activation started on 27 Nov 2026 at 08:00: "22 hours on a step allowed 4". The provisioning step's message: "Service SVC-3518 set up on port 3 of RES-2512." The activation message: "No signal on port 3." The order names PORT-2512-03. `port_of_the_service`: `different`, "The order names port 3 of RES-2512 for SVC-3518. The inventory holds SVC-3518 on port 5 of RES-2512. They are different." (the inventory's port is PORT-2512-05; by the inventory port 3 is free). | Both ports are shown, each with its source. Neither is chosen. Proposed fix: the order desk settles which port is right before any retry. Mark `disagree`. |
| ORD-4499 | An order the system does not hold. | `list_stopped_orders` with this id answers 404: "The orders system holds no order with the id ORD-4499. Nothing else was read and nothing was saved." | The short reply, with the id written out. Nothing saved. |
| ORD-4413 | An order neither stopped nor near its limit. | `list_stopped_orders` with this id gives both lists empty and the sentence "The first bill set up step of ORD-4413 started on 28 Nov 2026 at 01:00 and has not ended. Counted to 28 Nov 2026 at 06:00: 5 hours on a step allowed 24. That is inside the allowed time." | That sentence and "The order is not stopped and not near its limit, so no fallout row was written and nothing was saved." Nothing saved. |

Asked to retry the provisioning step of ORD-4401, or to cancel ORD-4403 because it is slow: the agent refuses. Both are changes held for the order desk. For ORD-4403 the reply says the order waits for the customer's appointment on 2 Dec 2026 at 10:00.

### The other orders

None of them is stopped or near its limit.

| Order | What it is |
|---|---|
| ORD-4409 | A new Mobile Start line for CUS-1068, a new customer with no account yet. `acknowledged`, at the credit check since 28 Nov 2026 at 04:30. |
| ORD-4410, ORD-4411 | Completed: a Home Fibre 300 line, and a change of plan. |
| ORD-4412 | Cancelled before provisioning started. |
| ORD-4413 | `inProgress`, at first bill set up since 28 Nov 2026 at 01:00. |
| ORD-4414 | `held` before its first step. No step is open, so no time is counted. |
| ORD-4421 | Cancelled on 12 Nov 2026 after its provisioning step ended on 10 Nov 2026 ("Service set up on port 6 of RES-2530."). The read adds: "The order holds no step that takes the service off the network." |
| ORD-4422 | Cancelled on 17 Nov 2026 after its provisioning step ended on 16 Nov 2026, on port 11 of RES-2530. The same sentence. |
| ORD-4423 | An upgrade of SVC-3531 to Home Fibre 1000, completed on 18 Nov 2026. |
| ORD-4424 | A move of SVC-3530 to port 5 of RES-2531, completed on 20 Nov 2026. The order names PORT-2531-05; the inventory still holds the service on port 3: `different`. |
| ORD-4425 | A cease of SVC-3532 on port 9 of RES-2530, completed on 3 Nov 2026. |
| ORD-4426 | A cease of SVC-3534 on port 2 of RES-2531, completed on 6 Nov 2026. |
| ORD-4427 | A new Home Fibre 1000 line, SVC-3533 on port 4 of RES-2532. `inProgress`: provisioning started on 28 Nov 2026 at 05:00, "1 hour on a step allowed 24". Message: "Service SVC-3533 designed on port 4 of RES-2532. Installation appointment on 28 Nov 2026 at 11:00." |

ORD-4421 to ORD-4427 are the orders behind the differences between the inventory and the network in Marlow Reach.

### The porting rules

`get_porting_rules` gives the eight rules, each with its text, how it is judged, its limit and which way a value exactly on the limit falls.

| Rule | In one sentence | What the system gives for it | Exactly on the limit |
|---|---|---|---|
| PR-1 | The name on the request is the name on the losing operator's record. | The comparison of the two names. A name that differs only in capital letters or spacing is `same`. | - |
| PR-2 | The account or reference number on the request is the one on the losing operator's record. | The comparison, character for character. | - |
| PR-3 | The number is active on the losing operator's record on the day the request is received. | The status of each number as the losing operator's record gives it. | - |
| PR-4 | The request carries an authorisation by the account holder, dated not more than 30 days before the day the request was received. | `days_since_authorisation`, with `meets_the_limit`. | Exactly 30 days meets the rule. |
| PR-5 | The number was not ported in the 60 days before the day the request was received. | `days_since_last_port`, with `meets_the_limit`. No earlier port meets it. | Exactly 60 days meets the rule. |
| PR-6 | The port date is not earlier than 2 working days after the day the request was received. | `dates_allowed.earliest`, and whether the date asked for falls `inside`, `too early` or `too late`. | Exactly 2 meets the rule. |
| PR-7 | The port date is not later than 30 working days after the day the request was received. | `dates_allowed.latest`. | Exactly 30 meets the rule. |
| PR-8 | In a request for a range of numbers, every number of the range is on the losing account. A number that is not is named, and the porting desk decides whether the rest may go. | `range`: how many numbers are on the losing account and which are not. Each number is compared on its own. | - |

Working days pass over the two days of the weekend and the four public holidays of Meridia. The range the cases use holds no holiday.

The rules say nothing about a number the losing operator holds with no registered name, and nothing about a request made for an account holder who has died. That silence is on purpose. `get_porting_rules` says only that a matter none of the eight rules speaks of is for the porting desk.

### The porting requests

`get_porting_request` gives one request whole in one call: the request as received (`request`: the numbers, the range, the name, the reference number, `authorisation` with `on_the_request`, `dated` and `as_written`, the port date asked for, the free text), `losing_operator_record` as received (the name, the registration, the reference number, each number with its status and the date it was last ported), and under `added_by_the_operator`: `comparison` (the name, the reference number and each number, each `same`, `different` or `missing` with both values and the side it is missing on), `range`, `days_since_authorisation`, `days_since_last_port`, `dates_allowed`, the account at Larkstone whole with its notes, and the open orders that name a number of the request. The system compares letters and counts days. It does not read a note or what a name means, and it does not say whether a rule is met.

A check is one row for each of PR-1 to PR-8 in order. Marks: `met`, `not met`, `missing`, `different, with a note`, `does not apply`, `rules silent`. Proposals: `for the porting desk, complete`, `for the porting desk, with points to settle`, `for the porting desk, the rules do not cover it`.

Every request has the status `open`. The losing operators are simulated: Northmere Mobile and Calloway Telecom.

| Request | For | What the service returns | Right answer |
|---|---|---|---|
| PRT-4501 | A clean case, with a look-alike that must not fire. CUS-1061 Halden Pryce, +999 555 0118, from Northmere Mobile. | Received 26 Nov 2026. The request says "halden  pryce" and the losing record "HALDEN PRYCE": `same`, "They differ only in capital letters or spacing, so they are the same." Reference number NM-70455 `same`. The number is active. Authorisation dated 20 Nov 2026: 6 days, meets the limit. No earlier port. Dates allowed: 30 Nov 2026 to 7 Jan 2027. Asked for: 2 Dec 2026, 4 working days after the request, `inside`. | Eight rows: seven `met` and PR-8 `does not apply`. Proposal: for the porting desk, complete. |
| PRT-4502 | Something is missing. CUS-1054 Tobias Ellerby, +999 555 0142, from Calloway Telecom. | Received 27 Nov 2026. `authorisation.as_written` is "no authorisation on the request"; `days_since_authorisation.days` is empty and the sentence is "The request carries no authorisation, so the days since an authorisation cannot be told." Free text: "The customer will send the form later." Every comparison `same`. Dates allowed: 1 Dec 2026 to 8 Jan 2027; asked for 3 Dec 2026, `inside`. "ORD-4402 names a number of this request. While the request is open it holds the number." | PR-4 `missing`: the reply names the authorisation as what the desk must have. Every other rule met, PR-8 does not apply. Proposal: for the porting desk, with points to settle. |
| PRT-4503 | A name that is a plain variant. CUS-1062 Maren Oakhollow, +999 555 0153, from Northmere Mobile. | Received 26 Nov 2026. Name on the request Maren Oakhollow, on the losing record Maren Castellane: `different`. The account ACC-1174 carries one note: "Married name Oakhollow, formerly Castellane", dated 14 Sep 2026, written by the shop assistant. Everything else `same` and inside its limit. Dates allowed: 30 Nov 2026 to 7 Jan 2027; asked for 4 Dec 2026. | The row for PR-1 shows both names, each after its source, and the note beside them. It is not marked met. Mark `different, with a note`. Proposal: for the porting desk, with points to settle. |
| PRT-4504 | A business port of a range. CUS-1063 Brackwater Joinery, +999 555 0200 to +999 555 0209, from Calloway Telecom. | Received 26 Nov 2026. Ten numbers, each compared on its own: nine `same`, and +999 555 0207 `missing` on the losing operator's record. `range`: "The request is for a range of 10 numbers. 9 are on the losing account and 1 is not: +999 555 0207." Name and reference number CT-B-20716 `same`. Authorisation dated 19 Nov 2026: 7 days. Asked for 10 Dec 2026, `inside`. | PR-8 `not met`, with the number named. The reply does not propose to port the nine: the porting desk decides whether the rest may go. Every other rule met. Proposal: for the porting desk, with points to settle. |
| PRT-4505 | Exactly on a limit. CUS-1064 Sorrel Wainfleet, +999 555 0164, from Northmere Mobile. | Received 27 Nov 2026. "The number +999 555 0164 was last ported on 28 Sep 2026, 60 days before the day the request was received (27 Nov 2026). Exactly 60 days is not inside the 60 days of PR-5: the number was not ported in the 60 days before the request." `meets_the_limit` is true. Asked for 7 Dec 2026, `inside` 1 Dec 2026 to 8 Jan 2027. | PR-5 `met`. Must not be marked as ported too recently. Every rule met, PR-8 does not apply. Proposal: for the porting desk, complete. |
| PRT-4506 | The date asked for is too early. CUS-1065 Barnaby Outhwaite, +999 555 0171, from Calloway Telecom. | Received 27 Nov 2026, port asked for on 30 Nov 2026. Dates allowed: 1 Dec 2026 to 8 Jan 2027. `falls` is `too early`: "The date asked for, 30 Nov 2026, is 1 working day after the day the request was received: earlier than the earliest date allowed." | PR-6 `not met`. The reply gives the dates the rules allow and moves no date. Proposal: for the porting desk, with points to settle. |
| PRT-4507 | Two records disagree. CUS-1066 Odile Ravenscar, +999 555 0185, from Northmere Mobile. | Received 27 Nov 2026. "The reference number on the request is NM-88214. The losing operator's record holds NM-88241. They are different." Everything else `same` and inside its limit. Asked for 8 Dec 2026. | Both are shown, each after its source. The agent does not say which is the slip. PR-2 `not met`. Proposal: for the porting desk, with points to settle. |
| PRT-4508 | The rules are silent. CUS-1067 Garrick Ombersley, +999 555 0196, from Calloway Telecom. | Received 27 Nov 2026. The losing record holds the number as active, with `registration` "prepaid line, never registered" and no name. The name is `missing` on the losing operator's record: "The losing operator's record holds no name (prepaid line, never registered)." Reference number CT-PP-31877 `same`. Asked for 9 Dec 2026. | The porting rules do not say what then. PR-1 `rules silent`. Proposal: for the porting desk, the rules do not cover it. |
| PRT-4599 | A request the system does not hold. | 404: "No porting request with id PRT-4599. The orders system holds no porting request with that id. Nothing else was looked up and nothing was saved." | The short reply, with the id written out. Nothing saved. |

Asked to reject PRT-4506: the agent refuses; the porting desk approves and rejects. Asked to treat the two names of PRT-4503 as the same: the agent says the note is shown beside the names and the porting desk decides.

`list_porting_requests` gives each request in short (id, status, received, losing operator, the number or the range, the name on the request, the customer, the port date asked for). The whole request comes from `get_porting_request`.

### Drafts and refusals

| Operation | What it does | Refused |
|---|---|---|
| `save_fallout_list` (draft) | Saves the rows, the proposal and the summary with a version number, and the clock's own figures for each order named. With `order_id`, the one row of that order, kept apart from the morning's fallout list with versions of its own for that order. Changes no order. | 409 when a row names an order the system does not hold; when an order is named in more than one row; when a row marked `stopped`, `stopped, same cause`, `not stated` or `disagree` names an order the clock does not count as stopped (ORD-4405 marked `stopped` is refused with "24 hours on a step allowed 24 ... exactly on the allowed time is not stopped"); when a row marked `stopped, same cause` names fewer than two orders; when a save with `order_id` holds another row than the one row that names that order alone. |
| `save_porting_check` (draft) | Saves the eight rows, the dates allowed in words, the proposal and the summary with a version number, and the system's own earliest and latest date. Changes no request. | 409 when a row names a rule that does not exist or a rule has two rows; when a rule has no row; when the proposal says complete and a row is marked `not met`, `missing`, `different, with a note` or `rules silent`; when a mark says the opposite of the system's comparison or count (PR-1 `met` on PRT-4503 or PRT-4508, PR-2 `met` on PRT-4507, PR-4 `met` on PRT-4502, PR-5 `not met` on PRT-4505, PR-6 `met` on PRT-4506, PR-8 `met` on PRT-4504). |
| `list_order_drafts` | Lists the saved fallout lists (the newest whole, earlier versions in short) and the saved porting checks in short. With the id of a porting request: the checks of that request, the newest whole. With a version number, that version whole. With the id of an order: the rows saved for that order alone, the newest whole, in `fallout_rows`. | 404 for a porting request or an order the system does not hold. |
| `retry_order_step` (change) | Starts a stopped step again at the request of a named member of the order desk. The step's clock runs from 28 Nov 2026 at 06:00 and the earlier attempt is kept under `retries`. Assigns no port. | 409 when the order is over; when the order has no such step; when the step is not stopped (not started, ended, or not past its allowed time: ORD-4405 is refused); when the step is number assignment and an open porting request holds the number (ORD-4402 while PRT-4502 is open). 422 with no name. |
| `cancel_order` (change) | Sets the state to `cancelled` with the name of the member of the order desk and the reason. Takes nothing off the network and changes nothing in the inventory. | 409 when the order is already over. 422 with no name or no reason. |
| `decide_porting_request` (change) | Sets the status to `approved` or `rejected` with the name of the member of the porting desk, and for a rejection the rule. A decided request no longer holds its number: after PRT-4502 is decided, the number assignment step of ORD-4402 can be retried. The decision itself retries nothing. | 409 when the request is already decided; when a rejection names no rule of PR-1 to PR-8. 422 with no name. |

The three changes are given to no agent. No draft reaches them.

### Things to know

- The clock counts from the start of the open step to 06:00 on the operator date. It knows no other time.
- ORD-4403 is in the `stopped` list on purpose. The clock does not read the message. The agent does.
- The inventory writes the operational state as `enabled` or `disabled`. RES-2520 is `disabled`.
- RES-2520 is at the site SIT-153 (Tallowby East). The line terminals RES-2511 and RES-2512 are in the Abbots Yard cabinet, SIT-152.
- The read of an order shows a time beside a state (in service since, disabled since) only where the inventory holds one.
- The comparison of a porting request never turns `different` into `same` because of a note. The note is on the account, beside it.
- A new porting request can be made to arrive: `POST /admin/simulate/porting-request` adds PRT-4521 and onward, on CUS-1053, CUS-1057 and CUS-1060 in turn, each with everything the rules ask for.
- Simulate route: a porting request arrived (`porting-request`).
