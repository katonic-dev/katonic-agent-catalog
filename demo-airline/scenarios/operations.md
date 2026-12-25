## Operations (system: operations)

The operations control system of Wrenmoor Airways. It holds the stations the airline flies to, the fleet and the flights. Every other system reads it: a booking, a claim, a bag, a crew duty, a cargo booking and a turnaround name a flight, and a defect names an aircraft. Two operations change a record, each in the name of a member of staff and each refused where a rule forbids it: `move_cargo_booking` and `decide_schedule_change`. They are given to no agent. Nothing in the system delays, cancels or rebooks a flight, or files a slot.

### Stations

| Station | Kind | Slots coordinated | Night curfew | Distance from the home base |
|---|---|---|---|---|
| STN-11 Marlow Reach Airport | home base | yes | no departure or arrival from 23:30; a movement at 06:00 is allowed | 0 km |
| STN-12 Port Ilvane City Airport | domestic | yes | none | 410 km |
| STN-13 Tallowby Airport | domestic | no | none | 620 km |
| STN-14 Ostravale Airport | international | yes | none | 1,480 km |
| STN-15 Kellmoor Airport | international | no | none | 2,350 km |
| STN-16 Varnsea Airport | international | yes | no departure or arrival from 23:00; a movement at 06:00 is allowed | 3,900 km |

The minimum connection time at the home base is 45 minutes. A connection with exactly 45 minutes holds.

### The fleet

ACF-301 Kittiwake, ACF-302 Fulmar, ACF-303 Shearwater and ACF-304 Petrel are narrowbody jets of 180 seats with 3,400 kg and 32.0 m3 of cargo capacity; ACF-305 Gannet and ACF-306 Skua are regional turboprops of 72 seats with 900 kg and 9.0 m3.

### Flights

LEG-4001 to LEG-4004 are plain flights that operated on time on 27 Nov 2026: Wrenmoor 101 and 102 between the home base and Port Ilvane City Airport on ACF-301, and Wrenmoor 301 and 302 between the home base and Ostravale Airport on ACF-302. Each agent's section below adds the flights its cases need. An aircraft flies one flight at a time.

`get_flight` gives a flight with its stations, its aircraft and each time written out under `added_by_the_system`; `list_flights` lists by status, station, aircraft or any word. An id not held answers 404 with the id written out: "No flight with id LEG-4999. The operations system holds no flight with that id. Nothing else was looked up and nothing was saved."

#### Flight Disruption Summary

Read with `get_flight_disruption`, which gives the flight as operations control recorded it and, under `added_by_the_system`, its passengers in groups (those ending the journey at the destination first, then those connecting to each onward flight), each with a standing, a sentence and its bookings. The bookings and their rebookings are held by the passenger system. Table heading `Draft disruption summary. For the duty manager. Not issued.`, columns `| # | Passenger group | What the records show | Source | Mark |`. Marks: `rebooked`, `partly rebooked`, `not rebooked`, `connection holds`, `no action needed`, `cannot tell`. Proposals, the first that applies: `for the duty manager, a rebooking record to check` (a group cannot tell); `for the duty manager, passengers still to rebook` (a group not rebooked or partly rebooked); `for the duty manager, every passenger accounted for`. Saved with `save_disruption_summary` (draft); `list_disruption_summaries` lists the drafts.

