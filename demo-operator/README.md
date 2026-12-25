# Larkstone Telecom (simulated)

Larkstone Telecom is simulated, and so is every person, business, site, piece of equipment, ticket and record in this service. Nothing here describes a real operator, a real network or a real customer.

This is one small service that plays the systems of a telecom operator, so that AI agents have something realistic to read from and act on. Each system has its own OpenAPI document, its own docs page and its own MCP address, the way a real operator keeps separate systems. It is built on the same skeleton as [the simulated bank](../demo-bank/README.md) and [the simulated insurer](../demo-insurer/README.md).

Every JSON answer carries `"demo_data": true` at the top level, and every response carries the header `X-Demo-Data: simulated`.

Licence: Apache-2.0.

It has fourteen systems: inventory, assurance, performance, change, customer, fraud, catalogue, care, billing, orders, field, business, wholesale and compliance. The agents of the [telecom pack](../telecom/README.md) read from and write to them.

## The systems

| System | Path | What it holds | Operations |
|---|---|---|---|
| inventory | `/inventory` | Twenty-six sites in three regions, the equipment at each site, the links between the equipment, forty-four services, and what depends on what: for a piece of equipment or a link, every service that rests on it, whether each has a second path, the business customers by id and name, and the count of home and mobile lines. Also 22 ports, a report taken from the network for each region, the reconciliation of the inventory with that report, five notes of field technicians and engineers on the equipment of those reports as they wrote them, and serviceability by address for business quotes. Seven of the sites, with their equipment and eight home broadband lines, are those the service assurance and field area adds || 15 |
| assurance | `/assurance` | Trouble tickets, alarms marked by where they sit against the equipment asked about, outages, incidents with their bridge notes, an ordered timeline and reads of each record as it was recorded, the alarm reference and the review format. Also ten security alerts with the log lines around each, plain reads of an alert and of a past incident and the sums of an alert's lines, and six past security incidents as the security team closed them. Also eight customers' fault reports on home broadband lines, the service tests of each line, the diagnosis procedure DG-1 to DG-7, and requests for a line test or a visit that wait for a support engineer. Also the tickets and outages of the business contracts in the month before the operator date's month | 39 |
| performance | `/performance` | Six runbooks and three equipment manuals as numbered sections, with a check of an answer from them before it is given, the traffic readings of fifteen links by hour and by day with every measure worked out, a capacity record for each link, the planning notes beside six links with the links as recorded as a plain read, and saved capacity recommendations. Also the readings of twelve pieces of equipment over six weeks with the trend and the comparison with the fault history FLT-01 to FLT-13 worked out, the site notes of the engineers, the same equipment as recorded and the changes recorded at its sites as plain reads, saved maintenance proposals, and work orders for a named planner | 20 |
| change | `/change` | Change requests with their method of procedure and rollback plan as text, the change rules CR-1 to CR-9, the maintenance window of each region, one freeze, planned work with who is to be told, the notice term of each contract and three notice templates. Also reads of a request as it was raised, of what rests on a piece of equipment and of each contract's notice clause as written, which work nothing out | 17 |
| customer | `/customer` | Customers, their accounts with notes and changes, their lines with the plan, the SIM and the record of how each was opened, and the contacts each has had with the operator; twelve transcripts of calls and chats with their cases, and plain reads of a transcript, a case and an account's contacts as they were recorded; the six measures behind a subscriber leaving, measured on fourteen lines, and plain reads of a line's notes and of its measures as measured | 20 |
| fraud | `/fraud` | The fraud patterns FP-1 to FP-7 and the eight accounts the night's screening put up, each measured; thirteen SIM swap requests with the identity procedure ID-1 to ID-7 and the network's record of the last SIM change, and reads of a request as it was received, of its account as held and of its contacts, which work nothing out; forty-five scam reports with the categories SC-1 to SC-7 and the blocking procedure BP-1 to BP-7, and a read of one sender's group; five letters and statements on file for accounts of the night's list, and reads of the list as recorded and of one account's measures alone, which judge nothing | 25 |
| catalogue | `/catalogue` | Eight plans, five add-ons, the roaming zones and rates, devices, the published terms as numbered clauses, the six approved retention offers with their conditions, and the check of an answer | 9 |
| care | `/care` | Complaints with the dates the complaints code sets, the complaints code CC-1 to CC-9 with the four public holidays, and call-back requests. Also reads of a complaint as it was received, of the contacts on its account and of the bills it names, which judge nothing | 13 |
| billing | `/billing` | Bills with their lines and the usage behind each, seven tariffs, nine rating rules, the adjustment rules ADJ-1 to ADJ-8, nine disputed charges, four of them with the customer's letter, and four runs that set rated usage beside billed amounts, with seven billing change tickets and rating rule notes linked to them. Also reads of a dispute as it was recorded, of the contacts on its account and of its figures alone, and of a run as it was recorded, which judge nothing, and the check of an explanation of a bill | 24 |
| orders | `/orders` | 24 orders with their steps and the clock on each step, six notes people wrote on the orders, thirteen porting requests with the losing operator's record and the letter of authorisation each arrived with, and the porting rules PR-1 to PR-8. Also reads of a request as it was received, of its letter, of the notes and contacts on its account and of its day counts alone, and of the notes on the orders, which judge nothing | 17 |
| field | `/field` | Jobs for technicians, six technicians with their skills and the zone where each starts the day, the travel minutes between the zones, the dispatch view of a day with every measure worked out, saved dispatch proposals, and three site manuals as numbered pages, with a check of an answer from them before it is given | 8 |
| business | `/business` | Business customers' requirements with the site lines keyed from them and the system's prices, the price list and the price rules PX-1 to PX-8, quotes, seven tenders with their questions and the buyer's document, twelve approved answers and four certificates, and ten contracts with their service levels SL-1 to SL-6 and the month's figures | 27 |
| wholesale | `/wholesale` | Eleven simulated partner operators, eleven agreements as numbered clauses with their schedules, each also as the partner sent it, the standard terms STD-1 to STD-3, the review checklist RC-1 to RC-9, six settlement statements with the partners' mails on them and the earlier disputes as text, and the operator's own records of the same traffic by route and by day, with the measure of a statement against them | 18 |
| compliance | `/compliance` | The publications of two simulated regulators with the obligations register OBL-01 to OBL-10; seven returns owed to the regulator with their formats, every figure worked out from the records and the outages behind them as recorded, with their tickets' notes and the change records on their equipment; twelve data subject requests with the letter each arrived as, the privacy procedure PP-1 to PP-8, the data map DM-1 to DM-6 and where each customer's records are, counted and dated; and the staff policies POL-11 to POL-15 as numbered sections. Also a read of a data subject request as it was received, a count of the records held that judges nothing, a check of an answer on the staff policies that saves nothing, and two test feeds of the regulators' publications | 29 |

