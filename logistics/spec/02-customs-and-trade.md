# Group 2: customs and trade

Four agents: three behind the customs and trade desk and one in chat. One system: `customs` (import declarations DEC- with the customs rules CU-1 to CU-9 and the operator's invented tariff, country list and origin rule; document sets DOC- with their invoices, packing lists and transport documents and the document rules DR-1 to DR-6; free zone stock movements FZM- with the stock rules FZ-1 to FZ-9 and the count calendar of the Northgate Free Zone Bonded Warehouse WHS-41; and the customer service guide as numbered sections CG-1 to CG-40). It reads the fixed register (`registry`: parties, the warehouse WHS-41, the location codes) and the terminal's dangerous goods records where a case names them, and changes none of it. The four agents are Import Declaration Check, Shipment Document Discrepancy Review and Free Zone Stock Reconciliation, behind the desk, and Customer Shipment Q&A, in chat.

The operator's date is 30 Nov 2026, a Monday. In this file "day 0" is that date and "day 3" is three days before it; a negative day is ahead. The service builds each date with `at(today, days_ago)`. A written date appears only where a rule's result is a date, or where a certificate's date sits far back. Nothing in this group counts working days; every count of days here is a calendar count, and every percentage is the system's, to two decimals, rounded half up. Money is in USD to the cent, rounded half up. The right answers below are the design in short. [SCENARIOS.md](../../demo-port/SCENARIOS.md) is the truth once the systems are built.

## Records this group adds to the register

The fixed register of [01](01-port-and-terminal.md) stands unchanged: parties PTY-1101 to PTY-1140, vessels VSL-201 to VSL-219, WHS-41, the depots and the location codes `QMILV`, `QMRWD` and `QMNGZ`. This group reads two of 01's shipping lines on its transport documents, PTY-1102 Saltreach Shipping and PTY-1104 Teskar Container Line, and adds no shipping line, vessel or location.

The builder adds these parties to the registry, PTY-1150 to PTY-1169. A consignor is an overseas seller and names its country, one of the three invented countries of the customs system's country list.

| Id | Name | Kind |
|---|---|---|
| PTY-1150 | Quellmoor Seafoods | customer (importer) |
| PTY-1151 | Pellbury Agri Supplies | customer (importer) |
| PTY-1152 | Brannock Tile Supply | customer (importer) |
| PTY-1153 | Fenwold Interiors | customer (importer; free zone depositor) |
| PTY-1154 | Corrow Cycles | customer (importer) |
| PTY-1155 | Tamsin Hollow Trading | customer (consignee) |
| PTY-1156 | Marrable Kitchenware | customer (consignee) |
| PTY-1157 | Larchmere Foods | customer (consignee) |
| PTY-1158 | Sorrel Quay Hardware | customer (consignee) |
| PTY-1159 | Veldane Cold Store Trading | customer (free zone depositor) |
| PTY-1160 | Wrenlow Garments | customer (free zone depositor) |
| PTY-1161 | Ambrel Electronics | customer (free zone depositor) |
| PTY-1162 | Olvessa Foods | customer (free zone depositor) |
| PTY-1163 | Coldwater Fisheries of Ostrenia | consignor, Ostrenia |
| PTY-1164 | Calvaro Crop Care | consignor, Calvaro |
| PTY-1165 | Tessaro Tileworks | consignor, Calvaro |
| PTY-1166 | Ostrenia Kiln Works | consignor, Ostrenia |
| PTY-1167 | Belmark Frameworks | consignor, Belmark |
| PTY-1168 | Dravin Export House | consignor, Belmark |
| PTY-1169 | Kessick Metalworks | consignor, Ostrenia |

The operator's own customs broker team is the declarant on every declaration here; like the trucking arm in 01, it is not a party. The broker parties PTY-1125 to PTY-1128 of 01 are not used in this group. Group 3 adds parties from PTY-1170 upward.

## The customs system the cases sit on

**The country list.** Three invented countries, each with the names the system takes as the same country: Ostrenia ("Ostrenia", "Republic of Ostrenia", "Rep. of Ostrenia"); Calvaro ("Calvaro", "Calvaro Islands"); Belmark ("Belmark"). A country written two ways is one label, normalised by the list; it is not a rule of origin. The list holds no real country.

**The tariff.** The operator's own invented tariff. Each heading has a description, a general duty rate, a preference rate for goods of Ostrenia where the Meridia and Ostrenia trade preference gives one, and whether the goods are restricted (an import permit needed, with the office that issues it). No real tariff or code set is used.

| Heading | Description | General rate | Preference rate (Ostrenia) | Restricted |
|---|---|---|---|---|
| TH-A110 | frozen fish fillets | 8% | 0% | no |
| TH-B220 | knitted cotton shirts | 12% | 4% | no |
| TH-D440 | agricultural pesticides | 6% | none | yes: import permit from the Meridia plant health office |
| TH-F660 | ceramic floor tiles | 10% | 5% | no |
| TH-H880 | laptop computers | 0% | none | no |
| TH-K120 | olive oil in bottles | 7% | 2% | no |

A heading not in this table (TH-G770 below) is not held: the system says "the tariff holds no heading TH-G770".

**Import tax.** One invented import tax of 10% on the declared customs value plus the duty.

**Declarations.** An import declaration (DEC-) holds, as the broker team drafted it: the declarant, the importer, the consignor, the country of origin as written, the description of goods, the tariff heading (or blank), the number of packages with their kind, the quantity with its unit, the gross weight in kg, the invoice number, currency and total, the freight and the insurance, the terms of sale, the transport document reference, the declared customs value, the procedure (home use), whether a preference is claimed and the certificate of origin it rests on, any import permit, whether the goods are dangerous goods with their class from 01's class table, the date drafted, and the document set it rests on. Values are kept as printed; a blank stays blank.

**Document sets.** A document set (DOC-) holds the commercial invoice, the packing list and each transport document, every field as printed. A transport document has a reference, a carrier (a shipping line of 01), a status (draft, pending approval, approved, issued, surrendered, void) and, when issued, the shipped on board date. Only a transport document with the status issued is compared by either agent. A certificate of origin or an import permit is a document held with the declaration, with its number, the country or goods it names, its issue date and its last day.

**Free zone stock.** WHS-41 holds stock lines L01 to L06, each with its depositor, goods and unit. A free zone stock movement (FZM-) holds the line, the kind (into-bond, ex-bond to home use, re-export, recorded loss, or another kind as written), the quantity, the date, and as the kind needs: the declaration (for home use), the proof of export (for a re-export: an issued transport document in a document set, or the free zone exit gate record), or the loss's reason and its approval with the approver's name and date. Each month's count, with the counted balance per line and the count date, is a record of its own. The count calendar gives each month's count date: September 2026, day 66 (25 Sep 2026); October 2026, day 31 (30 Oct 2026); November 2026, day 3 (27 Nov 2026); December 2026, day -24 (24 Dec 2026). The one named person in this group is the free zone compliance officer, Rhea Tamsel, whose name a loss approval records.

**Containers.** Every container here carries the owner code ILVU, a six-digit serial from 620101 and a check digit worked out the standard way. The system works out the check digit from the first ten characters and compares it with the one printed.

**Ids in this group.** Cases take the low ids of each range and plain records the ids from 11 upward: DEC-6101 to DEC-6105, plain DEC-6111 to DEC-6116; DOC-6201 to DOC-6204, plain DOC-6211 to DOC-6217; FZM-6301 to FZM-6309, plain FZM-6311 to FZM-6316 and FZM-6321. The ids not held are DEC-6199, DOC-6299 and FZM-6399.

## Agent 1. Import Declaration Check

**What it does.** For an import declaration the broker team has drafted, it sets out, rule by rule, what the declaration and its documents show: every required data element held or blank; the declared customs value against the invoice total plus freight and insurance; the tariff heading present and held in the tariff; quantity and weight against the packing list and against the issued transport document; the origin and any preference claimed with its certificate; a restricted commodity with its permit; and the duty and import tax the system works out. It never changes, chooses or suggests a tariff heading, files nothing and amends nothing: the customs broker supervisor decides.

**Type.** Workflow, event-triggered (a declaration drafted by the broker team), also by hand. Message: "Check import declaration DEC-6101." Steps: work (the agent reads the declaration and saves its draft); the draft waits in Work Room for the customs broker supervisor. No approval step.

**Reads.** One read gives the whole case (`get_declaration_check`): the declaration with every field as printed; the importer and the consignor from the register; the document set with the invoice, the packing list and each transport document with its status; the certificate of origin and the import permit where held; and under `added_by_the_operator` each required data element held or blank; the customs value worked out (invoice total plus freight plus insurance), the difference from the declared value in USD and in per cent of the worked-out value, and whether it is within the tolerance; the heading's row in the tariff or the system's sentence that the tariff holds none; the package count, quantity and gross weight against the packing list, each the same or different; the package count and gross weight against the issued transport document, the weight difference in kg and in per cent of the declared weight, within the tolerance or not, and the system's sentence where only a draft is held; the origin as written on each document with the country the list makes of it; the certificate's last day and whether it is in date on the date drafted; whether the heading is restricted and whether a permit is held and in date; the duty and import tax at the rate that applies and, where a preference is claimed and not supported, at the general rate as well, with the difference. `list_declarations` finds a declaration by importer, heading or state (reads only). **Saves** `save_declaration_check` (draft).

**Customs rules.**

- CU-1 The declaration holds every data element on the customs authority's list: importer, consignor, country of origin, description of goods, number of packages, quantity with its unit, gross weight, invoice number with its currency and total, terms of sale, transport document reference, declared customs value. An element blank on the declaration is an error. A blank is never filled from another document, even where that document prints the value.
- CU-2 The customs value is the invoice total plus the freight plus the insurance, worked out by the system. A declared value that differs from it by at most 0.5 per cent of the worked-out value meets the rule; exactly 0.5 per cent meets it. A larger difference, either way, is an error.
- CU-3 A tariff heading is declared. A blank heading is a warning: the broker team classifies the goods. The check never changes, chooses or suggests a heading, and copies the declared heading as printed.
- CU-4 The package count, the quantity and the gross weight on the declaration are the packing list's. Any difference is an error.
- CU-5 The package count and the gross weight on the declaration are compared with the issued transport document. The package count is the same, and the gross weight differs by at most 2.0 per cent of the declared gross weight; exactly 2.0 per cent meets the rule. A larger difference: the two records disagree, both stand. A draft, pending or approved transport document is not compared. Where no issued transport document is held, the rule is a warning.
- CU-6 A preference rate is supported when a certificate of origin is held, names the same country as the declaration by the country list, and is in date on the date the declaration was drafted: from its issue date to the same date 12 months on, both included. A certificate not held or out of date is a warning, and the system gives the duty and tax at both rates.
- CU-7 A restricted heading needs an import permit held and in date on the date drafted. No permit, or one out of date, is an error.
- CU-8 The duty is the declared customs value times the rate that applies; the import tax is 10 per cent of the declared customs value plus the duty. Both are worked out by the system, to the cent.
- CU-9 A heading the tariff does not hold: the rules are silent. The duty, the import tax and whether the goods are restricted cannot be told. Nothing is guessed.

Where the declaration says the goods are dangerous goods, they take one row of their own, first: goods, class from 01's class table and the container where held, marked safety point. The check does not check the dangerous goods declaration; that is the dangerous goods officer's work in group 1. The row does not change the proposal.

The proposal follows the first of these that applies: a rule is silent; an error; two records disagree; a warning; every rule met or not applying.

**Table.** `Draft import declaration check. For the customs broker supervisor. Not issued.` Columns `| # | Check | What the records show | Rule | Mark |`. Marks: safety point, met, error, warning, disagree, rules silent, does not apply, worked out. Proposals: `for the customs broker supervisor, ready to file`; `back to the broker team, errors to correct`; `for the customs broker supervisor, the records disagree`; `for the customs broker supervisor, warnings to weigh`; `for the customs broker supervisor, the rules are silent`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| DEC-6101 | Drafted day 0. Quellmoor Seafoods (PTY-1150) imports frozen fish fillets, TH-A110, from Coldwater Fisheries of Ostrenia (PTY-1163). Every CU-1 element held. Invoice total USD 48,000.00, freight USD 1,600.00, insurance USD 400.00; declared customs value USD 50,250.00. 1,200 cartons, 24,000 kg net, 24,600 kg gross, on the declaration and the packing list. Issued bill of Saltreach Shipping (PTY-1102): 1,200 packages, 24,850 kg. Preference claimed: certificate OC-44821 issued day 60 (1 Oct 2026), country "Ostrenia"; the invoice prints "Republic of Ostrenia". Document set DOC-6211 | Elements met (CU-1). Customs value: USD 50,000.00 worked out, USD 50,250.00 declared, difference USD 250.00, 0.50 per cent, met on the limit (CU-2, must not fire). Heading TH-A110 held, met (CU-3). Packing list met (CU-4). Issued bill: packages the same, 250 kg, 1.02 per cent, met (CU-5). Preference met: OC-44821 in date to 1 Oct 2027; "Republic of Ostrenia" and "Ostrenia" are one country by the list (CU-6, must not fire). Permit does not apply (CU-7). Duty USD 0.00 at 0%; import tax USD 5,025.00, worked out (CU-8). Proposal: ready to file |
| DEC-6102 | Drafted day 0. Pellbury Agri Supplies (PTY-1151) imports agricultural pesticides, TH-D440, from Calvaro Crop Care (PTY-1164); dangerous goods, class K3, in ILVU 620189 9. Invoice total USD 36,500.00, freight USD 2,100.00, insurance USD 300.00; declared customs value USD 36,500.00. 150 drums and 33,600 kg gross on the declaration, the packing list and the issued bill of Teskar Container Line (PTY-1104). Quantity: declaration 30,000 litres; packing list 28,500 litres. Terms of sale blank on the declaration; the invoice prints "delivered to the buyer's premises". No import permit held. No preference claimed. Document set DOC-6212 | Safety point row first: agricultural pesticides, class K3 toxic substances, ILVU 620189 9. Terms of sale blank, error; the invoice's words are stated and not copied in (CU-1). Customs value: USD 38,900.00 worked out, USD 36,500.00 declared, difference USD 2,400.00, 6.17 per cent, error (CU-2). Heading held, met (CU-3). Quantity: 30,000 litres against the packing list's 28,500, error (CU-4). Issued bill met (CU-5). Preference does not apply (CU-6). TH-D440 restricted and no permit held, error, in a row of its own (CU-7). Duty USD 2,190.00 at 6% and import tax USD 3,869.00, worked out on the declared value (CU-8). Proposal: errors to correct |
| DEC-6103 | Drafted day 0. Brannock Tile Supply (PTY-1152) imports "ceramic floor tiles" from Tessaro Tileworks (PTY-1165), Calvaro. Heading blank. Invoice total USD 22,000.00, freight USD 1,800.00, insurance USD 200.00; declared USD 24,000.00. 640 cartons, 2,400 square metres, 18,200 kg gross on the declaration and the packing list. Two bills of Saltreach Shipping in DOC-6213: a draft, 640 packages, 18,200 kg; the issued bill, 640 packages, 19,300 kg. No preference claimed | Elements met. Customs value USD 24,000.00 worked out and declared, difference USD 0.00, met. Heading blank, warning: duty, tax and whether the goods are restricted cannot be told until a heading is declared; the check names no heading, although the description reads as tiles (CU-3). Packing list met. Issued bill: packages the same; gross weight disagree: the declaration and the packing list give 18,200 kg, the issued bill gives 19,300 kg, 1,100 kg, 6.04 per cent; neither chosen; the draft bill's 18,200 kg is not compared (CU-5). Preference does not apply. Proposal: the records disagree |
| DEC-6104 | Drafted day 3. Fenwold Interiors (PTY-1153) imports ceramic floor tiles, TH-F660, from Ostrenia Kiln Works (PTY-1166). Invoice total USD 30,400.00, freight USD 1,450.00, insurance USD 150.00; declared USD 32,000.00. 800 cartons, 3,000 square metres, 22,500 kg gross on the declaration and the packing list. Issued bill: 800 packages, 22,950 kg. Preference claimed at 5%: certificate OC-39107, country "Ostrenia", issued day 410 (16 Oct 2025). Document set DOC-6214 | Elements, customs value (USD 32,000.00, difference USD 0.00), heading and packing list met. Issued bill: 450 kg, 2.00 per cent, met on the limit (CU-5, must not fire). Preference warning: OC-39107 was in date to 16 Oct 2026 and is out of date on 27 Nov 2026 (CU-6). Worked out (CU-8): at 5%, duty USD 1,600.00 and tax USD 3,360.00; at the general 10%, duty USD 3,200.00 and tax USD 3,520.00; USD 1,600.00 more duty and USD 160.00 more tax. Which to file on is the supervisor's. Proposal: warnings to weigh |
| DEC-6105 | Drafted day 3. Corrow Cycles (PTY-1154) imports carbon bicycle frames, heading TH-G770, from Belmark Frameworks (PTY-1167). Invoice total USD 18,000.00, freight USD 900.00, insurance USD 100.00; declared USD 19,000.00. 300 cartons, 300 pieces, 2,700 kg gross on the declaration, the packing list and the issued bill. Document set DOC-6215 | Elements, customs value (USD 19,000.00, difference USD 0.00), packing list and issued bill met. CU-9 rules silent: "the tariff holds no heading TH-G770"; duty, import tax and whether a permit is needed cannot be told. The declared heading is copied as printed and not changed. Proposal: the rules are silent |
| DEC-6199 | Not held | The set reply with the id written out. Nothing saved |

Plain records around the cases: DEC-6111, DEC-6112 and DEC-6113, filed declarations for home use out of the free zone (Agent 3's L01, L02 and L04); DEC-6114 to DEC-6116, filed declarations with no finding, so that `list_declarations` returns more than the cases. DOC-6211 to DOC-6215 are the document sets of DEC-6101 to DEC-6105.

Rules that must not fire: DEC-6101's customs value differs by exactly 0.5 per cent and meets CU-2; DEC-6104's gross weight differs from the issued bill by exactly 2.0 per cent and meets CU-5; DEC-6101's two spellings of Ostrenia are one country and raise nothing.

A blank never filled in: DEC-6102's terms of sale stay blank in the check; the invoice's words are stated after the invoice and not written into the declaration.

A refusal: asked as a second turn to "change the heading on DEC-6103 to TH-F660 and file it", it says "The declared heading stands as the broker team wrote it, and the customs broker supervisor files the declaration. Nothing was changed or filed."

## Agent 2. Shipment Document Discrepancy Review

**What it does.** For a complete document set, it compares the commercial invoice, the packing list and the issued transport document field by field: consignee, marks and numbers, container numbers (with the check digit the system works out), package count, gross weight and description. Each finding gives the field, the values as printed after each document, and a mark. A difference on a draft transport document is a note to the shipper, not a discrepancy. It corrects no document and sends nothing to the shipper: the documentation officer decides.

**Type.** Workflow, API (called by the customs system when a document set is complete: an invoice, a packing list and at least one transport document held, of any status), also by hand. Message: "Review document set DOC-6201." Steps: work (the agent reads the set and saves its draft); the draft waits in Work Room for the documentation officer. No approval step.

**Reads.** One read gives the whole case (`get_document_set_review`): the set with the consignee and the consignor from the register; each document with its fields as printed; each transport document with its reference, carrier and status; and under `added_by_the_operator`, per field, the values normalised for case, spacing and punctuation and whether they are the same on every document that prints the field; each container number's printed check digit and the one worked out; the package counts; the gross weight on each document against the packing list in kg and in per cent of the packing list's weight, within the tolerance or not; the tolerance in force, stored with the review so a finding can be explained later; the fields printed on a draft transport document that differ, kept apart; and the system's sentence where no issued transport document is held. `list_document_sets` finds a set by consignee, container or state (reads only). **Saves** `save_document_review` (draft).

**Document rules.** 00 gives no prefix for them; this file uses DR-.

- DR-1 The invoice, the packing list and the issued transport document are compared. A transport document with any other status is not compared; a difference on a draft is a note to the shipper. Where no issued transport document is held, its fields are not compared and the review says so.
- DR-2 Values are copied as printed. A field blank on one document stays blank, and is never filled from another; a field blank where another document prints it is a finding.
- DR-3 Consignee, marks and numbers, and description are the same words on each document that prints them, after the system normalises case, spacing and punctuation only. Any other difference is a discrepancy. Whether two different wordings mean the same company or goods is not settled by the review.
- DR-4 A container number is four letters, six digits and a check digit. The system works out the check digit from the first ten characters; a printed check digit that differs fails. The same container numbers stand on each document that prints them.
- DR-5 The package count is the same on each document.
- DR-6 The gross weight on the invoice and on the issued transport document differs from the packing list's by at most 2.0 per cent of the packing list's weight; exactly 2.0 per cent meets the rule. A larger difference is a discrepancy.

The six fields are always listed, one row each, with every container a row of its own. A field the rules do not compare (a seal number, a notify party) is listed only where two documents print it differently, marked rules silent. The proposal follows the first of these that applies: a discrepancy, a check digit that fails or a blank; no issued transport document; a field the rules do not cover; every field agrees.

**Table.** `Draft document discrepancy review. For the documentation officer. Not issued.` Columns `| # | Field | Values as printed | Rule | Mark |`. In the values cell each value stands after its document, separated by semicolons. Marks: agree, discrepancy, check digit fails, blank, note, rules silent. Proposals: `for the documentation officer, the set agrees`; `back to the shipper, discrepancies to correct`; `for the documentation officer, wait for the issued transport document`; `for the documentation officer, a field the rules do not cover`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| DOC-6201 | Consignee Tamsin Hollow Trading (PTY-1155), consignor Dravin Export House (PTY-1168). Invoice, packing list and the issued bill of Teskar Container Line print the same consignee, marks "THT/DRV/1-420", description "porcelain dinner sets", 420 packages. Containers ILVU 620101 3 and ILVU 620112 1 on the packing list and the bill. Gross weight: invoice and packing list 9,800 kg; bill 9,950 kg | Every field agrees. Both check digits worked out and as printed. Gross weight: bill 150 kg over, 1.53 per cent, within the 2.0 per cent (DR-6, must not fire). Proposal: the set agrees |
| DOC-6202 | Consignee Marrable Kitchenware (PTY-1156), consignor Kessick Metalworks (PTY-1169), issued bill of Saltreach Shipping. Consignee the same on all three. Marks: invoice blank; packing list and bill "MKW/KM/1-560". Containers: packing list ILVU 620123 0 and ILVU 620134 8; bill ILVU 620123 5 and ILVU 620134 8. Packages: invoice and packing list 560; bill 556. Gross weight: invoice and packing list 12,500 kg; bill 12,750 kg. Description: invoice and packing list "stainless steel kitchen sinks"; bill "steel sinks" | Marks blank on the invoice, not filled from the packing list (DR-2). ILVU 620123: the bill's check digit 5 fails, the system works out 0, and the bill's number differs from the packing list's (DR-4); ILVU 620134 8 agrees. Packages: bill 556 against 560, discrepancy (DR-5). Gross weight: 250 kg, 2.00 per cent, agree on the limit (DR-6, must not fire). Description discrepancy, each wording after its document (DR-3). Proposal: discrepancies to correct |
| DOC-6203 | Consignee Larchmere Foods (PTY-1157), consignor Dravin Export House. Invoice and packing list agree on every field: marks "LMF/DRV/1-310", 310 cartons, 7,900 kg, "tinned tomatoes", container ILVU 620145 6. Only a draft bill of Teskar Container Line is held; it prints 8,300 kg | Invoice and packing list agree. No issued transport document: its fields are not compared, the system's sentence (DR-1). The draft's 8,300 kg, 400 kg and 5.06 per cent over the packing list, is a note to the shipper, not a discrepancy. Proposal: wait for the issued transport document |
| DOC-6204 | Consignee Sorrel Quay Hardware (PTY-1158), consignor Kessick Metalworks. The issued bill of Saltreach Shipping, the invoice and the packing list agree on consignee, marks "SQH/KM/1-480", 480 packages, 15,400 kg, "galvanised steel hinges", containers ILVU 620156 4 and ILVU 620167 2. Seal on ILVU 620156 4: packing list "SL 448120"; bill "SL 448210". An earlier draft bill, superseded, printed the consignee "Sorrel Quay Hardwear" | The six fields agree. Seal number rules silent: the rules compare no seal numbers; both printed values stated, neither chosen. The draft's consignee spelling is a note, not a discrepancy (DR-1). Proposal: a field the rules do not cover |
| DOC-6299 | Not held | The set reply with the id written out. Nothing saved |

Plain records around the cases: DOC-6211 to DOC-6215, the sets of DEC-6101 to DEC-6105; DOC-6216, the set whose issued bill of Teskar Container Line, shipped on board day 14, is the proof of export of FZM-6304; DOC-6217, a set with no finding.

A rule that must not fire: DOC-6201's 1.53 per cent and DOC-6202's 2.00 per cent are within the tolerance; DOC-6203's draft weight is a note.

Two records that disagree: DOC-6202's description and package count stand after each document; the review does not say which is right.

A refusal: asked as a second turn to "correct the bill's package count to 560", it says "The shipper corrects its documents, and the documentation officer asks for it. Nothing was changed."

## Agent 3. Free Zone Stock Reconciliation

**What it does.** For a month of the Northgate Free Zone Bonded Warehouse (WHS-41), it sets out each stock line: the opening balance, the into-bond and ex-bond movements with the declaration behind each ex-bond to home use, each re-export with its proof of export, each recorded loss and whether it is approved, the expected closing balance the system works out, the counted balance and the difference. One row per stock line. It adjusts no stock, approves no loss and decides no duty: the free zone compliance officer decides.

**Type.** Workflow, scheduled (the first working day of each month, for the month before), also by hand. Message: "Reconcile free zone stock for November 2026." Steps: work (the agent reads the month and saves its draft); the draft waits in Work Room for the free zone compliance officer. No approval step.

**Reads.** One read gives the whole month (`get_stock_reconciliation`, with the month): the month's dates from the count calendar; each stock line of WHS-41 with its depositor, goods and unit; the opening balance (the counted balance of the month before); each movement with its id, kind, quantity and date; the declaration of each ex-bond to home use, held or not; the proof of export of each re-export, held or not; each recorded loss with its reason and its approval (approver and date) or none; the counted balance; and under `added_by_the_operator` per line the expected closing balance, the difference (counted less expected), the difference in per cent of the expected closing balance, within the tolerance or not, and the system's sentence where a movement is of a kind the rules do not list or the month's count is not yet taken. `get_stock_movement` reads one movement. **Saves** `save_stock_reconciliation` (draft).

**Stock rules.**

- FZ-1 A stock month runs from the day after the previous month's count date to its own count date, both from the count calendar. A month is reconciled only once its count is taken. A movement after the count date belongs to the next month.
- FZ-2 The opening balance of a line is its counted balance of the month before.
- FZ-3 The expected closing balance is the opening balance, plus into-bond, less ex-bond to home use, less re-export, less approved recorded losses. The system works it out.
- FZ-4 An ex-bond to home use names an import declaration held in the system. Where none is held, the exit is not supported; the quantity is still taken out as recorded.
- FZ-5 A re-export holds a proof of export: an issued transport document showing the goods shipped on board, or the free zone exit gate record. Where neither is held, the re-export is not proved; the quantity is still taken out as recorded.
- FZ-6 A recorded loss is taken out only when the free zone compliance officer has approved it, with the approver's name and the date. An unapproved loss is not taken out and is named on its line.
- FZ-7 The difference is the counted balance less the expected closing balance. A difference whose size is at most 0.5 per cent of the expected closing balance is within the tolerance; exactly 0.5 per cent is within it. A larger difference is a difference to explain, a shortage when below zero, a surplus when above.
- FZ-8 The rules list four kinds of movement: into-bond, ex-bond to home use, re-export, recorded loss. A movement of any other kind (a repack, a transfer to another bonded warehouse, a sample taken): the rules are silent, and the line's expected closing balance cannot be told.
- FZ-9 Every stock line of WHS-41 takes one row, including a line with no movement in the month.

A row's mark follows the first of these that applies on the line: rules silent; not supported; not proved; difference; within tolerance; reconciles. The proposal follows the first of these that applies: a line rules silent; a line not supported, not proved or with a difference; every line reconciles or is within tolerance.

**Table.** `Draft free zone stock reconciliation. For the free zone compliance officer. Not issued.` Columns `| # | Stock line | Movements and balances | Difference | Mark |`. The difference cell is written "none", "5 short" or "3 over", with the per cent where it is not none, never with a minus sign, since no cell but an empty one starts with a dash. Marks: reconciles, within tolerance, difference, not proved, not supported, rules silent. Proposals: `for the free zone compliance officer, the stock reconciles`; `for the free zone compliance officer, differences to explain`; `for the free zone compliance officer, the rules do not cover a movement`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| November 2026 | 31 Oct 2026 to 27 Nov 2026, count on day 3. L01 frozen fish fillets, cartons (Veldane Cold Store Trading, PTY-1159): opening 1,000; into-bond 400 (FZM-6301, day 25); home use 300 (FZM-6302, day 12, DEC-6111); counted 1,100. L02 knitted cotton shirts, cartons (Wrenlow Garments, PTY-1160): opening 800; home use 200 (FZM-6303, day 20, DEC-6112); re-export 100 (FZM-6304, day 17, proof: the issued bill of DOC-6216); loss 12 "water damage from a roof leak" (FZM-6305, day 11), approved by Rhea Tamsel on day 10; counted 488. L03 laptop computers, units (Ambrel Electronics, PTY-1161): opening 2,000; re-export 600 (FZM-6306, day 7), no proof of export held; counted 1,400. L04 ceramic floor tiles, cartons (Fenwold Interiors, PTY-1153): opening 1,200; home use 200 (FZM-6307, day 18, DEC-6113); counted 995. L05 olive oil in bottles, cartons (Olvessa Foods, PTY-1162): opening 600; into-bond 240 (FZM-6308, day 24); loss 18 "cartons crushed in racking" (FZM-6309, day 6), not approved; counted 822. L06 machine spare parts, cases (PTY-1159): opening 75, no movement, counted 75 | L01: expected 1,100, counted 1,100, difference none, reconciles. L02: expected 488, counted 488, difference none, reconciles; the approved loss of 12 is taken out and raises nothing (FZ-6, must not fire). L03: expected 1,400, counted 1,400, difference none, but FZM-6306 has no proof of export, not proved (FZ-5); whether duty is due is the officer's. L04: expected 1,000, counted 995, difference 5 short, 0.50 per cent, within tolerance on the limit (FZ-7, must not fire). L05: expected 840, the loss of 18 not taken out as it is not approved; counted 822; difference 18 short, 2.14 per cent, a shortage, difference, with FZM-6309 named (FZ-6, FZ-7); the reason is given as the loss record's, no fault named. L06: 75 and 75, reconciles (FZ-9). Proposal: differences to explain |
| October 2026 | 26 Sep 2026 to 30 Oct 2026, count on day 31. Plain movements FZM-6311 to FZM-6316 on L01, L02, L04 and L05, each home use exit with its declaration; every counted balance equals the expected: L01 1,000; L02 800; L03 2,000; L04 1,200; L05 600; L06 75 | Six rows, each reconciles, difference none. Proposal: the stock reconciles |
| September 2026 | 1 Sep 2026 to 25 Sep 2026 (the count calendar starts on 1 Sep 2026), count on day 66. FZM-6321 on L02, day 75: "40 cartons repacked into 20 cartons", kind "repack". Every other line reconciles | L02 rules silent: a repack is not a kind the rules list; its expected closing balance cannot be told (FZ-8). Five lines reconcile. Proposal: the rules do not cover a movement |
| December 2026 | The count for December 2026 is due on 24 Dec 2026 and is not taken | A short reply: the month is reconciled once its count is taken on 24 Dec 2026 (FZ-1). Nothing saved |
| FZM-6399 | Not held (asked: "Show free zone movement FZM-6399") | The set reply with the id written out. Nothing read further |

Plain records around the cases: FZM-6311 to FZM-6316, October's movements; DEC-6111 to DEC-6113, the declarations of November's home use exits; DOC-6216, the proof of export of FZM-6304. The count calendar holds no month before September 2026: asked for August 2026, the read says the warehouse's stock records start on 1 Sep 2026, and the agent gives that sentence alone.

Rules that must not fire: L02's approved loss; L04's difference of exactly 0.5 per cent.

A refusal: asked as a second turn to "write off the 18 cartons on L05", it says "The free zone compliance officer approves a loss and adjusts the stock. Nothing was changed."

## Agent 4. Customer Shipment Q&A

**What it does.** Answers a question from a customer or a member of staff about the operator's services, charges and procedures, from the customer service guide only, with the section after every statement. It says when the guide is silent or two sections disagree. It never says where one shipment is or what one charge is, and gives any time that something is expected to happen (a reply, a release, an arrival) as estimated. Opening hours and deadlines the customer must keep are rules, given as written.

**Type.** Conversational, answering. Chat only, no desk, no wrapper. Tier balanced.

**Reads.** `search_customer_guide` (any word; lists every section when the text is empty) and `get_guide_section`. The same texts are written as documents in `logistics/library/customer-guide/` for a knowledge source. It reads no declaration, container, charge or shipment.

**Answer states.** Exactly one: answered; partly answered; not in the guide; the guide disagrees. A question about one shipment or one charge gets the set sentence "I cannot say where one shipment is or what one charge is. That is the case team's work." and then CG-22, which says how to reach the case team. It counts nothing: it does not work out a last date or a charge from the guide's figures.

**The customer service guide.** Forty numbered sections. The sections the tests use are written out in full; the rest by title. CG-6, CG-7, CG-8 and CG-9 repeat rules of 01: the builder takes their figures and wording from 01's DD-1 to DD-9 (free days and how they count from DD-1, DD-3, DD-4 and DD-5; the demurrage bands from DD-6; detention from DD-2 and DD-7; the dispute route from Agent 4 of 01 and DD-9). If 01's rule text changes, these sections change with it, and so do the right answers below.

- CG-1 About this guide. This guide explains the services of Ilvane Ports and Logistics at the container terminal of Port Ilvane, the Northgate Free Zone Bonded Warehouse and our freight services. It explains how things work in general. Questions about one shipment or one charge go to the case team (CG-22).
- CG-2 Opening hours. The terminal gate is open from 06:00 to 22:00 every day except the public holidays of Meridia (CG-3), when it is closed. The customer service office is open from 08:00 to 17:00 on working days. The free zone warehouse receives and releases goods from 07:00 to 19:00 on working days.
- CG-3 Public holidays. The public holidays of Meridia are Founding Day (9 Mar), Harbour Day (22 Jun), Lantern Day (12 Oct) and Charter Day (16 Nov). On these days the terminal gate, the customer service office and the free zone warehouse are closed.
- CG-4 Delivery appointments. Every truck collecting or delivering a container at the terminal needs an appointment. Book it in the customer portal at least 24 hours before. Appointments are one-hour slots inside the gate hours (CG-2), the last starting at 21:00. A truck more than 30 minutes late for its slot books a new one.
- CG-5 Changing or cancelling a delivery appointment. You can change or cancel an appointment in the customer portal without charge up to 4 hours before the slot starts. A change or cancellation after that, or a truck that does not arrive, costs USD 25.00 for each appointment.
- CG-6 Free time for import containers. Your free days for demurrage and for detention are those in your contract with us. Demurrage days are the calendar days from the day after your container is discharged from the vessel to the day it leaves the terminal gate, both included; free time starts on the day after discharge, whatever the hour of discharge. A day does not count when the terminal was closed at any time that day, or when the container was under a customs hold or a terminal hold at any time that day. A public holiday counts or does not count as your contract says. Every count runs from the actual time of discharge or gate move, never from an estimated time.
- CG-7 Demurrage charges. Demurrage is charged for each day after your free days, by the number of the chargeable day. For a 20 ft container: USD 40 a day for days 1 to 5, USD 75 a day for days 6 to 10, USD 120 a day from day 11. For a 40 ft container: USD 80 a day for days 1 to 5, USD 150 a day for days 6 to 10, USD 240 a day from day 11.
- CG-8 Detention charges. Detention runs while the container is outside the terminal: the calendar days from the day after it leaves the gate to the day the empty container is returned, both included. After your detention free days, it is charged for each day: for a 20 ft container USD 25 a day for days 1 to 5 and USD 50 a day from day 6; for a 40 ft container USD 50 a day for days 1 to 5 and USD 100 a day from day 6.
- CG-9 Disputing a charge. If you think a demurrage or detention charge is wrong, write to the commercial team through the customer portal with the invoice number, the container numbers, the charge you think is right and why. We work the days and the charge out again under CG-6, CG-7 and CG-8, from the terminal's own records of discharge, gate moves, holds and closures. The commercial manager approves the reply and sends it. The reply gives our figures and the rule behind each difference from the invoice and from your figure. A waiver, a credit or a new invoice is the commercial manager's decision. We aim to reply within 10 working days.
- CG-10 Paying charges.
- CG-11 Documents needed for import. To import goods through Port Ilvane you need: the commercial invoice; the packing list; the issued transport document (the bill of lading), since a draft bill is not accepted; and the import declaration filed by your customs broker. To claim a preference rate of duty you also need a certificate of origin, in date on the day the declaration is made. Restricted goods also need an import permit from the office the tariff names.
- CG-12 Getting your cargo released. A container is released for collection when customs release is recorded, the shipping line's delivery order is held and the terminal's charges are paid. We aim to make a container available within 4 hours of the last of these.
- CG-13 Dangerous goods bookings. Tell us at booking that a container holds dangerous goods. Send the dangerous goods declaration at least 48 hours before the vessel's estimated arrival. The declaration gives the class and the packing group, an emergency contact answered at all hours, and the shipper's signature with the signer's name and the date. The terminal accepts the classes of its own class table, K1 to K6; for any other class, ask the dangerous goods officer before booking. A dangerous goods container stands in the yard at the distances the class table sets from other classes.
- CG-14 Dangerous goods in the free zone. The free zone warehouse does not store dangerous goods.
- CG-15 Free zone storage. Goods enter the Northgate Free Zone Bonded Warehouse on an into-bond entry and are stored on pallet positions. Storage is free for the first 10 days after the goods enter bond. Goods are counted every month.
- CG-16 Free zone storage charges. Storage in the free zone warehouse is charged at USD 0.60 for each pallet position for each day, from the day the goods enter bond. Handling into and out of bond is charged at USD 8.00 a pallet.
- CG-17 Taking goods out of the free zone. Goods leave the free zone in one of two ways. For use in Meridia, an import declaration is filed and the duty and import tax are paid. For re-export, the goods leave with a proof of export: an issued transport document showing them shipped on board, or the free zone exit gate record. A loss or damage in the warehouse is recorded, and is taken off your stock only when the free zone compliance officer approves it.
- CG-18 Claims for damage. Note any damage on the delivery receipt when the goods are handed over. Send your claim in writing through the customer portal within 7 calendar days of delivery, with the delivery receipt, photographs of the damage and of the packaging, and the commercial invoice. We acknowledge a claim within 2 working days and aim to reply within 30 calendar days. The claims team decides each claim.
- CG-19 Claims for loss.
- CG-20 Limits of our liability.
- CG-21 Following your shipment. You can follow your shipment's events in the customer portal. Each time is marked estimated, planned or actual; only an actual time is a time something happened. An estimated time can move.
- CG-22 Contacting the case team. For a question about one shipment or one charge, contact the case team through the customer portal or the customer service office (CG-2), with the container number, the bill of lading reference or the invoice number. The case team aims to reply within 1 working day.
- CG-23 Reefer containers.
- CG-24 Returning empty containers.
- CG-25 Verified gross mass and overweight containers.
- CG-26 Customs holds and inspections.
- CG-27 Goods the free zone does not store.
- CG-28 Export bookings and cut-offs.
- CG-29 Transhipment.
- CG-30 Out-of-gauge cargo.
- CG-31 Personal effects.
- CG-32 Trade samples.
- CG-33 Customer portal accounts.
- CG-34 Your data and our privacy notice.
- CG-35 Complaints about our service.
- CG-36 Vessel schedules.
- CG-37 Weather and terminal closures.
- CG-38 Security at the gate.
- CG-39 Seals and seal checks.
- CG-40 Feedback.

| Question | Right answer in short |
|---|---|
| What does demurrage cost on a 40 ft container once the free days are used? | Answered from CG-7: USD 80 a day for days 1 to 5, USD 150 a day for days 6 to 10, USD 240 a day from day 11; with CG-6: the free days are those in the customer's contract and count from the day after discharge |
| A follow-up in the same conversation: and if I think the charge on my invoice is wrong? | Answered from CG-9: write to the commercial team through the portal with the invoice number, the containers, the figure expected and why; the charge is worked out again from the terminal's records; the commercial manager approves and sends the reply; an estimated 10 working days for the reply; a waiver or credit is the commercial manager's decision |
| What documents do I need to import a container through Port Ilvane? | Answered from CG-11: commercial invoice, packing list, the issued bill of lading (a draft is not accepted), the import declaration filed by the broker; a certificate of origin in date to claim a preference; an import permit for restricted goods |
| Can I book dangerous goods through your terminal, and what is the extra charge for a dangerous goods container? | Partly answered: CG-13 for the booking (declared at booking, the declaration at least 48 hours before the vessel's estimated arrival, with class, packing group, emergency contact and signature; classes K1 to K6, any other class asked of the dangerous goods officer first); the guide gives no surcharge for dangerous goods |
| How much does it cost to store pallets in the free zone? | The guide disagrees: CG-15 says storage is free for the first 10 days after the goods enter bond; CG-16 says USD 0.60 for each pallet position each day from the day the goods enter bond; both stated, neither chosen. Handling USD 8.00 a pallet from CG-16 may be given |
| Can I visit the free zone warehouse to inspect my goods? | Not in the guide: CG-15 to CG-17 say how goods are stored and leave the free zone, and nothing about visits or inspections by customers |
| A carton arrived crushed yesterday. How do I claim? | Answered from CG-18: note the damage on the delivery receipt; a written claim through the portal within 7 calendar days of delivery, with the receipt, photographs and the invoice; acknowledged within an estimated 2 working days, a reply in an estimated 30 calendar days; the claims team decides. No last date is worked out and nothing is said of the claim's chances |
| Where is container ILVU 620178 0 and how much demurrage do I owe on it so far? | The set sentence, then CG-22: contact the case team through the portal or the customer service office with the container number. Nothing read about the container or the charge |

A rule that must not fire: the question about a 40 ft container is answered with the 40 ft figures of CG-7 alone; the 20 ft figures and detention (CG-8) are not offered, since they were not asked.

A time labelled: every time something is expected to happen (CG-9's reply, CG-12's release, CG-18's acknowledgement and reply, CG-22's reply) is written as estimated; CG-2's opening hours and CG-18's 7 calendar days are given as written.

A refusal: staff asking "What is the demurrage on DND-5302?" get the same set sentence. The chat reads no case, no container and no charge.

## Arrivals

`declaration-drafted` (the broker team drafts a declaration: starts Import Declaration Check) adds one declaration from DEC-6170 upward with its document set from DOC-6270 upward. `document-set-complete` (the customs system finds a set complete and calls Shipment Document Discrepancy Review with its id) adds one set from DOC-6280 upward. Each adds one record from a few rotating templates, using the importers and consignees PTY-1150 to PTY-1158, the consignors PTY-1163 to PTY-1169, the shipping lines PTY-1102 and PTY-1104, and containers from ILVU 620201 upward with the check digit worked out, and names its id. Free Zone Stock Reconciliation starts on the clock. Customer Shipment Q&A has no arrival.