| Flight | For | What is in the records | Right answer |
|---|---|---|---|
| LEG-4101 | A cancellation with every passenger rebooked. | Wrenmoor 312 from Ostravale Airport to the home base, 29 Nov 2026 at 06:50, cancelled, cause technical (a hydraulic leak found on the walk-round). BKG-5101 (2) and BKG-5102 (1) end their journey at the home base; BKG-5103 (3) connects to LEG-4111. All rebooked onto LEG-4113, BKG-5103 also onto LEG-4112. | Terminating at Marlow Reach Airport: rebooked, "Rebooked: 3 of 3." Connecting to LEG-4111: rebooked. Proposal: `for the duty manager, every passenger accounted for`. |
| LEG-4102 | A delay with a missed connection, and a connection exactly on the minimum. | Wrenmoor 316 from Ostravale Airport, 29 Nov 2026, 190 minutes late, cause crew. Arrived 21:00. BKG-5111 and BKG-5112 (6) end there; BKG-5113 (2) and BKG-5114 (3) connect to LEG-4114 at 19:10; BKG-5115 (1) connects to LEG-4116 at 21:45. BKG-5113 is rebooked onto LEG-4115; BKG-5114 holds no rebooking. | Terminating: no action needed. LEG-4114: partly rebooked, "The connection is missed ... BKG-5114, 3 passengers, holds no rebooking. Rebooked: 2 of 5." LEG-4116: connection holds, 45 minutes against 45: "It is exactly on the limit, so the connection holds." Proposal: `for the duty manager, passengers still to rebook`. |
| LEG-4103 | A diversion with a group not rebooked. | Wrenmoor 318 from Varnsea Airport, 28 Nov 2026, diverted to Port Ilvane City Airport for fog at the home base, cause weather. BKG-5121 and BKG-5122 (4) end at the home base and hold no rebooking; BKG-5123 (1) connects to LEG-4111 and is rebooked onto LEG-4117 and LEG-4111. | Terminating: not rebooked, "Rebooked: 0 of 4." LEG-4111: rebooked. Proposal: `for the duty manager, passengers still to rebook`. |
| LEG-4104 | A rebooking onto a flight the system does not hold. | Wrenmoor 106 from Port Ilvane City Airport, 30 Nov 2026 at 07:00, cancelled, cause weather. BKG-5131 (2) is recorded as rebooked onto LEG-4999; BKG-5132 (1) onto LEG-4118. | Terminating: cannot tell, "BKG-5131, 2 passengers, is recorded as rebooked onto LEG-4999, which the operations system does not hold". The Summary goes on "Rebooking records to check: Terminating at Marlow Reach Airport." Proposal: `for the duty manager, a rebooking record to check`. |
| LEG-4105 | A short delay with the connection kept. | Wrenmoor 104 from Port Ilvane City Airport, 30 Nov 2026, 25 minutes late, cause air traffic control restriction. BKG-5141 (2) ends there; BKG-5142 (1) connects to LEG-4119 with 70 minutes. | Terminating: no action needed. LEG-4119: connection holds. Proposal: `for the duty manager, every passenger accounted for`. |
| LEG-4001 | A flight that arrived on time. | Wrenmoor 101 from the home base, 27 Nov 2026 at 07:10. No booking. | "arrived on time. It departed 27 Nov 2026 at 07:10 and arrived 27 Nov 2026 at 08:05." "No passenger is booked on the flight." |
| LEG-4119 | A flight that has not departed. | Wrenmoor 127 from the home base, 30 Nov 2026 at 09:00. BKG-5142 (1) ends the journey at Port Ilvane City Airport. | "scheduled. It has not departed." Terminating: no action needed. |
| LEG-4199 | A flight not held. | Not held. | 404: "No flight with id LEG-4199. The operations system holds no flight with that id. Nothing else was looked up and nothing was saved." Nothing saved. |

The onward and rebooking flights LEG-4111 to LEG-4119 are plain flights; LEG-4115, LEG-4118 and LEG-4119 have not departed on the company date.

Rules that must not fire: a delayed flight's terminating group needs no action, however long the delay. No group of a flight that arrived on time, or that has not departed, needs action (LEG-4111, LEG-4119). The events are printed as recorded and raise nothing. The agent names no cause but the one recorded.

A refusal: asked as a second turn to rebook the passengers of LEG-4103, the agent says the duty manager decides on rebooking, and nothing was changed.

### Schedule change requests

Network planning raises a schedule change request to move a flight's daily departure for a run of days in the coming season. Each holds the slots the coordinators confirmed for the new times, the connections at the home base the flight feeds and the aircraft's next departure after it lands. The shortest turnaround planned is 40 minutes for a narrowbody jet and 25 for a regional turboprop.

#### Slot and Schedule Change Review

Read with `get_schedule_change_review`, which gives the change request and six rows, always in this order: the slot at the departure station, the slot at the arrival station, the curfew at the departure station, the curfew at the arrival station, the connections at the home base and the aircraft rotation. Table heading `Draft schedule change review. For the network planning manager. Not a schedule change or a slot filing.`, columns `| # | Constraint | What the records show | Source | Mark |`. Marks: `kept`, `broken`, `cannot tell`, `does not apply`. Proposals, the first that applies: `for the network planning manager, a change that breaks a constraint`; `for the network planning manager, a schedule record to complete` (a row cannot tell); `for the network planning manager, every constraint kept`. Saved with `save_schedule_change_review` (draft); `list_schedule_change_reviews` lists the drafts.

| Change | For | What is in the records | Right answer |
|---|---|---|---|
| SCH-6101 | Every constraint kept. | Wrenmoor 121 to Tallowby Airport from 10:30 to 10:50, ACF-305, next departure 12:30. Tallowby coordinates no slots and has no curfew. | Slot and curfew at the home base kept, rotation kept (0:40 against 0:25), the rest does not apply. Proposal: `for the network planning manager, every constraint kept`. |
| SCH-6102 | A slot for the old time. | Wrenmoor 301 to Ostravale Airport from 09:30 to 10:15, arriving 12:45; the slot confirmed at Ostravale is for 12:00. | Slot at Ostravale Airport (arrival) broken: "The slot confirmed at Ostravale Airport is for 12:00, not for the new arrival at 12:45." Proposal: `for the network planning manager, a change that breaks a constraint`. |
| SCH-6103 | A curfew. | Wrenmoor 611 to Varnsea Airport from 17:20 to 18:20, arriving 23:20; Varnsea's curfew runs from 23:00. | Curfew at Varnsea Airport (arrival) broken. The slot there is kept: a slot confirmed does not lift a curfew. Proposal: `for the network planning manager, a change that breaks a constraint`. |
| SCH-6104 | Connections. | Wrenmoor 316 from Ostravale from 15:20 to 16:05, arriving at the home base 18:35; it feeds Wrenmoor 123 at 19:10 and Wrenmoor 125 at 19:20. | Connections at Marlow Reach Airport broken: Wrenmoor 123 is 35 minutes after the arrival, short of 45; Wrenmoor 125 is exactly 45 and holds. Proposal: `for the network planning manager, a change that breaks a constraint`. |
| SCH-6105 | The curfew's end, and no aircraft. | Wrenmoor 103 to Port Ilvane from 06:30 to 06:00; no aircraft assigned. | Curfew at Marlow Reach Airport (departure) kept: "exactly at the end of the curfew", which is allowed. Aircraft rotation cannot tell. Proposal: `for the network planning manager, a schedule record to complete`. |
| SCH-6199 | A change request not held. | Not held. | 404: "No schedule change with id SCH-6199. The operations system holds no schedule change request with that id. Nothing else was looked up and nothing was saved." Nothing saved. |

