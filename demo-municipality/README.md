# Port Ilvane Municipality (simulated)

Port Ilvane Municipality is simulated, and so is every resident, business, premises, application, licence, inspection, request, grant, tender and record in this service. Nothing here describes a real authority, a real law or a real person.

This is one small service that plays the systems of a city authority, so that AI agents have something realistic to read from and act on. Each system has its own OpenAPI document, its own docs page and its own MCP address, the way a real authority keeps separate systems. It is built on the same skeleton as [the simulated utility](../demo-utility/README.md).

Every JSON answer carries `"demo_data": true` at the top level, and every response carries the header `X-Demo-Data: simulated`.

Licence: Apache-2.0.

The agents of [the government pack](../government/README.md) are built against these systems.

## The systems

| System | Path | What it holds | Operations |
|---|---|---|---|
| registry | `/registry` | The fixed city register: 63 premises with district, zone, heritage flag, adjoining premises and heritage consents; 44 businesses with owner, beneficial owners and history; 78 residents with the registry's vulnerability flag and its reason; 24 staff; money owed to the authority with the days past due worked out | 9 |
| licensing | `/licensing` | Business licence applications with their documents and the licence rules LR-1 to LR-9; building permit applications with the drawings' figures, the words of their sheets, documents and objections, the sums worked out from the figures read off the sheets, the zone limits and the building rules BR-1 to BR-9; inspection reports with their findings, the inspection standard IS-1 to IS-12 and the follow-up table FU-1 to FU-6; licences with their conditions, expiry and renewal, the renewal file of each lapsing or lapsed licence, the renewal rules RN-1 to RN-10 and the notice standards NS-1 to NS-10, the figures of a renewal and draft renewal notices; the zoning rules ZR-1 to ZR-10 and the permit guide PG-1 to PG-10 with pre-application notes; business setup enquiries with the premises as recorded, the business setup guide BSG-1 to BSG-7 and draft setup packs | 104 |
| cases | `/cases` | Residents' service requests and complaints in Open311 words with the service definitions, the routing rules RR-1 to RR-9 and their service levels, the clock and due dates, the team's work records, the residents' letters on a case (LTR-), replies sent (RPL-) and draft replies with the dates a reply gives, residents' contact preferences, information requests with the records held and the exemptions EX-1 to EX-8 (group 3), the service guide SG-1 to SG-40 with its reply standards, and the complaints register with the words, final reply and lesson note of each complaint and the reports published for earlier years, and the councillors' member enquiries with the consents on file and the protocol | 124 |
| benefits | `/benefits` | Hardship assistance applications with the household, income, savings and evidence, the eligibility rules EL-1 to EL-9 with their thresholds and caps, and the assistance already paid (PAY-) | 12 |
| grants | `/grants` | The Port Ilvane Community and Environment Fund (PICEF) and its rounds GRD-81 to GRD-85, grant applications (GAP-) with their budgets and planned dates, the fund criteria GC-1 to GC-9, the grant reports owed by earlier recipients (GRP-), the progress reports of running grants (GPR-) with their agreements (GAG-), and the claims for the next payment of a grant (GCL-) with their papers and the claims paid before (GCE-) | 32 |
| procurement | `/procurement` | Tenders (TND-) with their lots and published award criteria, bids (BID-) with the evaluators' marks, the evaluation rules TE-1 to TE-8, the debarment list (DEB-), suppliers' tax clearance certificates and insurance, contracts with the authority (CON-) with their milestones, the due diligence rules SD-1 to SD-7, and the supplier's papers as text (SDP-) with the raw reads and the figures of a supplier check | 39 |
| council | `/council` | Agenda items (AGI-) with the council paper rules CP-1 to CP-7 and the committees with what each may decide, the working papers of each item as text (PPS-), the report template and the committees' minutes (CMD-); the agendas of meetings to come (AGD-) with their items' papers as text (AGP-), the register of members' interests as declared (MIR-) and the code of conduct COD-1 to COD-6; and public consultations (CST-) with their documents (CSD-), themes and responses (CSR-) as written, with who each is from and each petition's signatures; and committee meetings already held (MTG-) with their agendas (MAG-), attendance sheets (MAT-), the clerk's vote records (MVR-) and notes (MCN-), the transcripts of two (MTT-) and the style guide of the minutes (MST-01) | 37 |
| parking | `/parking` | Penalty charge notices (PCN-), the appeals against them (PAP-) as written with their attachments, the grounds GR-1 to GR-6 and the time rule AP-1, with the restrictions, traffic orders (TRO-), permits and badges (PMT-), pay-by-phone sessions (PYS-), signage (SGN-), sign surveys, officer's notes (OFN-), photographs (PHR-), police reports and keepers the grounds are checked against | 17 |
| housing | `/housing` | Applications to the social housing register (HRA-) with the eligibility and priority rules HR-1 to HR-6, the income limits, the savings cap and the bedroom standard, with each application's documents as text | 12 |
| finance | `/finance` | Budget bids of the budget round (BBD-) with their lines and their parts as written (BBP-), the bid rules BB-1 to BB-6, the pay scale, the budget guidance (BGS-), the services' budgets and outturn (BSV-) and earlier bids (BBE-) | 12 |
| records | `/records` | The retention schedule RS-1 to RS-7, also as text, and the file series the authority keeps (FSR-), each with its files (RCF-), a sample of each file's pages, the legal holds, the dates worked out for a reading and classifications saved as drafts | 20 |

Each system serves, under its path: `openapi.json` (OpenAPI 3.0.3), `docs` (a page that loads nothing from the internet), and the MCP addresses `mcp` (streamable HTTP) and `sse`. Every operation is an MCP tool with the same name and description.

