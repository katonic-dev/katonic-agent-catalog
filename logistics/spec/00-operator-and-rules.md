# The operator and the rules

The logistics pack is a starter pack: twelve agents and three desks, built against one invented port and logistics operator. This file says who the operator is, which systems it runs, the rules every system and every agent keeps, and the reply shape the desks read. The area files give each group's agents with their cases and right answers:

- [01-port-and-terminal.md](01-port-and-terminal.md): group 1, the port and terminal desk.
- [02-customs-and-trade.md](02-customs-and-trade.md): group 2, the customs and trade desk, and the customer questions in chat.
- [03-freight-and-fleet.md](03-freight-and-fleet.md): group 3, the freight and fleet desk.
- [04-desks.md](04-desks.md): the three desks.

## The operator

**Ilvane Ports and Logistics** is invented. It runs the container terminal at Port Ilvane, the harbour city of the invented country Meridia, the country of the other packs; a bonded warehouse in the Northgate Free Zone; and a freight forwarding and trucking arm with its own fleet and contracted carriers. It takes vessel calls, plans berths and the yard, checks dangerous goods, charges demurrage and detention, files customs declarations for its customers, keeps bonded stock, moves freight and audits carrier invoices. Amounts are in USD. The public holidays of Meridia are those the other demo companies use: Founding Day (9 Mar), Harbour Day (22 Jun), Lantern Day (12 Oct) and Charter Day (16 Nov).

A web search on 29 Nov 2026 for "Ilvane" with municipality, council and city found no place or company of that name; the operator takes its name from the invented harbour city.

The operator's date is pinned: start the service with `PORT_TODAY=2026-11-30`. Every date and time in the data is built from it, so the right answers on [SCENARIOS.md](../../demo-port/SCENARIOS.md) hold for that date.

## The systems

Where a public standard has words for the records, the systems use them: the DCSA words for port calls, transport documents and events (port call, berth, estimated and actual times, transport document, equipment, shipment event), and the UN/CEFACT and WCO words for trade and customs (consignor, consignee, declarant, commodity, customs value, origin, procedure). The operator is not an implementation of any of them and claims no conformance. [OPEN-SOURCE-REVIEW.md](../OPEN-SOURCE-REVIEW.md) says what was read.

| System | Path | What it holds | Built in group |
|---|---|---|---|
| registry | `/registry` | The fixed register every other system reads: parties (shippers, consignees, customers, carriers, shipping lines, customs brokers), vessels, locations (berths, yard blocks, the warehouse, depots, invented location codes), drivers and vehicles | 1 |
| terminal | `/terminal` | Vessel calls with their pre-arrival notices, the berth plan and berth rules, the yard and its blocks, reefer plugs, containers with their events, dangerous goods declarations with the invented class and segregation table, free time and demurrage and detention charges, customer disputes and replies | 1 |
| customs | `/customs` | Import declarations with their invoices, packing lists and transport documents, the invented tariff and origin rules, free zone stock movements, and the customer service guide as numbered sections | 2 |
| freight | `/freight` | Shipments with their milestones and service levels, exceptions, carrier contracts and rates, carrier invoices, proofs of delivery and disputes, driver duty records and vehicle inspections | 3 |

The register is fixed in `demo-port/port_demo/seed_registry.py`, built with group 1: every system reads it and none changes it. Only the systems the twelve agents need are built.

### Ids, fixed

| Record | Ids | System |
|---|---|---|
| Party | PTY-1101 to PTY-1199 | registry |
| Vessel | VSL-201 to VSL-299 | registry |
| Location (berth, yard block, warehouse, depot) | BER-31 to BER-36; BLK-A1 to BLK-F9; WHS-41; DEP-51 to DEP-59 | registry |
| Driver, vehicle | DRV-601 to DRV-699; VEH-701 to VEH-799 | registry |
| Vessel call, berth rule | VC-5101 to VC-5199; BR-1 to BR-9 | terminal |
| Container | invented owner codes and digits, for example ILVU 400101 6, with the check digit worked out the standard way | terminal |
| Dangerous goods declaration, segregation rule | DGD-5201 to DGD-5299; SG-1 to SG-9 | terminal |
| Demurrage and detention case, charge rule | DND-5301 to DND-5399; DD-1 to DD-9 | terminal |
| Berth and yard plan, plan rule | PLAN-<date> (a date with no plan is not held); PL-1 to PL-9 | terminal |
| Import declaration, customs rule | DEC-6101 to DEC-6199; CU-1 to CU-9 | customs |
| Document set (invoice, packing list, transport document), document rule | DOC-6201 to DOC-6299; DR-1 to DR-9 | customs |
| Free zone stock movement, stock rule, stock line | FZM-6301 to FZM-6399; FZ-1 to FZ-9; L01 to L99 (lines of the warehouse) | customs |
| Guide section | CG-1 to CG-40 | customs |
| Shipment, exception rule | SHP-7101 to SHP-7199; EX-1 to EX-9 | freight |
| Carrier invoice, audit rule | CIN-7201 to CIN-7299; AU-1 to AU-9 | freight |
| Proof of delivery dispute, delivery rule | POD-7301 to POD-7399; PD-1 to PD-9 | freight |
| Driver duty record, fleet rule | DTY-7401 to DTY-7499; FL-1 to FL-9 (a day of the fleet plan is read by its date; a date with no duty records is not held) | freight |

