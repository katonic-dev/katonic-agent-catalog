# The authority and the rules

The government pack is a starter pack: twelve agents and three desks, built against one invented municipal authority. This file says who the authority is, which systems it runs, the rules every system and every agent keeps, and the reply shape the desks read. The area files give each group's agents with their cases and right answers:

- [01-permits-and-licensing.md](01-permits-and-licensing.md): group 1, the licensing desk.
- [02-citizen-services.md](02-citizen-services.md): group 2, the citizen service desk, and the service questions in chat.
- [03-grants-and-procurement.md](03-grants-and-procurement.md): group 3, the grants and procurement desk.
- [04-desks.md](04-desks.md): the three desks.

## The authority

**Port Ilvane Municipality** is invented. It is the city authority of Port Ilvane, the harbour city of the invented country Meridia, the country of the other packs. It licenses businesses, controls building, inspects premises, answers residents, pays hardship assistance, runs a community and environment grant fund and buys works, goods and services. Amounts are in USD. The public holidays of Meridia are those the other demo companies use: Founding Day (9 Mar), Harbour Day (22 Jun), Lantern Day (12 Oct) and Charter Day (16 Nov).

The city has five districts: Old Harbour, Kiln Quarter, Saltmarsh, Northgate and Ferry Row. Old Harbour holds the heritage area.

A web search on 29 Nov 2026 for "Ilvane" with municipality, council and city found no authority, company or place of that name.

The authority's date is pinned: start the service with `MUNICIPALITY_TODAY=2026-11-30`. Every date and time in the data is built from it, so the right answers on [SCENARIOS.md](../../demo-municipality/SCENARIOS.md) hold for that date.

## The systems

Where a public standard has words for the records, the systems use them: the Open311 GeoReport v2 words for service requests (service, service code, service request, status, agency responsible), the Open Contracting Data Standard words for buying (planning, tender, lot, bid, award, contract, party, supplier, buyer), and the 360Giving words for grants (grant, recipient organisation, funding organisation, amount awarded, planned dates, grant programme). The authority is not an implementation of any of them and claims no conformance. [OPEN-SOURCE-REVIEW.md](../OPEN-SOURCE-REVIEW.md) says what was read.

| System | Path | What it holds | Built in group |
|---|---|---|---|
| registry | `/registry` | The fixed city register every other system reads: premises with their district, zone and heritage flag; businesses with their owners and beneficial owners; residents; the authority's staff with their roles and interest declarations; money owed to the authority (fines, unpaid fees) | 1 (interest declarations: 3) |
| licensing | `/licensing` | Business licence applications with their documents and the licence rules; licences with their conditions and expiry; building permit applications with the drawings' figures and the building rules; inspection reports with their findings and the inspection standard | 1 |
| cases | `/cases` | Residents' service requests and complaints in Open311 words, the routing rules and service levels, replies, the service guide as numbered sections. Later: information requests, the records found for them and the exemption rules | 2 (information requests: 3) |
| benefits | `/benefits` | Hardship assistance applications with household, income and evidence, the eligibility rules, the assistance already paid | 2 |
| grants | `/grants` | The grant fund and its rounds, applications with budgets, the fund criteria, grant reports owed by earlier recipients | 3 |
| procurement | `/procurement` | Tenders with lots and published award criteria, bids, evaluators' marks, suppliers' compliance documents, the debarment list, contracts with their performance record | 3 |

The registry is fixed in `demo-municipality/municipality_demo/seed_registry.py`, built with group 1: every system reads it and none changes it. Only the systems the twelve agents need are built.

### Ids, fixed