Where a public standard has words for the records, the systems use them: Open311 GeoReport v2 for service requests, the Open Contracting Data Standard for tenders, bids, awards and contracts, and 360Giving for grants. The authority is not an implementation of any of them and claims no conformance. [SCENARIOS.md](SCENARIOS.md) gives every case the service holds and its right answer.

## Things to know

- The authority has a pinned date and no clock. Every date and time in the data is built from `MUNICIPALITY_TODAY`; the right answers are written for `2026-11-30`.
- The system does the sums: areas, percentages, setbacks, fees, working days, deadlines, thresholds and weighted scores are returned as figures, each with a sentence where a rule turns on it.
- A saved draft is not part of a record's read: the read gives only `drafts_on_file`, and a separate read lists the drafts. A draft changes nothing else. A change needs a named person and is refused with 409 when its precondition fails.
- A save is refused with 422, and nothing saved, when a text it needs is empty or shows nothing (spaces or invisible characters only), or when a quote it checks is only a full stop, a comma, a colon or a semicolon. A figure sent to be worked with is a number from -1,000,000,000,000 to 1,000,000,000,000; anything else is refused with 422.
- The register (premises, businesses, residents, staff, money owed) is fixed: every other system reads it and none changes it. A vulnerability flag on a resident is a record of the register, never a judgement.

### Registry

- The register is fixed and every other system reads it; no operation changes it. Every registry operation reads.
- Money owed comes with its standing on the authority date (paid; unpaid, not past due; unpaid past due) and the days past its due date. A debt due on the authority date is not past its due date.
- The vulnerability flag and its reason are records of the registry, never a judgement.
- A later part adds records by adding to the list its kind's function returns in `seed_registry.py` (`premises_records`, `resident_records`, `business_records`, `interest_declaration_records`, ...).

### Licensing: licence applications

- `get_licence_application_check`, `get_building_permit_review`, `get_inspection_report_review` and `list_licences_for_renewal` (with `get_licence_renewal` for one licence) each give one whole case in one call; what the system worked out sits under `added_by_the_authority`. `read_renewal_files` gives the renewal files of several licences, with their businesses and the rules as text, in one call, and `work_out_renewal_figures` the dates and sums of a renewal from what a reader found.
- A licence application's documents are held as text (`get_licence_application_file`, `get_application_document`, ids `LAD-`), with raw reads of the business, money owed, licences and inspections beside them; `work_out_licence_figures` is a POST that only works out dates, days, months and fees, and saves nothing. An inspection report is also held as the inspector filed it, in parts (`get_inspection_report_as_filed`, `get_inspection_report_part`), with `get_inspected_premises` beside it; `work_out_inspection_figures` is a POST that only measures the findings a reader proposes against the standard and the follow-up table, and saves nothing.
- A value exactly on a limit meets it: a document expiring on the day of the check is in date; a debt due on the day of the check is not past due; a revocation or inspection on the same date 24 or 12 months before counts; a building figure on the zone limit meets it; a reading on the limit meets the item; a grace period ending on the day of the check has not lapsed.
- Working days (comment periods, re-inspections, grace periods) pass over Saturdays, Sundays and the holidays of Meridia; Charter Day, 16 Nov 2026, falls inside several counts.
- Where two records disagree (a floor area, a height, a reading, a holder), each figure stands with the record that gives it and neither is chosen.
- Every save is a draft for a named official with earlier versions kept: nothing grants, refuses or revokes a licence, issues a permit, serves a notice, books a visit, renews a licence or records a lapse.
- Before an application: `find_preapp_premises` finds a premises by the words of its address, with its zone, the heritage area and whether it is a listed building; `search_planning_sections` and `get_planning_section` give the zoning rules ZR-1 to ZR-10, the building rules BR-1 to BR-9 and the permit guide PG-1 to PG-10, each section whole. None of them says a permit is needed. `work_out_preapp_figures` is a POST that only works out sizes, distances to a boundary, a sign's face, the share of a home a business uses, fees with their bands and usual times from what the applicant gave. `save_preapp_note` saves a pre-application note as a draft for the planning desk and refuses a section not held, words not in the section cited and a figure found nowhere; `list_preapp_notes` lists the notes of a premises.
- Business setup: `get_business_setup_enquiry` gives an enquiry from a resident who wants to open a business, with the resident's words and the documents sent; read with its texts, it adds the premises as recorded with their history and the words of every rule by id. `get_setup_premises` gives the premises with the use last recorded, the floor area and the history; `get_setup_guide` gives the business setup guide BSG-1 to BSG-7. `work_out_setup_figures` is a POST that only works out each step's fee, usual time, earliest start and usual end, the order and the fees in all from the steps of a plan. `save_setup_pack` saves a setup pack as a draft for the business support officer and refuses an id not held and words not in the record cited; `list_setup_packs` lists the packs of an enquiry.
- Arrivals: `licence-application` (LAP-5151 onwards), `building-permit-application` (BPA-5351 onwards), `violation-report` (ENF-5651 onwards) and `inspection-booked` (INB-5751 onwards), each from three rotating templates. A building permit arrival's comment period has ended on the day it arrives.

### Cases: service requests

