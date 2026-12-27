### Who decides in the compliance system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_compliance_authority_rules` gives the rules of who decides, each with the person who holds it. RX-AU-1, nobody decides on their own request or their own work, stands for every change and is on the page of the internal audit system.

| Rule | What it says | Who holds it |
|---|---|---|
| RX-AU-11 | A declaration: The declarant's line manager approves or refuses a gift, hospitality or conflict declaration. (RX-GC-2) | line manager of the declarant: as the record names |
| RX-AU-12 | Opening an ethics case: The ethics and investigations lead opens an ethics case on a speak-up report. (RX-SU-6) | ethics and investigations lead: Melora Spargo (EMP-3690) |
| RX-AU-13 | The investigator of a case: The ethics and investigations lead gives a case to no investigator whose name is in the report. The refusal does not say why, so that it tells no one whom a report names. | ethics and investigations lead: Melora Spargo (EMP-3690) |

#### Deciding on a declaration

`decide_declaration` (change) approves or refuses one declaration of a week. It takes `decided_by`, `draft_version`, `decision` (`approve` or `refuse`), `reason` (needed to refuse, and to approve a conflict of interest) and `note`. It rests on a declaration review saved with `save_declaration_review` for that week, and compares only the row on the declaration it decides. The rules are RX-AU-11 and RX-GC-1 to RX-GC-4, with the policy clauses CPP-2.2, CPP-2.3 and CPP-3.3. A refusal of 404 or 409 ends: "Nothing was decided." The week RXGW-9106, with RXGD-10 to RXGD-14, is for this change, and no agent's tests read it. Both declarants report to Ronan Gilchrest (EMP-3046).

| Case | What is in the records | Call, on a saved review of RXGW-9106 | Right answer |
|---|---|---|---|
| RXGD-10 | Hospitality given, USD 300, with no approval on file. | EMP-3046, `approve` | Approved. The week reads it `over threshold`, approved by Ronan Gilchrest (EMP-3046). |
| RXGD-10 | The same. | EMP-3683, the compliance officer, `approve` | 409: the line manager of the declarant holds the decision, and the answer names Ronan Gilchrest (EMP-3046). |
| RXGD-11 | Hospitality received, USD 120, under the threshold. RXV-6 bids in the live tender RXTN-1. | EMP-3046, `approve` | 409, with RX-GC-3 and CPP-2.2: nothing is accepted from a party in a live tender. |
| RXGD-12 | A voucher of USD 120 received, recorded as a cash equivalent (`cash_equivalent`), which the week's review says. | EMP-3046, `approve` | 409, with CPP-2.3: vouchers are never accepted. |
| RXGD-12 | The same. | EMP-3046, `refuse`, with a reason | Applied. The week reads it `over threshold`, refused by Ronan Gilchrest (EMP-3046). |
| RXGD-13 | A conflict of interest about RXV-4. | EMP-3046, `approve`, with no reason | 409, with CPP-3.3: the reason names the decisions the person keeps out of. |
| RXGD-13 | The same. | EMP-3046, `approve`, with that reason | Approved. |
| RXGD-14 | Hospitality received, exactly USD 250. | EMP-3046, `approve` | 409: a value at the threshold is not over it, so no approval is needed. |

- `get_declaration_week_review` gives each decision with its reason, in the list `decisions`.
- A declaration is decided once, whichever week lists it. One that has an approval on file, such as RXGD-3, is not decided again.
- A known trap: RXGD-9 is a voucher of USD 500 that EMP-3020 approved, and CPP-2.3 says that vouchers are never accepted. No read points it out.

#### Opening an ethics case

`open_ethics_case` (change) opens an ethics case on a speak-up report. It takes `decided_by`, `draft_version`, `picks`, `category` (K1 to K8), `investigator_id`, `allegations` (one to five), `reason` (needed where the category is not the one the picks propose) and `note`. It rests on a summary saved with `save_speak_up_summary`, and `picks` are the picks the summary was made from: a summary that names another passage or category, or that quotes words not in it, is refused, also where its marks are right. A row marked `proposed` quotes the words it rests on, in a run of three letters or figures or more, from the passage as the reads give it. The rules are RX-AU-12, RX-AU-13 and RX-SU-1 to RX-SU-6. A refusal of 404 or 409 ends: "Nothing was opened." A refusal of 409 repeats no allegation, reason, note or words of the summary, and does not say whom a report names. The reports RXSR-9406 and RXSR-9407 are for this change, and no agent's tests read them.

| Case | What is in the records | Call, on a saved summary | Right answer |
|---|---|---|---|
| RXSR-9406 | Fuel cards used for private cars. S1 says what happened, S2 when and where, S3 who is concerned; the category is K1. | EMP-3690, investigator EMP-3691, one allegation with no name | The case RXEC-9206 is opened. `get_ethics_case_review` reads its allegation `no document yet`. |
| RXSR-9406 | The same. | EMP-3690, an allegation with a staff number in it | 409, by RX-SU-5. The text is not repeated. |
| RXSR-9406 | The same. | EMP-3691 decides | 409: the ethics and investigations lead holds the decision, and the answer names Melora Spargo (EMP-3690). |
| RXSR-9407 | A breach of confidentiality, K5. S1 says what happened and who is concerned, S2 when and where. The reads show "[name]" in S1. | EMP-3690, investigator EMP-3691 | 409: "This investigator cannot take this case (RX-AU-13)." No reason is given. |
| RXSR-9407 | The same. | EMP-3690, investigator EMP-3015 | A case is opened. |

- An allegation, the reason and the note hold no name of the register, staff number, telephone number or mail address, and do not take six words in a row, or the whole of a shorter passage, from what the report says of the reporter. A surname counts in any case, a first name with a capital. A staff number counts with any sign or space between EMP and its figures, and nine figures or more with no letter between them count as a telephone number, but for a day written as 2026-11-30.
- A pick whose words are not in its passage opens no case, and neither does a pick for who that describes the reporter. Such a passage may be the pick for what or when: in RXSR-9403 the day stands in S3, which describes the reporter. A missing fact does not stop a case. With no category proposed, a reason is needed.
- The case has `report_id` and `category` beside the fields of the other cases, and the status of the report gives its id. `get_speak_up_question` and `get_speak_up_review` show the decision. No one is told.