| Record | Ids | System |
|---|---|---|
| Premises | PRM-1101 to PRM-1199 | registry |
| Business | BUS-2101 to BUS-2199 | registry |
| Resident | RES-3101 to RES-3199 | registry |
| Staff member | STF-401 to STF-499 | registry |
| Interest declaration | DEC-451 to DEC-499 | registry (group 3) |
| Money owed (fine, unpaid fee) | OWE-1501 to OWE-1599 | registry |
| Licence application, licence rule | LAP-5101 to LAP-5199; LR-1 to LR-9 | licensing |
| Licence | LIC-5201 to LIC-5299 | licensing |
| Building permit application, building rule | BPA-5301 to BPA-5399; BR-1 to BR-9 | licensing |
| Inspection report, finding, inspection standard item, follow-up rule | INR-5401 to INR-5499; FND-5501 to FND-5699; IS-1 to IS-12; FU-1 to FU-6 | licensing |
| Renewal rule | RN-1 to RN-7 | licensing |
| Service request, routing rule | REQ-6101 to REQ-6199; RR-1 to RR-9 | cases |
| Reply | RPL-6201 to RPL-6299 | cases |
| Service guide section | SG-1 to SG-40 | cases |
| Information request, record held, exemption | FOI-6301 to FOI-6399; DOC-6401 to DOC-6499; EX-1 to EX-8 | cases (group 3) |
| Assistance application, eligibility rule | HAA-7101 to HAA-7199; EL-1 to EL-9 | benefits |
| Assistance payment | PAY-7201 to PAY-7299 | benefits |
| Grant round, grant application, fund criterion | GRD-81 to GRD-89; GAP-8101 to GAP-8199; GC-1 to GC-9 | grants |
| Grant report owed | GRP-8201 to GRP-8299 | grants |
| Tender, lot, bid | TND-9101 to TND-9199; LOT-<tender>-<n>; BID-9201 to BID-9299 | procurement |
| Tender evaluation rule, due diligence rule | TE-1 to TE-8; SD-1 to SD-7 | procurement (group 3) |
| Debarment entry, contract | DEB-91 to DEB-99; CON-9301 to CON-9399 | procurement |
| Information request rule | IR-1 to IR-4 | cases (group 3) |

The id ending in 99 of each record kind is the id that is not held (LAP-5199, BPA-5399, INR-5499, LIC-5299, REQ-6199, HAA-7199, GAP-8199, TND-9199, BUS-2199, FOI-6399). Record set names start with the system's two letters: `rg_`, `lc_`, `cs_`, `bn_`, `gr_`, `pr_`. A system reads another system's records with `.get(..., {})`, so each works while another is a stub.

### The register, fixed

Every group reads these. Group 1 builds them; the area files may add plain records in the free ids, never change these.

- **Premises.** Each has an address, a district, a zone (commercial, mixed use, residential, industrial) and a heritage flag. PRM-1104 (14 Quay Street, Old Harbour, mixed use, heritage area); PRM-1107 (3 Rope Walk, Kiln Quarter, commercial); PRM-1111 (22 Saltmarsh Lane, Saltmarsh, residential); PRM-1115 (Unit 6, Northgate Trading Estate, industrial); PRM-1118 (41 Ferry Row, Ferry Row, mixed use). The area files add more.
- **Businesses.** Each has a trading name, an owner (a resident; for a charity, the chair of trustees is the owner of record), its beneficial owners (residents, each with a share as a percentage), its premises, a registration date and a legal form (group 3). BUS-2101 Harbourlight Kitchen (a restaurant, PRM-1104); BUS-2104 Kiln Quarter Print Works (PRM-1107); BUS-2108 Northgate Civil Works (a contractor, PRM-1115); BUS-2111 Saltmarsh Community Trust (a registered charity); BUS-2115 Ferry Row Greens (a grocer, PRM-1118). The area files add more.
- **Residents.** Each has a name, an address, a date of birth, a personal identifier (the scheme MPR and an id, group 3) and, where it applies, a vulnerability flag with its reason (for example "lives alone, aged over 80" or "a registered disability"). The flag is a record of the registry, never a judgement of an agent.
- **Staff.** Each has a name, a role and a team. Group 3 adds interest declarations: a staff member names a business or a person and the interest held.
- **Money owed.** Each entry names a business or a resident, the kind (fine or unpaid fee), the amount, the date due and whether it is paid.

## Rules every system keeps

These are the telecom and utilities packs' rules, unchanged. Each cost a failed test round in an earlier pack.

