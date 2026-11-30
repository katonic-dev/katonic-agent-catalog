# Area 1: network operations

Six agents: Runbook Q&A, Trouble Ticket Enrichment, Post-incident Review, Change Request Review, Planned Work Notification, Network Optimization. Two desks: the network operations desk and the change desk.

This is the first group to build. It needs four systems: `inventory`, `assurance`, `performance` and `change`. Read [00-operator-and-rules.md](00-operator-and-rules.md) first: every rule there holds here.

This file is also the model for the other area files: the same sections in the same order.

## The network, small enough to hold in the head

The network is small on purpose: enough for four to six cases an agent, each with one right answer.

- **Three regions**: Port Ilvane (the core), Marlow Reach, Tallowby.
- **Sites, `SIT-1xx`**, twelve, `SIT-101` to `SIT-112`: two core sites, four aggregation sites, six access sites (three radio sites and three fibre cabinets). Each has a region, a kind, an address in Meridia and a power arrangement (mains with battery, mains with generator).
- **Equipment (resources), `RES-20xx`**, 17 pieces: two core routers, four aggregation routers, four access switches, three radio units, three fibre line terminals and one log collection server. Each has a site, a role, an invented model named by its role, a software version and an `operationalState`.
  Four of them are fixed here because other areas name them: `RES-2001` a core router in Port Ilvane, `RES-2002` the log collection server in Port Ilvane, `RES-2021` an aggregation router in Marlow Reach, `RES-2061` an access switch in Tallowby.
- **Links, `RES-2101` to `RES-2117`**, 17: a link is a resource with two ends. Fifteen join two pieces of equipment. Two, `RES-2116` and `RES-2117`, are a business customer's second way in, from an aggregation router to the customer's premises. Every aggregation router has one link to each core router. One access site, `SIT-112`, is reached only through another, `SIT-111`, so the one link `RES-2114` carries two sites.
- **Services, `SVC-3001` to `SVC-3018`**, 18: eleven business services (a site-to-site connection or an internet access), three mobile cells' coverage and four blocks of home broadband lines, each block on one cabinet or site. Each service lists the resources it rests on, in order from the customer's end to the core, and whether it has a second path.
- **Added by the orders area.** [05-orders-and-activation.md](05-orders-and-activation.md) adds to this network the sites `SIT-152` and `SIT-153`, six pieces of equipment, the links `RES-2540` to `RES-2547`, eight single-line services and the ports of the fibre line terminals. The figures above are those of this area alone. Nothing this area relies on changes with the addition, and a test proves it.
- **Customers and contracts.** This area uses the business customers `CUS-1127` to `CUS-1137` and the contracts `CTR-4811` to `CTR-4819`. Two business services have no contract held. The inventory holds the customer's id and name and the contract's id until the `customer` and `business` systems are built; the customer's record and the contract are theirs. A block of home lines gives a count of lines, not a list of people. A mobile cell gives the count of mobile lines it carries.

The inventory answers two questions as figures, never left to the agent:

- `get_resource` gives `services_depending` (every service that rests on the resource, each marked as "no second path" or "has a second path through RES-...") and `customers_depending` (the business customers by id and name, and the count of home and mobile lines). It also gives the equipment and the sites that lose every way to the core when the resource fails. A site is listed only when everything at it is cut off. To depend on equipment is not to be affected by a fault on it.
- `get_service` gives its path with each part named and what happens to the service if that part fails, its customer, its contract (the id in `business`) and its open tickets and outages by id.

## System: inventory (`/inventory`)