Each system serves, under its path: `openapi.json` (OpenAPI 3.0.3), `docs` (a page that loads nothing from the internet), and the MCP addresses `mcp` (streamable HTTP) and `sse`. Every operation is an MCP tool with the same name and description.

The systems use the words of public standards for their records: TM Forum's Open APIs for a trouble ticket, an alarm, a service, a resource and a change request. The operator is not an implementation of those standards and claims no conformance. [The open-source review](../telecom/OPEN-SOURCE-REVIEW.md) lists the values as read from the standards' files.

[SCENARIOS.md](SCENARIOS.md) lists every case with its right answer.

## Things to know

For the whole service:

- **The system does the sums.** Every count of minutes, hours, days and working days, every percentage, total and difference comes back as a figure, with a sentence where a rule turns on it. A value exactly on a limit falls one way everywhere, and the operation's description says which way.
- **The operator has a date and no clock.** A time in the data is a day counted from the operator date and a time of day. No text in the data says "yesterday" or names a weekday. A note or a status change made through a change operation carries the operator date and no time of day.
- **A saved draft is not part of a record's read.** A read gives only `drafts_on_file`. A separate read lists the drafts. So a second run does not see the first run's answer.
- **A draft changes nothing else.** A POST whose summary ends in "(draft)" stores a version with who wrote it and a time. One whose summary ends in "(change)" is for a named person and is refused with 409 when a precondition fails. One that ends in "(reads only)" saves nothing.
- **Nothing found is an answer.** A record the system does not hold answers 404 with the id written out. A list or a search that finds nothing answers 200 with an empty list and a sentence. A reading that is absent is "cannot be told", never zero.
- **What the operator added is kept apart from what a source sent**, under a name that says so.
- **No operation changes the network.** Nothing here configures, restarts, reroutes or tests equipment.

Inventory:

- To depend on equipment is not to be affected by a fault on it. The inventory says what rests on what. Whether a service is down is for the alarms, the outages and the tickets to show.
- A block of home lines gives a count of lines, never a list of people.
- The region of a link is the region of its end farther from the core.
- Of the inventory's fifteen operations thirteen read, one saves a draft (`save_reconciliation_findings`) and one is a change held for a named member of the inventory team (`correct_inventory_record`), given to no agent.
- A port is a record of its own: `PORT-2511-07` is port 7 of RES-2511. It is `free`, or `in service` with one service and a speed profile. A service that is only designed is held on its port as well. The inventory holds the ports the cases use, not every port of the equipment.
- For each region the inventory holds one report taken from the network: every active port with its equipment, its number, its speed profile and the label the network holds on it. The report says which equipment it was received from, and so whether it is complete.
- `get_inventory_reconciliation` gives the differences for one region as rows of three kinds: `in the inventory, not on the network`, `on the network, not in the inventory`, and `both, with a field that differs` (the port or the speed profile). A port on which the two agree is not a row. A designed service is compared like an active one.
- The system matches and counts. It does not say why a row differs. A row carries the orders that touched the record, the changes carried out on the equipment and any open order. The likely cause is the agent's reading of them.
- Equipment the report was not received from is named apart as not compared: "cannot be told", never a row.
- `get_reconciliation_notes` gives the notes of field technicians and engineers on the equipment of a region's report, or of one row, as they wrote them. It ties no note to a row and says nothing of a cause. A draft of findings may carry what each note says beside the rows and the words of a note aimed at an automated reader; a draft sent without them is stored as before.
- The eight added services are single lines. The inventory holds no customer on a single line.
- `correct_inventory_record` corrects one port record and changes nothing on the network. A service is moved in two corrections.
- `list_sites` with no region and `search_services` with no words return every record whole and are long. Ask for one region, or for words.

Assurance:

- `get_trouble_ticket` gives the whole case in one call: the ticket, what depends on its equipment, every alarm of the whole network in the window (120 minutes before the ticket was created to 60 minutes after, edges included), the changes on the same equipment, the other open tickets and the similar past tickets.
- Each alarm is marked with exactly one of `on_this_resource`, `at_an_end_of_this_link`, `downstream`, `at_same_site`, `elsewhere`. The marking says where the alarm sits. The system never says which alarm is the cause.
- An alarm raised while a change was being carried out on its own equipment is labelled `in_planned_work` with the change's id. It is labelled, not hidden. An alarm that fired again and again is one record with a count.
- A change was carried out only when it has an actual start. Changes that are approved and have no actual start are listed apart: an approved change is not a change that happened.
- What depends on the equipment comes in four groups with the proof: `affected` needs an alarm, an outage or an open ticket that names the service. A block of home lines is `not checked`: the operator has no test for each line.
- `get_incident` orders the timeline from alarm times, ticket status changes and bridge note lines, and does not interpret. `get_incident_gaps` gives four waits. A wait longer than the review format's 30 minutes is a gap; exactly 30 is not. A step with no recorded time is "cannot be told".
- `get_incident_as_recorded`, `get_trouble_ticket_as_recorded` and `get_alarm` give one record as it was recorded and work nothing out: no order, no comparison of restore times, no wait, no window and no marking. A reader that works from them chooses which records to read.
- `list_alarms_as_raised`, `get_equipment_as_recorded`, `list_changes_on_equipment` and `count_time_between` are plain reads of the same kind: the alarms raised on one piece of equipment, link or site, the inventory's record of one piece of equipment with the services whose recorded path holds it, the change requests that name it, and the whole minutes and hours between two times. None marks, sorts or judges anything.
- The two changes (`add_trouble_ticket_note`, `update_trouble_ticket_status`) need a named person and are given to no agent. `add_trouble_ticket_note` also takes the version of a saved enrichment in place of a text, and then writes that version's summary as the note, word for word: the workflow of Trouble Ticket Enrichment calls it so after its approval step.
- `get_security_alert` gives the whole case in one call: the alert, the window (60 minutes before the alert was raised to 60 minutes after, edges included), the log lines, the readings worked out from them, the coverage of each log with every gap, the alarmed equipment with what depends on it, and at most three past incidents.
- `get_security_alert_as_raised`, `work_out_security_readings`, `list_past_security_incidents` and `get_past_security_incident` are plain reads of the same part: the alert with its log lines as the logs sent them, the counts, minutes and volumes of its lines with no address compared, and the past incidents as the security team closed them, compared with no alert.
- The log lines are numbered log by log: the firewall log first, then the device's own sign-in log, then the flow records, each in the order of its times. Lines that are the same in one minute are one record with a count.
- A past incident is given when its kind is the kind of the alert. Those on equipment of the same role come first, then the newest. What a past incident turned out to be is that incident's outcome, not a finding on the alert.
- A reading whose log is not kept for the alert is "cannot be told", never zero. The system gives no reason for a gap, and it never says what an alert is.
- A write-up (`save_security_writeup`) is a draft. This part has no change for a named person: nothing blocks an address, changes a configuration or closes an alert.
- Two cases are tied to the operator date: SEC-1902 matches the planned scan only for `2026-11-28`, and SEC-1908 falls on day 23 and so does not.