1. **The system does the sums.** Every total, count, difference, percentage, square metre, metre, weighted score, working day and deadline is returned as a figure, with a sentence where a rule turns on it. A value exactly on a limit falls one way everywhere, and the operation's description says which way.
2. **No text in the data counts time or names a weekday.** Dates are written out (27 Nov 2026), times as 14:05, built from the authority's date. A test checks this, and a second test builds the data for another date.
3. **One read gives one whole case.** An agent calls one tool at most eight times a turn.
4. **A search matches any word**, and lists everything when the text is empty.
5. **A saved draft is not part of a record's read.** The read gives `drafts_on_file`; a separate read lists the drafts.
6. **A draft changes nothing else.** Its summary ends in "(draft)". A change is a separate operation for a named person, refused with 409 and a plain sentence when a precondition fails; its summary ends in "(change)". A look-up sent as a POST ends in "(reads only)".
7. **A save is forgiving and exact.** Few required fields; every fixed choice is the plain words an agent writes in its reply; a refusal names what was wrong and says nothing was saved.
8. **Nothing found is an answer.** A record not held: 404 with the id written out. An empty search: 200, an empty list and a sentence. An absent figure is "cannot be told", never zero.
9. **What the authority worked out is kept apart** from what an applicant, a resident or a supplier sent, under `added_by_the_authority` or a name ending in `_worked_out`.
10. **No operation decides for a person.** Changes need a named person and no draft reaches them.
11. **Silence, a rule that must not fire, and two records that disagree are designed in.**
12. **Everything is invented.** No real authority, ministry, regulator, company, product, law or code table. People are named by role; a named person appears only where a record needs one, with an invented name.

## Rules every agent keeps

- It prepares, and a named official decides. No agent grants, refuses or revokes a licence, issues a permit, serves a notice, closes a case, sends a reply, pays or refuses assistance, awards a grant, awards a contract, excludes a supplier or releases a record.
- It judges no person. It names no motive, no fault and no risk the records do not show. A vulnerability or a conflict of interest is given as the record that holds it.
- It counts nothing and adds up nothing: every figure is the system's.
- It writes dates as 27 Nov 2026 and times as 14:05, shows no field name with an underscore, writes yes or no facts as words, and never mentions the count of drafts on file.
- Where two records disagree, each account stands after the id of the record that gives it, and neither is chosen. Where the rules are silent it says so, and does not guess.
- A record not held: a set reply that writes out the id, and nothing more is read.
- Set sentences, in quotation marks in the instructions, for "nothing connected" and for every refusal.
- A vulnerable resident is always named in a row of its own, with the registry's reason.

## The reply shape of an agent behind a desk

The same shape as the telecom and utilities packs. The exceptions come first (nothing connected; a record not held; asked for something it does not do; a follow-up question), each a short reply with no heading and no table. Otherwise:

1. The heading `Summary`, then at most six lines: the case, what the records show, what a person must decide. The last line starts `Saved:` and says whether the draft was saved and its version, or what the system said.
2. A blank line, then the heading the area file gives, of the form `Draft <thing>. For the <role>. Not issued.`
3. One Markdown table with the columns the area file names, one row per finding. The first column is always `#`, the row number: the desk reads a table by a header that starts with it. A cell is one line; several items are separated by semicolons; an empty cell holds `-`, and no other cell starts with a dash. The Mark column holds exactly one of the area file's marks, in lower case.
4. Only where the area file names one: a heading for the long writing (the reply to a resident, the letter), then the writing.
5. A blank line, then the last line, which starts `Proposal:` and is exactly one of the area file's proposals.

## Types and forms

Eleven of the twelve agents are workflow agents. Each is a chat agent, tested five runs a test, and a workflow (`workflow.yaml`) that wraps it so that staff start it from Work Room, Automations with a form, and a clock or an event can start it. Across the eleven: six are started by an event, three by a clock (Inspection Report Review each working day, Licence Renewal and Lapse Check each month, Grant Application Screening when a round closes), and two by a call from another system (Supplier Due Diligence, called before an award, and Tender Evaluation Support, called when the evaluators' marks are in). The wrapper of Citizen Correspondence Reply has an approval step: the team leader approves before the reply is sent. Service and Policy Q&A is a chat agent with no wrapper.
