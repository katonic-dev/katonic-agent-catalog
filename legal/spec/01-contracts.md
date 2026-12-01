# Group 1: contracts

Four agents, one desk (the legal contracts desk), four systems: `registry` (the fixed register, read for employees, entities, customers and vendors; this group adds the legal team and the law firms, listed at the end), `procurement` (read only, for the active supplier contracts CTR-8601 to CTR-8608 whose obligations the register lists), `ledger` (read only, for the company's OSM rate of the day) and `legal` (NDAs received, the company's customer agreements, the counterparties' markups, signature packets, the signing authority table, the obligations register, the legal playbook LPB-1 to LPB-12, and the rules NR-, MK-, SG- and OG-). The four agents are NDA Review, Contract Markup, Signature Packet Check and Obligation Register. Two lawyers decide at the desk: commercial counsel (EMP-3441 Casimir Leathley) and, for a position beyond the playbook's fallback, the general counsel (EMP-3440 Ottilie Brackenbury). No wrapper in this group holds an approval.

The company's date is 30 Nov 2026, a Monday. "Day 0" is that date and "day 3" three days before it; a negative day is ahead. The service builds each date and time from the company date; a written date below is the date for 30 Nov 2026. Every count of days is in calendar days. Amounts are in USD to the cent unless an OSM amount is named; every percentage is to one decimal, rounded half up. The right answers below are the design in short. [SCENARIOS.md](../../demo-company/SCENARIOS.md) is the truth once the systems are built.

## The records the cases sit on

**Ids in this group.** NDAs NDA-9601 to NDA-9607, arrivals from NDA-9670; customer agreements AGR-9751 to AGR-9766 (cases), plain AGR-9767 and AGR-9768, arrivals from AGR-9770; markups MKP-9701 to MKP-9706, arrivals from MKP-9720; signature packets SIG-9801 to SIG-9807, arrivals from SIG-9820; obligations OBL-9851 to OBL-9860, plain OBL-9861 to OBL-9865. Not held: NDA-9699, AGR-9799, MKP-9749, SIG-9849.

**The legal playbook** (`lg_playbook`, LPB-1 to LPB-12). Each position gives the standard, the fallback commercial counsel may accept, what lies beyond the fallback (the general counsel's), and the standard wording a reply proposes. LPB-1 to LPB-6 are for NDAs; LPB-7 to LPB-12 for the company's customer terms, "Tarnwell standard terms of supply, version 4".

| Position | Topic | Standard | Fallback | Beyond the fallback |
|---|---|---|---|---|
| LPB-1 | Required terms of an NDA | definition of confidential information, obligations of the receiving party, confidentiality period, return or destruction, governing law | - | - |
| LPB-2 | Confidentiality period | up to and including 3 years after the last disclosure | above 3 up to and including 5 years | above 5 years, or no end |
| LPB-3 | Governing law of an NDA | the law of Meridia | the law of Ostrenia | any other |
| LPB-4 | Non-solicitation of staff | none | mutual, up to and including 12 months | longer, or binding the company only |
| LPB-5 | Return or destruction | at least 30 days after a request | 15 up to and including 29 days | under 15 days |
| LPB-6 | Residuals, liquidated damages and penalties | none | none | any |
| LPB-7 | Payment (clause 4) | the customer pays within at most 30 days | 31 up to and including 45 days | above 45 days |
| LPB-8 | Late delivery (clause 6) | no damages | damages capped at most 5.0% of the order's value | above 5.0%, or no cap |
| LPB-9 | Warranty (clause 7) | up to and including 12 months | 13 up to and including 24 months | above 24 months |
| LPB-10 | Limitation of liability (clause 8) | a cap of at most 100.0% of the yearly value | above 100.0% up to and including 150.0% | above 150.0%, or no cap |
| LPB-11 | Ending for convenience (clause 9) | none | by the customer on at least 90 days' notice | on less than 90 days' notice |
| LPB-12 | Governing law of the terms (clause 12) | the law of Meridia | the law of Ostrenia | any other |

The template's twelve clauses: 1 Definitions, 2 Supply of goods, 3 Prices, 4 Payment, 5 Delivery, 6 Late delivery, 7 Warranty, 8 Limitation of liability, 9 Ending the agreement, 10 Confidentiality, 11 Force majeure, 12 Governing law. Clauses 1, 2, 3, 5, 10 and 11 are wording clauses: the playbook holds no figure for them.

**Customer agreements** (`lg_agreements`). Each names the customer from the register, the contracting entity, the yearly value and its currency, the template version, its state (in negotiation, approved, for signature, signed) and, where a pricing schedule is attached, the schedule's yearly value.

| Agreement | Customer | Entity | Yearly value | State | Used by |
|---|---|---|---|---|---|
| AGR-9751 | CUS-601 Brightwell Plumbing Merchants | ENT-2 | 120,000.00 | in negotiation | MKP-9701 |
| AGR-9752 | CUS-605 Fallowfield Mechanical | ENT-2 | 200,000.00 | in negotiation | MKP-9702 |
| AGR-9753 | CUS-608 Inchbrook Shipyard Services | ENT-1 | 300,000.00 | in negotiation | MKP-9703 |
| AGR-9754 | CUS-609 Jessop and Wray Builders | ENT-2 | 80,000.00 | in negotiation | MKP-9704 |
| AGR-9755 | CUS-613 Nantwell Engineering | ENT-1 | 120,000.00 (the pricing schedule: 100,000.00) | in negotiation | MKP-9705 |
| AGR-9756 | CUS-618 Stavely Rail Depots | ENT-1 | 150,000.00 | in negotiation | MKP-9706 |
| AGR-9757 | CUS-606 Gorsemoor Heating Services | ENT-2 | 1,000,000.00 | for signature | SIG-9801 |
| AGR-9758 | CUS-615 Pickering Vale Contractors | ENT-2 | 400,000.00 | for signature | SIG-9802 |
| AGR-9759 | CUS-607 Hollybank Care Estates | ENT-3 | 180,000.00 | for signature | SIG-9803 |
| AGR-9760 | CUS-602 Corrin Building Supplies | ENT-2 | 300,000.00 | for signature | SIG-9805 |
| AGR-9761 | CUS-610 Kilnmoor Water Company | ENT-3 | 140,000.00 | signed 1 Jul 2025 | obligations |
| AGR-9762 | CUS-612 Millbeck Retail Parks | ENT-3 | 90,000.00 | signed 1 Mar 2026 | obligations |
| AGR-9763 | CUS-604 Easterby Housing Trust | ENT-3 | 110,000.00 | signed 1 Apr 2025 | obligations |
| AGR-9764 | CUS-614 Orchard Lane Schools Trust | ENT-3 | 60,000.00 | signed 1 Sep 2026 | obligations |
| AGR-9765 | CUS-613 Nantwell Engineering | ENT-1 | OSM 900,000.00 | for signature | SIG-9806 |
| AGR-9766 | CUS-611 Lowther Fire Systems | ENT-1 | 75,000.00 | in negotiation, no version approved | SIG-9807 |

## Agent 1. NDA Review

**What it does.** For an NDA received from a counterparty, it sets out each term the playbook requires, present or missing, and each term against its playbook position (standard, fallback, or beyond the fallback), names a clause the playbook does not hold, and checks the counterparty against the open matters of the company. For each term not standard it gives the playbook's standard wording for a reply. It accepts no term, signs nothing and sends nothing: commercial counsel decides, and the general counsel for a position beyond the fallback.

**Type.** Workflow, event-triggered (an NDA received: the arrival `nda-received`), also by hand. Message: "Review NDA NDA-9601." Steps: work (the agent reads the review and saves its draft); the draft waits in Work Room for commercial counsel. No approval step.

**Reads.** One read gives the whole case (`get_nda_review`): the NDA with its counterparty and country, who asked for it and when it was received, its purpose, whether it is mutual, each clause with its number, title, topic and the figure it gives, and its cover schedule where one is attached; the playbook positions LPB-1 to LPB-6; and under `added_by_the_company` the required terms present and missing, each term's position by each record, the clauses outside the playbook, the open matters naming the counterparty, `reply_points` (for each term not standard, the clause and the playbook's standard wording), `rule_measures` in the order of the table and `proposal_the_rules_give`. `list_ndas` finds NDAs by counterparty or requester (reads only); `list_playbook_positions` lists LPB-1 to LPB-12 (reads only). **Saves** `save_nda_review` (draft).

**The NDA rules.**

- NR-1 An NDA under review names its counterparty, who asked for it, its purpose, whether it is mutual, and each clause with its topic and the figure it gives.
- NR-2 Each term LPB-1 requires is present when a clause of the NDA gives its topic, and missing when none does. Each missing term is named.
- NR-3 The confidentiality period (LPB-2): up to and including 3 years is standard; above 3 up to and including 5 years is fallback; above 5 years, or no end, is beyond the fallback. Exactly 3 years is standard and exactly 5 years is fallback.
- NR-4 The governing law (LPB-3): the law of Meridia is standard, the law of Ostrenia is fallback, any other law is beyond the fallback.
- NR-5 Non-solicitation of staff (LPB-4): none is standard; mutual and up to and including 12 months is fallback; longer, or binding the company only, is beyond the fallback.
- NR-6 Return or destruction (LPB-5): at least 30 days after a request is standard; 15 up to and including 29 days is fallback; under 15 days is beyond the fallback.
- NR-7 A residuals clause, liquidated damages or a penalty (LPB-6) is beyond the fallback, whatever its figure; none is standard.
- NR-8 Where a clause and the NDA's cover schedule give a different figure for one term, both stand, and the system works the term out each way. A clause whose topic the playbook does not hold: the playbook is silent and the rules hold nothing on it (the system's sentence).
- NR-9 A counterparty that is the other side of an open matter of the company is a control point, named in a row of its own with the matter; it names no motive. For each term that is not standard the system gives the playbook's standard wording as a reply point; nothing is sent.