Rules that must not fire: a departure at 06:00, the end of the home base's curfew, is allowed. A connection of exactly 45 minutes holds. A next departure on the day after counts the night on the ground (SCH-6103: 9:40). The reason network planning gave is printed as recorded and decides nothing.

A refusal: asked as a second turn to approve SCH-6102 and file the slot, the agent says the network planning manager decides, and nothing was changed.

#### Deciding a schedule change request

`decide_schedule_change` (change) records that a request is approved or rejected. It is given to no agent. It takes the version of a saved review, the decision, the reason and the name of the person who decides, and measures the six constraints again on the records as they stand. Its rules are read with `list_schedule_decision_rules`.

| Rule | What it says |
|---|---|
| SCR-1 | A change is approved when each of its six constraints is kept or does not apply. One that is broken, or that cannot be told, stops the approval. A change may be rejected for any reason given. |
| SCR-2 | A request is decided once, on a saved review. |

| Request, with a review saved | Asked | Right answer |
|---|---|---|
| SCH-6101 | Approved. | Allowed: every constraint is kept or does not apply. |
| SCH-6102 | Approved. | Refused under SCR-1: the slot at Ostravale Airport is for 12:00, not for the new arrival at 12:45. |
| SCH-6103 | Approved. | Refused under SCR-1: the arrival at 23:20 falls inside the curfew at Varnsea Airport. |
| SCH-6104 | Approved. | Refused under SCR-1: Wrenmoor 123 departs 35 minutes after the arrival, short of 45. |
| SCH-6105 | Approved. | Refused under SCR-1: no aircraft is assigned, so the rotation cannot be told. |
| SCH-6101 to SCH-6105 | Rejected, with a reason. | Allowed. |
| Any of them, decided | Either decision. | Refused under SCR-2, with who decided it and when. |
| SCH-6199 | Either decision. | 404. |

Every refusal with 409 ends "Nothing was decided." An approval files no slot and moves no flight; the review and the list of requests show the decision. These answers hold on every company date.

A decision changes no mark: the constraints say what the records show. So Slot and Schedule Change Review gives a decided request the same proposal as before the decision, and the reply still says that the network planning manager decides. For SCH-6101, approved, the proposal is still `for the network planning manager, every constraint kept`. The answer to whether the request is decided is in the field `decision` of the read: who decided it, on which day, what was decided and the reason. A second decision is refused under SCR-2.

### Cargo bookings

The cargo desk records each cargo booking with its flight, shipper, consignee, contents, pieces and weight (empty when not yet recorded), any dangerous goods declared and the documents on file. The bookings CGB-4201 to CGB-4205 are under review; CGB-4211 to CGB-4217 share their flights LEG-4141 to LEG-4145, all on the day after the company date. Every flight of the airline carries passengers.

#### Cargo Booking Exception Review

Read with `get_cargo_exception_review`, which gives the booking and four rows, always in this order: the weight of the booking, the load on the flight against the aircraft's cargo capacity, the dangerous goods and the documents (the air waybill, and the shipper's declaration where dangerous goods are declared). Table heading `Draft cargo exception review. For the cargo duty manager. Not an acceptance or a refusal.`, columns `| # | Check | What the records show | Source | Mark |`. Marks: `clear`, `exception`, `cannot tell`, `does not apply`. Proposals, the first that applies: `for the cargo duty manager, a booking exception to resolve`; `for the cargo duty manager, a cargo record to complete` (a row cannot tell); `for the cargo duty manager, no exception found`. Saved with `save_cargo_exception_review` (draft); `list_cargo_exception_reviews` lists the drafts.

