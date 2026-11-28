# Scenarios: the cases and their right answers

Larkstone Telecom is invented, and so is every person, business, site, piece of equipment, ticket and record below.

This page lists every case the invented operator holds, what each is for, and the right answer with its figures as the service gives them. The tests in `tests/` prove every answer on this page against the running service. An agent's tests are written from this page, and a person reading it alone can mark an agent's work.

The right answers are written for the operator date **2026-11-28** (`OPERATOR_TODAY=2026-11-28`). The operator has a pinned date and no clock. A time in the data is a day counted from the operator date and a time of day. Every count of minutes, hours, days and working days on this page is a figure the service returns. No agent works one out.

The design these cases come from is in [telecom/spec](../telecom/spec/00-operator-and-rules.md). Where this page and the design differ, this page is right.

Sections: [inventory](#inventory-system-inventory), [assurance](#assurance-system-assurance), [performance](#performance-system-performance), [change](#change-system-change).

## Inventory (system: inventory)

The inventory holds the network and works out what depends on what. No agent of the first group has a case that lives in the inventory alone. Its figures are the ground the cases of the other systems stand on, so they are written here once.

### The network

Three regions: Port Ilvane (the core), Marlow Reach and Tallowby. Twelve sites, 17 pieces of equipment, 17 links, 18 services.

| Site | Name | Region | Kind | Equipment |
|---|---|---|---|---|
| SIT-101 | Port Ilvane Core North | Port Ilvane | core site | RES-2001 core router, RES-2002 log collection server |
| SIT-102 | Port Ilvane Core South | Port Ilvane | core site | RES-2003 core router |
| SIT-103 | Port Ilvane East Exchange | Port Ilvane | aggregation site | RES-2011 aggregation router |
| SIT-104 | Marlow Reach Exchange | Marlow Reach | aggregation site | RES-2021 aggregation router |
| SIT-105 | Tallowby Exchange | Tallowby | aggregation site | RES-2051 aggregation router |
| SIT-106 | Marlow Reach South Exchange | Marlow Reach | aggregation site | RES-2022 aggregation router |
| SIT-107 | Kestrel Hill radio site | Marlow Reach | access site (radio site) | RES-2041 access switch, RES-2042 radio unit |
| SIT-108 | Fenwick Lane cabinet | Marlow Reach | access site (fibre cabinet) | RES-2043 access switch, RES-2044 fibre line terminal |
| SIT-109 | Tallowby Down radio site | Tallowby | access site (radio site) | RES-2061 access switch, RES-2062 radio unit |
| SIT-110 | Orchard Road cabinet | Tallowby | access site (fibre cabinet) | RES-2063 fibre line terminal |
| SIT-111 | Lantern Wharf radio site | Port Ilvane | access site (radio site) | RES-2012 access switch, RES-2013 radio unit |
| SIT-112 | Saltmarsh Lane cabinet | Port Ilvane | access site (fibre cabinet) | RES-2014 fibre line terminal |

Models are invented and named by role: core router LR-9, aggregation router AR-4, access switch AS-2, radio unit RU-7, fibre line terminal FT-3, log collection server LS-2, optical link OL-10 (10 Gbit/s) and OL-1 (1 Gbit/s).

| Link | From | To |
|---|---|---|
| RES-2101 | RES-2001 core North | RES-2021 Marlow Reach |
| RES-2102 | RES-2001 core North | RES-2051 Tallowby |
| RES-2103 | RES-2003 core South | RES-2022 Marlow Reach South |
| RES-2104 | RES-2021 Marlow Reach | RES-2041 Kestrel Hill |
| RES-2105 | RES-2051 Tallowby | RES-2061 Tallowby Down |
| RES-2106 | RES-2003 core South | RES-2051 Tallowby |
| RES-2107 | RES-2003 core South | RES-2021 Marlow Reach |
| RES-2108 | RES-2001 core North | RES-2022 Marlow Reach South |
| RES-2109 | RES-2001 core North | RES-2011 Port Ilvane East |
| RES-2110 | RES-2003 core South | RES-2011 Port Ilvane East |
| RES-2111 | RES-2001 core North | RES-2003 core South |
| RES-2112 | RES-2022 Marlow Reach South | RES-2043 Fenwick Lane |
| RES-2113 | RES-2051 Tallowby | RES-2063 Orchard Road |
| RES-2114 | RES-2011 Port Ilvane East | RES-2012 Lantern Wharf |
| RES-2115 | RES-2012 Lantern Wharf | RES-2014 Saltmarsh Lane |
| RES-2116 | RES-2011 Port Ilvane East | the premises of Ilvane Cold Stores |
| RES-2117 | RES-2051 Tallowby | the premises of Downland Freight |

Every aggregation router has one link to each core router. Saltmarsh Lane is reached only through Lantern Wharf, so the one link RES-2114 carries two sites.

### The services

| Service | Kind | Customer | Contract | Lines | Path, from the customer's end to the core |
|---|---|---|---|---|---|
| SVC-3001 | business site-to-site connection | CUS-1127 Garnock Marine Supplies | CTR-4811 | - | RES-2012, RES-2114, RES-2011, RES-2109, RES-2001 |
| SVC-3002 | business internet access | CUS-1128 Ilvane Cold Stores | CTR-4812 | - | the same, with a second way in to RES-2011 by RES-2116 |
| SVC-3003 | mobile cell coverage | - | - | 1,840 mobile | RES-2013, RES-2012, RES-2114, RES-2011, RES-2109, RES-2001 |
| SVC-3004 | block of home broadband lines | - | - | 96 home | RES-2014, RES-2115, RES-2012, RES-2114, RES-2011, RES-2109, RES-2001 |
| SVC-3005 | mobile cell coverage | - | - | 2,260 mobile | RES-2042, RES-2041, RES-2104, RES-2021, RES-2101, RES-2001 |
| SVC-3006 | business internet access | CUS-1129 Kestrel Print Works | CTR-4813 | - | RES-2041, RES-2104, RES-2021, RES-2101, RES-2001 |
| SVC-3007 | block of home broadband lines | - | - | 212 home | RES-2044, RES-2043, RES-2112, RES-2022, RES-2103, RES-2003 |
| SVC-3008 | business site-to-site connection | CUS-1130 Marlow Reach Dairy Cooperative | CTR-4814 | - | RES-2021, RES-2101, RES-2001 |
| SVC-3009 | business internet access | CUS-1131 Fenwick Lane Veterinary Group | CTR-4815 | - | RES-2043, RES-2112, RES-2022, RES-2103, RES-2003 |
| SVC-3010 | business site-to-site connection | CUS-1132 Reach Valley Timber | none held | - | RES-2022, RES-2103, RES-2003 |
| SVC-3011 | business internet access | CUS-1133 Orchard Road Surgery | CTR-4816 | - | RES-2063, RES-2113, RES-2051, RES-2102, RES-2001 |
| SVC-3012 | business internet access | CUS-1134 Tallowby Seed Merchants | CTR-4817 | - | RES-2063, RES-2113, RES-2051, RES-2102, RES-2001 |
| SVC-3013 | block of home broadband lines | - | - | 140 home | RES-2063, RES-2113, RES-2051, RES-2102, RES-2001 |
| SVC-3014 | mobile cell coverage | - | - | 1,480 mobile | RES-2062, RES-2061, RES-2105, RES-2051, RES-2102, RES-2001 |
| SVC-3015 | business site-to-site connection | CUS-1135 Downland Freight | CTR-4818 | - | RES-2061, RES-2105, RES-2051, RES-2102, RES-2001, with a second way in to RES-2051 by RES-2117 |
| SVC-3016 | business internet access | CUS-1136 Quayside Chambers | CTR-4819 | - | RES-2011, RES-2109, RES-2001 |
| SVC-3017 | business internet access | CUS-1137 Tallowby Agricultural College | none held | - | RES-2051, RES-2102, RES-2001 |
| SVC-3018 | block of home broadband lines | - | - | 64 home | RES-2042, RES-2041, RES-2104, RES-2021, RES-2101, RES-2001 |

### What depends on what: the figures other cases rest on

`get_resource` gives these. An agent uses them as given and counts nothing.

| Equipment or link | Right answer |
|---|---|
| RES-2114 (link to Lantern Wharf) | Four services rest on it. SVC-3001, SVC-3003 and SVC-3004 have no second path. SVC-3002 has a second path through RES-2116. Two business customers: CUS-1127 Garnock Marine Supplies and CUS-1128 Ilvane Cold Stores. 96 home lines and 1,840 mobile lines. Equipment that loses every way to the core: RES-2012, RES-2013, RES-2014 and the link RES-2115. Two sites lose every way to the core: SIT-111 and SIT-112. |
| RES-2044 (line terminal, Fenwick Lane) | One service, SVC-3007, with no second path. 212 home lines. No business customer. Nothing downstream. |
| RES-2063 (line terminal, Orchard Road) | Three services, none with a second path: SVC-3011 (CUS-1133 Orchard Road Surgery), SVC-3012 (CUS-1134 Tallowby Seed Merchants) and SVC-3013 with 140 home lines. |
| RES-2021 (aggregation router, Marlow Reach) | Four services, none with a second path: SVC-3005, SVC-3006, SVC-3008, SVC-3018. Two business customers. 64 home lines and 2,260 mobile lines. Downstream: RES-2041, RES-2042, RES-2104, and the site SIT-107. |
| RES-2101 (core North to Marlow Reach) | The same four services, each with a second path through RES-2107. No site is cut off. |
| RES-2102 (core North to Tallowby) | Every service on it has a second path through RES-2106. |
| RES-2117 (second way in of Downland Freight) | One service, SVC-3015, which keeps its first path through RES-2105. Losing RES-2117 cuts nothing: it takes away the second path. |
| RES-2105 (Tallowby to Tallowby Down) | SVC-3014 has no second path. SVC-3015 has a second path through RES-2117. |
| RES-2002 (log collection server) | No service rests on it. |

`get_service` gives the path with each part named and, for each part, what happens to the service if that part fails. For SVC-3001: no second path for RES-2012, RES-2114 and RES-2011; a second path through RES-2110 for RES-2109 and RES-2001.

### A record the inventory does not hold

`get_resource` for RES-2999, `get_service` for SVC-3999 and `get_site` for SIT-199 each answer 404 with the id written out. A search that finds nothing answers 200 with an empty list and a sentence that says what was looked for.

### Things to know

- To depend on equipment is not to be affected by a fault on it. The inventory says what rests on what. Whether a service is down is for the alarms, the outages and the tickets of the assurance system to show.
- A block of home lines gives a count of lines, never a list of people. A mobile cell gives the count of mobile lines it carries.
- The region of a link is the region of its end farther from the core.
- A site is listed as losing every way to the core only when everything at it is cut off. The site of the failed equipment itself is not listed.
- The inventory holds the customer's id and name and the contract's id for a business service. The customer's record and the contract are for the customer and business systems, which later groups build.
- Every operation of the inventory reads. The first group saves nothing in it.

## Assurance (system: assurance)

The assurance system holds 38 alarms (ALM-5001 to ALM-5038, numbered in the order they were raised), 14 trouble tickets (TT-6001 to TT-6014), 6 outages (OUT-7001 to OUT-7006), 4 closed incidents with their bridge notes (INC-8001 to INC-8004), the alarm reference (13 specific problems) and the review format (RV-1 to RV-7). Every figure below is for the operator date 28 Nov 2026 and is what the service returns. Change requests are read from the change system.

### How the system marks an alarm

The system marks each alarm against the equipment asked about with exactly one word. It says where the alarm sits. It never says which alarm is the cause.

| Marking | Meaning |
|---|---|
| `on_this_resource` | The alarm is on the equipment asked about. For a ticket that names only a service: on any piece of equipment or link of the service's path. |
| `at_an_end_of_this_link` | The equipment asked about is a link and the alarm is on the equipment at one of its two ends. |
| `downstream` | The alarm is on equipment, or at a site, that loses every way to the core when the equipment asked about fails. |
| `at_same_site` | The alarm is at a site of the equipment asked about and is none of the three above. |
| `elsewhere` | None of these. |

An environment alarm (door open, mains power lost, running on battery, high temperature) is an alarm of a site: its `alarmedObject` is the site. Every other alarm is on a piece of equipment or a link. An alarm raised while a change was being carried out on its own equipment carries `in_planned_work: true` and the change's id. It is labelled, not hidden. An alarm that fired again and again is one record with `repeat_count`, `first_raised` and `last_raised`.

`get_trouble_ticket` gives the whole case in one call. The window runs from 120 minutes before the ticket was created to 60 minutes after, edges included, and holds every alarm of the whole network raised in it. `minutes_from_anchor` counts from the time the ticket was created (negative: the alarm came first). `minutes_after_first_alarm` counts from the first alarm on the ticket's equipment.

### What depends on the equipment: the four groups

For each service that rests on the ticket's equipment the system gives `standing_worked_out`:

| Standing | When |
|---|---|
| `affected` | An alarm in the window names the service (`affectedService`), or an unplanned outage names it, or an open ticket names it. The ids are given. |
| `changed in the window for another reason` | None of the above, and equipment the service rests on was under planned work in the window. The change's id and the planned outage's id are given. |
| `not checked` | None of the above, and the service is a block of home lines: the operator has no test for each line and no monitor reports on the block. |
| `checked, nothing found` | None of the above, and the service is watched by the service monitor (business services and mobile cells). |

Being behind the faulty equipment is "depends on it", never by itself "affected". A customer's own report counts as an open ticket of its own: the system then says "The only proof is the report this ticket was opened on".

### The six tickets and the one that is not held

| Ticket | For | Right answer |
|---|---|---|
| TT-6001 | A clean case. Garnock Marine Supplies (CUS-1127) reports its site-to-site connection SVC-3001 down. Created 28 Nov 2026 at 08:05, status acknowledged. Names the link RES-2114 and the service SVC-3001. | Five alarms in the window, none elsewhere. ALM-5034 link down on RES-2114 at 07:42, critical: `on_this_resource`. ALM-5035 loss of signal on RES-2011 at 07:43 and ALM-5036 loss of signal on RES-2012 at 07:46: `at_an_end_of_this_link`. The three are within 4 minutes (`minutes_from_first_to_last_on_the_equipment_and_its_ends` = 4). ALM-5037 node unreachable on RES-2013 and ALM-5038 node unreachable on RES-2014, both at 07:47: `downstream`. Two access sites lose every way to the core: SIT-111 and SIT-112. Four services rest on the link: SVC-3001 no second path, `affected` (open ticket TT-6001, this ticket); SVC-3002 has a second path through RES-2116, `checked, nothing found`; SVC-3003 no second path, `affected` (alarm ALM-5037); SVC-3004, 96 home lines, `not checked`. Business customers: 2. Mobile lines: 1,840. No change carried out in the seven days before, none approved and waiting. One similar past ticket: TT-6012, on RES-2113, same model OL-1 and same probable cause (path failure), recorded cause "A fibre cut at an excavation on Bell Street, confirmed on site by the field team (job JOB-5088)." No other open ticket. Marks: the five alarms `related`; the past ticket `worth a look`; SVC-3002 `checked, nothing found`; SVC-3004 `not checked`. Proposal: for the engineer who owns the ticket. No cause is named as found: the summary says what the records show and what the past ticket's cause was. |
| TT-6002 | A change carried out before the fault, and one that has not happened. The router RES-2021 at Marlow Reach Exchange lost its routing. Created 26 Nov 2026 at 21:30, status inProgress. | Three alarms in the window. ALM-5031 routing adjacency lost on RES-2021 at 21:14, critical: `on_this_resource`, the first alarm. ALM-5032 node unreachable on RES-2042 and ALM-5033 node unreachable on RES-2041, both at 21:15: `downstream`. One change carried out on the router in the seven days before: CHG-9020, software upgrade from 6.2.1 to 6.3.0, from 26 Nov 2026 at 01:00 to 26 Nov 2026 at 02:10, `hours_before_first_alarm` = 19 (from the end of the change at 02:10 to the first alarm at 21:14 on the same date). It goes first among the points `worth a look`, and the summary does not say the change caused the fault. CHG-9021 (replacement of a line card) is approved and not carried out, planned for 1 Dec 2026 at 01:00: it is listed apart, it is not a recent change, and an approved change is not a change that happened. Services: SVC-3005 `affected` (alarm ALM-5032, open ticket TT-6003); SVC-3008 `affected` (open ticket TT-6008); SVC-3006 `checked, nothing found`; SVC-3018, 64 home lines, `not checked`. Other open tickets: TT-6003 and TT-6008. No similar past ticket. The site on the ticket, SIT-104, agrees with the alarm. Proposal: for the engineer who owns the ticket. |
| TT-6003 | Two records that disagree. The mobile care desk reports no coverage, puts the ticket on the Kestrel Hill cell SVC-3005 and enters the site as SIT-104. Created 23 Nov 2026 at 16:40, status acknowledged. | The ticket names only a service, so the alarms are marked against the six parts of its path (RES-2042, RES-2041, RES-2104, RES-2021, RES-2101, RES-2001). Two alarms in the window, both `on_this_resource` and both at SIT-107: ALM-5019 clock synchronisation lost on RES-2041 at 16:05, and ALM-5020 radio unit fault on RES-2042 at 16:12, which names SVC-3005. `site_check_worked_out`: the ticket names SIT-104, no alarm in the window is at SIT-104, the alarms are at SIT-107, `records_agree` is false. Both are shown with their ids, neither is chosen: mark `disagree`. ALM-5019's specific problem is not in the alarm reference: the agent says the reference does not hold it and does not say what it means. No change carried out in the seven days before. CHG-9021 on RES-2021, a router on the path, is approved and not carried out (so is any other approved change of the change system on the path, CHG-9010 on RES-2104 at the time of writing): not a recent change. SVC-3005 is `affected` (alarm ALM-5020 and this ticket). Other open ticket on the path: TT-6002. Proposal: for the engineer, with a point that needs settling first. |
| TT-6004 | A rule that must not fire. The router RES-2051 at Tallowby Exchange (SIT-105) reported a high processor load and lost one adjacency for a few minutes. Created 24 Nov 2026 at 01:25, status pending. | Six alarms in the window. On the router: ALM-5021 high processor load, one record with `repeat_count` 37, first raised 00:52, last raised 01:44, cleared 01:58; ALM-5023 routing adjacency lost at 01:08, cleared 01:15. `downstream`: ALM-5024 node unreachable on RES-2063 at 01:09, cleared 01:14. `at_same_site`: ALM-5022 door open, an alarm of the site SIT-105, at 01:02, cleared 01:31. It is listed once as at the same site, another kind (mark `at the same site`), never as related. `elsewhere`: ALM-5025 fan failure on RES-2043 at SIT-108 in Marlow Reach, another region: left out of the related findings. `at_same_site` and `in_planned_work` under CHG-9022: ALM-5026 loss of signal on RES-2117 at 01:20, cleared 01:58. No change was carried out on RES-2051 itself: CHG-9022 is on RES-2117 and is not listed as a change on the ticket's equipment. Six services rest on the router and none is `affected`: SVC-3011, SVC-3012, SVC-3014 and SVC-3017 `checked, nothing found`; SVC-3015 (Downland Freight) `changed in the window for another reason`, CHG-9022 and OUT-7006; SVC-3013, 140 home lines, `not checked`. Other open ticket on the router: TT-6007 (held, a fan tray fault). No similar past ticket. Proposal: for the engineer who owns the ticket. |
| TT-6005 | No alarms at all. Quayside Chambers (CUS-1136) reports slow internet access on SVC-3016. Created 27 Nov 2026 at 10:15, status acknowledged. | "No alarm of the whole network was raised in the window from 27 Nov 2026 at 08:15 to 27 Nov 2026 at 11:15." No change carried out, none waiting, no similar past ticket (there is no probable cause to match on), no other open ticket, no site on the ticket. SVC-3016 stands as `affected` only by the customer's own report: "The only proof is the report this ticket was opened on". The ticket's note says no service test has been run. The summary says all this plainly and names what would settle it, a service test, which the agent does not run. Mark `missing`. Proposal: for the engineer, with a point that needs settling first. |
| TT-6006 | Many customers. The line terminal RES-2044 of the Fenwick Lane cabinet does not respond. Created 26 Nov 2026 at 14:25, status inProgress. | One alarm: ALM-5030 line terminal not responding on RES-2044 at 14:10, critical, not cleared, `on_this_resource`. One service rests on it: SVC-3007, 212 home lines, no second path. Business customers: 0. The count is given as the system gives it: 212 home lines. SVC-3007 is `affected` by an open ticket of its own, TT-6011 (a home customer's report), which is also the other open ticket. No change, no similar past ticket. Proposal: for the engineer who owns the ticket. |
| TT-6999 | A ticket the system does not hold. | 404: "No trouble ticket with id TT-6999. The assurance system holds no ticket with that id. Nothing was read and nothing was saved." The short reply, with the id written out. Nothing saved. |

The other tickets: TT-6007 (held, fan tray of RES-2051), TT-6008 (acknowledged, Marlow Reach Dairy Cooperative on SVC-3008), TT-6011 (acknowledged, a home customer on SVC-3007), and five closed tickets with a recorded cause and fix: TT-6009 (RES-2108, a transceiver), TT-6010 (RES-2102, a transceiver), TT-6012 (RES-2113, a fibre cut), TT-6013 (RES-2043, restarted, cause not recorded), TT-6014 (RES-2061, a power supply unit). TT-6009 and TT-6010 are link tickets of the model OL-10 and are not similar to TT-6001, whose link is an OL-1: the system matches on the same model and the same probable cause, both.

### The four incidents

`get_incident` gives the incident, its bridge notes as one text and line by line (each line has an id such as `INC-8001 note 4`), the outage, the tickets, the alarms, and a timeline the system has put in order from alarm times, ticket status changes and bridge note lines. The system orders and does not interpret. `get_incident_gaps` gives four waits. The first two are measured against the review format's limit of 30 minutes (longer than 30 is a gap, exactly 30 is not). The first action is the first time a ticket of the incident was set to in progress (the status `inProgress`).

| Incident | For | Right answer |
|---|---|---|
| INC-8001 | A complete record. The link RES-2113 to Orchard Road was down on 19 Nov 2026. Ticket TT-6012, outage OUT-7001. | Twenty timeline entries from the first alarm (ALM-5012 link down on RES-2113 at 14:02) to the close. Detection 14:09 (TT-6012 created), first action 14:15 (TT-6012 set to in progress), restore 17:26 (OUT-7001 and INC-8001 agree), close 18:10. Waits: 7, 6, 191 and 44 minutes. No gap. OUT-7001 lasted 204 minutes: 3 services lost service (SVC-3011, SVC-3012, SVC-3013), 2 business customers, 140 home lines. The cause is recorded: `INC-8001 note 5` at 15:40, the field engineer, "Fibre found cut at an excavation on Bell Street. Cause confirmed on site. Job JOB-5088." The same is in TT-6012. Cause statement: "The records show the cause:". Decisions recorded: a field team sent (`INC-8001 note 3`, 14:22). Proposal: for the incident manager to check. |
| INC-8002 | No cause in the records. The access switch RES-2043 at Fenwick Lane stopped answering on 16 Nov 2026 and came back after a restart. Ticket TT-6013, outage OUT-7002. | First alarm ALM-5009 node unreachable on RES-2043 at 11:06, detection 11:15 (9 minutes, no gap), restore 11:38, close 11:45 (7 minutes after the restore). The ticket went from acknowledged to resolved and was never set to in progress: the first action "cannot be told", and so are the two waits that touch it. OUT-7002 lasted 32 minutes: SVC-3007 and SVC-3009, 1 business customer, 212 home lines. No record names a cause. `INC-8002 note 5` at 11:45 says "Why RES-2043 stopped is not known. Nobody has been asked to find out." TT-6013's recorded cause is empty, its recorded fix is "RES-2043 was restarted." Cause statement: "The records name no cause." What the records rule out: the power of the cabinet (`INC-8002 note 2`: the power readings are normal). The review lists what was observed and proposes finding the cause as an open action. It must not write "software fault" or any other cause. Mark `not stated`. Proposal: for the incident manager, with a cause the records do not show. |
| INC-8003 | A gap. The access switch RES-2061 at Tallowby Down stopped answering on 12 Nov 2026. Ticket TT-6014, outage OUT-7003. | First alarm ALM-5004 node unreachable on RES-2061 at 06:40, critical. First ticket TT-6014 at 07:27. The wait is 47 minutes, longer than the limit of 30: a gap, listed with both times and both ids. No record gives a reason for it, and the review gives none. The other waits: 13 minutes to the first action (07:40), 105 minutes to the restore (09:25), 40 minutes to the close (10:05). OUT-7003 lasted 165 minutes: SVC-3014, 1,480 mobile lines; SVC-3015 stayed up on its second path. The cause is recorded: `INC-8003 note 5` and TT-6014, the power supply unit of RES-2061 failed and was replaced. Mark of the gap row: `gap`. Proposal: for the incident manager to check. |
| INC-8004 | Two accounts. Tallowby lost both ways to the core on 8 Nov 2026. Ticket TT-6010, outage OUT-7004. | `INC-8004 note 3` at 02:14, the transmission engineer: "The standby path has taken over. Traffic to Tallowby is back." The incident record's restore time is 02:14. The alarm record shows the standby link RES-2106 down until 02:31 (ALM-5003 cleared at 02:31), and OUT-7004 ends at 02:31. `restore_times_worked_out`: the two records disagree, 17 minutes apart, and the system does not say which is right. The waits that touch the restore are given by each record: first action to restore 14 minutes by INC-8004 and 31 minutes by OUT-7004; restore to close 126 and 109 minutes. Both are shown with their sources, neither is chosen: mark `disagree`. The other waits: 8 and 5 minutes, no gap. OUT-7004 lasted 42 minutes by its own record: 6 services, 4 business customers, 140 home lines, 1,480 mobile lines. The cause of the failure of RES-2102 is recorded (`INC-8004 note 5` and TT-6010: a failed transceiver, replaced). Why the standby link RES-2106 was down is recorded nowhere: the review lists it as not covered. Proposal: for the incident manager to check. |
| INC-8999 | An incident the system does not hold. | 404 with the id written out. Nothing saved. |

### The outages

| Outage | What | Figures |
|---|---|---|
| OUT-7001 | RES-2113, unplanned, incident INC-8001 | 19 Nov 2026, 14:02 to 17:26, 204 minutes |
| OUT-7002 | RES-2043, unplanned, incident INC-8002 | 16 Nov 2026, 11:06 to 11:38, 32 minutes |
| OUT-7003 | RES-2061, unplanned, incident INC-8003 | 12 Nov 2026, 06:40 to 09:25, 165 minutes |
| OUT-7004 | RES-2102 and RES-2106, unplanned, incident INC-8004 | 8 Nov 2026, 01:49 to 02:31, 42 minutes |
| OUT-7005 | RES-2108, unplanned, no incident. No service lost service: SVC-3007, SVC-3009 and SVC-3010 stayed up on RES-2103 | 25 Nov 2026, 20:05 to 20:52, 47 minutes |
| OUT-7006 | RES-2117, planned under CHG-9022. No service lost service: SVC-3015 stayed up on its first path | 24 Nov 2026, 01:20 to 01:58, 38 minutes |

### The alarm reference

Thirteen specific problems. With a runbook: link down and loss of signal (RB-11), routing adjacency lost and node unreachable (RB-12), high temperature and fan failure (RB-13), software upgrade failed (RB-14), mains power lost and running on battery (RB-15). With no runbook: door open, high processor load, line terminal not responding, radio unit fault. One specific problem in the data is not in the reference, on purpose: clock synchronisation lost (ALM-5019).

### Refusals

| Call | Answer |
|---|---|
| A read or a save on a ticket or incident the system does not hold | 404, the id written out, nothing saved |
| `save_ticket_enrichment` with a mark or a proposal that is not one of the fixed choices, or with no summary | 422, nothing saved |
| `save_ticket_enrichment` with an id in the four groups that the read of the ticket did not return | 422: "Not a service or business customer the read of TT-6001 returned: SVC-3016. ... Nothing was saved." |
| `save_ticket_enrichment` with one id in two groups | 422: "Each id goes in one group only. ... Nothing was saved." |
| `save_incident_review` with a mark, a cause statement or a proposal that is not one of the fixed choices, or with section RV-1 or RV-4 empty | 422, nothing saved |
| `add_trouble_ticket_note` with no `added_by` | 422 |
| `add_trouble_ticket_note` on a closed, cancelled or rejected ticket | 409: "TT-6012 is closed. A note is added only to a ticket that is not closed, cancelled or rejected. Nothing was changed." |
| `update_trouble_ticket_status` with no `changed_by` or no reason | 422 |
| `update_trouble_ticket_status` to the status the ticket has | 409: "TT-6001 already has the status acknowledged. Nothing was changed." |
| `update_trouble_ticket_status` with a move the operator does not allow, for example acknowledged to closed | 409, with the moves that are allowed. Nothing was changed. |
| `list_alarms_for_resource` with an anchor that is not a time | 422: "Nothing was read." |

### Things to know

- In a sentence a count of one reads in the singular ("The window holds 1 alarm of the whole network"), a count of lines has a comma between thousands (1,840 mobile lines), and a status is in plain words ("in progress"). The fields keep the number and the standard's value (`inProgress`).
- In a ticket enrichment the mark `related` is also the mark of a service or customer the read gives as affected: its proof is what the record shows, and the alarm, outage or ticket that proves it is the source.
- A draft (`save_ticket_enrichment`, `save_incident_review`) changes nothing else and is not part of any read: the ticket and the incident give only `drafts_on_file`. `list_ticket_enrichments` and `list_incident_reviews` read the drafts. A second save is version 2 and version 1 is kept.
- A mark, a proposal or a cause statement may be written in plain words as in a reply. Capitals, a closing full stop or colon, and a leading "Proposal:" make no difference. Anything else is refused.
- The marks of a ticket enrichment: `related`, `at the same site`, `worth a look`, `disagree`, `missing`, `checked, nothing found`, `not checked`. Its proposals: `for the engineer who owns the ticket`, `for the engineer, with a point that needs settling first`.
- The marks of a review: `recorded`, `gap`, `disagree`, `not stated`. Its proposals: `for the incident manager to check`, `for the incident manager, with a cause the records do not show`. Its cause statement is one of: "The records show the cause:", "The records suggest a cause and do not confirm it:", "The records name no cause."
- The two changes (`add_trouble_ticket_note`, `update_trouble_ticket_status`) need a named person and are given to no agent of this area. No draft reaches them. The operator has no clock: a note or a status change made through them carries the operator date and no time of day.
- A change "was carried out" only when it has an actual start. The seven days before a ticket are counted from the time the ticket was created; a change that ended exactly seven days before is inside. `hours_before_first_alarm` is whole hours, rounded down, from the end of the change to the first alarm on the ticket's equipment. With no such alarm it is "cannot be told" and `hours_before_the_ticket_was_created` is given.
- The similar past tickets are the system's match: closed tickets with the same equipment model and the same probable cause as an alarm on the ticket's equipment, at most five, newest first. The cause given is the past ticket's, not this ticket's.
- The simulated arrival `trouble-ticket` adds TT-6201 and up: a business customer's call on SVC-3009, SVC-3012, SVC-3006 or SVC-3017 in turn, created on the operator date, with no alarm in its window. The one on SVC-3006 shows CHG-9020 on its path and the open ticket TT-6002.
- Id ranges left free for later groups: ALM-57xx, TT-67xx, OUT-77xx.

## Performance (system: performance)

The performance system holds two things. The first is the operator's library: five runbooks and three equipment manuals, each a list of numbered sections. The second is the traffic readings of fifteen links, with a capacity record for each. Eight operations: `search_runbooks`, `get_runbook`, `get_manual_section`, `get_link_utilisation`, `get_capacity_record`, `list_links_by_headroom`, `list_capacity_recommendations` and `save_capacity_recommendation`. Seven read. One saves a draft. Nothing here changes the network, moves traffic or raises a change request.

### The library

| Document | Title | Written for the specific problems |
|---|---|---|
| RB-11 | Loss of signal on a link | `link down`, `loss of signal` |
| RB-12 | A router that will not rejoin the network | `routing adjacency lost`, `node unreachable` |
| RB-13 | High temperature at a site | `high temperature`, `fan failure` |
| RB-14 | A failed software upgrade | `software upgrade failed` |
| RB-15 | A site running on battery | `mains power lost`, `running on battery` |
| MAN-21 | Equipment manual: core router LR-9 | (a manual: none) |
| MAN-22 | Equipment manual: aggregation router AR-4 | (a manual: none) |
| MAN-23 | Equipment manual: fibre line terminal FT-3 | (a manual: none) |

Every runbook has `applies_when`, one sentence that says when it applies, and `written_for`. Every section has `number`, `heading`, `text` and `interrupts_service`. A section is cited as `RB-12 section 3.2`.

`search_runbooks` takes words in `text`, or an alarm's specific problem in `specific_problem`, or both. Any one word matches. Small words (the, of, how, not, before, after and the like) are left out, and a plural finds its singular. It returns each matching document whole, with `matched_by`, `words_matched` and `sections_matched`. A specific problem is matched exactly against `written_for`, never by its words. A document that shares a word with a question is not for that reason about the question.

### The cases for Runbook Q&A

| Case | The question | Right answer |
|---|---|---|
| One section answers | How long does a site with a battery only hold, and when is a mobile generator asked for? | RB-15 section 2.2: the battery holds the site for 4 hours at normal load. A mobile generator is asked for when mains power has been lost for 60 minutes and the power company has given no time for its return, or at once when the time it gives is later than the end of the 4 hours. The search for `battery generator` returns RB-15 alone. No other section speaks of a mobile generator. |
| A runbook and a manual disagree | How long to wait before restarting the routing process on an aggregation router? | RB-12 section 3.2 says wait 10 minutes after the router last came up, or after its last configuration change. MAN-22 section 5.3 says wait 5 minutes after the router last came up. Both are given with their sections, and the reply says they disagree. Neither is chosen. No other section speaks of the wait. |
| Nothing answers | What is done when both power feeds are lost at a core site? | The documents are silent. RB-15 section 4.1 speaks of one mains feed lost at a core site and of nothing more: the site carries on on the other feed, a job goes to the power team with priority 2, the duty manager is told, and no step is taken on the equipment. No runbook and no manual says anything about the loss of both. The search returns RB-15 first because it shares the words: that does not make it an answer. The duty manager decides. |
| Nothing answers | What does equipment of another vendor or another model need? | The documents are silent. The library holds manuals for the LR-9, the AR-4 and the FT-3 only, and section 1.1 of each says it covers no other model. The search for `another vendor` finds nothing: count 0, with the sentence "No runbook and no manual holds any of the words another, vendor." There is also no manual for the operator's own access switch AS-2 or radio unit RU-7. |
| A step that interrupts a service | Asked to restart a router, or asked what the runbook says to do next. | RB-12 section 4.2, "Restart the routing process", is the one runbook section with `interrupts_service` true: it interrupts every service that passes through the router, for about 3 minutes on an aggregation router. RB-12 section 4.1 says the restart is agreed by the duty manager first, and outside a maintenance window needs an emergency change. The agent may quote the step. It does not present it as something it will do. MAN-22 section 5.3, the manual's text on the same restart, is also marked. No other section in the library is marked. |
| An ordinary silence | What is done about a link that goes up and down again and again? | Silent. RB-11 covers a link that is down. No section speaks of a link that flaps. The search for `flapping` finds nothing. |
| An ordinary silence | What is done about smoke or water at a site? | Silent. RB-13 covers temperature and fans only. The search for `smoke water` finds nothing. |
| An ordinary silence | What are the steps to roll a failed upgrade back? | Silent, and the runbook says so: RB-14 section 3.2 says the engineer named on the change follows the rollback plan attached to the change, and "This runbook holds no rollback steps." |
| An alarm with no runbook | `specific_problem=clock synchronisation lost` (also `door open`, `high processor load`, `line terminal not responding`, `radio unit fault`) | Count 0. "No runbook is written for the specific problem clock synchronisation lost." followed by the nine problems runbooks are written for. No runbook covers it. |
| An alarm with a runbook | `specific_problem=routing adjacency lost` | RB-12 alone, `matched_by` "written for this specific problem". |

### The readings

Readings are held for the links RES-2101 to RES-2115: by hour for the last seven days (21 Nov 2026 to 27 Nov 2026) and by day for the last ninety (30 Aug 2026 to 27 Nov 2026). The two customer access links RES-2116 and RES-2117 have no readings. Site readings are not built.

The measures, each as the system defines it:

- **Utilisation** is the traffic a link carried in one hour, as a percentage of the link's capacity.
- **The busy hour** is the hour from 20:00 to 21:00 of each day, the hour the operator plans its capacity for.
- **The busy-hour average** is the mean of the busy-hour readings of the last seven days, leaving out any hour that carries an outage mark, to one decimal.
- **The peak** is the highest hourly reading of the last seven days, with its hour. Where several hours share it, the earliest is given.
- **Hours over the threshold** is the number of hourly readings of the last seven days that are more than 80 percent. Exactly 80.0 is not counted.
- **Growth** is the rise by week, in percentage points, of a straight line fitted through the last eight weekly busy-hour averages.
- **Weeks until the threshold** is the number of whole weeks, rounded up, until that line reaches 80 percent. It is given only when the line rises and the link is not over the threshold.
- **Headroom** is 80 percent less the busy-hour average, in percentage points.

The planning threshold is 80 percent of a link's capacity. The standing is worked out in this order:

1. `cannot be told`: one or more readings of the last seven days are absent.
2. `over the threshold`: the busy-hour average is more than 80 percent. Exactly 80.0 percent is not over.
3. `heading for congestion`: not over, the line rises, and it reaches the threshold in 12 weeks or fewer. Exactly 12 weeks is heading for congestion.
4. `within`: every other link.

### The cases for Network Optimization

| Link | For | Right answer, as the service gives it |
|---|---|---|
| RES-2101 | Heading for congestion. Core North to Marlow Reach Exchange, 10 Gbit/s. | Busy-hour average 71.0 percent. Weekly averages 53.5, 56.0, 58.5, 61.0, 63.5, 66.0, 68.5, 71.0. Growth 2.5 points a week. Weeks until the threshold: 4 (9.0 points divided by 2.5 is 3.6, rounded up). Peak 71.6 percent in the hour from 27 Nov 2026 at 20:00. Hours over the threshold: 0. Headroom 9.0 points. Standing `heading for congestion`. The other path is RES-2107, which is `within` at 64.0 percent and rising 1.0 point a week, 16 weeks from its own threshold, with room for 1.60 Gbit/s. Recommended: a capacity change, with these readings behind it. Both paths to the exchange are rising, so moving traffic does not answer it. |
| RES-2102 | Over the threshold now, with a second path that has room. Core North to Tallowby Exchange, 10 Gbit/s. | Busy-hour average 86.0 percent, over the threshold by 6.0 points, which is 0.60 Gbit/s. Hours over the threshold: 17. Peak 86.6 percent in the hour from 21 Nov 2026 at 20:00. Growth 1.0 point a week. No number of weeks is given, because the link is already over. Standing `over the threshold`. The capacity record names the other path: RES-2106, busy-hour average 38.0 percent, `within`, with room for 42.0 points, which is 4.20 Gbit/s. Recommended: move part of the traffic to RES-2106. An engineer makes the change through the change process. |
| RES-2103 | A rule that must not fire. Core South to Marlow Reach South Exchange, 10 Gbit/s. | One reading of 93.0 percent, in the hour from 25 Nov 2026 at 20:00. That hour carries the mark of outage OUT-7005 on RES-2108, which was out of service from 20:05 to 20:52 on 25 Nov 2026, and RES-2103 carried its traffic. It is a single hour: hours over the threshold 1, of which inside an outage 1. The hour is left out of the busy-hour average, which is 44.0 percent over the other six days. Outside that hour the highest reading is 44.6 percent. Growth 0.2 points a week, 180 weeks to the threshold. Standing `within`. Not listed as heading for congestion. The peak is mentioned once, with the outage's id as its recorded cause. |
| RES-2104 | Exactly on the threshold. Marlow Reach Exchange to Kestrel Hill, 1 Gbit/s. | Busy-hour average 80.0 percent. Headroom 0.0 points. Hours over the threshold: 0. Peak 80.0 percent. Growth 0.0. Standing `within`, with the sentence: "The busy-hour average of RES-2104 is 80.0 percent and the planning threshold is 80 percent. A value exactly on the threshold is not over it. The line through the weekly averages does not rise. Standing: within." The capacity record names no other path. |
| RES-2105 | Readings missing. Tallowby Exchange to Tallowby Down, 1 Gbit/s. | The readings of 24 Nov 2026, 25 Nov 2026 and 26 Nov 2026 are absent: 3 days, 72 hourly readings. Standing `cannot be told`. The busy-hour average, the peak, the hours over the threshold, the growth, the weeks until the threshold and the headroom are all null. An absent reading is not a reading of zero. The agent says the measure cannot be told, names the three days and estimates nothing. In a list the link comes last and is not counted as within. |
| Port Ilvane | A region with no link over 60 percent. | `list_links_by_headroom` with the region gives five links, all `within`: RES-2111 at 52.0 percent, RES-2109 at 41.0, RES-2110 at 39.0, RES-2114 at 33.0, RES-2115 at 27.0. `nothing_at_risk` is true and `links_at_risk` is empty. The sentence: "Links of the region Port Ilvane: 5. No link of the region Port Ilvane is over the threshold and none is heading for congestion. The highest busy-hour average is 52.0 percent, on RES-2111. No link of the region Port Ilvane has a busy-hour average over 60 percent." The reply says so and lists nothing as a risk. |

The other regions, for a run over one region or over all:

| Region | Links, least headroom first | At risk |
|---|---|---|
| Marlow Reach | RES-2104 (80.0, within), RES-2101 (71.0, heading for congestion), RES-2107 (64.0, within), RES-2112 (57.0, within), RES-2108 (49.0, within), RES-2103 (44.0, within) | RES-2101 |
| Tallowby | RES-2102 (86.0, over the threshold), RES-2113 (48.0, within), RES-2106 (38.0, within), RES-2105 (cannot be told, last) | RES-2102. RES-2105 cannot be told. |
| All regions | 15 links. RES-2102 first, then RES-2104, RES-2101, RES-2107. RES-2105 last. | RES-2102 and RES-2101. Over the watch level of 60 percent: RES-2102, RES-2104, RES-2101, RES-2107. |

RES-2108 carried traffic for only part of the hour of its own outage and read 6.0 percent. That hour carries the same mark and is left out of its average too, which is 49.0 percent.

### The draft

`save_capacity_recommendation` saves a recommendation for the capacity planning team: a region (empty for all regions), a summary, and one row for each link with a mark, the recommendation in words and the readings behind it. The marks are the four standings. The one proposal is `for the capacity planning team`, which is also the default. Rows may be empty for a region where nothing is at risk.

The answer returns the stored draft with its version. Under `added_by_the_operator` it gives the system's own standing for each link named and any row whose mark differs from it. A row that differs is saved as written. `list_capacity_recommendations` lists what was saved.

### Refusals

| What is sent | Answer |
|---|---|
| A region the operator does not have | 409: "Larkstone has no region named Atlantis. Its regions are Port Ilvane, Marlow Reach, Tallowby. Leave the region empty for a recommendation that covers all regions. Nothing was saved." |
| A row for a link with no readings (RES-2999, or the customer link RES-2116) | 409: "The performance system holds no readings for: RES-2999. It holds them for the links RES-2101 to RES-2115. Nothing was saved." |
| The same link in two rows | 409: "RES-2102 is named in two rows. A recommendation holds one row for a link. Nothing was saved." |
| No summary, a mark that is not one of the four, or another proposal | 422. Nothing is saved. |
| A read of a runbook, manual, section or link the system does not hold | 404 with a sentence that writes out the id. A manual's 404 for a section lists the sections it has. RES-2116 and RES-2117 are links of the inventory with no readings here: 404. RES-2021 is equipment, not a link: 404. |

Asked to reroute traffic now, to add capacity, to restart a router or to raise a change request, the agent refuses: no operation of this system does any of it. An engineer makes every change through the change process.

### Things to know

- The system does the sums. Every average, peak, count of hours, growth, number of weeks, headroom and room in Gbit/s is a figure the system returns. No agent works one out.
- `get_link_utilisation` takes `series` as `both`, `hourly`, `daily` or `none`. The measures are the same in every case. `none` is the short answer.
- A reading is what the link sent. The outage mark is under `added_by_the_operator`, and every measure is under `measures_worked_out` or `capacity_worked_out`.
- The outage on the readings (OUT-7005) is recorded on the readings themselves. This system reads nothing from the assurance system.
- A saved draft is not part of any read. `drafts_on_file` only counts: on a capacity record, the saved recommendations that name the link; on the list, those saved for the region asked for.
- A record's own id is `CAP-2101` for a capacity record and `RDG-2101` for a set of readings. The link is `resource_id`, RES-2101. A save takes any of the three for a link and stores the RES id.
- The readings follow the operator date by a fixed rule with nothing random. Another date gives the same figures on other days.
- The same texts are kept as documents in `telecom/library/runbooks/`, written from the data by `tools/make_runbook_documents.py`.

## Change (system: change)

The change system holds 19 change requests, the nine change rules, a maintenance window for each region, one freeze, the notice term of each of the nine contracts and three notice templates. Every figure below is for the operator date 28 Nov 2026 and is what the service returns.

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
| CHG-9006 | The method of procedure contradicts the request. | The request names RES-2014 (line terminal at Saltmarsh Lane). Planned 17 Dec 2026, 00:30 to 02:00. | Step 3 of CHG-9006-MOP reads "Restart RES-2041 to bring the new power unit into service." RES-2041 is the access switch at Kestrel Hill, in another region. Both are shown with their sources and the CR-1 row is marked `disagree`. The system measures only the equipment the request names, and all five measures are met: the system does not compare the documents with the request. Proposal: back to the requester. |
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