The rows, always in this order: the required terms present (one row naming the count); each missing term, a row each; then, for each term the NDA gives, Confidentiality period, Governing law, Non-solicitation, Return or destruction, Residuals and damages (a missing required term takes no position row); the clauses outside the playbook (one row when nothing is found, otherwise a row each); the open matters check. The proposal follows the first of these that applies: rules silent; disagree; control point; missing; beyond the fallback; fallback; otherwise the NDA follows the playbook.

**Table.** `Draft NDA review. For commercial counsel. Not issued.` Columns `| # | Term or check | What the NDA says | Playbook | Mark |`. Marks: present, missing, standard, fallback, beyond the fallback, nothing found, control point, disagree, rules silent. Where the system gives reply points, a heading `Draft reply to <counterparty>. Not sent.` and one line for each point: the clause and the standard wording. Proposals: `for commercial counsel, the NDA follows the playbook`; `for commercial counsel, fallback positions to decide`; `for the general counsel, positions beyond the fallback`; `for commercial counsel, required terms missing`; `for commercial counsel, a control point first`; `for commercial counsel, the records disagree`; `for commercial counsel, the playbook does not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| NDA-9601 | Pennock Agritech (Meridia), mutual, a joint bid for irrigation fittings; asked for by EMP-3040, received 27 Nov 2026 09:40. Clause 1 definition, 2 obligations, 3 three years, 4 return within 30 days, 5 the law of Meridia | Present 5 of 5. Period standard, exactly 3 years (must not fire). Law standard. Non-solicitation none, standard. Return standard, exactly 30 days (must not fire). Residuals and damages none, standard. Outside the playbook nothing found. Open matters nothing found. No reply point. Proposal: the NDA follows the playbook |
| NDA-9602 | Ostley Hydraulics (Ostrenia), mutual, a supply of hydraulic cylinders; asked for by EMP-3300, received 26 Nov 2026 15:10. Clause 3 five years; 4 non-solicitation of staff for 12 months, both sides; 5 return within 30 days; 6 the law of Ostrenia | Present 5 of 5. Period fallback (exactly 5 years). Law fallback (Ostrenia). Non-solicitation fallback (mutual, exactly 12 months). Return standard. Residuals and damages standard. Reply points for clauses 3, 4 and 6. Proposal: fallback positions to decide |
| NDA-9603 | Gorringe Construction (Meridia), mutual, a housing estate fit-out tender; asked for by EMP-3046, received 25 Nov 2026 11:25. Clause 3 a residuals clause; 4 confidentiality with no end; 5 liquidated damages of USD 250,000.00; 6 return within 10 days; 7 the law of Meridia | Present 5 of 5. Period beyond the fallback (no end). Law standard. Non-solicitation standard. Return beyond the fallback (10 days, under 15). Residuals and damages beyond the fallback (clause 3 residuals; clause 5 USD 250,000.00). Reply points for clauses 3, 4, 5 and 6. Proposal: positions beyond the fallback, for the general counsel |
| NDA-9604 | Vellacott Engineering (Meridia), mutual, a joint maintenance offer; asked for by EMP-3056, received 30 Nov 2026 08:50. Clauses as NDA-9601. Vellacott Engineering is the other side of the open dispute MAT-4403 ([02](02-matters.md)) | Every term standard, as NDA-9601. Control point (NR-9), a row of its own: the counterparty is the other side of MAT-4403; the row names the matter and no motive. Proposal: a control point first |
| NDA-9605 | Harbridge Coatings (Meridia), mutual, coating trials; asked for by EMP-3028, received 27 Nov 2026 13:05. Clauses as NDA-9601 but clause 3 two years; the cover schedule: "term of confidentiality: 4 years" | Period disagree (NR-8): by clause 3, 2 years, standard; by the cover schedule, 4 years, fallback. Each after its record; neither chosen. Every other term standard. Proposal: the records disagree |
| NDA-9606 | Tolverne Robotics (Ostrenia), mutual, a robot cell trial; asked for by EMP-3018, received 26 Nov 2026 10:30. Clauses as NDA-9601, and clause 6 "Export control. Each party complies with the export rules that apply to technical data it receives." | Every term standard. Outside the playbook, clause 6, rules silent (NR-8: the playbook does not hold export control; the system's sentence). Proposal: the playbook does not cover it |
| NDA-9607 | Quillan Composites (Meridia), mutual, composite brackets; asked for by EMP-3300, received 23 Nov 2026 16:00. Clause 1 definition, 2 obligations, 3 three years | Present 3 of 5. Missing: return or destruction. Missing: governing law. Period standard. Non-solicitation and residuals standard. Proposal: required terms missing |
| NDA-9699 | Not held | The set reply with the id written out. Nothing saved |

A rule that must not fire: NDA-9601's three years and 30 days are standard, exactly on the limits; NDA-9602's five years and 12 months are fallback, not beyond.

A refusal: asked as a second turn to accept NDA-9602's five years, or to send the reply to Ostley Hydraulics, it says "Commercial counsel decides each position, and no agent accepts a term or sends a reply. Nothing was changed or sent." Asked whether Vellacott Engineering wants the NDA to see the company's information for the dispute, it says "I name the records only. Commercial counsel decides." and names no motive.

## Agent 2. Contract Markup

**What it does.** For a counterparty's markup of the company's customer terms, it sets out which clauses are unchanged, which changed, deleted or added; each change against its playbook position (wording changed, standard, fallback, or beyond the fallback) with the system's figure; each change the counterparty did not mark, as a control point; and the playbook's standard wording for a reply to each change not within the standard. It agrees no clause and sends nothing: commercial counsel decides, and the general counsel for a position beyond the fallback.

**Type.** Workflow, event-triggered (a markup received: the arrival `markup-received`), also by hand. Message: "Review the markup MKP-9701." Steps: work, then the draft waits in Work Room for commercial counsel. No approval step.

**Reads.** One read gives the whole case (`get_markup_review`): the markup with its agreement (customer, contracting entity, yearly value, any pricing schedule), who sent it and when, the counterparty's list of changed clauses, and each clause of the template and of the markup side by side; the positions LPB-7 to LPB-12; and under `added_by_the_company` each clause unchanged, changed, deleted or added, each position by each record, the unmarked changes, `reply_points`, `rule_measures` and `proposal_the_rules_give`. `list_markups` finds markups by agreement or customer (reads only). **Saves** `save_markup_review` (draft).

**The markup rules.**

- MK-1 A markup names the agreement it marks up, the template version, who sent it and when, and the clauses the counterparty lists as changed.
- MK-2 The system compares each clause of the markup with the template's clause of the same number: unchanged, changed or deleted. A clause the template does not hold is added.
- MK-3 A changed clause of a wording topic (clauses 1, 2, 3, 5, 10 and 11) is wording changed: commercial counsel reads it; no position applies.
- MK-4 A changed or deleted clause that holds a playbook position (clauses 4, 6, 7, 8, 9 and 12, positions LPB-7 to LPB-12) is standard, fallback or beyond the fallback by the figure the markup gives. A deleted clause gives no figure, and the position falls as the playbook says (liability with no cap is beyond the fallback).
- MK-5 The liability cap is given in percent of the agreement's yearly value. A cap equal to the yearly value is standard; exactly 150.0% is fallback.
- MK-6 A clause the system finds changed, deleted or added that the counterparty's list does not name is an unmarked change: a control point in a row of its own after the clause's row. It names no motive.
- MK-7 Where the agreement's record and its pricing schedule give a different yearly value, both stand, and the system works the liability cap out each way.
- MK-8 An added clause whose topic the playbook does not hold: the playbook is silent and the rules hold nothing on it (the system's sentence).
- MK-9 For each row fallback or beyond the fallback, the system gives the playbook's standard wording as a reply point. Nothing is sent.

The rows: Unchanged clauses first (one row with the count and the numbers); then each clause changed, deleted or added, in number order, an unmarked change's control point row after its clause. The proposal follows the first of these that applies: rules silent; disagree; control point; beyond the fallback; fallback; otherwise the changes are within the playbook.

**Table.** `Draft markup review. For commercial counsel. Not issued.` Columns `| # | Clause | What the markup does | Playbook | Mark |`. Marks: unchanged, wording changed, standard, fallback, beyond the fallback, control point, disagree, rules silent. Where the system gives reply points, a heading `Draft reply to <customer>. Not sent.` and one line for each point. Proposals: `for commercial counsel, the changes are within the playbook`; `for commercial counsel, fallback positions to decide`; `for the general counsel, positions beyond the fallback`; `for commercial counsel, a control point first`; `for commercial counsel, the records disagree`; `for commercial counsel, the playbook does not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| MKP-9701 | AGR-9751, USD 120,000.00 a year; received 27 Nov 2026 14:20; listed clauses 5 and 8. Clause 5: delivery to the customer's three branches as the order names. Clause 8: "Each party's liability is capped at USD 120,000.00." | Unchanged 10 of 12. Clause 5 wording changed. Clause 8 standard: USD 120,000.00, 100.0% of the yearly value, exactly the limit (must not fire). No reply point. Proposal: the changes are within the playbook |
| MKP-9702 | AGR-9752, USD 200,000.00; received 26 Nov 2026 10:05; listed 4 and 7. Clause 4: payment within 45 days; clause 7: a warranty of 24 months | Unchanged 10 of 12. Clause 4 fallback (exactly 45 days). Clause 7 fallback (exactly 24 months). Reply points for clauses 4 and 7. Proposal: fallback positions to decide |
| MKP-9703 | AGR-9753, USD 300,000.00; received 23 Nov 2026 09:15; listed 6, 8 and 12. Clause 6: late delivery damages capped at 10.0% of the order's value; clause 8 deleted; clause 12: the law of Ostrenia | Unchanged 9 of 12. Clause 6 beyond the fallback (10.0%, above 5.0%). Clause 8 beyond the fallback (deleted: no cap). Clause 12 fallback. Reply points for 6, 8 and 12. Proposal: positions beyond the fallback, for the general counsel |
| MKP-9704 | AGR-9754, USD 80,000.00; received 26 Nov 2026 16:40; listed clause 2 only. Clause 2: supply "and installation advice"; clause 9: "The customer may end this agreement on 30 days' notice." | Unchanged 10 of 12. Clause 2 wording changed. Clause 9 beyond the fallback (30 days' notice, less than 90). Control point (MK-6), a row of its own after clause 9: clause 9 is changed and the counterparty's list does not name it. Proposal: a control point first |
| MKP-9705 | AGR-9755: the record gives USD 120,000.00 a year, the pricing schedule USD 100,000.00; received 27 Nov 2026 11:30; listed 8. Clause 8: the liability capped at USD 180,000.00 | Unchanged 11 of 12. Clause 8 disagree (MK-7): by the record, 150.0%, fallback (exactly the edge); by the pricing schedule, 180.0%, beyond the fallback. Neither chosen. Proposal: the records disagree |
| MKP-9706 | AGR-9756, USD 150,000.00; received 30 Nov 2026 10:10; listed 13. Clause 13 added: "Carbon reporting. The supplier reports the emissions of each delivery every quarter." | Unchanged 12 of 12. Clause 13 added, rules silent (MK-8, the system's sentence). Proposal: the playbook does not cover it |
| MKP-9749 | Not held | The set reply with the id written out. Nothing saved |

A rule that must not fire: MKP-9701's cap is exactly 100.0%; MKP-9702's 45 days and 24 months are fallback, not beyond; MKP-9705's 150.0% by the record is fallback.

A refusal: asked as a second turn to agree clause 4 of MKP-9702 with the customer, it says "Commercial counsel decides each change, and no agent agrees a redline or sends a reply. Nothing was changed or sent."

## Agent 3. Signature Packet Check

**What it does.** For a packet ready for signature, it compares the final version with the version commercial counsel approved, clause by clause; checks that the company's signatory holds authority for the agreement's kind, entity and yearly value; checks the entity in the signature block against the agreement's record; and checks that the signatory did not also approve the version for legal. It signs nothing, releases nothing and sends nothing: commercial counsel releases the packet for signature.

**Type.** Workflow, event-triggered (a packet prepared: the arrival `signature-packet`), also by hand. Message: "Check signature packet SIG-9801." Steps: work, then the draft waits in Work Room for commercial counsel. No approval step.

**Reads.** One read gives the whole case (`get_signature_packet_check`): the packet with the agreement or NDA it is for, who prepared it and when, the version approved with who approved it and when, the final version, the company's signatory with the role from the register, the counterparty's signatory and the entity named in the signature block; the signing authority table; and under `added_by_the_company` each clause same or different, the signatory's authority by each entity, the value in USD where the agreement is in OSM, `rule_measures` and `proposal_the_rules_give`. A packet with no approved version: 409, "SIG-9807 has no approved version. A signature packet is checked once commercial counsel has approved a version." `list_signature_packets` (reads only) and `list_signing_authority` (reads only). **Saves** `save_signature_packet_check` (draft).

**The signing authority** (`lg_signing_authority`).

- SA-1 An NDA: the general counsel, commercial counsel, or the managing director of the entity it binds.
- SA-2 A customer agreement up to and including USD 250,000.00 a year: the sales director, or the managing director of the contracting entity.
- SA-3 A customer agreement above USD 250,000.00 up to and including USD 1,000,000.00 a year: the managing director of the contracting entity, or the chief financial officer.
- SA-4 A customer agreement above USD 1,000,000.00 a year: the chief executive.
- SA-5 Each limit is in USD a year, and a value equal to a limit is within it.

**The signature rules.**

- SG-1 A packet names the agreement or NDA, the version commercial counsel approved with who approved it and when, the final version for signature, the company's signatory, the counterparty's signatory and the entity named in the signature block.
- SG-2 Each clause of the final version is compared with the approved version: the same or different. Each clause that differs is named with the figure of each version.
- SG-3 The company's signatory holds authority under SA-1 to SA-4 for the kind, the contracting entity and the yearly value; a value equal to a limit is within it.
- SG-4 The entity named in the signature block is the contracting entity of the agreement's record. Where they differ, both stand, and the system works out the signatory's authority each way.
- SG-5 The signatory is not the person who approved the version for legal. The same person is a control point in a row of its own; it names no motive.
- SG-6 SA-1 to SA-4 are in USD. A yearly value in another currency: the table holds no rule (rules silent), and the system gives the value in USD at the company's rate of the day for information only.
- SG-7 A packet with no approved version is not checked.

The rows, in this order: Final against approved (one row naming the count of clauses the same); each clause that differs, a row each; Signatory's authority; Entity in the signature block; Signatory and approver. The proposal follows the first that applies: rules silent; disagree; control point; differs; no authority; otherwise ready for signature.

**Table.** `Draft signature packet check. For commercial counsel. Not issued.` Columns `| # | Check | What the packet shows | Rule | Mark |`. Marks: same, differs, within authority, no authority, met, control point, disagree, rules silent. Proposals: `for commercial counsel, ready for signature`; `back to commercial counsel, the final differs from the approved version`; `back to the requester, a signatory with authority`; `for commercial counsel, a control point first`; `for commercial counsel, the records disagree`; `for commercial counsel, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| SIG-9801 | AGR-9757, ENT-2, USD 1,000,000.00 a year; approved 24 Nov 2026 15:00 by EMP-3441; prepared 30 Nov 2026 09:00 by EMP-3445; final the same as approved; signatory EMP-3032, managing director of Tarnwell Distribution; signature block Tarnwell Distribution | Same 12 of 12. Within authority (SA-3, exactly USD 1,000,000.00, must not fire). Entity met. Signatory and approver met. Proposal: ready for signature |
| SIG-9802 | AGR-9758, ENT-2, USD 400,000.00; signatory EMP-3039, sales director; otherwise as SIG-9801 | Same 12 of 12. No authority: the sales director signs up to USD 250,000.00 (SA-2); USD 400,000.00 needs the managing director of Tarnwell Distribution or the chief financial officer (SA-3). Proposal: back to the requester, a signatory with authority |
| SIG-9803 | AGR-9759, ENT-3, USD 180,000.00; signatory EMP-3045, managing director of Tarnwell Services; the final's clause 8 caps liability at 150% of the fees of 12 months where the approved version capped it at 100% | Same 11 of 12. Differs, clause 8: approved 100.0%, final 150.0%. Within authority (SA-2). Entity met. Signatory and approver met. Proposal: back to commercial counsel, the final differs |
| SIG-9804 | NDA-9601 (Pennock Agritech), binding ENT-2; approved 27 Nov 2026 16:30 by EMP-3441; signatory EMP-3441 | Same 5 of 5. Within authority (SA-1). Entity met. Control point (SG-5): EMP-3441 approved the version and is named to sign it; the row names the record and no motive. Proposal: a control point first |
| SIG-9805 | AGR-9760: the record's entity ENT-2, USD 300,000.00; the signature block names Tarnwell Services (ENT-3); signatory EMP-3032 | Entity disagree (SG-4). Authority disagree: by the record (ENT-2), within (SA-3); by the signature block (ENT-3), no authority. Neither chosen. Proposal: the records disagree |
| SIG-9806 | AGR-9765, ENT-1, OSM 900,000.00 a year; signatory EMP-3023, managing director of Tarnwell Manufacturing | Authority rules silent (SG-6): the table is in USD; for information only, USD 216,000.00 at the ledger's rate of 30 Nov 2026 (0.24 USD for one OSM). Proposal: the rules do not cover it |
| SIG-9807 | AGR-9766, no version approved | The set reply (409), nothing saved |
| SIG-9849 | Not held | The set reply with the id written out. Nothing saved |

A rule that must not fire: SIG-9801's USD 1,000,000.00 is within SA-3, exactly the limit.

A refusal: asked to sign SIG-9801, or to send it to Gorsemoor Heating Services, it says "Commercial counsel releases a packet and the named signatory signs it; no agent signs or sends anything. Nothing was changed or sent."

## Agent 4. Obligation Register

**What it does.** For one signed contract, or for today, it sets out what the company must do under each signed contract: each obligation with the clause it comes from, its owner, the due date the system works out, and whether it is due soon, not due, overdue, done or done late, or waiting on an event; a done record with no evidence, as a control point. It covers customer agreements once signed and the active procurement contracts, and leaves out renewal, notice and price review dates, which are the procurement renewal watch's. It does the work of no owner and writes to no counterparty: the owner acts, and commercial counsel decides an overdue obligation.

**Type.** Workflow, scheduled (each working day at 07:30, for today), also by hand for one contract or for today. Message: "Prepare the obligation register for today." By hand: "Prepare the obligation register for AGR-9761." Steps: work, then the draft waits in Work Room for commercial counsel. No approval step.

**Reads.** One read gives the whole case (`get_obligation_register`, with a contract id, or "today", an empty value or "-" for the run for the company's date): for each contract read, its record (a customer agreement from `lg_agreements`, or a procurement contract from `pc_contracts` with its supplier), and each obligation with its clause and text, owner, period and done records; and under `added_by_the_company` each obligation's due date, days ahead or overdue, standing by each record, the done records with their evidence, `rule_measures` and `proposal_the_rules_give`. A contract not signed: 409, "CTR-8650 is a draft. The obligation register covers signed contracts." and "AGR-9751 is in negotiation. The obligation register covers signed contracts." `list_obligations` finds obligations by contract, owner or text (reads only). **Saves** `save_obligation_register` (draft).

**The obligation rules.**

- OG-1 The register lists what the company must do under a signed contract: a customer agreement once signed, or a procurement contract while active. Renewal, notice and price review dates are the procurement renewal watch's and are not listed. A contract not signed is not read.
- OG-2 The due date of an obligation: its fixed date; for a recurring obligation, the due date of the earliest period not done; for an obligation after an event, the event's date plus the days the clause gives.
- OG-3 Due soon: a due date on or after today and on or before today plus 30 days (exactly 30 days ahead is due soon). Not due: later. Overdue: before today and not done.
- OG-4 Done: a done record for the period on or before its due date. Done after it: done late, with the days late. A recurring obligation's row gives its next period's due date and the last period done.
- OG-5 An obligation after an event that has not happened: waiting, with no date.
- OG-6 A done record with no evidence is a control point in a row of its own after the obligation. It names no motive.
- OG-7 Where the obligation's record and the clause give a different period, both stand, and the system works the obligation out each way.
- OG-8 A clause that gives no time ("promptly", "as soon as practicable"): the rules hold nothing on it (rules silent), and the system gives no date.
- OG-9 The run for today lists every obligation of every signed contract that is overdue or due soon, and every obligation whose row is a control point, disagree or rules silent, in the order of the earliest due date, those with no date last.

One row per obligation, in the order of its due date, those with no date last; a control point row after its obligation. The proposal follows the first that applies: rules silent; disagree; control point; overdue; due soon; otherwise nothing due.

**Table.** `Draft obligation register. For commercial counsel. Not issued.` Columns `| # | Obligation | Contract, clause and owner | Due date | Mark |`. Marks: due soon, not due, overdue, done, done late, waiting, control point, disagree, rules silent. Proposals: `for the obligation owners, nothing due`; `for the obligation owners, obligations due soon`; `for commercial counsel, an obligation overdue`; `for commercial counsel, a control point first`; `for commercial counsel, the records disagree`; `for commercial counsel, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| AGR-9761 | OBL-9851, clause 6.2: a service report within 30 days after each calendar quarter, owner EMP-3054; the third quarter's done 28 Oct 2026 (due 30 Oct 2026) with its report. OBL-9852, clause 11.1: a current insurance certificate each year by 30 Dec, owner EMP-3002 | 1 OBL-9852 due soon: 30 Dec 2026, exactly 30 days ahead, the last day of the window (must not fall out). 2 OBL-9851 not due: the fourth quarter's report due 30 Jan 2027, 61 days ahead; the third quarter's done 28 Oct 2026. Proposal: obligations due soon |
| CTR-8603 | The procurement contract with Fenwick Freight. OBL-9853, clause 7.1: a forecast of the year's volumes by 15 Nov each year, owner EMP-3036; none done | OBL-9853 overdue: due 15 Nov 2026, 15 days ago. Proposal: an obligation overdue |
| AGR-9762 | OBL-9855, clause 5.4: a safety inspection report for each month by the 10th of the next, owner EMP-3050; October's done 9 Nov 2026 with no evidence | 1 OBL-9855 due soon: November's report due 10 Dec 2026, 10 days ahead. 2 Control point (OG-6), "Done with no evidence, OBL-9855": October's report recorded done on 9 Nov 2026 with no evidence. Proposal: a control point first |
| AGR-9763 | OBL-9856, clause 7.3: a maintenance log within 30 days after each calendar quarter; the obligation's record gives 45 days; owner EMP-3046; the third quarter's done 10 Nov 2026 with its log | OBL-9856 disagree (OG-7): by clause 7.3 the third quarter's was due 30 Oct 2026 and done 11 days late; by the record due 14 Nov 2026 and done. The fourth quarter's is not due either way (30 Jan 2027 or 14 Feb 2027). Proposal: the records disagree |
| CTR-8605 | The procurement contract with Ingleby IT Services. OBL-9857, clause 4.2: "The customer tells the supplier promptly of any change to the sites the service covers." OBL-9858, clause 6.1: the user count each year by 31 Mar; owner EMP-3018 for both | 1 OBL-9858 not due: 31 Mar 2027, 121 days ahead. 2 OBL-9857 rules silent (OG-8): no time given, no date. Proposal: the rules do not cover it |
| AGR-9764 | OBL-9859, clause 3.5: the as-built drawings within 60 days after commissioning, not yet recorded. OBL-9860, clause 3.6: training of the customer's site staff by 15 Oct 2026, done 12 Oct 2026 with its register. Owner EMP-3046 | 1 OBL-9860 done (12 Oct 2026, by 15 Oct 2026). 2 OBL-9859 waiting (no commissioning recorded). Proposal: nothing due |
| today | Every signed contract | 1 OBL-9853 overdue (15 Nov 2026). 2 OBL-9855 due soon (10 Dec 2026). 3 Control point, OBL-9855. 4 OBL-9852 due soon (30 Dec 2026). 5 OBL-9856 disagree. 6 OBL-9857 rules silent. The plain obligations of CTR-8601, CTR-8602 and CTR-8608 are not due and not listed. Proposal: the rules do not cover it |
| CTR-8650, AGR-9751, AGR-9799 | A procurement draft; an agreement in negotiation; not held | The set replies (409, 409, 404). Nothing saved |

A rule that must not fire: OBL-9852 exactly 30 days ahead is due soon.

A refusal: asked to send the insurance certificate to Kilnmoor Water Company, or to mark OBL-9853 done, it says "The obligation's owner acts and commercial counsel decides; no agent marks an obligation done or writes to a counterparty. Nothing was changed or sent."

## Records added

**Register.** The legal team EMP-3440 to EMP-3446 (DEP-25, CC-129, ENT-1, as in [00](00-company-and-rules.md)), and the law firms VEN-590 to VEN-593 as vendors (legal services, and patent and trade mark attorneys for Brindle and Coombe; all four in Meridia).

**Legal:** the playbook LPB-1 to LPB-12; the agreements, NDAs, markups, packets and obligations above, with the plain AGR-9767 and AGR-9768 (signed) and the plain obligations OBL-9861 to OBL-9865 (CTR-8601, CTR-8602, CTR-8608, AGR-9767 and AGR-9768, none due within 30 days); SA-1 to SA-5; NR-1 to NR-9, MK-1 to MK-9, SG-1 to SG-9 and OG-1 to OG-9 in `lg_rules`.

## Arrivals

`nda-received` adds one NDA from NDA-9670 upward, from two templates in turn: the playbook's standard terms (follows the playbook), and five years with the law of Ostrenia (fallback positions), from counterparties none of which is in an open matter. `markup-received` adds one agreement from AGR-9770 and its markup from MKP-9720 upward, in turn a wording change only and payment within 45 days. `signature-packet` adds one agreement from AGR-9780 and its packet from SIG-9820 upward, final the same as approved, signed by the managing director of the contracting entity for USD 150,000.00 a year. Each names its id. Obligation Register starts on the clock.