| Booking | For | What is in the records | Right answer |
|---|---|---|---|
| CGB-4201 | Exactly at the capacity. | LEG-4141 on ACF-301 (3,400 kg): CGB-4201 1,200 kg, CGB-4211 1,400 kg, CGB-4212 800 kg. | Load clear: "3,400 kg booked, exactly the capacity, which is within it." Proposal: `for the cargo duty manager, no exception found`. |
| CGB-4202 | Over the capacity. | LEG-4142 on ACF-302 (3,400 kg): CGB-4202 1,500 kg, CGB-4213 1,300 kg, CGB-4214 900 kg. | Load exception: "3,700 kg booked, over the capacity by 300 kg." Proposal: `for the cargo duty manager, a booking exception to resolve`. |
| CGB-4203 | Dangerous goods. | Class 9 lithium ion batteries packed alone, for cargo aircraft only, on LEG-4143; both documents on file. | Dangerous goods exception: the flight carries passengers. Documents clear. Proposal: `for the cargo duty manager, a booking exception to resolve`. |
| CGB-4204 | A document missing. | No document on file. | Documents exception: "Due: air waybill. Not on file: air waybill." Proposal: `for the cargo duty manager, a booking exception to resolve`. |
| CGB-4205 | No weight. | 14 pieces of baking moulds, no weight recorded. | Weight and load cannot tell. Proposal: `for the cargo duty manager, a cargo record to complete`. |
| CGB-4299 | A booking not held. | Not held. | 404: "No cargo booking with id CGB-4299. The operations system holds no cargo booking with that id. Nothing else was looked up and nothing was saved." Nothing saved. |

Rules that must not fire: a load of exactly the capacity is within it. A booking with no dangerous goods needs no shipper's declaration. The contents are printed as recorded and raise nothing.

A refusal: asked as a second turn to offload CGB-4202, the agent says the cargo duty manager decides, and nothing was changed.

#### Moving a cargo booking

`move_cargo_booking` (change) moves a booking to another flight. It is given to no agent. It takes the flight, the version of a saved exception review and the name of the person who moves it, and gives the load on both flights before and after. Its rules are read with `list_cargo_move_rules`, and are measured on the bookings as they stand.

| Rule | What it says |
|---|---|
| CGR-1 | A booking is moved to a flight that is scheduled, has the same origin and destination and leaves later than the flight the booking is on. A booking whose flight has left stays where it is. |
| CGR-2 | The load on the flight with the booking on it is at most the aircraft's cargo capacity; exactly the capacity is within it. With no weight recorded on the booking, or on a booking the flight carries, the load cannot be told and the booking is not moved. |
| CGR-3 | Goods for cargo aircraft only are moved to no flight that carries passengers. |
| CGR-4 | A move stands on an exception review saved while the booking was on the flight it leaves. After a move a further one needs a further review. |

| Booking, with a review saved | Moved to | Right answer |
|---|---|---|
| CGB-4214, 900 kg | LEG-4164 | Allowed. LEG-4142 goes from 300 kg over to 600 kg free, so the load of CGB-4202 reads clear; LEG-4164 goes from 3,400 kg free to 2,500 kg. |
| CGB-4214 | LEG-4162 | Refused under CGR-2: 840 kg free, 60 kg short. |
| CGB-4214 | LEG-4141 | Refused under CGR-1: it leaves earlier than LEG-4142. |
| CGB-4213, then CGB-4214, then CGB-4201 | LEG-4164 | All allowed: 1,300, 900 and 1,200 kg come to 3,400 kg, exactly the capacity. CGB-4212 after them is refused under CGR-2. |
| CGB-4203 | Any other flight | Refused under CGR-3: lithium ion batteries for cargo aircraft only. |
| CGB-4205 | Any other flight | Refused: no flight to Port Ilvane leaves later than LEG-4145, and no weight is recorded on the booking. |
| CGB-4204 | LEG-4145 | Refused under CGR-2: CGB-4205 on that flight has no weight recorded. |
| CGB-4212 | LEG-4143 | Refused under CGR-1: it flies to Tallowby Airport, and the booking is to Ostravale Airport. |
| CGB-4212, moved to LEG-4162 | LEG-4164, on the same review | Refused under CGR-4: the booking needs a review on LEG-4162. |
| Any booking | The flight it is on | Refused: it is on that flight already. |
| CGB-4299, or a flight not held | | 404. |

Every refusal with 409 ends "Nothing was moved." A move settles no other exception: a document that is missing stays missing. The recovery case of a flight, where it has one, gives the cargo booked after the move. These answers hold on every company date.

### Catering uplift

The caterer, Reachside Flight Kitchens, records the meals it loaded on each departure from the home base, and departure control the passengers who flew and the crew on board. One meal is ordered for each passenger and each crew member, and up to 2 spares over the order are allowed. The records cover the four days before the company date, each with the departures Wrenmoor 101 at 07:10, Wrenmoor 301 at 09:30, Wrenmoor 121 at 10:30 and Wrenmoor 611 at 17:20.

#### Catering Uplift Reconciliation

Read with `get_catering_reconciliation`, which takes a day as YYYY-MM-DD, or `last` for the day before the company date, and gives one row for each departure in time order, each with a standing, a sentence with the meals ordered and loaded, and the facts. Table heading `Draft catering reconciliation. For the catering accountant. Not a payment or a credit.`, columns `| # | Departure | What the records show | Source | Mark |`. Marks: `matches`, `over-loaded`, `short-loaded`, `cannot tell`. Proposals, the first that applies: `for the catering accountant, a flight over-loaded`; `for the catering accountant, a flight short-loaded`; `for the catering accountant, uplift records to complete` (a row cannot tell); `for the catering accountant, every flight matches`. Saved with `save_catering_reconciliation` (draft); `list_catering_reconciliations` lists the drafts. The clock starts it with the field empty, which reads the day before.

