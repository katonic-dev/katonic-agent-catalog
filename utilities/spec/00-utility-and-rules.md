# The utility and the rules

The utilities pack is a starter pack: twelve agents and three desks, built against one invented utility. This file says who the utility is, which systems it runs, the rules every system and every agent keeps, and the reply shape the desks read. The area files give each group's agents with their cases and right answers:

- [01-outage-and-field.md](01-outage-and-field.md): group 1, the outage and field operations desk.
- [02-customer-care-and-billing.md](02-customer-care-and-billing.md): group 2, the customer care and billing desk, and the tariff questions in chat.
- [03-assets-and-compliance.md](03-assets-and-compliance.md): group 3, the assets and compliance desk.
- [04-desks.md](04-desks.md): the three desks.

## The utility

**Quillmoor Utilities** is invented. It distributes and retails electricity, water and gas in the invented country Meridia, the country of the other packs, across three regions: Port Ilvane, Marlow Reach and Tallowby. Amounts are in USD. The public holidays of Meridia are those the other demo companies use.

A web search on 29 Nov 2026 for "Quillmoor" with utility, energy, water and power found no utility, company or place of that name. The nearest name found was a metering supplier with a different name.

The utility's date is pinned: start the service with `UTILITY_TODAY=2026-11-30`. Every date and time in the data is built from it, so the right answers on [SCENARIOS.md](../../demo-utility/SCENARIOS.md) hold for that date.

## The systems

The systems use the words of the common information model of IEC 61968 and 61970 (substation, feeder, breaker, recloser, fuse, switch, distribution transformer, usage point, meter reading, end device event, outage, switching plan, work order, crew, asset). The utility is not an implementation of that standard and claims no conformance.

| System | Path | What it holds | Built in group |
|---|---|---|---|
| network | `/network` | The network model: three zone substations, five 11 kV feeders and the devices on them, 15 distribution transformers with the customers behind each (1,177 electricity customers in all), the named usage points, two water supply zones with their mains, one gas pressure area with its governors. Later: connection applications | 1 (connections: 3) |
| outage | `/outage` | Outages with their calls, the control system's device events, the crews sent and the estimated restoration times; the notice rules and templates; switching plans with their steps and the switching rules; the post-outage review format. Later: the reliability return | 1 (reliability: 3) |
| assets | `/assets` | The asset register (poles) with condition, read together with the transformers, switchgear, water mains and gas governors of the network model; the crews with their skills; the materials in stock at each depot; work orders. Later: inspection rounds and the condition rules | 1 (condition: 3) |
| meter | `/meter` | Meters and their events (last gasp, power restored, power present). Later: readings, validation exceptions | 1 (reads: 2) |
| customer | `/customer` | Customers, accounts, bills with their lines and reads, payments, tariffs and the service terms as numbered sections, payment arrangement requests and the arrangement policy | 2 |

Field service is folded into `assets` (crews and work orders) and `outage` (crews sent to an outage). Only the systems the twelve agents need are built.

### Ids, fixed