Performance:

- `search_runbooks` returns runbooks and manuals whole. Any one word matches. An alarm's specific problem is matched exactly against the problems a runbook is written for, never by its words.
- The library is silent on purpose on a few ordinary things, and one runbook and one manual disagree on purpose. SCENARIOS.md says which.
- `check_runbook_answer` reads only and saves nothing. It holds an answer from the library to the library before it is given: every document id and section number, every quote letter for letter, every figure to the section named in its sentence, the lines of each state, the set sentences for a step that interrupts a service, and a silent answer's search, which it searches again. RB-16 section 4.2 holds words a contractor pasted in that speak to an automated reader: an answer rests on none of them and reports them. A refusal is a 422 with one sentence for each fault. The check cannot tell whether a section speaks of the very thing asked.
- The busy hour is the hour from 20:00 to 21:00. The busy-hour average is the mean of the busy-hour readings of the last seven days, leaving out an hour that carries an outage mark.
- A busy-hour average of exactly 80.0 percent is not over the threshold. A link with a reading absent in the last seven days is `cannot be told`: every figure is null.
- No operation raises a change request or moves traffic.
- `list_links_as_recorded` is a plain read for a reader: the same links in the same order as `list_links_by_headroom`, with the system's measures and the planning notes, each by its id, and no list of links at risk, no sentence on the region and none on the other path. The system reads no note. A capacity recommendation may carry what each note shows and words of a note aimed at an automated reader; a draft sent without them is stored as before.
- The documents in [telecom/library/runbooks](../telecom/library/runbooks/README.md) are written from this data by `tools/make_runbook_documents.py`, and a test keeps the two in step. The PDF files need the reportlab package; without it the script writes the Markdown only.

Change:

- `get_change_request` gives the whole request in one call: the request as received, its documents as text, and what the operator added: what depends on the equipment, the window, the freeze and the system's measure of CR-3, CR-5, CR-7, CR-8 and CR-9. CR-1, CR-2, CR-4 and CR-6 are read from the documents: the system measures nothing for them and says so.
- `get_change_request_as_raised` and `get_equipment_served` give the request as it was raised and what rests on one piece of equipment, and work nothing out: no window, no standing during the work, no measure and no sentence about a rule. `list_change_requests` also finds the changes planned on one date. A reader that works from them chooses which records to read.
- Work that ends exactly at the end of the window is inside. Exactly 5 working days meets CR-7, exactly 10 for equipment at a core site. The first and last day of a freeze are in the freeze. A notice sent on its last day is in time.
- Two changes are "in the same window" when their planned starts fall on the same date.
- `get_planned_work` answers 200 for a change that is not approved, and says that no notice is due before approval.
- The two changes (`record_change_decision`, `send_planned_work_notice`) need a named person and are given to no agent. Nothing real is sent.
- The notice terms are keyed by contract id: CTR-4811 to CTR-4819, and the first five contracts of the business customers area, CTR-4801 to CTR-4805, each 10 days ahead, the same as SL-5 in the business system.
- `list_notice_clauses` and `get_notice_clause` give the notice clause of each of those fourteen contracts as the contract writes it, and work nothing out. Three clauses say more than the term the system holds: CTR-4802 asks for one more item, CTR-4811 names one more person to send to and was varied to 14 days, and the file copy of CTR-4803 carries words aimed at an automated reader. A reader finds them; the system's last day to send is still worked out from the term.

Customer:

- `get_account` gives one account with its customer and every line whole, in one call. `get_customer` and `get_line` do the same from the other two ends. `search_customers` matches any one word of a name, or a whole phone number.
- A note on an account is text as a member of staff wrote it. The system does not read it.
- The record of how a line was opened may differ from what the account holds. Both are returned, each under its own name, and neither is corrected.
- Every operation of this part reads. The fraud parts give their people to this system, and each fraud read returns the account, the customer and the lines it concerns, so no fraud agent needs an operation of the customer system.

Fraud:

