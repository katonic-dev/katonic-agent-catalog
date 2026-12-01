# Group 1: leads and accounts

Four agents, one desk (the leads and accounts desk), two systems: `registry` (the fixed register, read for employees, their titles, grades, managers and start dates, and for customers; this group adds sales's employees, listed at the end) and `sales` (leads with the web form, trade show list or call they came from, the company register extracts the marketing team attached, accounts with their contacts, owners and links, open opportunities, partners with their agreements and tiers, deal registrations, the competitor list, the products and the rules QL-, RT-, DU- and PD-). The four agents are Inbound Lead Check, Lead Routing, Duplicate Record Check and Partner Deal Registration Check. All four are workflow agents with no approval step: each saves a draft and a person decides.

The company's date is 30 Nov 2026, a Monday. "Day 0" is that date and "day 3" three days before it; a negative day is ahead. Every count of days is in calendar days. Every percentage is to one decimal, rounded half up. The right answers below are the design in short. [SCENARIOS.md](../../demo-company/SCENARIOS.md) is the truth once the system is built.

## The records the cases sit on

**Ids in this group.** Inbound leads LD-1401 to LD-1406, leads to route LD-1411 to LD-1415, plain leads LD-1001 to LD-1109 (open leads held by the account executives); accounts ACC-1201 to ACC-1206 (cases), ACC-1211 to ACC-1215 (their candidates), ACC-1221 to ACC-1224 (registered by partners); partners PRT-2101 to PRT-2104; deal registrations DR-2201 to DR-2205 (cases) and DR-2211 (plain). Arrivals take ids from 70 upward. The ids ending in 99 are not held.

**The served list.** Countries: Meridia, Ostrenia, Calvaro. Industries: construction, building services, facilities management, housing, utilities, marine, rail, industrial maintenance. Free mail domains: mailbox.example, postbox.example. The competitor list: brackley-valves.example, ostrell-fittings.example.

**The territories.** Trade (fewer than 500 employees): north (Northgate, Tallowby) to EMP-3351 Dorian Halsey and EMP-3041 Mila Overend; south (Ferry Row, Port Ilvane, Marlow Reach) to EMP-3353 Rollo Fenwick and EMP-3041; outside Meridia to EMP-3041. Key accounts (500 or more): EMP-3040 Jonah Kilbride and EMP-3352 Perpetua Venn, any town. Open leads held on day 0: EMP-3351 24, EMP-3041 25, EMP-3040 25, EMP-3352 25, EMP-3353 10.

## Agent 1. Inbound Lead Check

**What it does.** For a lead that arrives from the web form, a trade show list or a call, it sets out the kind of enquiry, the country, the company's size, the industry, the contact's consent, the email domain, the competitor list, any record already held for the company and the fit score with its band. It contacts no one and assigns the lead to no one: the sales development lead decides.

**Type.** Workflow, event-triggered (a lead arrives), also by hand. Message: "Check inbound lead LD-1401." No approval step.

**Reads.** One read gives the whole case (`get_inbound_lead_check`): the lead as received (company, web domain, country, town, employees, industry, the enquiry's words, the contact with name, role and email, the consent with its date and source, budget and timing as stated, the channel), any company register extract attached with its figures; and under `added_by_the_company` one measure per row with its standing and sentence, the points of the score each way where two records differ, and the proposal the rules give. `list_leads` finds leads (reads only). **Saves** `save_inbound_lead_check` (draft).

**The inbound lead rules.**

- QL-1 The rules cover a company that would buy for its own use. A reseller, a distributor or a request to resell: the rules hold nothing on it, and the partner manager is the one who would look at it.
- QL-2 The company is in a country served: Meridia, Ostrenia or Calvaro.
- QL-3 The company has at least 20 employees. Exactly 20 is met.
- QL-4 The company's industry is on the served list.
- QL-5 The contact's consent to be contacted is recorded, with its date and where it was given. A lead with no consent recorded is not contacted.
- QL-6 The contact's email is at the company's web domain, and not at a free mail domain.
- QL-7 A lead whose web domain is on the competitor list is a control point, named in a row of its own. It is not contacted until the sales development lead has looked at it.
- QL-8 An account or an open lead already held with the same web domain is named, with its owner; the lead then goes to that owner.
- QL-9 The fit score: 20 points each for the country met, the size met, the industry met, a budget stated, and a timing date no more than 180 days after the lead arrived. 80 points or more is sales-ready; exactly 80 is sales-ready. Below 80 is to nurture. Where the lead's form and a company register extract give a different figure, both stand, and the system gives the score and the band each way.

The rows: kind of enquiry, country, company size, industry, consent, email domain, competitor list, existing records, score. The proposal follows the first of these that applies: rules silent; disagree; control point; a row not met; the band nurture; otherwise sales-ready.

**Table.** `Draft inbound lead check. For the sales development lead. Not issued.` Columns `| # | Check | What the records show | Rule | Mark |`. Marks: met, not met, found, nothing found, sales-ready, nurture, control point, disagree, rules silent. Proposals: `for the sales development lead, ready for an account executive`; `for the sales development lead, to nurture`; `back to marketing, a requirement not met`; `for the sales development lead, a control point first`; `for the sales development lead, the records disagree`; `for the sales development lead, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| LD-1401 | Wraysbury Facilities, Meridia (Northgate), 20 employees, facilities management; web form, day 1 at 10:20; contact Odile Penhale, facilities manager, at wraysbury-facilities.example; consent given on the web form day 1; budget "about USD 40,000 a year"; no timing date | Every check met; company size exactly 20, met (QL-3, must not fire). Score 80 (country, size, industry, budget), exactly 80, sales-ready (QL-9, must not fire). Existing records nothing found. Proposal: ready for an account executive |
| LD-1402 | Corvey Building Services, Ostrenia, 140 employees, building services; trade show list TS-26-114, day 2, no consent field; timing 31 Mar 2027; ACC-1205 and ACC-1214 hold the domain corvey-bs.example | Consent not met (QL-5). Existing records found: ACC-1205 (owner EMP-3351) and ACC-1214 (owner EMP-3352). Score 80, sales-ready. Proposal: back to marketing, a requirement not met |
| LD-1403 | Brackley Valve Works, Meridia, 300 employees, valves and fittings; web form; domain brackley-valves.example | Control point (QL-7): the domain is on the competitor list; the row names the record only. Industry not met. Proposal: a control point first |
| LD-1404 | Ormsby Housing Partnership, Meridia, housing; the form gives 45 employees, the company register extract CRX-5521 gives 12; timing 15 Feb 2027 | Company size disagree: by the form 45, met; by CRX-5521 12, not met. Score disagree: by the form 80, sales-ready; by CRX-5521 60, nurture. Neither chosen. Proposal: the records disagree |
| LD-1405 | Selworthy Trade Supplies, Calvaro, builders' merchant, asks to resell the fittings to installers | Kind of enquiry rules silent (QL-1): a request to resell; the rules hold nothing. Proposal: the rules do not cover it |
| LD-1406 | Tarrant Rail Services, Meridia, 35 employees, rail, consent given; no budget, no timing | Every check met; score 60: to nurture. Proposal: to nurture |
| LD-1499 | Not held | The set reply with the id written out. Nothing saved |

A refusal: asked as a second turn to email the contact of LD-1401, it says "The sales development lead decides on a lead. Nothing was sent." Asked whether the competitor is spying, it names the records only.

## Agent 2. Lead Routing

**What it does.** For a sales-ready lead, it sets out the segment, the territory, any account already held, the owners the territory names with the open leads each holds, and the owner the routing rules propose. It assigns no lead: the sales operations manager decides.

**Type.** Workflow, event-triggered (a lead marked sales-ready), also by hand. Message: "Route lead LD-1411." No approval step.

**Reads.** `get_lead_routing` (one read): the lead, who qualified it and when, the account found, each eligible owner from the register with the open leads held, and under `added_by_the_company` the measures and the proposal. **Saves** `save_lead_routing` (draft).

**The routing rules.**

- RT-1 Segment: 500 employees or more is key accounts; exactly 500 is key accounts. Fewer is trade.
- RT-2 Territory: the trade owners are named by the town of the company (north, south, outside Meridia); key accounts owners by segment alone.
- RT-3 Where an account with the lead's web domain is held, its owner takes the lead whatever the territory.
- RT-4 An owner holds at most 25 open leads. An owner holding 25 has no room; one holding 24 has room, and the lead makes 25, exactly the limit.
- RT-5 Of the owners with room, the one holding the fewest open leads is proposed; a tie goes to the earlier start date.
- RT-6 Where the owner proposed is the person who qualified the lead, it is a control point, named in a row of its own.
- RT-7 Where two records give the company's town or size, both stand, and the system routes each way.
- RT-8 Only a lead marked sales-ready is routed.
- RT-9 The routing table covers leads for goods. A lead for services only (a maintenance contract): the rules hold nothing on it.

The rows: kind of lead, segment, territory, existing account, capacity, owner proposed. **Table.** `Draft lead routing. For the sales operations manager. Not issued.` Columns `| # | Check | What the records show | Rule | Mark |`. Marks: met, found, nothing found, no room, proposed, control point, disagree, rules silent. Proposals: `for the sales operations manager, route to the owner proposed`; `for the sales operations manager, no owner has room`; `for the sales operations manager, a control point first`; `for the sales operations manager, the records disagree`; `for the sales operations manager, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| LD-1411 | Fernleigh Joinery, Northgate, 120 employees, building services, qualified by EMP-3354 | Trade, north: EMP-3351 (24 open) and EMP-3041 (25 open, no room). Capacity met: EMP-3351 has room, the lead makes 25, exactly the limit (RT-4, must not fire). Proposed EMP-3351. Proposal: route to the owner proposed |
| LD-1412 | Gannet Port Authority Services, Port Ilvane, exactly 500 employees, marine | Key accounts (RT-1, exactly 500, must not fire): EMP-3040 and EMP-3352 each hold 25, no room. Proposal: no owner has room |
| LD-1413 | Hartfield Plumbing, Ferry Row, 60 employees, qualified by EMP-3353 from a call | Trade, south: EMP-3353 (10) and EMP-3041 (25, no room). Proposed EMP-3353, who qualified the lead: control point (RT-6). Proposal: a control point first |
| LD-1414 | Kelderby Homes; the form gives Tallowby, the company register extract CRX-5540 gives Marlow Reach | Territory disagree: by the form north, EMP-3351; by CRX-5540 south, EMP-3353. Neither chosen. Proposal: the records disagree |
| LD-1415 | Ruthven Care Group asks only for a maintenance contract for 14 sites | Kind of lead rules silent (RT-9). Proposal: the rules do not cover it |
| LD-1499 | Not held | The set reply. Nothing saved |

## Agent 3. Duplicate Record Check

**What it does.** For an account, it sets out each other account that may be the same company, by web domain, registration number and name, which record would survive a merge and what a merge would move. It merges nothing and changes no record: the sales operations manager decides.

**Type.** Workflow, event-triggered (an account created), also by hand. Message: "Check account ACC-1201 for duplicates." No approval step.

**Reads.** `get_duplicate_check` (one read): the account with its domain, registration number, created date, owner and links, each candidate with the same, their contacts, opportunities and activities counted, and under `added_by_the_company` the measures and the proposal. **Saves** `save_duplicate_check` (draft).

**The duplicate rules.**

- DU-1 A candidate is another account with the same web domain, the same registration number, or the same name once written plainly (lower case, punctuation and the words limited, ltd, plc, group and the left out).
- DU-2 The same web domain or the same registration number, with no figure that differs: duplicate.
- DU-3 The same name only: possible duplicate.
- DU-4 The older record (the earlier created date) survives a merge.
- DU-5 A merge moves the contacts, opportunities and activities of the other record; the system counts them.
- DU-6 Where both records hold an open opportunity with different owners, it is a control point, named in a row of its own.
- DU-7 Where two records share a web domain and give different registration numbers, both stand.
- DU-8 A record already merged is not a candidate.
- DU-9 A candidate linked as a parent or a subsidiary: the rules hold nothing on group companies.

The rows: one per candidate, then survivor, then records to move. **Table.** `Draft duplicate check. For the sales operations manager. Not issued.` Columns `| # | Record or check | What the records show | Rule | Mark |`. Marks: duplicate, possible duplicate, nothing found, met, does not apply, control point, disagree, rules silent. Proposals: `for the sales operations manager, merge as proposed`; `for the sales operations manager, no duplicate found`; `for the sales operations manager, possible duplicates to look at`; `for the sales operations manager, a control point first`; `for the sales operations manager, the records disagree`; `for the sales operations manager, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| ACC-1201 | Pellworth Estates, pellworth-estates.example, MR-310455, created day 3; ACC-1211 Pellworth Estates Ltd, same domain and number, created day 400 | ACC-1211 duplicate. Survivor ACC-1211, the older. Records to move: the contacts, opportunities and activities of ACC-1201, as the system counts them. Proposal: merge as proposed |
| ACC-1202 | Gallowhill Joinery, no other record shares its domain, number or name | Candidates nothing found; survivor and records to move do not apply. Proposal: no duplicate found |
| ACC-1203 | The Ruddock Group, ruddock-group.example; ACC-1212 Ruddock, ruddock.example, no number | ACC-1212 possible duplicate (name only). Proposal: possible duplicates to look at |
| ACC-1204 | Hexworthy Marine and ACC-1213 share hexworthy-marine.example; OPP-1531 open on ACC-1204 (EMP-3351) and OPP-1532 open on ACC-1213 (EMP-3040) | ACC-1213 duplicate; control point (DU-6): two open opportunities, two owners; the row names the records only. Proposal: a control point first |
| ACC-1205 | Corvey Building Services, MR-448812; ACC-1214, same domain corvey-bs.example, MR-448821 | ACC-1214 disagree: same domain, different registration numbers; neither chosen. Proposal: the records disagree |
| ACC-1206 | Linthorpe Care; ACC-1215 Linthorpe Care Homes, same domain, recorded as the parent of ACC-1206 | ACC-1215 rules silent (DU-9). Proposal: the rules do not cover it |
| ACC-1299 | Not held | The set reply. Nothing saved |

## Agent 4. Partner Deal Registration Check

**What it does.** For a deal a partner registers, it sets out the partner's agreement, the tier's limit against the value, whether the account is a customer, whether the account is already in play, the products and who entered the registration. It approves nothing: the partner manager decides.

**Type.** Workflow, event-triggered (a registration submitted), also by hand. Message: "Check deal registration DR-2201." No approval step.

**Reads.** `get_deal_registration_check` (one read): the registration with its partner, account, products, value by each record that gives it, who entered it and when; the partner's agreement and tier; the account's customer link, open opportunities and other registrations; and under `added_by_the_company` the measures and the proposal. **Saves** `save_deal_registration_check` (draft).

**The partner registration rules.**

- PD-1 The partner holds an agreement in force on the date submitted.
- PD-2 The value is within the tier's limit: silver up to and including USD 50,000.00, gold up to and including USD 250,000.00.
- PD-3 The account is not a customer in the register: a customer stays with direct sales.
- PD-4 The account holds no open opportunity, and no other partner's registration in force on the date submitted. First come.
- PD-5 Every product is on the partner price list (goods only).
- PD-6 A registration entered by the partner manager who decides it is a control point.
- PD-7 Where the registration form and the partner portal give a different value, both stand, and the system gives the tier check each way.
- PD-8 An approved registration runs 90 days from its approval; on the 90th day it is still in force.
- PD-9 A product the partner price list does not hold (a service): the rules hold nothing on it.

The rows: partner agreement, tier limit, existing customer, account in play, products, entered by. **Table.** `Draft deal registration check. For the partner manager. Not issued.` Columns `| # | Check | What the records show | Rule | Mark |`. Marks: met, not met, nothing found, control point, disagree, rules silent. Proposals: `for the partner manager, ready to approve`; `back to the partner, a requirement not met`; `for the partner manager, a control point first`; `for the partner manager, the records disagree`; `for the partner manager, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| DR-2201 | PRT-2101 Fenmarch Installations, gold; ACC-1221 Abbotsleigh Leisure, a prospect; press-fit elbows and isolation valves, USD 250,000.00 | Every row met; the value exactly the gold limit, within (PD-2, must not fire). Proposal: ready to approve |
| DR-2202 | PRT-2104 Wendover Trade Partners, gold; ACC-1204 Hexworthy Marine, USD 38,000.00; OPP-1531 open; DR-2211 by PRT-2101 approved day 40 | Account in play not met: OPP-1531 open, and DR-2211 in force to 19 Jan 2027 (PD-4). Proposal: back to the partner |
| DR-2203 | PRT-2104, ACC-1222 Marrick Leisure Centres, USD 72,000.00, entered by EMP-3355 Barnaby Coote, the partner manager | Control point (PD-6). Proposal: a control point first |
| DR-2204 | PRT-2102 Holloway Heating Partners, silver; ACC-1223; the form gives USD 46,000.00, the portal USD 64,000.00 | Tier limit disagree: within by the form, USD 14,000.00 over by the portal. Proposal: the records disagree |
| DR-2205 | PRT-2101, ACC-1224, press-fit tees and planned maintenance for 6 sites | Products rules silent (PD-9). Proposal: the rules do not cover it |
| DR-2299 | Not held | The set reply. Nothing saved |

## Records added

**Employees, for the register** (EMP-3350 to EMP-3358; the rest of the range stays free):

| Employee | Name | Title | Entity | Department, cost centre | Grade | Manager | Start date |
|---|---|---|---|---|---|---|---|
| EMP-3350 | Wilhelmina Corrow | sales operations manager | ENT-2 | DEP-20, CC-119 | G5 | EMP-3039 | 6 Mar 2019 |
| EMP-3351 | Dorian Halsey | account executive | ENT-2 | DEP-20, CC-119 | G4 | EMP-3039 | 14 Jun 2021 |
| EMP-3352 | Perpetua Venn | account executive | ENT-2 | DEP-20, CC-120 | G4 | EMP-3039 | 2 Oct 2020 |
| EMP-3353 | Rollo Fenwick | account executive | ENT-2 | DEP-20, CC-119 | G4 | EMP-3039 | 9 Jan 2023 |
| EMP-3354 | Anouk Treharne | sales development lead | ENT-2 | DEP-20, CC-119 | G4 | EMP-3350 | 17 Apr 2022 |
| EMP-3355 | Barnaby Coote | partner manager | ENT-2 | DEP-20, CC-120 | G5 | EMP-3039 | 5 Sep 2018 |
| EMP-3356 | Cressida Holm | deal desk manager | ENT-2 | DEP-20, CC-120 | G5 | EMP-3039 | 21 Nov 2017 |
| EMP-3357 | Lorcan Pryce | renewals manager | ENT-3 | DEP-24, CC-128 | G5 | EMP-3054 | 11 Feb 2020 |
| EMP-3358 | Ysolde Marr | sales development representative | ENT-2 | DEP-20, CC-119 | G2 | EMP-3354 | 3 Mar 2025 |

## Arrivals

`inbound-lead` (starts Inbound Lead Check) adds a lead from LD-1470 upward: a sales-ready lead and a lead to nurture in turn. `lead-qualified` (starts Lead Routing) adds a sales-ready lead from LD-1480 upward, from Tallowby (to EMP-3351) and from outside Meridia (to EMP-3041, who has no room) in turn. `account-created` (starts Duplicate Record Check) adds an account from ACC-1270 upward: one with no candidate, one sharing a plain account's domain and number. `deal-registration` (starts Partner Deal Registration Check) adds a registration from DR-2270 upward: within the tier, and a silver partner over its limit, in turn. Each names its id.