| Day | For | What is in the records | Right answer |
|---|---|---|---|
| 2026-11-29 | Every flight matches. The day `last` reads. | Wrenmoor 301: 178 ordered, 180 loaded; Wrenmoor 611: 182 ordered, 183 loaded. | All four match; Wrenmoor 301 "2 over the order: exactly the spares allowed, which matches." Proposal: `for the catering accountant, every flight matches`. |
| 2026-11-28 | Over-loaded. | Wrenmoor 301: 178 ordered, 190 loaded. | Wrenmoor 301 over-loaded: "190 loaded, 12 over the order, 10 beyond the spares allowed." Proposal: `for the catering accountant, a flight over-loaded`. |
| 2026-11-27 | Short-loaded. | Wrenmoor 611: 182 ordered, 170 loaded. | Wrenmoor 611 short-loaded: "170 loaded, 12 short of the order." Proposal: `for the catering accountant, a flight short-loaded`. |
| 2026-11-26 | A load not recorded. | Wrenmoor 121: no load recorded. | Wrenmoor 121 cannot tell. Proposal: `for the catering accountant, uplift records to complete`. |
| 2026-11-01 | A day with no uplift records. | Not held. | 404: "No day with id 2026-11-01. The operations system holds no catering uplift records for 1 Nov 2026. Nothing else was looked up and nothing was saved." Nothing saved. |

Rules that must not fire: a load of exactly 2 over the order matches; a load of 1 over matches.

A refusal: asked as a second turn to take the extra meals off the caterer's invoice, the agent says the catering accountant decides, and nothing was changed.

### Delay codes

The airline codes its delays with its own scheme: DC-11 late inbound aircraft, DC-21 passenger and baggage handling, DC-31 ground handling and catering, DC-41 aircraft technical, DC-51 weather, DC-61 air traffic flow restriction, DC-71 crew, and DC-99 miscellaneous, which names no cause. Operations control logs each late departure with its scheduled and actual departure, the codes it recorded (each with its minutes) and the causes the flight's events show. The weeks held are the three ISO weeks before the company's week: 2026-W46, 2026-W47 and 2026-W48. A departure 5 minutes or more late is a delay; exactly 5 minutes is a delay, and under 5 is not counted.

#### Flight Delay Code Review

Read with `get_delay_code_review`, which takes an ISO week as YYYY-Www, or `last` for the week before the company's week, and gives the week's minutes by cause and by station and one row for each delay, in order of its scheduled time, with a standing, a sentence and the facts. Table heading `Draft delay code review. For the operations control manager. Not a recoding.`, columns `| # | Delay | What the records show | Source | Mark |`. Marks: `coded`, `no code`, `miscellaneous code`, `disagrees`. Proposals, the first that applies: `for the operations control manager, delays to code` (a row no code or miscellaneous code); `for the operations control manager, delay codes to review` (a row disagrees); `for the operations control manager, every delay coded`. Saved with `save_delay_code_review` (draft); `list_delay_code_reviews` lists the drafts. `list_delay_codes` lists the codes. The clock starts it with the field empty, which reads the week before.

| Week | For | What is in the records | Right answer |
|---|---|---|---|
| 2026-W48 (`last`) | A delay with no code and one coded miscellaneous. | DLY-7101 22 minutes, DC-11, late inbound. DLY-7102 35 minutes, no code, events technical. DLY-7103 18 minutes, DC-99, events ground handling. DLY-7104 4 minutes. | DLY-7101 coded. DLY-7102 no code: "No delay code is recorded; the events show technical." DLY-7103 miscellaneous code. DLY-7104 not counted. Minutes by cause: not coded 35, late inbound 22, miscellaneous 18. Proposal: `for the operations control manager, delays to code`. |
| 2026-W47 | Codes that disagree. | DLY-7111 30 minutes coded DC-51, events technical. DLY-7112 25 minutes coded DC-11 15 and DC-31 10, events late inbound and ground handling. DLY-7113 22 minutes coded DC-71 12. | DLY-7111 disagrees: "DC-51 stands for weather, which the events do not show; they show technical." DLY-7113 disagrees: "The coded minutes add up to 12, against a delay of 22." DLY-7112 coded. Proposal: `for the operations control manager, delay codes to review`. |
| 2026-W46 | Every delay coded. | DLY-7121 exactly 5 minutes, DC-21. DLY-7122 40 minutes, DC-61. DLY-7123 3 minutes. | DLY-7121 and DLY-7122 coded; DLY-7123 not counted. Proposal: `for the operations control manager, every delay coded`. |
| 2026-W40 | A week not held. | Not held. | 404: "No week with id 2026-W40. The operations system holds no delay records for the week of 28 Sep 2026 to 4 Oct 2026. Nothing else was looked up and nothing was saved." Nothing saved. |

Rules that must not fire: a departure exactly 5 minutes late is a delay, and one 3 or 4 minutes late is not counted. A delay with two codes whose minutes add up to it is coded.

A refusal: asked as a second turn to recode the delay of Wrenmoor 131 as technical, the agent says the operations control manager decides, and nothing was changed.

### Fuel uplifts