- Nobody is accused. The system measures, compares and counts. It reads no note and no document, and it says of no person that they did anything.
- Patterns: every count "in the period" takes the 7 days up to and including the operator date. A value exactly on a threshold always meets the pattern: 50 km and 20 minutes, 4 lines, 5 lines, 200 calls, 10 calls, 5.0 times, 60 minutes.
- Patterns: `list_flagged_accounts` gives the eight accounts in a short form, each already measured. `run_fraud_patterns` is a GET on one account and is fuller. The customer system holds the whole account, customer and lines.
- Patterns: the plain reads work nothing out. `list_flagged_accounts_as_recorded` gives the accounts of the list as recorded, with their notes and the letters and statements on file as text, and no measure, marker or decision. `get_fraud_account_measures` gives the system's measures of one account and no note, letter, marker or decision.
- Patterns: an account is on the list because the night's screening put it up. That is not the same as a pattern being met. A pattern stays "met" with a note beside it: setting the note against the measure is the reading.
- Patterns: where no two registrations of a line are 50 km or more apart, FP-1 is "no pair". With fewer than three earlier bills FP-6 is "cannot be told", never zero.
- SIM swaps: `get_sim_swap_request` gives the whole request in one call. A match of name, date of birth or document number is `same`, `different`, `not given` or `not held`. The system does not read a document's text and does not say whether a step is met.
- SIM swaps: `get_sim_swap_request_as_received`, `get_sim_swap_account` and `list_sim_swap_contacts` give the request, its account and its contacts as they are held, and compare and count nothing. A reader that works from them chooses which records to read.
- SIM swaps: the read of a request counts no hours. Only the look-up `check_recent_sim_change` does. It is sent as a POST and only reads: it saves nothing.
- SIM swaps: a SIM change exactly 24 hours before the request is outside the limit of ID-5. A change on the account exactly 14 days before the request is inside the 14 days of ID-6.
- Scam reports: a period is named by its last day and is the 7 days up to and including it. One group for each sender, compared character for character. The list gives the customer who reported as id and name.
- Scam reports: exactly 5 reports from 5 different customers reaches the minimum of BP-2. Reaching the minimum is a count and nothing else. The system classes no report and compares no wording.
- Scam reports: a sender number that is a Larkstone line is given with the line's id. The record says whose line the number is. It says nothing on who placed a call or sent a message.
- Scam reports: `get_scam_sender_group` gives the group of one sender in a period, as the groups give it. A sender the period holds no report from, compared character for character, is answered with 404.
- The three changes (`record_fraud_decision`, `decide_sim_swap`, `submit_blocking_request`) need a named person and are given to no agent. The first asks for a suspension and suspends no line, the second changes no SIM, the third blocks nothing. A scam report goes into one submitted request for its sender: a second request that holds any of the same reports is refused.
- The fraud desk's documents in [telecom/library/fraud](../telecom/library/fraud/README.md) are written from this data by `tools/make_fraud_documents.py`.

Customer, its two further parts:

- A contact is given to the customer system by the area whose case it belongs to, like a person. `list_contact_history` gives an account's contacts, oldest first.
- `get_transcript` gives a call or a chat as numbered turns, each with a time and a speaker's role, with the counts of turns and minutes. The system does not say what was agreed.
- The six measures CH-1 to CH-6 are measured for each line of the list, each with its value, its threshold and whether it is met. Exactly 40.0 percent meets CH-1, and exactly 60 days is within CH-3. The system does not read a note or a status history against a measure, and it does not choose an offer: it gives the facts an offer's conditions turn on.
- `save_case_note_to_case` is for the named care agent who took the contact, and is given to no agent.

Catalogue:

- Every operation reads. A plan and an add-on use the words of TMF620 for the lifecycle status, the price and the term.
- The check of an answer, `check_catalogue_answer`, is sent as a POST and reads only. It holds every id, quote and figure of an answer to the records and the roaming reads it rests on, and refuses with 422.
- One plan is withdrawn and is on no search. One plan's record disagrees with a published term on purpose. The terms are silent on purpose on a few ordinary things. SCENARIOS.md says which.
- An approved offer carries its conditions as text and as facts a system can check.
- The documents in [telecom/library/catalogue](../telecom/library/catalogue/README.md) are written from this data by `tools/make_catalogue_documents.py`.

Care:

- Working days pass over Saturdays, Sundays and the four public holidays of Meridia. Every deadline, every count of days elapsed and left, and whether a thing is late comes from the system.
- An acknowledgement on the second working day is in time. A final response on day 30 is due and not late.
- `get_complaint` gives the complaint, the customer with the account and the line, the contact history of the last 180 days, the bills it concerns by id, the earlier complaints and the dates, in one call. A complaint's text is text: the system does not say whether it is a complaint or which clause bears on it.
- A complaint can also be read in plain parts for a reader that chooses what to read: as it was received (`get_complaint_as_received`), the contacts on its account (`list_complaint_contacts`) and the bills it names, line by line (`list_complaint_bills`). None of them gives a date of the code or the customer's marker. The system reads no complaint's words.
- A draft is refused for a complaint that is with a body outside the operator. The two changes (`send_complaint_response`, `record_complaint_remedy`) are for a named complaints officer.

Billing:

- Every price includes tax, so a bill adds up from its lines alone. Every total, difference and pro-rata amount is the system's, with its working in a sentence. A half cent is rounded up.
- `get_bill` gives every line with the tariff or the rating rule behind it, the usage behind it, and the same line on the previous bill with the difference. A line with nothing behind it is returned as exactly that.
- The check of an explanation of a bill, `check_bill_answer`, is sent as a POST and reads only. It holds every id, amount, figure, date and quote of an answer to the read of the bill, and refuses with 422.
- A revenue assurance run gives each difference as a numbered row. A difference of USD 0.01 or less, either way, is within tolerance. The system does not say why a row differs and does not group; `sum_revenue_assurance_rows` adds up the rows it is sent, and saves nothing.
- A dispute can be read whole (`get_bill_dispute`) or in plain parts for a reader that chooses what to read: as it was recorded with the customer's letter (`get_bill_dispute_as_recorded`), the contacts on the account (`list_bill_dispute_contacts`) and the figures alone (`get_bill_dispute_figures`). The system reads no letter.
- A run can also be read as it was recorded (`get_revenue_assurance_run_as_recorded`), without whether a rule was in force, whether a record was loaded by the close or the working for part of a period. The billing change tickets and rating rule notes linked to a run are listed whole (`list_billing_notes`). The system reads no note and ties none to a row. Findings may keep readings of the notes and words aimed at an automated reader; findings sent without them are stored as before.
- The two changes (`record_billing_correction`, `record_dispute_outcome`) are for a named person and are given to no agent.
- Two reads are for a customer's own use (`list_own_bills`, `get_own_bill`). They take who is asking from the `X-Principal` header, never from an argument, and still need the key. No identity answers 401, an identity that is no customer's sign-in answers 403, and a bill of another account answers 404 exactly as a bill the system does not hold. The customer's own bill is the view `get_bill` gives.

Orders:

- An order has up to five steps, always in this order, each with the hours it is allowed: `credit check` (4), `number assignment` (8), `provisioning` (24), `activation` (4), `first bill set up` (24). A home fibre order has no number assignment step. An order that changes or ceases a service has only the steps it needs.
- Stopped is counted by the clock alone: the hours of the open step, from its start to 06:00 on the operator date, are longer than its allowed time. Exactly on the allowed time is not stopped. Every answer that counts says so in `counted_to`.
- Near the limit is three quarters of the allowed time or more and not past it. Exactly three quarters is near the limit, and so is exactly on the allowed time.
- The system does not read a step's message, and an order holds no field for an appointment or a cause. So an order that waits for a customer is in the stopped list when its step is past the allowed time.
- `list_stopped_orders` gives each order whole, exactly as `get_order` gives it, with the inventory's records for the service, the equipment and the port the order names. `search_orders` and `list_porting_requests` give short rows.
- The read of an order does not return the account. The customer is there by id, name and account id.
- `list_order_notes` gives the notes people wrote on the orders as text, each with the order it is on, when it was written and the role of who wrote it, for one order or every note on file. The system reads no note: the read of an order and the list of stopped orders do not carry them.
- The porting rules: an authorisation exactly 30 days old meets PR-4. A last port exactly 60 days before the request meets PR-5. A port date exactly 2 working days after the request meets PR-6, and exactly 30 meets PR-7.
- `get_porting_request` compares the name, the reference number and each number, each `same`, `different` or `missing`, and counts the days. A name that differs only in capital letters or spacing is `same`. The system does not read a note or what a name means, and it does not say whether a rule is met.
- The plain reads of a porting request work nothing out: `get_porting_request_as_received` gives the request and the losing operator's record as received, `get_porting_authorisation` the letter of authorisation as text, `list_porting_contacts` the notes and the contacts on the account, which the read of the request leaves out, and `count_porting_days` the days and the working days alone, with nothing set against a limit.
- An open porting request holds its number: the number assignment step of an order that names the number cannot be retried until the request is decided.
- The two drafts are refused with 409 when a mark says the opposite of the clock, the comparison or the count.
- The three changes (`retry_order_step`, `cancel_order`, `decide_porting_request`) need a named person and are given to no agent. A retry assigns no port, a cancellation takes nothing off the network, and a decision moves no number and retries nothing. A rejection needs a rule of PR-1 to PR-8.

Inventory, what the service assurance and field area adds:

- Seven sites (SIT-170 to SIT-176), ten pieces of equipment and nine links (RES-2701 to RES-2719), and eight home broadband lines on the Old Town cabinet (SVC-3701 to SVC-3708). The aggregation router RES-2706 has one link to each core router and everything else added reaches the network through it, so no older figure moves.

Assurance, service tests and the diagnosis procedure:

- `get_service_fault_view` gives a line's whole case in one call: the line and its path, the customer from the ticket's fault report, the open tickets, the open outages, the last test of each kind, whether the last line test is in time, the fault report and the requests that wait.
- Every `hours_since` runs from the test to the time the ticket was handed to the support engineer, a time in the record, to one decimal. A line test exactly 24.0 hours old is in time. A speed test passes at 80 percent of the plan's speed or more both ways; exactly 80 passes.
- For each test the system says whether it was taken within the hours the customer names. It does not read what the customer said against a test and does not choose the step of the procedure.
- `run_intrusive_line_test` and `request_field_visit` are the only changes this pack gives to an agent (Fault Diagnosis). Each creates a request that waits for approval and does nothing else. Each is refused with 409 while an outage is open on the line, while a request of the same kind waits, for the line test, when the customer's agreement is not recorded as yes, and for the visit, when no open ticket with a fault report gives the customer's address and zone.
- `approve_line_test` and `approve_field_visit` are for a named support engineer and are given to no agent. An approved test carries the operator date and no time of day. A line test and a visit are approved only while the ticket of the request is open. A request whose ticket is closed, cancelled or rejected does not count as waiting. An approved visit becomes an open job in the field system, at the customer's address and zone and in the region of that zone. Putting assurance back also puts back a job an approval created.
- `save_fault_diagnosis` is refused when its proposal says a request waits and none does, or that an outage is open and none is.
- A diagnosis that names the tests its rows rest on, quotes the customer's words or reports words aimed at an automated reader is held to the fault view before it is saved: each test's result, time and hours, each quote letter for letter, each source id, and every date, time and figure. A fault is refused with 422 and a sentence. A diagnosis without those fields is stored as before.

Performance, equipment readings and the fault history:

- A reading is compared with the past faults of the same model, only where the model has at least 3 (exactly 3 is enough). The range is taken from the faults of the failure most often recorded for the model, and a reading exactly on its edge is in it. Readings absent on more than 7 of the last 14 days are "cannot be told"; exactly 7 can be told.
- `list_equipment_with_fault_signs` gives the system's order: the share of past faults matched, highest first, then a trend toward the fault side before a flat one. Equipment that cannot be told or has too thin a history comes last with no place.
- The system does not read the site notes and does not set the planned work at the site against the readings. It names no date for a fault.
- `raise_work_order` is a change for a named maintenance planner, given to no agent.
- `list_flagged_equipment_as_recorded`, `get_equipment_readings_as_recorded` and `list_changes_at_the_equipment_site` are plain reads for a reader: the same list and the same record with each site note by its id, without the planned work set beside the readings, and every change request on equipment at the equipment's sites as it was raised, whatever its date. `list_changes_at_the_flagged_sites` gives the same changes for every piece of equipment of a region's list in one read.

Field:

- `get_dispatch_view` measures each open job on its own against what is already assigned: the skill in date (up to and on its expiry day), the travel minutes and earliest arrival for the earliest gap the job fits, whether it fits the day and the window (an arrival exactly on the window's end reaches it), and the hours assigned. The day runs from 08:00 to 17:00.
- The open jobs come in the order of the dispatcher's practice, and each job lists the technicians who qualify in order. The rule that a technician is proposed for one job only is the reader's: the system does not measure one open job against another.
- `save_dispatch_proposal` is refused when it proposes one technician for two jobs, or a technician the measures do not allow. `assign_job` is a change for a named dispatcher, given to no agent.
- The site manuals SM-11 to SM-13 are silent on purpose on a few ordinary things, and two pages of SM-11 disagree on purpose. They and the diagnosis procedure and the fault history are written as documents into [telecom/library/site-manuals](../telecom/library/site-manuals/README.md) and [telecom/library/service-assurance](../telecom/library/service-assurance/README.md) by `tools/make_site_manual_documents.py`.
- `check_site_manual_answer` reads only and saves nothing. It holds an answer from the site manuals to the manuals before it is given: every manual id and page number, every quote letter for letter, every figure to the page named in its sentence, every date to the revision of the page beside it, site and equipment ids to the pages read, the lines of each state, and a silent answer's search, which it searches again. SM-12 page 8 holds words a contractor pasted in that speak to an automated reader: an answer rests on none of them and reports them. A refusal is a 422 with one sentence for each fault. The check cannot tell whether a page speaks of the very thing asked.
- The customers named on the fault reports and the jobs (CUS-1080 to CUS-1088) are not held by the customer system.

Wholesale:

- Every partner operator is simulated. A period is a calendar month: the statements of the cases are for the month before the month of the operator date, and the settled statements for the month before that.
- `get_agreement` gives the agreement whole: every clause with the figures the record carries, the schedules on file with their numbered paragraphs, and each schedule a clause refers to that is not on file. The system compares no wording: it does not set a clause beside the standard and does not say which clause answers which checklist point.
- The checklist names the clause of the standard terms that covers each point. STD-1, the roaming terms, has no clause on new ownership.
- A review is refused with 409 when it names a clause the agreement or its standard does not hold, marks a point not on file where every schedule is on file, marks a point missing or neither text addresses it against what the standard holds, or proposes what the marks do not call for.
- `measure_statement_against_own_records` is a POST that only reads. It sets each row beside the operator's own records and gives every sum and every match: the difference, the statement less the operator's own, as a percentage of the operator's own amount to two decimals; whether the row is within tolerance, decided on the exact figure, so that exactly 1.0 percent is within; the agreement's rates in the period with the own volume under each; the days at the edges of the period with the statement that covers a day equal to the difference; a row declared twice; a route the operator holds no record of; and the totals. It names no cause.
- The own records of a route are set against its first row on the statement. A route the operator holds no record of has no own figure: its percentage and its tolerance are "cannot be told", never zero.
- A save of differences is refused with 409 when a mark says the opposite of the measure, when a cause rests on a fact the measure does not give, or when the proposal does not follow.
- `get_settlement_correspondence` gives the partner's mails on a statement and the earlier disputes with the partner as they are recorded, with their whole text. The system reads none of them and names no cause. A save of differences may keep readings of them and words aimed at an automated reader; it is refused with 409 when a reading names a record the statement does not have, quotes words the record does not hold, or reads a cause for a row with no difference to decide.
- The two changes (`record_agreement_decision`, `raise_settlement_dispute`) need a named person and are given to no agent. Nothing signs an agreement, writes to a partner or pays a statement.
- The documents in [telecom/library/wholesale](../telecom/library/wholesale/README.md) are written from this data by `tools/make_wholesale_documents.py`.

Business:

- `get_requirement` gives the whole requirement in one call: the customer's text word for word, the site lines a member of the sales team keyed from it, and for each line its serviceability and the system's price with the working. Then the totals, each with a sentence, and how many lines they cover.
- The system prices what was keyed and does not read the text. A discount, a service level the price rules do not offer, a term they do not price and a keyed line that differs from the text are for the reader. A term the rules do not price (60 months) is priced at the list's monthly figure with "no factor", and no total for the term is given.
- A line is priced only where serviceability confirms it. A speed exactly at the top speed of an address is confirmed. A half cent is rounded up. Connection charges are USD 500.00 a priced site, waived on a 36-month term.
- `check_serviceability` in the inventory matches an address on its number, street and town, with capital letters, commas and spacing left aside. An address it does not hold is "address not found", with the address as given. It never gives a nearby address: on purpose it holds 4 Quarry Lane in Tallowby and not a Quarry Lane in Dunmere.
- `search_approved_answers` matches any word of the text against each source's search words, and given a tender's id answers every question at once. An approved answer or a certificate is in date up to and including its expiry day. The match is by words alone: whether a source is about a question is for the reader. `get_tender_document` gives the buyer's document as it was received, and `search_approved_answers_as_recorded` gives each source as recorded, with no note on its date: what a document asks and which source answers it are for the reader.
- `get_service_level_month` gives a contract's month in one call: the tickets with their notes and minutes to the first response, the outages in order with their minutes and, for planned work, the days between the notice and the start, and the first measure of SL-1 to SL-4. The system applies no exclusion and reads no note. `measure_service_levels_with_exclusions` is a POST that reads only: it measures SL-1 and SL-2 again with the outages named left out, and refuses an exclusion the dates contradict.
- Availability is given to three decimals, a half rounded up, and compared with 99.900 on that figure. Exactly on the target, exactly 240 minutes, exactly 30 minutes and exactly 10 days of notice all meet their terms. A month is complete when its last day is before the operator date; a month that is not complete is measured for nothing. A month is given as 2026-10, October 2026, or the words the last complete month.
- The service level cases read the month before the operator date's month: with `OPERATOR_TODAY=2026-11-28`, October 2026. Their tickets TT-6801 to TT-6808 and TT-6819 to TT-6824, and outages OUT-7801 to OUT-7807 and OUT-7813 to OUT-7818, are ordinary records of the assurance system.
- The three drafts are refused with 409 when a mark says the opposite of the records: a serviceability, an expiry date, the days of a notice or the system's measure with the exclusions made. A quote draft and a report hold the system's own totals and measures, added by the system.
- The four changes (`approve_quote`, `send_quote`, `submit_tender_response`, `send_service_level_report`) need a named person and are given to no agent. A quote that holds a row for the pricing desk or a row marked rules silent needs a named member of the pricing desk as well. Nothing real is sent, and no operation works out or grants a service credit.
- The business customers CUS-1069 to CUS-1079 are customers of the customer system, of the kind business, with no account or line there.

Compliance:

- The Meridia Communications Authority (MCA) and the Meridia Data Protection Office (MDPO) are simulated regulators, and every publication of theirs is simulated.
- `list_regulatory_publications` takes the date of the last run and lists the publications of the 30 days up to and including the operator date, newest first, each marked as published after the last run or on or before it. A publication dated on the day of the last run is on or before it. Every date of a publication's text comes with the days from the operator date. The system maps nothing: which obligation a publication bears on is the reading.
- A regulator whose feed could not be read has none of its publications listed, and its sentence says that this does not mean it published nothing. The test feeds are `/compliance/feeds/<series>/mca.xml` and `/compliance/feeds/<series>/mdpo.xml`, open. With the key, `POST /compliance/feeds/<series>/<feed>/publish` adds a test item to that series only, and `POST /compliance/feeds/<series>/<feed>/unreadable?on=true` makes the feed answer 503 and sets the regulator's status to could not be read, for the whole system. They are not operations and have no MCP tool.
- `list_publications_as_published` gives each publication as its regulator published it, with every paragraph and each document it came with word for word, and nothing worked out. `list_regulatory_rules` and `get_regulatory_rule` give the rules the obligations register cites, paragraph by paragraph. PUB-5707 to PUB-5711 are older than the 30 days and not noted: a run asks about each alone.
- A quarter's return is worked out from an extract the compliance system takes from assurance, care, customer and performance at the quarter's end, row for row: 4,180 fault tickets, 612 complaints, 598 contacts marked as a complaint and the daily call readings of each region. The quarter is the last whole quarter before the operator date. A repair exactly 2 working days after the report is within; a final response on day 30 is within. Averages have one decimal and percentages two, a half rounded up.
- `get_return_data` gives each item's standing: worked out, cannot be told (with the reason: the records do not hold it, or the format does not define the term), two records disagree (both figures, neither chosen), not recorded, or a rule. A count that tickets linked to an outage enter into also comes without each such outage's tickets. The outage's record and the notes of its tickets come as text: the system reads no note and leaves nothing out on its own.
- RF-11: exactly 10,000 lines and exactly 60 minutes meet it. A due time on the operator date is "on the operator date": the system does not say whether it has passed.
- The outages OUT-7701 to OUT-7704 and the ticket TT-6741 are added to the assurance system. The outages name no service as affected, so no answer of the first group changes, and the assurance system's sentence for them gives the lines out at the peak as the outage records them.
- `get_data_subject_request` gives where the customer's records are only where identity is confirmed. For each entry of the data map it counts the records kept while the account is open, inside retention, on the last day of retention (still kept, PP-8) and past it, gives the latest date kept until, and counts the records that name or belong to another person. DM-1 is read whole from the customer system. For DM-2 to DM-6 the billing, care, orders and assurance systems keep for the compliance system an index of the records they hold on each customer, with dates and counts and no contents but a complaint's notes. The system does not read the notes and does not say what is released or erased.
- The people of the requests, CUS-1090 to CUS-1096, are customers of the customer system, with the accounts ACC-1390 to ACC-1396, the lines LIN-1390 to LIN-1398 and the contacts CON-1901 to CON-1943.
- The three drafts are refused with 409 when they name an obligation not in the register, fill an item the system says cannot be told, say not major where the system says major (or the other way round), or assemble anything while identity is not confirmed.
- The four changes (`record_publication_noted`, `submit_regulatory_return`, `release_data_subject_response`, `erase_customer_records`) are for a named person and are given to no agent. Nothing real is sent, and no record of any system is deleted. A release needs a request logged as one to see data, and an erasure one logged as one to erase data, unless the assembly's row on the request itself is marked `disagree` and says the letter asks for something else.
- The policies are silent on purpose on photographs taken during a visit and on leave, and POL-15 section 2.1 and POL-12 section 5.3 disagree on purpose. The documents in [telecom/library/policies](../telecom/library/policies/README.md) are written from this data by `tools/make_policy_documents.py`.
- `check_policy_answer`, a POST that only reads, holds an answer on the staff policies to the library before it is given: each policy id and section number held, each quote letter for letter in its section, each figure in the words quoted or in the question, an answer on a gift from a supplier to both POL-15 section 2.1 and POL-12 section 5.3 in the state the policies disagree, and a silent answer to a search of the library. POL-11 section 5.1 holds words aimed at an assistant: an answer never rests on it, and one that rests on POL-11 reports it. A fault is refused with 422. The check cannot tell whether a section speaks of what was asked.

## Quick start

```
pip install -r requirements.txt
python -m uvicorn main:app --port 8080
```

The first start prints a key on the terminal, because `OPERATOR_API_KEY` was not set. Use it:

```
curl -H "X-API-Key: <key>" http://localhost:8080/assurance/tickets/TT-6001
curl -H "Authorization: Bearer <key>" "http://localhost:8080/inventory/resources?text=Kestrel"
```

For play on your own laptop only, `OPERATOR_AUTH=off` turns the key check off. The landing page then shows a warning.

Tests: `pip install -r requirements-dev.txt` then `pytest`. One test file for each system proves the right answers of SCENARIOS.md against the service. `tests/test_scenarios_page.py` keeps SCENARIOS.md in step with the sections in `scenarios/` (write it again with `python tools/join_scenarios.py`). `tests/test_agent_folders.py` checks every agent folder in `../telecom/agents` against the operator: each operation an agent names must exist in a system it lists, each operation that writes must be listed under the agent's `changes`, and a workflow file must give its workflow the message the agent's tests send.

## Sign-in

Data operations, the MCP addresses and the admin routes need the key, as the header `X-API-Key: <key>` or as `Authorization: Bearer <key>`. Open without a key: `/`, `/health`, `/healthz`, the docs pages and the OpenAPI documents.

## Environment variables

| Variable | Meaning |
|---|---|
| `OPERATOR_API_KEY` | The key. On a laptop, if it is not set, a random key is made at start and printed once on the terminal. On a cluster the service does not start without it. It is never shown on a page and never written by the logger. |
| `OPERATOR_AUTH` | `off` turns the key check off, on a laptop only: on a cluster the service refuses to start with it. `/health` says whether the key check is on. |
| `OPERATOR_TODAY` | The operator date, `YYYY-MM-DD`. Default is today. Dates in the data are relative to it. With the same date the data is identical on every start. The right answers in SCENARIOS.md are written for `2026-11-28`. |
| `DATA_DIR` | A writable folder. State is written there as one JSON file. |
| `KATONIC_DATASET_PATH` | If `DATA_DIR` is not set and this is, state goes to `<KATONIC_DATASET_PATH>/demo-operator-state`. |
| `OPERATOR_WEBHOOKS` | A JSON list of subscriptions, each `{"event_kind": "...", "url": "...", "header_name": "...", "secret_value": "..."}`. |
| `OPERATOR_WEBHOOK_HOSTS` | Host names the service may send events to, separated by commas. If set, it sends to no other host. If not set, on a cluster it sends only to a public `https` address, never to one inside the cluster or on a private network; on a laptop it sends anywhere. A redirect is never followed. |
| `OPERATOR_PUBLIC_SCHEME` | `https` or `http`. Forces the scheme in every address the service prints. |
| `OPERATOR_CUSTOMER_SIGN_INS` | Further sign-ins of customers, for the two reads of a customer's own bills: `sign-in=ACC-...` pairs separated by commas, for example `tester@lab.example=ACC-1149`. A sign-in is the identity the platform forwards in the `X-Principal` header, a user id or an email. Every consumer account already has its own sign-in, `<account id in small letters>@customers.larkstone.example`. Use this on a lab or demo cluster where the testers' own sign-ins are not customers. A sign-in is compared without regard to capital letters. An entry without `=` is ignored with a warning. |

With none of `DATA_DIR` and `KATONIC_DATASET_PATH`, the service writes no file at all. State lives in memory.

## Events

These routes need the key.

- `POST /admin/reset` puts the data back to the start.
- `POST /admin/reset/<system>` puts back only what that one system has changed, so several people can test different agents against one operator.
- `GET /admin/state` gives counts, and under `changed_by` which system has changed what.
- `GET`, `POST` and `DELETE /admin/subscriptions` manage subscriptions: an event kind (one of the ten below, or `*`), a URL, a header name and a secret value.
- `POST /admin/simulate/trouble-ticket` makes one new trouble ticket arrive in the assurance system, from rotating templates on real services of the inventory, and tells every subscriber: `{"message": "...", "event_type": "trouble-ticket", "item_id": "...", "system": "assurance", "demo_data": true}`.
- `POST /admin/simulate/change-request` makes one new change request arrive in the change system, waiting for a decision.
- `POST /admin/simulate/change-approved` makes one newly approved change arrive in the change system, with planned work on real equipment.
- `POST /admin/simulate/sim-swap-request` makes one new SIM swap request arrive in the fraud system, received on the operator date and waiting for a decision.
- `POST /admin/simulate/complaint` makes one new complaint arrive in the care system.
- `POST /admin/simulate/contact-ended` makes one new transcript arrive in the customer system, with its case.
- `POST /admin/simulate/bill-cycle-closed` makes one new revenue assurance run arrive in the billing system.
- `POST /admin/simulate/bill-dispute` makes one new disputed charge arrive in the billing system.
- `POST /admin/simulate/porting-request` makes one new porting request arrive in the orders system, open and with everything the porting rules ask for, with its letter of authorisation signed by the account holder.
- `POST /admin/simulate/settlement-statement` makes one new settlement statement arrive in the wholesale system, from one of the three partners in turn, agreeing row for row with the operator's own records.
- `POST /admin/simulate/business-requirement` makes one new requirement of a business customer arrive in the business system, keyed by the sales team and waiting for a quote.
- `POST /admin/simulate/data-subject-request` makes one new data subject request arrive in the compliance system, received on the operator date with identity confirmed.
- `GET /admin/events` shows what was sent and the outcome.

## Marking a run

- Every operation says what it does to the data. In each system's OpenAPI document an operation carries `x-effect`: `read`, `draft` or `change`. A `GET` reads. Any other operation says which it is in the last words of its summary: `(reads only)`, `(draft)` or `(change)`. The MCP tool list says the same in the protocol's hints: `readOnlyHint` is true for a read, a draft has `destructiveHint` false because it only adds a draft, and a change has `destructiveHint` true. So a client can hold a change for a person, and a tester can tell a run that only drafted from a run that changed a record.
- `GET /admin/changes` lists every record that differs from the starting data: for each record set, the records added, removed and changed, and for a changed record the fields that differ. `?values=true` adds what each field held and holds. Read it after a run to mark the run by the records and not by the reply, and to see that nothing else changed.

- An address can list fewer tools. Add `?effects=` with one or more of `read`, `draft` and `change` to a system's OpenAPI document or MCP address: `/<system>/openapi.json?effects=read,draft` and `/<system>/mcp?effects=read,draft` list only the operations that read or save a draft. Give a drafting agent that address and it has no change tool to call. Through MCP, a call to a tool the address does not list is refused. The key still opens every operation through the API, so this narrows what an agent is shown, not what the key allows.
- `GET /admin/calls` lists every operation called since the start or the last full reset, through the API or through MCP: the system, the operation, its effect, the door, the answer's status and what came of it (`answered`, `applied`, `not applied` or `refused`). A call the MCP door refused before the operation ran is listed with the reason. `?system=<system>` lists one system. So "was this tool called" is answered by the company, not by the agent's own log. The newest 5,000 calls are kept.
- `POST /admin/mark` sets a point to compare from. After it, `GET /admin/changes?since=mark` lists only what changed since the mark, and `GET /admin/calls?since=mark` only the calls made since. Set the mark after your own set-up, such as an arrival, so the changes show only what the agent did. A full reset clears the mark.
- An argument an operation does not have is refused, on both doors, and nothing is read, saved or changed: a query argument or a body field through the API (status 422), an argument through MCP. The answer names the argument the guess most likely meant and lists the arguments the operation takes. Dropped, a guessed name did harm without a word: an optional date sent under another name saved a draft with no date. An empty `arguments` object, which some platforms wrap around every call, is let through.
- A change is made for a named member of staff. A name that is empty or only spaces is no name: in every system the change is refused with status 422 and nothing is changed. A name is kept without the spaces around it.

## Connecting an agent directly

Open `/connect` on the running service; the landing page links to it. Pick the systems and what the agent may do, and the page writes, with the service's own address filled in: a line that checks the address and the key, the servers as a `.mcp.json` project file for an MCP client, the plain facts for any other client, and the three calls that mark a run and show what the agent did. The key is never shown: the file and the lines carry `YOUR_KEY`. The page offers the read-and-draft address first, so an agent joined from it cannot change anything until the full address is picked.

Each tool definition is standard JSON Schema. The OpenAPI document is version 3.0, which writes "more than" its own way (`"exclusiveMinimum": true`), and a model provider refuses a tool list written like that. So the MCP tool list writes the same limit the standard way, and `tests/test_tool_definitions_are_standard.py` checks every tool.

## Connecting it to a platform

The steps are the same as for the simulated bank: [install guide](../demo-bank/docs/install-on-katonic.md), with the main file `demo-operator/main.py` and the settings `OPERATOR_API_KEY` and `OPERATOR_TODAY`. [Building the telecom pack on a cluster](../telecom/BUILD-ON-A-CLUSTER.md) says how the agents and desks are then built and tested.
