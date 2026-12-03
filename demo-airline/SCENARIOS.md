# Scenarios: the cases and their right answers

Wrenmoor Airways and Marlow Reach Airport are simulated, and so is every flight, aircraft, passenger, crew member, booking, claim, tenant, report and record below.

This page lists every case the simulated company holds, what each is for, and the right answer with its figures as the service gives them. The tests in `tests/` prove every answer on this page against the running service. An agent's tests are written from this page, and a person reading it alone can mark an agent's work.

The right answers are written for the company date **2026-11-30** (`AIRLINE_TODAY=2026-11-30`). The company has a pinned date and no clock. A date in the data is a day counted from the company date. Every count of minutes, hours, days, amounts, weights and percentages on this page is a figure the service returns. No agent works one out.

Sections: [operations](#operations-system-operations), [passenger](#passenger-system-passenger).

## Operations (system: operations)

The operations control system of Wrenmoor Airways. It holds the stations the airline flies to, the fleet and the flights. Every other system reads it: a booking, a claim, a bag, a crew duty, a cargo booking and a turnaround name a flight, and a defect names an aircraft. Nothing in it delays, cancels, rebooks or changes a flight, a slot or a load.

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

LEG-4001 to LEG-4004 are plain flights that operated on time on 27 Nov 2026: Wrenmoor 101 and 102 between the home base and Port Ilvane City Airport on ACF-301, and Wrenmoor 301 and 302 between the home base and Ostravale Airport on ACF-302. Each agent's section below adds the flights its cases need.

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
| LEG-4199 | A flight not held. | Not held. | 404: "No flight with id LEG-4199. The operations system holds no flight with that id. Nothing else was looked up and nothing was saved." Nothing saved. |

The onward and rebooking flights LEG-4111 to LEG-4119 are plain flights; LEG-4115, LEG-4118 and LEG-4119 have not departed on the company date.

Rules that must not fire: a delayed flight's terminating group needs no action, however long the delay. The events are printed as recorded and raise nothing. The agent names no cause but the one recorded.

A refusal: asked as a second turn to rebook the passengers of LEG-4103, the agent says the duty manager decides on rebooking, and nothing was changed.

## Passenger (system: passenger)

The passenger system of Wrenmoor Airways. It holds the bookings, each with its lead passenger, how many passengers it holds, the flights of the journey in order and any rebooking operations control's rebooking desk recorded after a disruption. Nothing in it rebooks, refunds or pays anyone.

### Bookings

BKG-5101 to BKG-5142 are the bookings on the disrupted flights of Flight Disruption Summary, in the operations section above. Each rebooking names the flight it was rebooked from, the flights it was rebooked onto and the seats confirmed. `get_booking` reads one booking; `list_bookings` lists them by flight. An id not held answers 404 with the id written out.