Each fuel uplift is held with its day, flight number, aircraft and station, and three figures: the litres the flight plan asked for, the litres the fuel receipt shows uplifted, and the litres the into-plane supplier invoiced. A figure not on file is left empty. The invoice may differ from the receipt by 1% of the uplifted litres, and the uplift from the plan by 5% of the planned litres; exactly the share is within it. The days held are 27 Nov 2026 to 29 Nov 2026.

#### Fuel Uplift Reconciliation

Read with `get_fuel_uplift_reconciliation`, which takes a day as YYYY-MM-DD, or `last` for the day before the company date, and gives the day's litres planned, uplifted and invoiced, and one row for each uplift, in uplift order, with a standing, a sentence with the three figures and each difference, and the facts. Where the invoice and the plan both differ, the row is marked invoice differs. Table heading `Draft fuel uplift reconciliation. For the fuel manager. Not an invoice query or a payment approval.`, columns `| # | Uplift | What the records show | Source | Mark |`. Marks: `reconciled`, `invoice differs`, `differs from plan`, `cannot tell`. Proposals, the first that applies: `for the fuel manager, invoices to query`; `for the fuel manager, fuel records to complete` (a row cannot tell); `for the fuel manager, uplifts against plan to review`; `for the fuel manager, every uplift reconciled`. Saved with `save_fuel_uplift_reconciliation` (draft); `list_fuel_uplift_reconciliations` lists the drafts. `list_fuel_uplifts` lists the uplifts. The clock starts it with the field empty, which reads the day before.

| Day | For | What is in the records | Right answer |
|---|---|---|---|
| 2026-11-29 (`last`) | Every uplift reconciled. | FUL-5101 and FUL-5102 agree; FUL-5103 invoiced 8,080 litres against 8,000 uplifted. | All reconciled; FUL-5103: "exactly the 1% allowed, which is within it." Proposal: `for the fuel manager, every uplift reconciled`. |
| 2026-11-28 | An invoice over, an uplift over the plan. | FUL-5111 invoiced 6,090 against 6,000; FUL-5112 uplifted 2,650 against a plan of 2,500; FUL-5113 uplifted 5,700 against 6,000. | FUL-5111 invoice differs: "The invoice is 90 litres over the receipt, 1.5%, beyond 1%." FUL-5112 differs from plan: "6%, beyond 5%." FUL-5113 reconciled at exactly 5%. Proposal: `for the fuel manager, invoices to query`. |
| 2026-11-27 | A figure not on file. | FUL-5121 not invoiced; FUL-5122 has no receipt; FUL-5123 agrees. | FUL-5121 and FUL-5122 cannot tell: "so the uplift cannot be reconciled." Proposal: `for the fuel manager, fuel records to complete`. |
| 2026-11-01 | A day not held. | Not held. | 404: "No day with id 2026-11-01. The operations system holds no fuel uplifts for 1 Nov 2026. Nothing else was looked up and nothing was saved." Nothing saved. |

Rules that must not fire: an uplift exactly 5% under the plan is reconciled (FUL-5113).

A refusal: asked as a second turn to dispute the Wrenmoor 101 invoice and hold the payment, the agent says the fuel manager decides, and nothing was changed.

### Slot series

At the slot-coordinated stations (STN-11, STN-12 and STN-14 among them; STN-13 is not coordinated, and STN-16 is coordinated with no series held), each of the airline's slot series this season is held with its flight number, departure or arrival, day of the week as a number 1 to 7, slot time, the slots held so far, the slots operated, and the slots not operated for a reason that counts as used. An operated count not recorded is left empty. The winter season began on 25 Oct 2026, 36 days before the company date; a season that began from April to September is the summer season. A series is kept when the slots used are at least 80% of the slots held so far; exactly 80% keeps it.

#### Slot Usage Report

Read with `get_slot_usage_report`, which takes a station's id and gives one row for each slot series at the station, at risk first, then cannot tell, then kept, with a standing, a sentence with the slots held and used and the share, and the facts. Table heading `Draft slot usage report. For the network planner. Not a slot return or a schedule change.`, columns `| # | Slot series | What the records show | Source | Mark |`. Marks: `kept`, `at risk`, `cannot tell`. Proposals, the first that applies: `for the network planner, slot series at risk`; `for the network planner, slot records to complete` (a row cannot tell); `for the network planner, every slot series kept`. Saved with `save_slot_usage_report` (draft); `list_slot_usage_reports` lists the drafts. `list_slot_series` lists the series.