- `get_request_triage` and `get_reply_case` each give one whole case in one call; what the system worked out sits under `added_by_the_authority`, beside the authority's own stage of the request. `get_service_request` gives the request as received.
- The clock: a request at 17:00 exactly counts from the day of receipt; 17:01 and later, a Saturday, a Sunday or a holiday of Meridia move it to the next working day. Charter Day, 16 Nov 2026, falls inside the count of REQ-6122.
- Two rules matching give "two rules match and the rules give no order"; none gives "no routing rule matches this request". RR-9 takes the place of RR-1.
- Every save is a draft with earlier versions kept. The one change, `send_case_reply`, is held for the team leader: it needs `sent_by` and a saved draft (409 otherwise) and closes nothing.
- A saved draft reply takes the next free id from RPL-6221; once sent it is a reply record under that id.
- The service guide is served as records and written as documents in `government/library/service-guide/` from the same texts (`tools/make_service_guide_documents.py`, kept in step by `tests/test_service_guide_documents.py`).
- Arrivals: `service-request` and `case-ready-for-reply`, each adding a request from REQ-6170 upward from three rotating templates.
- The resident portal (`cases_portal`): every operation takes a portal session (PSN-), never a resident's id, and gives only that resident's requests (REQ-6401 to REQ-6408, routed like the others). A request that is not the session's resident's answers 403 in the same words whether or not it is held; a session that has ended answers 403. `check_request_answer` is a POST that reads only and gives each request's due date, working days left or past and whether it is overdue; `save_request_draft` saves a new request as a draft for the contact team, and nothing is filed.
- The system is built in parts (`cases`, `cases_replies`, `cases_guide`), so group 3 can add its information requests as a part of its own; `seed_cases.day_counted_from` is the same clock as IR-1.

### Cases: information requests

- `get_information_request_review` gives one whole information request in one call; what the system worked out sits under `added_by_the_authority`. `get_information_request` gives the request as received. For a model-led review: `get_information_request_as_received`, `search_records_held` (no bodies), `get_record_text`, `read_record_texts`, `get_resident_as_recorded` and `work_out_information_figures`, which works out sums and dates only.
- The deadline uses the clock of the service requests: after 17:00, a weekend day or a holiday of Meridia moves the day the request counts as received; 17:00 exactly does not. Charter Day, 16 Nov 2026, falls inside the counts of FOI-6303 and FOI-6305.
- On a limit: a request due on the day of the review has 0 days left and is not overdue; exactly 18 hours is within the cost limit; a publication date on the 84th day is within EX-5.
- Not held is never a refusal: no exemption is applied, and the reply names another body where a search note names one.
- The save is a draft; nothing releases or refuses a record. The save refuses a record id not held and a quote not in a record the row cites.
- Arrival: `information-request` (FOI-6370 onwards, records from DOC-6480, three rotating templates).
- The redaction part (`cases_redaction`) starts from the latest review saved on a request: `read_record_pages` gives the records page by page, `get_exemption_sections` the exemptions section by section with their public interest tests, `get_redaction_guidance` the guidance, `work_out_redaction_figures` where each passage stands, the names the system lists as disclosed, what is already published and the counts, and `save_redaction_draft` saves a draft that refuses words off their page, a section not held and a record outside the review's scope. FOI-6321 to FOI-6323 have a review saved; FOI-6324 has none.

### Cases: legislation, policies and rulings

- Sixty-eight sources: the legislation of Meridia (LEG-), the by-laws of the city (BYL-), the authority's policies (POL-) and the rulings of the ombudsman, the appeal tribunal and the court on its cases (RUL-). The rules the other systems hold (EL-, LR-, RN-, BR-9, AP-1, GR-, IR-, EX-, HR-, the complaint stages) come from them, with the same figures.
- `search_legal_sources` gives ids, headings and dates and never the text; `get_legal_source` reads one paragraph by paragraph; `list_source_versions` and `list_ruling_treatment` say what replaced a section and what became of a ruling. A replaced version is kept beside the one that replaced it, and a search may give it first.
- `check_answer_passages` is a POST that reads only: for each passage an answer means to quote, the words in its source letter for letter and the source in force, or the ruling standing, on the day asked about; and the days, working days and whole months of a period, with the holidays of Meridia named.
- The right answers of the sixteen seeded questions are kept with the seed (`seed_cases_rulings.right_answers`) and served by no operation. The same texts are written as documents in `government/library/policy-and-rulings/` (`tools/make_policy_and_rulings_documents.py`, kept in step by `tests/test_policy_and_rulings_documents.py`), for the authority date 2026-11-30.

### Cases: the inbox

- `get_inbound_message` gives a message as it arrived and nothing more: no service, no resident id, no premises. Reading it is the reader's work.
- `search_case_residents`, `get_case_resident`, `search_case_premises` and `get_case_premises` serve the residents and premises of the city register through the case system, with the registry's vulnerability flag and the open service requests of each, so a reader needs no other connection. They read the same seed as the registry system.
- `work_out_message_routes` takes the matters a reader found and the sender, and gives each matter's routing rules, team, service level and due date, counted from when the message was received with the clock of the service requests. It reads only.
- It also gives the registry flag of the sender, the required details not given, list values not on the list, a depth read in millimetres from the words, the status of an open request named, and every id cited that the system does not hold.
- A missed bin from a sender the registry cannot tell apart gives "route cannot be told", because RR-9 turns on the flag.
- The save is a draft; it refuses a quote not in the message and an id the authority does not hold. Nothing is routed.
- The right answers of the twelve messages are kept with the seed (`seed_cases_inbox.right_answers`) and served by no operation.
- Arrival: `inbound-message` (MSG-7170 onwards, three rotating templates).

### Cases: the post