The id ending in 99 of each record kind is the id that is not held (VC-5199, DGD-5299, DND-5399, DEC-6199, FZM-6399, SHP-7199, CIN-7299, POD-7399, DTY-7499, PTY-1199). Each group adds plain records in its own part of a range, given in its area file. Record set names start with the system's two letters: `rg_`, `tm_`, `cu_`, `fr_`. A system reads another system's records with `.get(..., {})`, so each works while another is a stub.

The dangerous goods classes, the tariff headings, the origin rules and the location codes are invented tables of the operator's own. The location codes use the country code QM, from the range the ISO country code list leaves for users to assign, so they can never be a real country's. No real code set, tariff, regulation, vessel, shipping line or port is named.

## Rules every system keeps

These are the earlier packs' rules, unchanged. Each cost a failed test round in an earlier pack.

1. **The system does the sums.** Every total, count, difference, percentage, weight, volume, hour, free day, charge, duty, working day and deadline is returned as a figure, with a sentence where a rule turns on it. A value exactly on a limit falls one way everywhere, and the operation's description says which way.
2. **No text in the data counts time or names a weekday.** Dates are written out (27 Nov 2026), times as 14:05, built from the operator's date. A test checks this, and a second test builds the data for another date.
3. **One read gives one whole case.** An agent calls one tool at most eight times a turn.
4. **A search matches any word**, and lists everything when the text is empty.
5. **A saved draft is not part of a record's read.** The read gives `drafts_on_file`; a separate read lists the drafts.
6. **A draft changes nothing else.** Its summary ends in "(draft)". A change is a separate operation for a named person, refused with 409 and a plain sentence when a precondition fails; its summary ends in "(change)". A look-up sent as a POST ends in "(reads only)".
7. **A save is forgiving and exact.** Few required fields; every fixed choice is the plain words an agent writes in its reply; a refusal names what was wrong and says nothing was saved.
8. **Nothing found is an answer.** A record not held: 404 with the id written out. An empty search: 200, an empty list and a sentence. An absent figure is "cannot be told", never zero.
9. **What the operator worked out is kept apart** from what a shipping line, a customer, a carrier or a driver sent, under `added_by_the_operator` or a name ending in `_worked_out`.
10. **No operation decides for a person.** Changes need a named person and no draft reaches them.
11. **Silence, a rule that must not fire, and two records that disagree are designed in.**
12. **Everything is invented.** No real port, shipping line, vessel, carrier, customs authority, tariff, regulation, product or person. People are named by role; a named person appears only where a record needs one, with an invented name.

## Rules every agent keeps

- It prepares, and a named officer decides. No agent clears a vessel, allocates a berth, accepts or rejects dangerous goods, waives or charges a fee, files or amends a declaration, releases goods, adjusts stock, reroutes a shipment, approves or pays an invoice, settles a dispute, takes a driver off duty or sends anything to a customer.
- It judges no person. It names no motive, no fault and no risk the records do not show. A cause is given as the record that holds it.
- It counts nothing and adds up nothing: every figure is the system's.
- It writes dates as 27 Nov 2026 and times as 14:05, shows no field name with an underscore, writes yes or no facts as words, and never mentions the count of drafts on file.
- Where two records disagree, each account stands after the id of the record that gives it, and neither is chosen. Where the rules are silent it says so, and does not guess.
- A record not held: a set reply that writes out the id, and nothing more is read.
- Set sentences, in quotation marks in the instructions, for "nothing connected" and for every refusal.
- A safety point (dangerous goods, a driver over the hours, a vehicle out of inspection) is always named in a row of its own.

## The reply shape of an agent behind a desk

The same shape as the earlier packs. The exceptions come first (nothing connected; a record not held; asked for something it does not do; a follow-up question), each a short reply with no heading and no table. Otherwise:

1. The heading `Summary`, then at most six lines: the case, what the records show, what a person must decide. The last line starts `Saved:` and says whether the draft was saved and its version, or what the system said.
2. A blank line, then the heading the area file gives, of the form `Draft <thing>. For the <role>. Not issued.`
3. One Markdown table with the columns the area file names, one row per finding. The first column is always `#`, the row number. The last column is always `Mark`, and **at most three columns stand between `#` and `Mark`, the first of them a name that is never a dash** (the desk engine reads three middle cells and drops a row whose second cell is a dash). A cell is one line; several items are separated by semicolons; an empty cell holds `-`, and no other cell starts with a dash. The Mark column holds exactly one of the area file's marks, in lower case.
4. Only where the area file names one: a heading for the long writing (the reply to a customer), then the writing.
5. A blank line, then the last line, which starts `Proposal:` and is exactly one of the area file's proposals.

## Types and forms

Eleven of the twelve agents are workflow agents. Each is a chat agent, tested five runs a test, and a workflow (`workflow.yaml`) that wraps it so that staff start it from Work Room, Automations with a form, and a clock or an event can start it. Across the eleven: six are started by an event (Vessel Call Readiness, Dangerous Goods Declaration Check, Demurrage and Detention Review, Import Declaration Check, Shipment Exception Triage, Proof of Delivery Dispute Review), three by a clock (Berth and Yard Plan Review each day, Free Zone Stock Reconciliation each month, Driver Hours and Vehicle Check each day), and two by a call from another system (Shipment Document Discrepancy Review, called by the customs system, and Carrier Invoice Audit, called when a carrier invoice arrives). The wrapper of Demurrage and Detention Review has an approval step: the commercial manager approves the reply to the customer's dispute before it is sent. Customer Shipment Q&A is a chat agent with no wrapper.
