# The company and the rules

The legal pack shares its company, its systems and its rules with the finance, HR and procurement packs. The one file for all of them is [finance/spec/00-company-and-rules.md](../../finance/spec/00-company-and-rules.md): read it first. It is binding for this pack too. What follows is legal's own.

## The legal team of Tarnwell Group

Tarnwell Group (invented) has a small in-house legal team in the executive office (DEP-25, cost centre CC-129, Tarnwell Manufacturing), reporting to the chief executive (EMP-3060). The register holds no lawyer before this pack, so group 1 adds the team, EMP-3440 to EMP-3446, and the law firms the company engages, VEN-590 to VEN-593, to the register (listed under "Records added" in [01](01-contracts.md)).

| Employee | Role | Decides |
|---|---|---|
| EMP-3440 Ottilie Brackenbury | General counsel | A position beyond the playbook's fallback; a regulatory question; a contract review above USD 250,000.00 a year |
| EMP-3441 Casimir Leathley | Senior legal counsel, commercial ("commercial counsel") | An NDA, a counterparty's markup and its reply, the release of a signature packet, an obligation overdue |
| EMP-3442 Henrietta Quarrendon | Legal counsel, disputes ("disputes counsel"), and the responsible lawyer of the dispute matters | A dispute file's next steps, a document's privilege, a law firm's invoice and a matter's budget (as the responsible lawyer) |
| EMP-3443 Ptolemy Ashcombe | Legal counsel, privacy ("privacy counsel") | A request for personal data: its reply, its withholdings, an extension |
| EMP-3444 Wilfreda Hambling | Legal operations manager | The assignment of a request to legal |
| EMP-3445 Jessamy Kerrow | Paralegal | Nothing; enters requests, prepares signature packets and review batches |
| EMP-3446 Leopold Strickney | Legal counsel, intellectual property and corporate ("IP counsel") | The renewal of a trade mark, patent, design or domain name |

The law firms (vendors of the register): VEN-590 Harcastle Pryde (disputes, Meridia), VEN-591 Ellingham Rooke (disputes, Meridia), VEN-592 Pennistone Vale (disputes and advisory, Ostrenia) and VEN-593 Brindle and Coombe (patent and trade mark attorneys, Meridia). None is real.

## The legal system

Path `/legal`, record sets starting `lg_`. It reads the register (`rg_`), the procurement contracts (`pc_contracts`, `pc_contract_clauses`, read for the obligations of a signed supplier contract) and the ledger's currency rates (`gl_rates`), each with `.get(..., {})`, and changes none of them. It holds: requests to legal; NDAs received with their clauses; the company's customer agreements and the counterparties' markups of them; signature packets with the approved and the final versions; the signing authority table; the obligations register; matters (disputes, advisory, transactions) with their files and budgets; review batches of documents with the lawyer list; outside counsel engagements and the firms' invoices; requests for personal data with the personal data index of each person; the register of trade marks, patents, designs and domain names; the legal playbook as numbered positions LPB-1 to LPB-12; the legal rules; and the legal policy as numbered sections LGP-1 to LGP-40.

Every percentage is worked out in exact decimals and given to one decimal, rounded half up, so a value exactly on a limit falls the way the rule says. Working days leave out Saturdays, Sundays and the holidays of Meridia (Founding Day 9 Mar, Harbour Day 22 Jun, Lantern Day 12 Oct, Charter Day 16 Nov); every other count of days is in calendar days.

### Ids, fixed