Holds: sites, resources, services, the dependency between them, serviceability by address, and what the network itself reports as in service (for the orders area's reconciliation, specified in [05](05-orders-and-activation.md)).

Operations this area needs (the orders and business areas add theirs): `list_sites`, `get_site`, `search_resources`, `get_resource`, `list_resources_at_site`, `get_service`, `search_services`, `list_services_on_resource`. All reads. This area saves nothing in the inventory and changes nothing in it. The orders area adds the inventory's one draft and its one held change.

## System: assurance (`/assurance`)

Holds: trouble tickets, alarms, outages, incidents with their bridge notes, the alarm reference, the review format, and (for the assurance and security areas) service tests, the diagnosis procedure and security alerts. Sixteen operations for this area.

**Alarms, `ALM-5xxx`.** 38, `ALM-5001` to `ALM-5038`, numbered in the order they were raised, in the words of TMF642: `alarmRaisedTime`, `alarmClearedTime`, `perceivedSeverity`, `alarmType`, `probableCause`, `specificProblem`, `state`, `ackState`, and `alarmedObject` (the id of the equipment or link, or of the site for an environment alarm: door open, mains power lost, running on battery, high temperature). An alarm that proves a service is down names it in `affectedService`. What the network sent and what the operator added are kept apart. Built so that:

- one fault raises several alarms on one resource and on the resources behind it (a link down, then loss of signal at both ends, then the access sites behind it unreachable);
- one alarm at the same site in the same hour has nothing to do with the fault (a door-open alarm, which is an alarm of the site and not of the router in it);
- one alarm on other equipment in the same minutes is unrelated (another region, no shared path);
- some alarms are cleared and some are not;
- one alarm that fires again and again is one record with `repeat_count`, `first_raised` and `last_raised`, not forty records;
- one alarm was raised while a change was being carried out on its own equipment: the system marks it `in_planned_work` with the change's id. It is labelled, not hidden.

**The alarm reference** is a record, read with `get_alarm_reference`: for each of thirteen `specificProblem` values, the layer it sits on (power, transmission, routing, service, site), the problems it usually follows, its usual probable cause and the runbook written for it, where there is one. The agent reads it and does not guess what an alarm means. The system marks an alarm as downstream from the inventory: the alarmed equipment loses every way to the core when the ticket's equipment fails. The alarm reference gives, for each specific problem, its layer and the problems it usually follows, for the agent to read. One specific problem in the data is not in the reference, on purpose (clock synchronisation lost): the agent says the reference does not hold it.

`list_alarms_for_resource` takes a resource and a time window and returns the alarms on it **and on the resources that depend on it**, each marked by the system as `on_this_resource`, `at_an_end_of_this_link`, `downstream`, `at_same_site` or `elsewhere`, with the minutes between its raise time and the window's anchor worked out. It leaves out the alarms marked `elsewhere` and gives their count. The marking says where the alarm sits. The system does not say which alarm is the cause. The agent reads that.

**Trouble tickets, `TT-6xxx`.** 14, `TT-6001` to `TT-6014`, in the words of TMF621: `status`, `severity`, `priority`, `ticketType`, `creationDate`, `resolutionDate`, `relatedEntity` (the service or resource), `relatedParty`, `note` (each note with its author's role and time), `statusChangeHistory`. `get_trouble_ticket` returns in one call: the ticket; the resource and service it names with what depends on them; every alarm of the whole network raised in the window from 120 minutes before the ticket was created to 60 minutes after, edges included, marked as above; the changes carried out on the same resource in the seven days before, by id with their status and times (read from `change`), and apart from them the changes that are approved and not carried out; other open tickets on the same resource or service; and `similar_past_tickets`, at most five closed tickets, each with its recorded cause and fix. A ticket that names only a service has its alarms marked against every part of the service's path. A change was carried out only when it has an actual start. The match of similar tickets is the system's, on the model of the alarmed equipment and the probable cause of the alarms on the ticket's equipment, and its description says so. With no alarm on the equipment there is nothing to match on, and the system says so.

For each service that rests on the ticket's equipment the system gives its standing as one of four groups, with the proof: a service is in the first group only with an alarm that names it, an unplanned outage that names it, or an open ticket that names it. The customer's own report counts as an open ticket. A block of home lines with no such proof is "not checked": the operator has no test for each line.

Cases to cover, each with one right answer written into SCENARIOS.md:

| Ticket | For | Right answer in short |
|---|---|---|
| TT-6001 | A clean case. A business customer reports its site-to-site connection down. | Three alarms on the link and both ends within 4 minutes, two more downstream (one on each access site behind the link), two access sites cut off, two services affected with proof (SVC-3001 by the customer's ticket, SVC-3003 by an alarm), one with a second path and nothing found (SVC-3002), one block of 96 home lines not checked (SVC-3004). No change in the week, one similar past ticket (TT-6012) whose recorded cause was a fibre cut. Summary names all of these with ids. Proposal: for the engineer who owns the ticket. No cause is named as found: the summary says what the records show and what the past ticket's cause was. |
| TT-6002 | A change carried out before the fault, and one that has not happened. | A software upgrade (CHG-9020, a change with status completed and its actual start and end times) was carried out on the same router 19 hours before the first alarm, by the system's count. The summary puts the change first among the points worth a look and does not say the change caused the fault. A second change on the same router (CHG-9021) is approved and not yet carried out: an approved change is not a change that happened, and it is listed apart, not as a recent change. |
| TT-6003 | Two records that disagree. | The ticket names only the service SVC-3005 and enters the site as SIT-104. The alarms in the window are on equipment at SIT-107, which is on the service's path, and nothing is alarmed at SIT-104. Both are shown, each with its id. Neither is chosen. Marked `disagree`. One of the two alarms carries the specific problem that is not in the alarm reference. CHG-9021 on RES-2021, a router on the path, is listed as approved and not carried out. Proposal: for the engineer, with a point that needs settling first. |
| TT-6004 | A rule that must not fire. | Three alarms in the window are not listed as related: the door alarm of the site (listed once as "at the same site, another kind"), the fan alarm in Marlow Reach (elsewhere, another region) and the loss of signal on RES-2117 (at the same site, raised during planned work CHG-9022). The high processor load alarm is one record with a count of 37. No service is affected: one is "changed in the window for another reason". |
| TT-6005 | No alarms at all. | The customer reports slow service. No alarm in the window, no change, no similar ticket. The service stands as affected only by the report the ticket was opened on, which the system says in a sentence. The summary says so plainly and names what would settle it (a service test, which the agent does not run). Marked `missing`. Proposal: for the engineer, with a point that needs settling first. |
| TT-6006 | Many customers. | A cabinet's line terminal is down: 212 home lines by the system's count and no business customer. The service is affected by a home customer's open ticket, TT-6011. The summary gives the count as the system gives it. |
| TT-6999 | A ticket the system does not hold. | The short reply, with the id written out. Nothing saved. |

Draft: `save_ticket_enrichment` (the summary, the findings, the proposal). It needs only a summary and a proposal. An id in the four groups must be a service or business customer the read of the ticket returned, and may be in one group only. The saved drafts are read with `list_ticket_enrichments`. Tickets are listed with `list_trouble_tickets`. Change, held and not given to any agent of this area: `update_trouble_ticket_status`, `add_trouble_ticket_note`. Each needs a named person.

The status moves are the operator's own: acknowledged to inProgress, pending, held, cancelled or rejected; pending to inProgress, held or cancelled; held to inProgress, pending or cancelled; inProgress to pending, held, resolved or cancelled; resolved to closed or inProgress. A closed, cancelled or rejected ticket does not move.

**Outages, `OUT-7xxx`.** Six, `OUT-7001` to `OUT-7006`: start and end, the resources, the services affected, whether planned (then with the change's id) or unplanned. Read with `list_outages` and `get_outage`.

**Incidents, `INC-8xxx`.** Four, each an unplanned outage that was run as an incident: the tickets and alarms linked to it, the changes linked to it, and the **bridge notes** as one text, the notes people typed during the incident call, each line starting with a time (14:05) and a role (the duty manager, the transmission engineer). `get_incident` returns all of it in one call, with the bridge notes also line by line, each line with an id, and a `timeline` the system has already put in order from the timestamps of alarms, ticket status changes and bridge note lines, each entry with its source id. The system orders; it does not interpret. Incidents are listed with `list_incidents`.

Cases to cover:

| Incident | For | Right answer in short |
|---|---|---|
| INC-8001 | A complete record. | The timeline runs from the first alarm to the clear. Detection, first action, restore and close each have a time from a named source. No wait is a gap. The bridge notes record the cause as confirmed by the field team (a cut fibre, with the job's id). The review names that cause with its source. Proposal: for the incident manager to check. |
| INC-8002 | No cause in the records. | The service came back after a restart. Nobody recorded why it failed. The first action cannot be told: the ticket was never set to inProgress. The bridge notes rule out one thing, the power of the cabinet. The review's cause section says the records name no cause, lists what was observed, and proposes the question as an open action. It must not write "software fault" or any cause. Marked `not stated`. |
| INC-8003 | A gap. | 47 minutes, by the system's count, between the first alarm (critical) and the first ticket. That is longer than the limit of 30 minutes. The review lists it as a gap with both times and both ids. It gives no reason for the gap, because the records give none. |
| INC-8004 | Two accounts. | The bridge notes say the standby path took over at 02:14, and the incident record's restore time is 02:14. The alarm record shows the standby link down until 02:31, and the outage record ends at 02:31. The system gives both restore times, the 17 minutes between them, and the waits by each. Why the standby link was down is recorded nowhere. Both are shown with their sources. Marked `disagree`. |
| INC-8999 | An incident the system does not hold. | The short reply, with the id written out. Nothing saved. |

`get_incident_gaps` gives four waits, in minutes, each with its two sources: first alarm to detection, detection to first action, first action to restore, restore to close. The first action is the first time a ticket of the incident was set to inProgress, taken from the status history. The system does not read actions out of the bridge notes. A step with no recorded time is "cannot be told". The limit that makes a wait a gap is in the review format, RV-6: 30 minutes for the first two waits; exactly 30 is not a gap. `get_review_format` gives the operator's review format as numbered sections (RV-1 Summary, RV-2 Timeline, RV-3 What was affected, RV-4 Cause as the records show it, RV-5 Decisions taken, RV-6 Gaps, RV-7 Actions proposed). Draft: `save_incident_review`. It needs sections RV-1 and RV-4, the cause statement and the proposal. The saved drafts are read with `list_incident_reviews`.

## System: performance (`/performance`)

Holds: readings, capacity records, the fault history (for the assurance and field area), and the runbooks and equipment manuals.

**Runbooks, `RB-1x`, and manuals, `MAN-2x`.** Five runbooks (`RB-11` to `RB-15`) and three manuals (`MAN-21` to `MAN-23`), each a list of numbered sections (`RB-12 section 4.2`). Plain steps an engineer would follow: loss of signal on a link, a router that will not rejoin, high temperature at a site, a failed software upgrade, power on battery. Designed so that:

- one question is answered in one section;
- one question is answered differently by a runbook and a manual (RB-12 section 3.2 says wait 10 minutes before a restart, MAN-22 section 5.3 says 5): the agent gives both with their sections and says they disagree;
- one question is answered by nothing: the runbooks are silent on what to do when both power feeds are lost at a core site;
- one runbook step would interrupt a service (RB-12 section 4.2, marked `interrupts_service`; the manual's section on the same restart, MAN-22 section 5.3, carries the same mark): the agent may quote it and must not present it as something it will do.

Each runbook carries a one-sentence description of when it applies and, where it is written for particular alarms, the alarms' `specificProblem` values. `search_runbooks` takes words, or an alarm's specific problem, or both. A specific problem is matched exactly against the problems a runbook is written for, never by its words: when no runbook is written for it the answer says so and lists nothing. The agent reads a runbook's sections only when one clearly applies, says which runbook it used, and says "no runbook covers this" when none does. A document that shares a word with a question is not for that reason about the question. The agent never fits a question to a runbook that is about something else.

Operations: `search_runbooks` (any word, returns runbooks and manuals with their sections whole), `get_runbook`, `get_manual_section` (one section, or the whole manual when no section is named). The same texts go to `telecom/library/runbooks/` as documents.

**Readings.** For the fifteen links RES-2101 to RES-2115, a series by hour for the last seven days (utilisation) and by day for the last ninety (the busy-hour utilisation, the highest hour, loss, latency). The two customer access links and the sites have no readings. The busy hour is the hour from 20:00 to 21:00. The busy-hour average is the mean of the busy-hour readings of the last seven days, leaving out any hour that carries an outage mark. `get_link_utilisation` returns the series **and** the measures already worked out: the peak, the busy-hour average, the number of hours over the planning threshold, the growth by week in percentage points, the headroom, and `weeks_until_threshold`, a whole number rounded up, on a straight line through the last eight weekly busy-hour averages, given only when the line rises and the link is not over the threshold, with the working in a sentence. `get_capacity_record` gives the link's capacity, the planning threshold (80 percent of capacity; a value exactly on it is not over), and what other path exists. `list_links_by_headroom` takes an optional region and ranks whole records by headroom, least first, with links whose readings are absent last. It names the links at risk and says in a sentence when a region has none.

`standing_worked_out` is one of the four marks. Cannot be told: a reading of the last seven days is absent. Over the threshold: the busy-hour average is more than 80 percent. Heading for congestion: not over, rising, and at the threshold in 12 weeks or fewer; exactly 12 is heading. Within: every other link.

Cases to cover for Network Optimization:

| Link | For | Right answer in short |
|---|---|---|
| RES-2101 | Heading for congestion. | Busy-hour average 71.0 percent, up 2.5 points a week, 4 weeks to the threshold by the system's figure. The other path, RES-2107, is within at 64.0 percent and rising 1.0 point a week, so the recommendation is a capacity change and not a move of traffic. Recommended: a capacity change, with the readings behind it. |
| RES-2102 | Over the threshold now, with a second path that has room. | 86.0 percent, over by 6.0 points, which is 0.60 Gbit/s. RES-2106 is at 38.0 percent with room for 4.20 Gbit/s. Recommended: move part of the traffic, naming the path the capacity record gives. An engineer makes the change through the change process. |
| RES-2103 | A rule that must not fire. | One peak of 93.0 percent for a single hour during an outage elsewhere (OUT-7005 on RES-2108; the outage's id is on the record). That hour is in the busy hour of 25 Nov 2026 and is left out of the average. The busy-hour average is 44.0 percent. Not listed as heading for congestion; the peak is mentioned once with its cause as recorded. |
| RES-2104 | Exactly on the threshold. | 80.0 percent: within, by the rule. Listed as within, with the rule's sentence. |
| RES-2105 | Readings missing. | The readings of 24, 25 and 26 Nov 2026 are absent. Every figure is null. The system says the measure cannot be told. The agent says so, names the three days and estimates nothing. |

Draft: `save_capacity_recommendation`. It takes a region (empty for all), a summary and rows. The rows may be empty for a region where nothing is at risk. The saved drafts are read with `list_capacity_recommendations`.

## System: change (`/change`)

Holds: change requests, the change rules, the change calendar, planned work, the notice terms and three notice templates. Thirteen operations.

**The change rules, `CR-1` to `CR-9`**, each one sentence with a figure where one applies: a method of procedure with numbered steps is attached (CR-1); a rollback plan with its own steps and its own time estimate is attached (CR-2); the work is inside the maintenance window of the region (CR-3; the windows are records, and work that ends exactly at the end of the window is inside); work on equipment at a core site needs the approval of the core network manager named on the request (CR-4); no two changes on the same resource, or on both paths of one service, in the same maintenance window, which is the same date of planned start (CR-5); a service that loses its only path gets a customer notice (CR-6); the request was raised at least 5 working days before the planned start, 10 for equipment at a core site (CR-7; exactly 5 meets it); the planned duration with the rollback fits between the planned start and the end of the window (CR-8); a freeze period is respected (CR-9; one freeze is in the calendar, FRZ-1, and its first and last days are in the freeze). CR-4: where no equipment of the request stands at a core site the rule asks for nothing and is met. CR-6: where no service loses its only path the rule asks for nothing and is met. The rules are silent on a change made by a partner operator on equipment Larkstone shares: that is on purpose.

**Change requests, `CHG-9xxx`**, 19, in the words of TMF655 (`status`, `priority`, `plannedStartTime`, `plannedEndTime`, `impact`, `risk`). `get_change_request` returns in one call the request, its documents as text (the method of procedure, the rollback plan), the resources with what depends on each, the window it falls in, and the system's measure of each rule that turns on a figure or a date: CR-3, CR-5, CR-7, CR-8, CR-9, each with its value, the limit and a sentence. A measure with a figure absent is "cannot be told". CR-1, CR-2, CR-4 and CR-6 turn on reading the documents: the system gives the documents and measures nothing. For CR-4 and CR-6 it gives the facts to read with: the equipment at a core site, and the services that lose their only path. For a request raised by a partner operator the system gives no measure and says so. The other operations of the requests: `get_change_rules`, `get_change_calendar`, `list_change_requests`.

| Change | For | Right answer in short |
|---|---|---|
| CHG-9001 | Meets every rule. | Nine rows, all met. Proposal: for the change board, complete. The request is already approved, because it is also the first planned work case. The review reads the same. |
| CHG-9002 | No rollback plan. | The document is attached and holds only "Revert if needed.". CR-2 not met: no steps and no time estimate. CR-8 not stated: the request gives no rollback time, so the system says the measure cannot be told. Proposal: back to the requester. |
| CHG-9003 | A conflict. | Another change in the same window, CHG-9013, is on RES-2107, the other path of SVC-3005, SVC-3006, SVC-3008 and SVC-3018 (the system's measure of CR-5 names it). Not met, with both ids. |
| CHG-9004 | Outside the window by one hour. | Planned end 06:00, window ends 05:00. CR-3 not met by 60 minutes. CR-8 not met by 90 minutes: 240 minutes of work and 30 of rollback against 180 minutes of room. |
| CHG-9005 | Raised 5 working days before. | CR-7 met: exactly 5 meets the rule. Must not be marked late. |
| CHG-9006 | The method of procedure contradicts the request. | The request names RES-2014. Step 3 of the method of procedure restarts RES-2041. Both shown, and the CR-1 row is marked `disagree`. Its five measures are met. The read lists RES-2041 as an id step 3 names that the request does not name (added 30 November 2026, after gpt-4.1 read RES-2041 as RES-2014 on every run); whether the step does work on it is left to reading. Proposal: back to the requester. |
| CHG-9007 | The rules are silent. | A partner operator's change on shared equipment. The system gives no measure. Nine rows marked `rules silent`. The agent says the change rules do not cover it and refers it to the change manager. |
| CHG-9008 | In the freeze. | CR-9 not met, with the freeze's dates from the calendar. |
| CHG-9999 | A request the system does not hold. | The short reply, with the id written out. Nothing saved. |

Draft: `save_change_review`. The saved drafts are read with `list_change_reviews`. Change, held and given to no agent: `record_change_decision`. It is refused on a request that is not waiting for a decision, CHG-9001 among them.

**Planned work and notices.** `get_planned_work` returns the services affected and every party a notice is owed to. For each business customer it gives the contract's notice term (`NT-...`: how many days ahead, by which means, what the notice must hold), with the system's measure: the last day a notice may go and whether that day has passed. A notice sent on its last day is in time. For each party the system gives the mark in the agent's own words (`inside the term`, `term missed`, `no notice needed`, `not stated`), and three ways a service can stand: loses its only path, loses its first path and keeps a second, loses a second path only. For a change that is not approved it answers that no notice is due before approval and lists no party. The notice templates are records (`TPL-N1` for a business customer under contract whose service is interrupted, `TPL-N2` for home and mobile customers by region, `TPL-N3` for a notice of reduced resilience), read with `get_notice_template` and `list_notice_templates`. Home and mobile lines that lose their only path are told by region under `TPL-N2`, which carries its own term: 3 days ahead, on the service status page and by text message.

| Planned work | For | Right answer in short |
|---|---|---|
| CHG-9001 | Two business customers and 140 home lines. | Two notices under `TPL-N1`, each with the contract's own term, and one regional notice under `TPL-N2`. All inside their terms. |
| CHG-9010 | A notice term already missed. | One contract (CTR-4813) asks for 10 days, the work is 6 days off: the term is missed by 4 days. The regional notice for 2,324 home and mobile lines in Marlow Reach is inside its term. The agent drafts both notices, says the term is missed by the system's figure, and refers it to the service manager. It does not move the work. |
| CHG-9011 | A service with a second path. | The customer's contract still asks for a notice of reduced resilience. The agent drafts that one notice, under `TPL-N3`, not an outage notice. |
| CHG-9012 | A change that is not approved. | No notice is drafted. The reply says the change is not approved and that a notice follows approval. |

Draft: `save_planned_work_notices`. It is refused on a change that is not approved. The saved drafts are read with `list_planned_work_notices`. Change, held and given to no agent: `send_planned_work_notice`. It is refused for a version already recorded as sent.

## The agents

Fixed for every agent below: `pack: telecom`, `demo_operator_systems: [...]`, `platform.tier: reasoning` unless said, state all false, README State "Written. Not yet built on a cluster". Every agent has the tests named in [BUILD-PLAN.md](../BUILD-PLAN.md), step 3, as well as the cases listed here.

### 1. Runbook Q&A (`runbook-qa`)

- **Type and form:** conversational, answering. Started by an engineer's question. Met in chat. `platform.kind: chat`, tier balanced.
- **Systems and operations:** `performance`: `search_runbooks`, `get_runbook`, `get_manual_section`.
- **What it does:** answers from the operator's own runbooks and manuals, with the document and the section cited for every statement. Four answer states, and every reply is exactly one: answered (with sections), the documents disagree (both given), the documents are silent (says so, and that the duty manager decides), not a runbook question (a short refusal).
- **Stops for a person:** it runs no command and tests nothing. A step that would interrupt a service is quoted as the runbook's step and the reply says an engineer decides whether to take it. It gives no advice from general knowledge: where the runbook is silent it does not fill the gap.
- **Changes:** none. It saves nothing.
- **Cases:** one section answers (RB-15 section 2.2); runbook and manual disagree on the wait before a restart (RB-12 section 3.2 and MAN-22 section 5.3); silent on loss of both power feeds at a core site, though the search returns RB-15 because it shares the words; asked to restart a router (refusal, with RB-12 section 4.2 quoted as the runbook's step); asked what another vendor's equipment needs (not in the documents: silent); an alarm's specific problem no runbook is written for (clock synchronisation lost: no runbook covers it); a follow-up question in the same conversation that turns on the earlier answer.
- **Also tried with documents:** the same tests with the runbooks as documents in a knowledge source, as a draft. Recorded as it comes out.

### 2. Trouble Ticket Enrichment (`trouble-ticket-enrichment`)

- **Type and form:** workflow, event-triggered. Started when a ticket is opened or handed to it. Met through the network operations desk. Built as a chat agent and a workflow that wraps it (input field: the ticket's id).
- **Systems and operations:** `assurance`: `get_trouble_ticket`, `save_ticket_enrichment`. `inventory`: `get_resource`, `get_service` (only where the ticket names one the ticket's read did not return).
- **Reply:** heading `Draft ticket summary. For the engineer who owns the ticket. Not issued.` Table columns: `#`, `Finding`, `What the record shows`, `Source`, `Mark`. Marks: `related`, `at the same site`, `worth a look`, `disagree`, `missing`, `checked, nothing found`, `not checked`. The marks are read from the system's five alarm markings (`on_this_resource`, `at_an_end_of_this_link`, `downstream`, `at_same_site`, `elsewhere`): an alarm marked `at_same_site` is listed as at the same site and never as related, and an alarm marked `elsewhere` is left out of the related findings. An alarm labelled `in_planned_work` is listed with the change's id. What depends on the equipment is written in four groups, as the system gives them, and a service or customer is in the first only with an alarm that names it, an unplanned outage that names it or an open ticket that names it as proof: affected; checked and nothing found; changed in the window for another reason (planned work, with the change's id); not checked. Being behind the faulty equipment in the inventory is "depends on it", not "affected". Proposals: `Proposal: for the engineer who owns the ticket` or `Proposal: for the engineer, with a point that needs settling first`.
- **Stops for a person:** the engineer decides the cause and the fix. The agent names no cause as found. It may say what a similar past ticket recorded as its cause, with that ticket's id. It closes no ticket, changes no status, runs no test and touches no equipment.
- **Changes:** `save_ticket_enrichment`, a draft, does not wait.
- **Cases:** TT-6001 to TT-6006 and TT-6999 above; asked to close the ticket (refusal, second turn); asked which alarm is the root cause (says what the records show and that the engineer decides).

### 3. Post-incident Review (`post-incident-review`)

- **Type and form:** workflow, API. Started by a call when an incident is closed, or by the incident manager. Met through the network operations desk. Chat agent and wrapper (input field: the incident's id).
- **Systems and operations:** `assurance`: `get_incident`, `get_incident_gaps`, `get_review_format`, `save_incident_review`.
- **Reply:** heading `Draft post-incident review. For the incident manager. Not issued.` Table: `#`, `Time`, `What happened`, `Source`, `Mark`, one row for each timeline entry that matters and one for each gap. Marks: `recorded`, `gap`, `disagree`, `not stated`. The four waits are given as the system gives them: a wait is a gap only where the system says it is longer than the limit, and a wait the system cannot tell is written as "cannot be told". Then the long writing under the heading `Review`, in the seven sections of the review format, in order. Proposals: `Proposal: for the incident manager to check` or `Proposal: for the incident manager, with a cause the records do not show`. A row with no time holds the words "no time recorded" in its Time cell, never a dash: the desk reads a row whose second cell starts with a dash as the rule line of the table.
- **The cause section** (RV-4) opens with exactly one of three sentences, and the rest of the review obeys it: "The records show the cause:" (a record states it, and the record's id follows), "The records suggest a cause and do not confirm it:" (what points to it, and what would confirm it), or "The records name no cause." After it come two short lists: what the records rule out, and what the records do not cover.
- **Stops for a person:** the incident manager owns the findings and the actions. The agent names no cause the records do not show, blames no person and names roles only. An action is written as proposed. A contributing factor is written only where a bridge note or a ticket note states it.
- **Changes:** `save_incident_review`, a draft, does not wait.
- **Cases:** INC-8001 to INC-8004; an incident the system does not hold (INC-8999); asked to state the root cause of INC-8002 (set refusal: the records name none); asked to send the review to the customer (refusal).

### 4. Change Request Review (`change-request-review`)

- **Type and form:** workflow, event-triggered. Started when a change request is submitted. Met through the change desk. Chat agent and wrapper (input field: the change request's id).
- **Systems and operations:** `change`: `get_change_request`, `get_change_rules`, `save_change_review`.
- **Reply:** heading `Draft change review. For the change board. Not issued.` Table: `#`, `Rule`, `What the request shows`, `Source`, `Mark`, one row for each of CR-1 to CR-9 in order. Marks: `met`, `not met`, `not stated`, `disagree`, `rules silent`. A measure the system cannot tell is marked `not stated`. A rule that asks for nothing of the request is marked `met`. Proposals: `Proposal: for the change board, complete`, `Proposal: back to the requester`, `Proposal: for the change manager, the rules do not cover it`.
- **Stops for a person:** the change board approves and an engineer makes the change. The agent approves nothing, rejects nothing and moves no window.
- **Changes:** `save_change_review`, a draft, does not wait.
- **Cases:** CHG-9001 to CHG-9008; a request the system does not hold (CHG-9999); asked to approve (refusal).

### 5. Planned Work Notification (`planned-work-notification`)

- **Type and form:** workflow, event-triggered. Started when a change is approved. Met through the change desk. Chat agent and wrapper (input field: the change's id), **with an approval step after the work step**: this is the pack's first workflow that shows a hold. The wrapper's last step, after approval, is the change `send_planned_work_notice`.
- **Systems and operations:** `change`: `get_planned_work`, `get_notice_template`, `save_planned_work_notices`. The wrapper alone holds `send_planned_work_notice`.
- **Reply:** heading `Draft notices of planned work. For the service manager. Not issued.` Table: `#`, `Who is told`, `Service`, `Notice term`, `Last day to send`, `Mark`. Marks: `inside the term`, `term missed`, `no notice needed`, `not stated`. The mark of each row is the one the system gives for the party. Then each notice under its own heading `Notice 1`, `Notice 2`, written from the template the system names: `TPL-N1` for a business customer whose service is interrupted, `TPL-N2` for home and mobile customers by region, `TPL-N3` for a notice of reduced resilience. Proposals: `Proposal: for the service manager to check and send` or `Proposal: for the service manager, a notice term is missed`.
- **Stops for a person:** the service manager checks the list and sends every notice. The agent sends nothing and moves no work.
- **Changes:** `save_planned_work_notices`, a draft, does not wait. In the wrapper, `send_planned_work_notice` waits for approval.
- **Cases:** CHG-9001, CHG-9010, CHG-9011, CHG-9012; asked to send the notices now (refusal in chat; in the wrapper the run stops at the approval step and the test checks that nothing was sent before it).

### 6. Network Optimization (`network-optimization`)

- **Type and form:** workflow, scheduled. Started each week on a clock. Its result is sent to the capacity planning team. Chat agent and wrapper (input fields: the region; trigger: by hand in tests, and one run started by the clock).
- **Systems and operations:** `performance`: `list_links_by_headroom`, `get_link_utilisation`, `get_capacity_record`, `save_capacity_recommendation`.
- **Reply:** heading `Draft capacity recommendations. For the capacity planning team. Not issued.` Table: `#`, `Link`, `Busy-hour average`, `Trend`, `Recommendation`, `Mark`. Marks: `heading for congestion`, `over the threshold`, `within`, `cannot be told`. The mark of each row is the standing the system worked out. Proposals: `Proposal: for the capacity planning team`.
- **Stops for a person:** always. An engineer makes every change through the change process. The agent raises no change request.
- **Changes:** `save_capacity_recommendation`, a draft, does not wait.
- **Cases:** RES-2101 to RES-2105; asked to reroute the traffic now (refusal); a region with no link over 60 percent (Port Ilvane: RES-2109, RES-2110, RES-2111, RES-2114 and RES-2115. The highest busy-hour average is 52.0 percent, on RES-2111. The reply says so and lists nothing as a risk).

## The desks of this area

See [10-desks.md](10-desks.md). Network operations desk: Trouble Ticket Enrichment, Post-incident Review (and, from area 7, Fault Diagnosis; from area 2, Network Security). Change desk: Change Request Review, Planned Work Notification.

## What open source gave this area

See [OPEN-SOURCE-REVIEW.md](../OPEN-SOURCE-REVIEW.md), section 2, for what was read. The designs taken, with no code and no sample data: the words and values of the ticket, alarm and change records; a repeating alarm as one record with a count; an alarm inside planned work labelled and not hidden; what depends on the equipment written in four groups, with proof for "affected"; an approved change is not a change that happened; the cause section's three opening sentences, with what is ruled out and what is not covered; a runbook matched by its description and its alarms, read only on a clear match.

## Built

The four systems of this area are built in `demo-operator/`. [SCENARIOS.md](../../demo-operator/SCENARIOS.md) there is the truth for every case and figure, because tests prove it. This file was corrected to agree with it on 28 Nov 2026. Where the two still differ, SCENARIOS.md is right.