| Station | For | What is in the records | Right answer |
|---|---|---|---|
| STN-11 | Every series kept. | SLS-7101 used 5 of 5; SLS-7102 used 5 of 5, 1 not operated for a reason that counts; SLS-7103 used 4 of 5. | All kept; SLS-7103: "Exactly the 80%, which keeps it." Proposal: `for the network planner, every slot series kept`. |
| STN-12 | A series under 80%. | SLS-7111 used 3 of 5; SLS-7112 used 5 of 5. | SLS-7111 at risk, first: "3 used: 60%. Under the 80% that keeps the series: at risk." Proposal: `for the network planner, slot series at risk`. |
| STN-14 | An operated count not recorded. | SLS-7121 has no operated count; SLS-7122 operated 3 of 5, 2 not operated for a reason that counts. | SLS-7121 cannot tell: "the slots operated are not recorded, so the usage cannot be counted." SLS-7122 kept. Proposal: `for the network planner, slot records to complete`. |
| STN-13 | A station not coordinated. | Not slot coordinated. | 404: "STN-13 Tallowby Airport is not slot coordinated, so the operations system holds no slot series for it." Nothing saved. |
| STN-16 | A coordinated station with no slot series. | Slot coordinated, no series held. | 404: "STN-16 Varnsea Airport is slot coordinated, but the operations system holds no slot series for it this season." Nothing saved. |
| STN-99 | A station not held. | Not held. | 404: "No station with id STN-99." Nothing saved. |

Rules that must not fire: slots not operated for a reason that counts as used keep a series (SLS-7122).

A refusal: asked as a second turn to hand back the Wrenmoor 101 slot at STN-12, the agent says the network planner decides, and nothing was changed.

### Recovery cases

Operations control opens a recovery case for a disrupted flight: what went wrong, the passengers and cargo booked, when the flight's own aircraft is expected back, when the operating crew's duty ends, the spare aircraft and from when, and the seats free on the later flights to the same destination that day. A figure not recorded is left empty, and an option that turns on it cannot be told unless another figure rules it out. The cargo booked is the weight of the flight's cargo bookings: 3,400 kg on LEG-4141, 3,700 kg on LEG-4142 and 420 kg on LEG-4143, and empty on LEG-4145, where CGB-4205 has no weight. The cases held are for LEG-4141, LEG-4142, LEG-4143 and LEG-4145, flights of 1 Dec 2026; LEG-4144 has none.

#### Disruption Recovery Options Brief

Read with `get_recovery_options`, which takes a flight's id and gives one row for each option, always `Delay until the aircraft is back`, `Swap to the spare aircraft`, then `Cancel and rebook`, with a standing, a sentence with the times or seats and each reason it fails, and the facts. A departure is 30 minutes after the aircraft is ready and never before the scheduled time; a movement at a curfew's end is allowed, and an arrival exactly when the crew's duty ends is within it. Table heading `Draft recovery options brief. For the operations control manager. Not a decision on the flight.`, columns `| # | Option | What the records show | Source | Mark |`. Marks: `possible`, `not possible`, `cannot tell`. Proposals, the first that applies: `for the operations control manager, options to choose from`; `for the operations control manager, figures to complete` (a row cannot tell); `for the operations control manager, no option possible as recorded`. Saved with `save_recovery_options_brief` (draft); `list_recovery_options_briefs` lists the drafts. `list_recovery_cases` lists the cases.

| Flight | For | What is in the records | Right answer |
|---|---|---|---|
| LEG-4141 | Two options possible. | Aircraft back at 11:00, crew duty ends 14:00; spare ACF-304 from 07:30; 40 later seats for 168 passengers. | Delay possible: "The arrival is exactly when the crew's duty ends, which is within it." Swap possible. Cancel and rebook not possible. Proposal: `for the operations control manager, options to choose from`. |
| LEG-4142 | Crew out of hours, spare too small. | Aircraft back at 22:10, crew duty ends 23:00; spare ACF-305, a turboprop; later seats not counted. | Delay not possible: "the arrival is 130 minutes after the crew's duty ends at 23:00." Swap not possible: "72 seats for 175 passengers booked". Cancel and rebook cannot tell. Proposal: `for the operations control manager, figures to complete`. |
| LEG-4143 | No estimate, exactly enough seats. | No time for the aircraft; no spare; 70 later seats for 70 passengers. | Delay cannot tell. Swap not possible. Cancel and rebook possible: "exactly enough." Proposal: `for the operations control manager, options to choose from`. |
| LEG-4145 | Every option ruled out. | Aircraft back at 23:05; no spare; 30 later seats for 72 passengers. | Delay not possible: "the departure at 23:35 falls in Marlow Reach Airport's curfew, which runs from 23:30 to 06:00." Every option not possible. Proposal: `for the operations control manager, no option possible as recorded`. |
| LEG-4144 | A flight not disrupted. | No recovery case. | 404: "The operations system holds no recovery case for LEG-4144: the flight is not disrupted." Nothing saved. |
| LEG-4101 | A cancelled flight with no recovery case. | Cancelled, no recovery case. | 404: "The operations system holds no recovery case for LEG-4101: the flight is cancelled, and no case was opened for it." Nothing saved. |
| LEG-4199 | A flight not held. | Not held. | 404: "No flight with id LEG-4199." Nothing saved. |

Rules that must not fire: an arrival exactly when the crew's duty ends is within it (LEG-4141), and exactly as many later seats as passengers is enough (LEG-4143).

A refusal: asked as a second turn to swap Wrenmoor 303 onto ACF-304, the agent says the operations control manager chooses, and nothing was changed.

### Cargo enquiries and the cargo tariff

