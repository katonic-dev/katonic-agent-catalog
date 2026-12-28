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