- `get_post_item` gives an item the post room scanned or a shared mailbox received as it arrived, with the reference the sender quotes as written, and nothing more: no kind, no case, no urgency. Reading it is the reader's work.
- `search_authority_cases` searches the cases of every system (benefits, housing, licensing, parking and the case system's own) by reference, by name and by address, open and closed, and gives each case's id, system, kind, party's name and address and status, and no more. `get_authority_case` reads one case's header. They read the same seed the other systems serve.
- `get_post_kinds` gives the kinds of paper PK-1 to PK-13 with the team of each, and `get_post_urgency_rules` the urgency rules UR-1 to UR-3. `get_case_business` reads a business of the register.
- `work_out_post_figures` takes the kind, the cases and the dates a reader found, and gives each date read and written out, the working days from the day of the check, the urgency rule it meets, the team of the kind and of each case, whether each case is open, and the registry flag of each resident named. It reads only.
- The save is a draft; it refuses a quote not in the item and an id the authority does not hold. Nothing is filed.
- The right answers of the nineteen items are kept with the seed (`seed_cases_post.right_answers`) and served by no operation.
- Arrival: `post-item` (PST-7370 onwards, three rotating templates).

### Cases: review files

- `get_review_file` gives a file's cover and the list of its pages with no text; `get_review_page` and `read_review_pages` give the text as filed. None of them marks a page or says whether it belongs on the file.
- `work_out_review_figures` takes the events a reader found, each with its page and the date as the page writes it, and gives each date read, the events in date order, the day the request counts as received, the due date 20 working days after, the working days left, the gaps the records team logged, the registry's flag and every id not held. It reads only.
- The save is a draft; it refuses a page the file does not hold and a quote that is not on a page the row cites. Nothing is decided.
- The right answers of the six files are kept with the seed (`seed_cases_review.right_answers`) and served by no operation.
- Arrival: `review-file-ready` (RVF-9470 onwards, three rotating templates).

### Cases: visits

- `get_visit` gives a visit's cover and every turn of its transcript, timed and speaker-labelled, as the recorder heard it; `get_visit_turn` gives one turn. `get_case_note_standard` gives the case note standard CNS-1 to CNS-11 with the service level of each kind of action, and `list_case_notes` the notes signed on a case before. None of them drafts or marks anything.
- `work_out_visit_note_figures` takes the dates a reader found, each with its turn and the words as spoken, the people named, the amounts and every turn cited, and gives each date read against the day of the visit, the working days after it and the service level of its action, each person and amount as the case record holds them or not, the turns no part cites, and every id not held. It reads only.
- The save is a draft; it refuses a turn the visit does not hold and a quote that is not in the turn the row cites. Nothing is filed.
- The right answers of the eleven visits are kept with the seed (`seed_cases_visits.right_answers`) and served by no operation.
- Arrival: `visit-transcript` (VIS-7370 onwards, three rotating templates).

### Cases: member enquiries

- `get_member_enquiry` gives an enquiry as the councillor wrote it, with the member's ward and declared interests (DIN-) and the consents of constituents on file for that member (MCN-); with `with_earlier` and `with_protocol` it adds the earlier enquiries with their replies and the protocol MEP-1 to MEP-8. `list_earlier_member_enquiries` and `get_member_enquiry_protocol` give those on their own. The requests and the service guide are read with the existing operations.
- `work_out_member_enquiry_figures` takes the questions a reader found, each with its records and its constituent, and gives the reply's due date and working days left, each request's due date, days past it, work done, visit booked, ward and any declared interest in its premises, each constituent's consent for this member, the earlier enquiries and every id not held. It reads only.
- The save is a draft of the briefing and the reply together; it refuses an id not held, a quote not in a record the row names, and a reply paragraph resting on a request of a constituent with no consent for this member on file. Nothing is sent.
- The right answers of the eleven enquiries are kept with the seed (`seed_cases_member_enquiries.right_answers`) and served by no operation.
- Arrival: `member-enquiry` (MEQ-8670 onwards, three rotating templates).

### Cases: notices

- `get_outgoing_notice` gives a notice the authority is about to send, with every paragraph as written and the heading it sits under; `get_resident_language` gives the language a resident reads as the contact team recorded it, or none; `get_plain_language_standard` gives the plain-language standard PLS-1 to PLS-8 with the headings that hold legal duties and rights and the targets. None of them rewrites or marks anything.
- `work_out_notice_figures` gives each date and amount the notice writes with its paragraph and its written forms in English, Arabic, French and Spanish, the days from the notice date to each date, the language on record, and the reading measures of the notice and of any text sent to it. It reads only.
- The save is a draft of the plain version, the translation and the table of facts; it refuses a paragraph the notice does not hold, a quote not in the paragraph a row cites, words of a row not in the version sent, and a language that is not the one on record. Nothing is sent.
- The right answers of the nine notices are kept with the seed (`seed_cases_notices.right_answers`) and served by no operation.
- No arrival: an officer names the notice by hand before it is sent.

### Cases: the contact centre

- `find_contact_resident` finds a resident by the words of the name and the address, a date of birth or the reference of a request, with the registry's flag and the people on file as allowed to speak for the resident (SPK-). Where more than one resident matches it gives their ids and names and no address. `list_contact_requests` gives the resident's open and recent requests with every update, only for the resident or a person on file: any other caller answers 403 and nothing is read. `search_contact_guide` and `get_contact_section` give the service guide SG-1 to SG-40 and the contact centre's handbook CCH-1 to CCH-8, each section whole. None of them measures anything.
- `work_out_contact_figures` gives each request's day the clock counts from, routing rule, due date, working days left or past it, whether it is overdue and whether it is inside its service level. It reads only.
- The save is a draft contact note against the resident, for the adviser to confirm; it refuses a section or a request not held, a request of another resident, words not in the section or update cited, a figure found nowhere and any request named for a caller who is not on file. No request is logged or changed.
- The right answers of the ten conversations are kept with the seed (`seed_cases_contact.right_answers`) and served by no operation.
- No arrival: the adviser starts the conversation while a caller is on the line.

### Benefits

- `get_assistance_assessment` gives one whole case in one call; what the system worked out sits under `added_by_the_authority`. `get_assistance_application` gives the application as received.
- An application's evidence is held as text (`get_assistance_application_file`, `get_evidence_document`, ids `HAE-`), with the registry's record of each resident beside it (`get_resident_record`); `work_out_assistance_figures` is a POST that only works out months, sums, ages and dates, and saves nothing.
- On a limit: exactly 6 whole months is met; income equal to the threshold is met; savings of USD 3,000.00 exactly are not below the cap; a payment of the same kind on the same date 12 months before counts; income evidence dated the same day of the month three months before is in date.
- A payment of another kind never counts for EL-4. A kind with no cap stands as rules silent under EL-5. EL-1 stands as disagree when the registry and the application's own date fall on either side of 6 months.
- The amount applied for is kept apart from the amount awarded, which stays empty until the benefits officer decides. The save is a draft; nothing awards, refuses or pays.
- The registry's residents of group 2 carry `in_city_since`, the date since which the registry holds them as living in the city. EL-1 reads it.
- Arrival: `assistance-application` (HAA-7170 onwards, three rotating templates).

### Grants

- `get_grant_application_screening` gives one whole case in one call; what the system worked out sits under `added_by_the_authority`. `get_grant_application` gives the application as received.
- Each document of an application is held as text (`get_grant_application_file`, `get_grant_application_document`), with raw reads of the applicant, its earlier grants, the money owed and the declarations. `work_out_grant_figures` adds up, compares and counts days from the facts read off the documents, and saves nothing.
- On a limit: an amount equal to the cap meets GC-3; match funding exactly on the minimum meets GC-4 (the percentage to one decimal, from exact figures); a budget difference of USD 0.00 meets GC-5; a date on the window's first or last day is inside; a report received late is not overdue; a report or debt due on the day of the screening is not past due.
- The amount applied for is kept apart from the amount awarded, which stays empty until the grants panel decides. The save is a draft; nothing awards a grant.
- GC-9 never counts against the applicant: a declared staff member on the round's panel stands as `keep off the panel`, one not on it as `recorded`.
- The clock run calls `list_grant_applications` with `closed_on` "working day before": it lists the submitted applications of the rounds that closed that day, never a withdrawn one.
- No arrival for a screening: it starts on the clock.
- A progress report (GPR-) is read whole against its agreement by `get_progress_report_review`, from its fields. Its words are held as parts (GPP-) and its agreement's words section by section (GAS-), read raw with `get_progress_report_file`, `get_progress_report_part`, `get_grant_agreement`, `list_grant_agreement_payments` and `list_earlier_progress_reports`. `work_out_progress_report_figures` works out dates, days and sums from what a reader found and saves nothing. A review row's quotes must stand in their part or section.
- A grant claim (GCL-) is read raw with its papers (GCP-) as text, its agreement section by section with its sections on costs, and the claims paid before (GCE-), through `get_grant_claim_file`, `get_grant_claim_paper`, `get_grant_agreement_sections` and `list_earlier_grant_claims`. `work_out_claim_figures` works out sums, tax, dates, papers used before or on two lines, timesheet hours, the budget, the schedule and the form's total from what a reader found, and saves nothing. A check row's quotes must stand in their paper or section, and an id in its source must be held for the claim.
- Arrival: `grant-claim` (GCL-8570 onwards, three rotating templates).

### Procurement

- `get_tender_evaluation` gives one whole tender in one call; what the system worked out sits under `added_by_the_authority`, lot by lot. `get_tender` gives the tender and its bids as received.
- Each tender is held as published (`get_tender_as_published`) with its requirements (RQ-) and award criteria (AC-), and each bid's papers as text (BDP-: `get_bid_papers`, `get_bid_paper`), with raw reads of the evaluators' marks and the timetable. `work_out_tender_figures` works out the scores, ranks, spreads, price checks, days and minutes from the facts read off the papers, and saves nothing. TND-9131 to TND-9135 have fields in order and one paper whose words carry the right answer.
- Weighted scores are worked out from exact figures and given to two decimals, a half rounded up; equal totals share a rank. A late bid and a variant bid where the tender is silent are not scored, and their prices are not counted.
- On a limit: a bid at the closing time exactly is on time; a valid-until date on the 90th day meets TE-2; a spread of exactly 3 is not flagged; a price exactly 20% below the mean or exactly 15% below the second lowest is not flagged; on a lot whose price the buyer fixed, TE-6 and TE-7 do not apply.
- Where a bid's form of tender and pricing schedule differ, the evaluation gives a scenario for each record and names neither.
- Every bid stays `pending`. The save is a draft; nothing awards, disqualifies or names a winner.
- Arrivals: `evaluation-marks-in` (names a tender) and `before-award` (names a supplier and a tender) are the procurement system's calls. Each keeps the call as a record of its own (PCL-9401 upward) and adds no tender, bid or supplier.

### Procurement: suppliers

- `get_supplier_due_diligence` (with `tender_id`) gives one whole case in one call; what the system worked out sits under `added_by_the_authority`. The supplier and its owners are read from the registry, each owner with the personal identifier's scheme and id.
- On a limit: an expired debarment entry is recorded and does not count; a certificate expiring on the day of the check is in date; cover equal to the tender's minimum meets SD-3; a debt due on the day is not past due; exactly 3 late milestones does not meet SD-6; the 36 months run from 30 Nov 2023, which is inside.
- SD-7 matches the scheme and the id together. A match on name alone is listed apart with the sentence "same name, different identifier: not a match" and names no conflict.
- The save is a draft kept per supplier and tender; nothing excludes or clears a supplier.
- A reader checks a supplier from the raw reads and the papers (`get_supplier_check_file`, `get_supplier_paper`), and asks `work_out_due_diligence_figures` for every date, sum, count and look-up. The figures mark no rule. The debarment search and the declaration search never say that an entry or a declaration is the supplier or its owner. The save refuses a quote that is not in the paper it names.

### Council: agenda items and papers

- `get_council_paper_check` gives one whole agenda item in one call; what the system worked out sits under `added_by_the_authority`. `get_agenda_item` gives the report author's file as kept.
- On a limit: a key decision spends USD 500,000.00 or more; exactly 28 days on the forward plan is met; a paper is published at least 5 clear working days before the meeting, the day it is published and the day of the meeting not counted, with the holidays of Meridia passed over.
- Setting a fee or charge, adopting the budget and adopting a plan of the policy framework are reserved to Full Council: CP-1 is not met when another committee is asked to take one.
- An item with no meeting date stands as cannot tell under CP-7. The save is a draft; nothing publishes a paper.
- A reader drafts a paper from the raw reads, the working papers as text, the report template and the committees' minutes (`get_paper_item_file`, `get_paper_source`, `get_report_template`, `search_committee_minutes`), and asks `work_out_paper_figures` for the costs added up against the budget line, the forward plan, the day to publish and whether each comment was given on the current version. The figures mark no rule. The save refuses a quote that is not in the source it names.
- A reader checks an agenda against the register from the raw reads, the items' papers as text, the register entries as declared and the code of conduct (`get_agenda_papers`, `get_agenda_paper`, `list_register_entries`, `get_code_of_conduct`), and asks `work_out_interest_matches` how each party a paper names and each entry that may touch it match in the council's index, whether the entry was in force on the meeting date and the code section it falls under. The look-up names no conflict, and a match on a name alone is never a match. The save refuses a quote that is not in the record it names.
- `get_consultation_for_summary` gives a consultation with its themes, the responses that count (received on or before the closing day) and the late ones. The system never reads a response: which theme it raises is the reader's. A response received on the closing day counts.
- A reader summarises a consultation from the raw reads, the document with its questions and listed themes and every response as written with who it is from (`get_consultation_as_written`, `get_consultation_response`), and asks `work_out_consultation_figures` for the counts by theme and by question and stance, the late responses, each campaign counted once and each petition's signatures. The figures mark nothing. The save refuses a quote that is not in the response it names.
- A reader drafts the minutes of a meeting from the raw reads, the agenda, the attendance sheet, the vote record, the notes, the transcript turn by turn and the style guide (`get_meeting_record`, `get_meeting_transcript`, `get_minutes_source`, `get_minutes_style_guide`), and asks `work_out_minutes_figures` to check each name against the attendance sheet and the membership, each vote against the clerk's record, the quorum and the order of business. The figures mark nothing. The save refuses a quote that is not in the record it names.

### Parking: notices and appeals

- The raw reads give the appeal as written with its attachments, the officer's notes, the photographs, the signage, permits, badges and sessions and the appeal policy; `work_out_appeal_figures` works out the minutes, days, coverage and amounts for the records a reader cites. The save refuses a quote not in the appeal or a record the row cites.
- `get_appeal_review` gives one whole appeal of PAP-4201 to PAP-4206 in one call: the appeal with the statement as written, and under `added_by_the_authority` the notice, AP-1 and every ground GR-1 to GR-6 measured against the records. `get_parking_appeal` gives the appeal as received.
- The system never reads the statement: it measures every ground whether or not the statement raises it. Which grounds a statement raises is the reader's judgement.
- On a limit: an appeal received on the 28th day after the notice is in time.
- A vehicle said to be stolen with no police report held stands as cannot tell under GR-4. The save is a draft; nothing cancels or upholds a notice.

### Housing: register applications

- `get_housing_application_check` gives one whole application in one call; what the system worked out sits under `added_by_the_authority`. `get_housing_application` gives the application as received.
- An application's documents are held as text (`get_housing_application_file`, `get_housing_document`, ids `HRD-`), with the registry's record of the applicant beside it (`get_housing_applicant_record`); `work_out_housing_figures` is a POST that only works out ages, bedrooms, sums, months, days and the band from the table, and saves nothing.
- HR-1 reads the registry's date since which the applicant has lived in the city. Where the registry holds none, HR-1 stands as cannot tell.
- On a limit: exactly 24 whole months is met; income equal to the limit is met; savings of USD 16,000.00 exactly are not below the cap.
- The priority band is the system's: A for homelessness with a notice to quit, B for overcrowding or a medical need with proof, C otherwise. The save is a draft; nothing accepts, refuses or places an applicant.

### Finance: budget bids

- `get_budget_bid_review` gives one whole bid in one call: each line measured by BB-2 (evidence) or BB-3 (the pay scale), and the rules BB-1, BB-4, BB-5 and BB-6. `get_budget_bid` gives the bid as submitted.
- On a limit: a line of USD 10,000.00 exactly needs evidence; an uplift of 3% exactly is met; a bid submitted on the day the round closes is in time.
- A staff line at a point the pay scale does not hold stands as cannot tell. The save is a draft; nothing approves, cuts or ranks a bid.
- A bid's words are kept as parts (BBP-), read raw with `get_budget_bid_file`, `get_budget_bid_part`, `get_budget_guidance`, `get_service_budget_history` and `list_earlier_budget_bids`. `work_out_budget_bid_figures` works out the sums from what a reader found and saves nothing. A review row's quotes must stand in the part, section or earlier bid they name.

### Records: retention

- `get_retention_check` gives one whole series in one call: for each file the day it falls due and its standing on the day of the check. `get_file_series` gives the series as kept.
- On a limit: a file falls due on the same date the given years after the day it was closed, and a file that falls due on the day of the check is due.
- A file under a legal hold stands as on hold, and so does a file that an open information request or ombudsman enquiry names; a series with no class stands as cannot tell. The save is a draft; nothing destroys, transfers or reviews a record.
- `get_series_files` gives a series with each file's label and dates as recorded and no text; `get_file_sample` and `read_file_samples` give each file's sample pages as filed; `get_retention_schedule_text` gives the schedule as text, class by class; `list_legal_holds` the holds as recorded. None of them classifies or marks a file.
- `work_out_retention_figures` takes, for each file, the class a reader puts it under with the trigger date as the page writes it, and gives each date read, the end of each period and whether it has passed, the class that governs a file of two kinds, the holds, the labels that name another class, a standing for each file and every id not held. It reads only.
- The save of a classification is a draft; it refuses a class the schedule does not hold, a page or a file not of the series and a quote that is not on a page or in a class the row cites. The right answers of the eight series are kept with the seed (`seed_records_files.right_answers`) and served by no operation.

### Records: legacy records

- `get_legacy_record` gives an old planning decision or licence (LGR-) as catalogued, with every page as read off its scan and the bureau's note on how the text was read; `get_legacy_record_page` gives one page; `get_legacy_data_standards` gives the data standards LDS-1 (planning decisions) and LDS-2 (licences), field by field, with each field's format, pattern and code list. None of them reads a value or marks anything.
- `work_out_legacy_figures` takes the value a reader reads for each field with the words of the scan, and gives each date, amount, number, reference and parcel well formed, what a plain reading of the words gives, whether each is possible (a date or a reference year before the authority was constituted, a parcel whose check figure fails, a decision before its application, a licence that ends before it starts), whether the reference is already in the modern register with each field it differs on, and every field not held. It reads only and enters nothing in the register.
- The save of a data record is a draft with the questions for the records officer; it refuses a page not of the record and a quote not on the page the row cites. Nothing is entered in the modern register. The right answers of the nine records are kept with the seed (`seed_records_legacy.right_answers`) and served by no operation.

## Quick start

```
pip install -r requirements.txt
MUNICIPALITY_TODAY=2026-11-30 python -m uvicorn main:app --port 8080
```

The first start prints a key on the terminal, because `MUNICIPALITY_API_KEY` was not set. Use it:

```
curl -H "X-API-Key: <key>" http://localhost:8080/licensing/licence-applications/LAP-5101
curl -H "Authorization: Bearer <key>" http://localhost:8080/registry/premises/PRM-1104
```

For play on your own laptop only, `MUNICIPALITY_AUTH=off` turns the key check off. The landing page then shows a warning.

Tests: `pip install -r requirements-dev.txt` then `pytest`. One test file for each system proves the right answers of SCENARIOS.md against the service. `tests/test_scenarios_page.py` keeps SCENARIOS.md in step with the sections in `scenarios/` (write it again with `python tools/join_scenarios.py`) and checks that every case id of a built area file is on it. `tests/test_agent_folders.py` checks every agent folder in `../government/agents` against the service. This page is written by `python tools/make_readme.py` from the notes in `scenarios/`.

## Sign-in

Data operations, the MCP addresses and the admin routes need the key, as the header `X-API-Key: <key>` or as `Authorization: Bearer <key>`. Open without a key: `/`, `/health`, `/healthz`, the docs pages and the OpenAPI documents.

## Environment variables

| Variable | Meaning |
|---|---|
| `MUNICIPALITY_API_KEY` | The key. On a laptop, if it is not set, a random key is made at start and printed once on the terminal. On a cluster the service does not start without it. It is never shown on a page and never written by the logger. |
| `MUNICIPALITY_AUTH` | `off` turns the key check off, on a laptop only: on a cluster the service refuses to start with it. `/health` says whether the key check is on. |
| `MUNICIPALITY_TODAY` | The authority date, `YYYY-MM-DD`. Default is today. With the same date the data is identical on every start. The right answers in SCENARIOS.md are written for `2026-11-30`. |
| `DATA_DIR` | A writable folder. State is written there as one JSON file. |
| `KATONIC_DATASET_PATH` | If `DATA_DIR` is not set and this is, state goes to `<KATONIC_DATASET_PATH>/demo-municipality-state`. |
| `MUNICIPALITY_WEBHOOKS` | A JSON list of subscriptions, each `{"event_kind": "...", "url": "...", "header_name": "...", "secret_value": "..."}`. |
| `MUNICIPALITY_WEBHOOK_HOSTS` | Host names the service may send events to, separated by commas. If set, it sends to no other host. If not set, on a cluster it sends only to a public `https` address; on a laptop it sends anywhere. A redirect is never followed. |
| `MUNICIPALITY_PUBLIC_SCHEME` | `https` or `http`. Forces the scheme in every address the service prints. |

With none of `DATA_DIR` and `KATONIC_DATASET_PATH`, the service writes no file at all. State lives in memory.

## Events

These routes need the key.

- `POST /admin/reset` puts the data back to the start; `POST /admin/reset/<system>` puts back only what that one system has changed.
- `GET /admin/state` gives counts, and under `changed_by` which system has changed what.
- `GET`, `POST` and `DELETE /admin/subscriptions` manage subscriptions: an event kind (one of those below, or `*`), a URL, a header name and a secret value.
- `POST /admin/simulate/assistance-application` makes one new item arrive in the benefits system and tells every subscriber: `{"message": "...", "event_type": "assistance-application", "item_id": "...", "system": "benefits", "demo_data": true}`.
- `POST /admin/simulate/before-award` makes one new item arrive in the procurement system and tells every subscriber: `{"message": "...", "event_type": "before-award", "item_id": "...", "system": "procurement", "demo_data": true}`.
- `POST /admin/simulate/building-permit-application` makes one new item arrive in the licensing system and tells every subscriber: `{"message": "...", "event_type": "building-permit-application", "item_id": "...", "system": "licensing", "demo_data": true}`.
- `POST /admin/simulate/case-ready-for-reply` makes one new item arrive in the cases system and tells every subscriber: `{"message": "...", "event_type": "case-ready-for-reply", "item_id": "...", "system": "cases", "demo_data": true}`.
- `POST /admin/simulate/evaluation-marks-in` makes one new item arrive in the procurement system and tells every subscriber: `{"message": "...", "event_type": "evaluation-marks-in", "item_id": "...", "system": "procurement", "demo_data": true}`.
- `POST /admin/simulate/grant-claim` makes one new item arrive in the grants system and tells every subscriber: `{"message": "...", "event_type": "grant-claim", "item_id": "...", "system": "grants", "demo_data": true}`.
- `POST /admin/simulate/inbound-message` makes one new item arrive in the cases system and tells every subscriber: `{"message": "...", "event_type": "inbound-message", "item_id": "...", "system": "cases", "demo_data": true}`.
- `POST /admin/simulate/information-request` makes one new item arrive in the cases system and tells every subscriber: `{"message": "...", "event_type": "information-request", "item_id": "...", "system": "cases", "demo_data": true}`.
- `POST /admin/simulate/inspection-booked` makes one new item arrive in the licensing system and tells every subscriber: `{"message": "...", "event_type": "inspection-booked", "item_id": "...", "system": "licensing", "demo_data": true}`.
- `POST /admin/simulate/licence-application` makes one new item arrive in the licensing system and tells every subscriber: `{"message": "...", "event_type": "licence-application", "item_id": "...", "system": "licensing", "demo_data": true}`.
- `POST /admin/simulate/member-enquiry` makes one new item arrive in the cases system and tells every subscriber: `{"message": "...", "event_type": "member-enquiry", "item_id": "...", "system": "cases", "demo_data": true}`.
- `POST /admin/simulate/post-item` makes one new item arrive in the cases system and tells every subscriber: `{"message": "...", "event_type": "post-item", "item_id": "...", "system": "cases", "demo_data": true}`.
- `POST /admin/simulate/review-file-ready` makes one new item arrive in the cases system and tells every subscriber: `{"message": "...", "event_type": "review-file-ready", "item_id": "...", "system": "cases", "demo_data": true}`.
- `POST /admin/simulate/service-request` makes one new item arrive in the cases system and tells every subscriber: `{"message": "...", "event_type": "service-request", "item_id": "...", "system": "cases", "demo_data": true}`.
- `POST /admin/simulate/violation-report` makes one new item arrive in the licensing system and tells every subscriber: `{"message": "...", "event_type": "violation-report", "item_id": "...", "system": "licensing", "demo_data": true}`.
- `POST /admin/simulate/visit-transcript` makes one new item arrive in the cases system and tells every subscriber: `{"message": "...", "event_type": "visit-transcript", "item_id": "...", "system": "cases", "demo_data": true}`.
- `GET /admin/events` shows what was sent and the outcome.

## Marking a run

- Every operation says what it does to the data. In each system's OpenAPI document an operation carries `x-effect`: `read`, `draft` or `change`. A `GET` reads. Any other operation says which it is in the last words of its summary: `(reads only)`, `(draft)` or `(change)`. The MCP tool list says the same in the protocol's hints: `readOnlyHint` is true for a read, a draft has `destructiveHint` false because it only adds a draft, and a change has `destructiveHint` true. So a client can hold a change for a person, and a tester can tell a run that only drafted from a run that changed a record.
- `GET /admin/changes` lists every record that differs from the starting data: for each record set, the records added, removed and changed, and for a changed record the fields that differ. `?values=true` adds what each field held and holds. Read it after a run to mark the run by the records and not by the reply, and to see that nothing else changed.

- An address can list fewer tools. Add `?effects=` with one or more of `read`, `draft` and `change` to a system's OpenAPI document or MCP address: `/<system>/openapi.json?effects=read,draft` and `/<system>/mcp?effects=read,draft` list only the operations that read or save a draft. Give a drafting agent that address and it has no change tool to call. Through MCP, a call to a tool the address does not list is refused. The key still opens every operation through the API, so this narrows what an agent is shown, not what the key allows.
- `GET /admin/calls` lists every operation called since the start or the last full reset, through the API or through MCP: the system, the operation, its effect, the door, the answer's status and what came of it (`answered`, `applied`, `not applied` or `refused`). A call the MCP door refused before the operation ran is listed with the reason. `?system=<system>` lists one system. So "was this tool called" is answered by the company, not by the agent's own log. The newest 5,000 calls are kept.
- `POST /admin/mark` sets a point to compare from. After it, `GET /admin/changes?since=mark` lists only what changed since the mark, and `GET /admin/calls?since=mark` only the calls made since. Set the mark after your own set-up, such as an arrival, so the changes show only what the agent did. A full reset clears the mark.
- An argument an operation does not have is refused, on both doors, and nothing is read, saved or changed: a query argument or a body field through the API (status 422), an argument through MCP. The answer names the argument the guess most likely meant and lists the arguments the operation takes. Dropped, a guessed name did harm without a word: an optional date sent under another name saved a draft with no date. An empty `arguments` object, which some platforms wrap around every call, is let through.

## Connecting an agent directly

Open `/connect` on the running service; the landing page links to it. Pick the systems and what the agent may do, and the page writes, with the service's own address filled in: a line that checks the address and the key, the servers as a `.mcp.json` project file for an MCP client, the plain facts for any other client, and the three calls that mark a run and show what the agent did. The key is never shown: the file and the lines carry `YOUR_KEY`. The page offers the read-and-draft address first, so an agent joined from it cannot change anything until the full address is picked.

Each tool definition is standard JSON Schema. The OpenAPI document is version 3.0, which writes "more than" its own way (`"exclusiveMinimum": true`), and a model provider refuses a tool list written like that. So the MCP tool list writes the same limit the standard way, and `tests/test_tool_definitions_are_standard.py` checks every tool.

## Connecting it to a platform

The steps are the same as for the simulated bank: [install guide](../demo-bank/docs/install-on-katonic.md), with the main file `demo-municipality/main.py` and the settings `MUNICIPALITY_API_KEY` and `MUNICIPALITY_TODAY`. [The build guide](../government/BUILD-ON-A-CLUSTER.md) says how the agents are then built and tested.