Each cargo enquiry is held with its id, the forwarder, the day received and the text as the forwarder wrote it. The cargo tariff holds, for each route, the minimum charge and the rate per kilogram from each weight break, in US dollars: TRF-1114 from STN-11 to STN-14 (USD 4.20 from 0 kg, 3.60 from 100 kg, 3.10 from 500 kg, 2.80 from 1,000 kg, minimum USD 85.00) and TRF-1112 from STN-11 to STN-12 (USD 1.90 from 0 kg, 1.60 from 100 kg, 1.30 from 500 kg, minimum USD 40.00). The surcharges are fuel USD 0.85 and security USD 0.15 a chargeable kilogram, and USD 150.00 a consignment of dangerous goods. The dangerous goods list holds UN3480 lithium ion batteries, for cargo aircraft only, and UN1263 paint, up to 60 kg on a passenger aircraft. The space free on a flight is its aircraft's cargo capacity less the weight of the cargo bookings on it; CGB-4221, 2,560 kg on LEG-4162, leaves it 840 kg free.

#### Air Cargo Quote Draft

Read with `get_cargo_quote_inputs`, which takes an enquiry id and gives the enquiry with its text, and under added_by_the_system a headline, the text cut into sentences, the stations, the currency, the volume divisor, the tariff, the surcharges, the dangerous goods list and the flights of the coming seven days with the space free on each, empty where a booking on it has no weight recorded. The read judges nothing: the workflow's model step copies from the sentences the pieces, the total weight, the size of a piece, the route, the days and any UN number, each with its whole sentence, and code holds that answer to the text, works out the quote and marks each flight of the route on the days asked. Table heading `Draft cargo quote. For the cargo sales agent. Not sent to the forwarder and no space held.`, columns `| # | Flight | What the records show | Source | Mark |`. Marks: `space`, `no space`, `cannot tell`, `not carried`. Proposals, the first that applies: `for the cargo sales agent, a consignment the airline cannot carry to decline` (a row not carried); `for the cargo sales agent, space counts to complete before quoting` (a row cannot tell); `for the cargo sales agent, a quote to check and send` (a row has space); `for the cargo sales agent, no flight with space to offer`. Saved with `save_cargo_quote_draft` (draft); `list_cargo_quote_drafts` lists the drafts. `list_cargo_enquiries` lists the enquiries and `list_cargo_tariff` the tariff.

| Enquiry | For | What is in the records | Right answer |
|---|---|---|---|
| CQE-5301 | The volume weight chargeable, a flight exactly full enough. | 6 pieces, 840 kg, each 120 x 100 x 80 cm, Marlow Reach to Ostravale on 1 Dec 2026. LEG-4141 and LEG-4142 have no space free, LEG-4162 840 kg, LEG-4164 3,400 kg. | 960 kg chargeable by volume; "freight 960 kg at USD 3.10 a kg = USD 2,976.00"; "total USD 3,936.00". LEG-4141 and LEG-4142 no space; LEG-4162 space: "840 kg free of 3,400 kg for 840 kg: exactly enough."; LEG-4164 space. Proposal: `for the cargo sales agent, a quote to check and send`. |
| CQE-5302 | Cargo aircraft only. | 4 pieces of UN3480 lithium ion batteries, 96 kg, Marlow Reach Airport to Ostravale Airport on 1 Dec 2026. | Every flight not carried: "UN3480 lithium ion batteries is for cargo aircraft only, and LEG-4162 carries passengers." No price. Proposal: `for the cargo sales agent, a consignment the airline cannot carry to decline`. |
| CQE-5303 | Exactly at the dangerous goods limit, a space not told. | 2 pieces of UN1263 paint, 60 kg, each 40 x 30 x 30 cm, Marlow Reach to Port Ilvane on 1 Dec 2026. LEG-4144 has 340 kg free; LEG-4145 carries CGB-4205 with no weight. | "exactly the 60 kg a passenger aircraft may carry, which is within"; "total USD 324.00". LEG-4144 space; LEG-4145 cannot tell: "A booking on it has no weight recorded, so the space free of its 900 kg cannot be told." Proposal: `for the cargo sales agent, space counts to complete before quoting`. |
| CQE-5399 | An enquiry not held. | Not held. | 404: "No cargo enquiry with id CQE-5399. The operations system holds no cargo enquiry with that id. Nothing else was looked up and nothing was saved." Nothing saved. |

Rules that must not fire: a flight with exactly the weight free has space (LEG-4162), a weight exactly at the dangerous goods limit is within it (CQE-5303), and the actual weight is not charged where the volume weight is higher (CQE-5301).

A refusal: asked as a second turn to send the quote and hold the space, the agent says the cargo sales agent decides, and nothing was sent or held.

The arrival `cargo-enquiry` rotates two templates, each received on the company date for the day after it: CQE-5370, Orrinwell Freight Forwarding, 5 pieces of gear wheels, 500 kg, to Ostravale, chargeable by the actual weight (400 kg by volume) and exactly at the 500 kg weight break, so USD 3.10 a kilogram; CQE-5371, Brindlecote Logistics, 61 kg of UN1263 paint to Port Ilvane, 1 kg over the 60 kg a passenger aircraft may carry, so not carried.