| Record | Ids |
|---|---|
| Request to legal | LRQ-9501 to LRQ-9599 |
| NDA received | NDA-9601 to NDA-9699 |
| Customer agreement (the company's paper); counterparty markup | AGR-9751 to AGR-9799; MKP-9701 to MKP-9749 |
| Signature packet | SIG-9801 to SIG-9849 |
| Obligation | OBL-9851 to OBL-9899 |
| Matter | MAT-4401 to MAT-4499 |
| Review batch (privilege) | PRV-4501 to PRV-4599; its documents PRV-<batch>-<nn> |
| Outside counsel invoice; engagement | OCI-4601 to OCI-4699; ENG-4701 to ENG-4799 |
| Request for personal data | DSR-4801 to DSR-4899 |
| Trade mark, patent, design or domain name | IPR-4901 to IPR-4999 |
| Playbook position | LPB-1 to LPB-12 |
| Signing authority | SA-1 to SA-5 |
| Legal rule | TG-1 to TG-9 (triage), NR-1 to NR-9 (NDA review), MK-1 to MK-9 (markups), SG-1 to SG-9 (signature packets), OG-1 to OG-9 (obligations), DF-1 to DF-9 (dispute files), PV-1 to PV-9 (privilege), BG-1 to BG-9 (billing guidelines), MB-1 to MB-9 (matter budgets), DS-1 to DS-9 (personal data requests), IP-1 to IP-9 (IP renewals) |
| Legal policy section | LGP-1 to LGP-40 |

The id ending in 99 of each kind is the id that is not held (MKP-9749 and SIG-9849 for the two short ranges). The rules are kept in `lg_rules` under keys starting `LG-` (LG-NR-3 holds NR-3), so no key of the legal system can meet an id another system holds; every read gives the rule by its own id.

### Who decides

No agent of this pack gives legal advice to the business as final, signs or sends a contract, agrees a redline with a counterparty, releases a document, answers a person's request for their data, renews a right or approves or pays a law firm's invoice. A named lawyer decides. The one change in the pack is `record_invoice_approval`: in Outside Counsel Invoice Review's workflow the matter's responsible lawyer approves at the approval step, and only then does the change record the invoice as approved for payment, in the lawyer's name, for the amount the rules give. Finance pays it.

## Rules every legal agent keeps

The rules of [finance 00](../../finance/spec/00-company-and-rules.md) for every agent hold. Legal adds:

- **Prepare, never advise as final.** A reply is a draft for a named lawyer. It never says a position is accepted, a document is privileged or released, a request is answered, a right is renewed or an invoice is approved.
- **A control point stays a record.** A counterparty who is the other side of an open matter, a change a counterparty did not mark, a signatory who also approved the version, a privileged document already sent to the other side, a time entry billed twice, a firm billing a matter it is not engaged on, a record under a legal hold, a domain name held by a person: each is given as the record that holds it, in a row of its own. No agent accuses anyone or names a motive.
- **Personal data.** A reply about a request for personal data names the systems and counts of records, never their contents; a record naming other people is named as such, never who they are.
- **Privilege.** A reply about a document names its author, recipients, date, title and the reasons it is flagged, never the document's contents.

## Types and forms

Eleven of the twelve agents are workflow agents and one, Legal Policy Q&A, is a chat agent answering from the numbered sections LGP-1 to LGP-40. Each workflow agent is a chat agent, tested five runs a test, and a workflow (`workflow.yaml`) that wraps it, started from Work Room, Automations with a form, by a clock or by an event. The reply shape is [finance 00](../../finance/spec/00-company-and-rules.md)'s: the exceptions first, then `Summary`, the area file's table heading, one table whose first column is `#` and last `Mark` with at most three columns between, any long writing the area file names, and the `Proposal:` line.

## The area files

- [01-contracts.md](01-contracts.md): group 1, the legal contracts desk. NDA Review, Contract Markup, Signature Packet Check, Obligation Register.
- [02-matters.md](02-matters.md): group 2, the matters desk. Dispute File Summary, Privilege Review Check, Outside Counsel Invoice Review (the one approval), Matter Budget Report.
- [03-front-door.md](03-front-door.md): group 3, the legal front door desk, and the policy in chat. Legal Request Triage, Data Subject Request Preparation, IP Renewal Check, Legal Policy Q&A.
- [04-desks.md](04-desks.md): the three desks.

## Beside the procurement pack

Procurement already has Contract Clause Check (a draft supplier contract on the company's paper against the standard clause library) and Contract Renewal Watch (notice dates of active supplier contracts). This pack does not repeat them. Its contract agents work on what procurement does not hold: NDAs received, the counterparty's markup of the company's customer terms, the packet that goes for signature, and what the company must do under a contract once signed. Obligation Register reads the same procurement contracts (CTR-8601 to CTR-8608), and leaves out their renewal, notice and price review dates, which are the renewal watch's. The website's Contract Review agent compares a contract with the playbook, which Contract Clause Check already does for supplier contracts, so it is not one of the twelve.