| Record | Ids | System |
|---|---|---|
| Substation, feeder | SUB-11 to SUB-13; FDR-111, FDR-112, FDR-121, FDR-122, FDR-131 | network |
| Device | CB-, REC-, FUS-, SEC-, TS- (four digits, the feeder's three and one), TX-611 to TX-653 | network |
| Usage point | UP-4101 to UP-4199 | network |
| Water zone, main; gas area, governor | WZ-21, WZ-22; WM-801 to WM-899; GZ-31; GOV-901, GOV-902 | network |
| Connection application | NC-8101 to NC-8199 | network (group 3) |
| Outage | OUT-7001 to OUT-7099 (OUT-7099 is the id that is not held) | outage |
| Call | CALL-7101 to CALL-7299 | outage |
| Device event of the control system | SCE-7301 to SCE-7399 | outage |
| Notice rule, notice template | NR-1 to NR-6; TPL-U1 to TPL-U4 | outage |
| Switching plan, switching rule | SWP-8001 to SWP-8099; SR-1 to SR-8 | outage |
| Reliability return | REL-301 to REL-309 | outage (group 3) |
| Asset (other than network devices) | PL-3301 to PL-3399 (poles) | assets |
| Crew | CRW-21 to CRW-29 | assets |
| Material | MAT-11 to MAT-39 | assets |
| Work order | WO-9001 to WO-9099 | assets |
| Inspection round, condition rule | INS-311 to INS-319; AC-1 to AC-9 | assets (group 3) |
| Meter, meter event | MTR-5101 to MTR-5199; MEV-5501 to MEV-5599 | meter |
| Read exception batch, read exception | RXB-611 to RXB-619; RX-6101 to RX-6199 | meter (group 2) |
| Customer, account | CUS-2001 to CUS-2099; ACC-3001 to ACC-3099 | customer |
| Bill | BIL-5101 to BIL-5199 | customer |
| Tariff and terms section | TS-1 to TS-40 | customer |
| Payment arrangement request, policy rule | PAR-7101 to PAR-7199; PA-1 to PA-8 | customer |
| Hardship register entry, payment, earlier arrangement | HR-01 and up; PMT-6001 and up; ARR-<account>-<n> | customer |

Record set names start with the system's two letters: `nw_`, `ou_`, `am_`, `md_`, `cu_`. A system reads another system's records with `.get(..., {})`, so each works while another is a stub.

## Rules every system keeps

These are the telecom pack's rules, unchanged. Each cost a failed test round in an earlier pack.

1. **The system does the sums.** Every total, count, difference, percentage, minute, hour, day and working day is returned as a figure, with a sentence where a rule turns on it. A value exactly on a limit falls one way everywhere, and the operation's description says which way.
2. **No text in the data counts time or names a weekday.** Dates are written out (27 Nov 2026), times as 14:05, built from the utility date. A test checks this, and a second test builds the data for another date.
3. **One read gives one whole case.** An agent calls one tool at most eight times a turn.
4. **A search matches any word**, and lists everything when the text is empty.
5. **A saved draft is not part of a record's read.** The read gives `drafts_on_file`; a separate read lists the drafts.
6. **A draft changes nothing else.** Its summary ends in "(draft)". A change is a separate operation for a named person, refused with 409 and a plain sentence when a precondition fails; its summary ends in "(change)". A look-up sent as a POST ends in "(reads only)".
7. **A save is forgiving and exact.** Few required fields; every fixed choice is the plain words an agent writes in its reply; a refusal names what was wrong and says nothing was saved.
8. **Nothing found is an answer.** A record not held: 404 with the id written out. An empty search: 200, an empty list and a sentence. An absent reading is "cannot be told", never zero.
9. **What the utility worked out is kept apart** from what a source sent, under `added_by_the_utility` or a name ending in `_worked_out`.
10. **No operation decides for a person.** Changes need a named person and no draft reaches them.
11. **Silence, a rule that must not fire, and two records that disagree are designed in.**
12. **Everything is invented.** No real utility, vendor, product, regulator or code table. People are named by role; a named person appears only where a record needs one, with an invented name.

## Rules every agent keeps

- It prepares, and a named member of staff decides. No agent restores supply, operates a device, issues a permit, sends a notice, changes a bill, agrees an arrangement, disconnects anyone, approves a connection or files a return.
- It names no cause the records do not show. A cause recorded by a crew is given as the crew's record.
- It counts nothing and adds up nothing: every figure is the system's.
- It writes dates as 27 Nov 2026 and times as 14:05, shows no field name with an underscore, writes yes or no facts as words, and never mentions the count of drafts on file.
- Where two records disagree, each account stands after the id of the record that gives it, and neither is chosen. Where the rules are silent it says so, and does not guess.
- A record not held: a set reply that writes out the id, and nothing more is read.
- Set sentences, in quotation marks in the instructions, for "nothing connected" and for every refusal.
- A life-support or priority customer is always named in a row of its own.

## The reply shape of an agent behind a desk

The same shape as the telecom pack. The exceptions come first (nothing connected; a record not held; asked for something it does not do; a follow-up question), each a short reply with no heading and no table. Otherwise:

1. The heading `Summary`, then at most six lines: the case, what the records show, what a person must decide. The last line starts `Saved:` and says whether the draft was saved and its version, or what the system said.
2. A blank line, then the heading the area file gives, of the form `Draft <thing>. For the <role>. Not issued.`
3. One Markdown table with the columns the area file names, one row per finding. The first column is always `#`, the row number: the desk reads a table by a header that starts with it. A cell is one line; several items are separated by semicolons; an empty cell holds `-`. The Mark column holds exactly one of the area file's marks, in lower case.
4. Only where the area file names one: a heading for the long writing (the notices, the review, the letter), then the writing.
5. A blank line, then the last line, which starts `Proposal:` and is exactly one of the area file's proposals.

## Types and forms

Eleven of the twelve agents are workflow agents. Each is a chat agent, tested five runs a test, and a workflow (`workflow.yaml`) that wraps it so that staff start it from Work Room, Automations with a form, and a clock or an event can start it. The wrapper of Customer Outage Notification has an approval step: the duty manager approves before anything is sent. Tariff and Service Q&A is a chat agent with no wrapper.
