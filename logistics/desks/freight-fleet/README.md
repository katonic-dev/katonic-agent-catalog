# Freight and fleet desk

The settings folder that turns the Katonic case desk into the freight and fleet desk of a freight forwarding and trucking arm. Four kinds of case sit in one queue: the triage of an exception raised on a shipment, the audit of a carrier invoice, the review of a customer's dispute of a proof of delivery, and the morning check of the day's drivers and vehicles. Each kind goes to its own agent. A controller, an officer, a team leader or a manager decides.

Ilvane Ports and Logistics (an invented operator), its customers, carriers, shipments, invoices, deliveries, drivers and vehicles are invented.

## The four kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Shipment exception | [Shipment Exception Triage](../../agents/shipment-exception-triage/README.md) | The shipment with its events and the exception raised | One row for each exception rule the system measures: kind and evidence, promised time, hours late, who holds it, the contract's promise, dangerous goods where carried, the earlier exceptions on the lane | The operations controller |
| Carrier invoice | [Carrier Invoice Audit](../../agents/carrier-invoice-audit/README.md) | The invoice as the carrier sent it, line by line | One row for each invoice line priced against the card in force on the shipment date, then a row for duplicates and a row for the invoice total | The freight payables officer |
| Delivery dispute | [Proof of Delivery Dispute Review](../../agents/proof-of-delivery-dispute-review/README.md) | The dispute, the delivery records and the proof of delivery | One row for each fact the customer disputes, and a row of its own for the customer's statement about a signature | The customer service team leader |
| Driver and vehicle check | [Driver Hours and Vehicle Check](../../agents/driver-hours-and-vehicle-check/README.md) | The day's duty records, as they stood at 05:00 | For each duty record a row for the driver and for the vehicle, a row of its own for each finding, and a row for each dangerous goods load | The fleet manager |

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in a few lines and then repeats, word for word, the "How to work", "Output", "The marks" and "What you do not do" sections of the agent's `instructions.md`, so the two stay in step. The case carries the message the agent's own tests send: "Triage shipment exception on SHP-7101.", "Audit carrier invoice CIN-7201.", "Review proof of delivery dispute POD-7301." or "Check driver hours and vehicles for 30 Nov 2026." The agent reads the record itself from the operator's freight system.

## What the desk does not do

A decision on this desk records that a person accepts, sends back or sets aside the agent's draft, and nothing more. It moves no shipment, reroutes nothing, lifts or places no hold, opens no claim, approves, disputes or pays no invoice, settles no dispute, credits nothing, judges no signature, takes no driver off duty, swaps no vehicle, changes no plan and sends nothing to a customer. The desk calls no change operation of the operator. "Accept the route" records that the operations controller moves the shipment, the claims team opens the claim or the customer service team tells the customer, in the freight system; "Accept the audit" records that the freight payables officer pays, queries or holds the invoice there; "Accept the review" records that the customer service team leader answers the customer; "Accept the check" records that the fleet manager acts on each driver and vehicle. The person who entered a case cannot decide it.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above, and within a kind the case to see first at the top: the shipment the operations controller must move first, the oldest invoice, the oldest dispute and today's fleet plan. Each line has the title (the id and a few words, or the fleet day and its number of drivers), when (raised, received or the day of the plan, or entered by hand) and the status.
- **A chip of its own**, "Safety point", in amber, in the queue and in the head of a case with a safety point: a shipment that carries dangerous goods, and a fleet day with a driver over the hours, a vehicle out of inspection or a defect in a safety category. The head names each point. In the demo: SHP-7102 (ILVU 400377 0, class K4, declaration DGD-5227) and the fleet day of 30 Nov 2026 (DRV-604 over the 7 day hours, VEH-705 out of inspection, VEH-714 with a brake defect). A closed case shows no chip.
- **The case beside the draft.** The shipment's events, the invoice's lines and the day's duty records each sit under a heading of their own. On a phone the case is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the proposal in one line. Each part of the count is a button: pressing "4 flagged for safety" on the fleet day shows only those rows, and "Show all rows" brings the rest back. A row's lines are "The records show" (on an invoice, "Invoice and card") and "Rule". A mark of several words stays on one line in the count.
- **The register** afterwards: case, kind, decision, who, when, the note and the draft version.

### The marks

| Kind | Mark | Shown as |
|---|---|---|
| Shipment exception | recorded, counted | Quiet: grey, a dot |
| Shipment exception | not late, on time | Quiet: grey, a tick |
| Shipment exception | late, still open, meets the claim threshold, repeat on the lane | Amber, an exclamation mark: a finding to act on, not a broken rule |
| Shipment exception | safety point | Blue, an exclamation mark: the dangerous goods named in a row of their own. A fact for the operations controller, not a finding |
| Carrier invoice | as expected, not a duplicate | Quiet: grey, a tick |
| Carrier invoice | within tolerance | Quiet: grey, an almost-equal sign |
| Carrier invoice | total | Quiet: grey, a sum sign |
| Carrier invoice | overcharged, not in the contract, duplicate, shipment not held | Red, a cross: the line is not to be paid as invoiced |
| Carrier invoice | undercharged | Amber, an exclamation mark: reported like an overcharge, not a fault |
| Delivery dispute | yes | Quiet: grey, a tick |
| Delivery dispute | no | Red, a cross: the records answer the disputed fact no |
| Delivery dispute | unknown | Neutral, a question mark: the records do not answer it |
| Delivery dispute | recorded | Quiet: grey, a dot: the customer's statement about a signature, not judged |
| Driver and vehicle check | met | Quiet: grey, a tick |
| Driver and vehicle check | recorded | Quiet: grey, a dot: a defect outside the safety categories, or a vehicle with no rule met outright |
| Driver and vehicle check | safety point | Red, an exclamation mark: a driver over the hours, a vehicle out of inspection, a defect in a safety category, or a dangerous goods load, met or not |
| Driver and vehicle check | question | Neutral, a question mark: a gap in a driver's log, never a breach |
| Every kind | disagree | The brand colour, a not-equal sign: two records differ and a person settles it |
| Every kind | rules silent | Amber, a question mark: nothing is guessed |

A mark that is not a failure is never red with a cross, and no mark is green. The count says "flagged for safety" for a safety point, "answered no" and "not answered" for no and unknown, so it reads the same for one row or several.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Shipment exception | Accept the route | The triage is accepted; the operations controller moves the shipment, the claims team opens the claim or the customer service team tells the customer |
| Carrier invoice | Accept the audit | The audit is accepted; the freight payables officer pays, queries or holds the invoice |
| Delivery dispute | Accept the review | The review is accepted; the customer service team leader answers the customer |
| Shipment exception, carrier invoice, delivery dispute | Settle a record first | The record to settle and who settles it. The case waits; what was settled is added and the agent drafts again |
| Driver and vehicle check | Accept the check | The check is accepted; the fleet manager acts on each driver and vehicle |
| Driver and vehicle check | Query a driver's log | The driver and the gap to ask about. The case waits; the driver's answer is added and the agent checks again |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has. On a shipment exception the three routes mark "Accept the route", and "the records disagree" and "the rules do not cover it" mark "Settle a record first": on this desk each turns on a record to settle, the true delivery time or who holds the shipment. On a carrier invoice and a delivery dispute it is the same: the three outcomes mark the accept button, and "the records disagree" and "the rules do not cover it" mark "Settle a record first" (the time at the site, a rate for a 45 ft container, a list of authorised receivers). On a driver and vehicle check "nothing to act on" and "a safety point first" mark "Accept the check", "a driver's log to query" marks "Query a driver's log", and "a record to settle first" marks no button: the fleet desk has no such step, and the fleet manager settles the record and then accepts the check. Every decision takes a note. The server refuses a decision the kind does not offer.

## The twenty-three demo cases

In the order of the queue. Every figure is what the invented operator returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| SHP-7102 | Damaged, the carrier's damage report with 3 photos; promised 1 Dec 2026 10:05, not late; held by the carrier since 30 Nov 2026 06:00; safety point row ILVU 400377 0, class K4, declaration DGD-5227; one route, the operations controller first. A shipment to move |
| SHP-7105 | Held by the Meridia Medicines Office: who holds it, rules silent; 2 earlier exceptions counted. The rules do not cover it |
| SHP-7104 | Hours late and the contract promise disagree: 12 hours 40 by the carrier's event feed, 25 hours 30 by the driver's handheld. The records disagree |
| SHP-7103 | 20 pallets counted against 24, 4 short; on time by 1 hour; 3 earlier exceptions, a repeat on the lane; SHP-7115 one day outside the window, not counted. A claim to open |
| SHP-7101 | Not late: the estimate 5 hours 30 after the promise counts no hour; 1 earlier exception counted. The customer to be told |
| SHP-7199 | Not held: two sentences |
| CIN-7205 | Lines 3 and 4 rules silent: card A holds nothing for 45 ft; 518.40 not priced. The rules do not cover it |
| CIN-7202 | Fuel overcharged, +19.00; waiting undercharged, -20.00; a congestion surcharge not in the contract, +35.00. Lines outside the tolerance |
| CIN-7201 | Line 1 exactly at the tolerance, +10.60, within; line 4 priced by card A, not card B. Every line within the tolerance |
| CIN-7203 | DH-5502 is also CIN-7213's number and line 1 a duplicate; line 2 the same container on another date, not a duplicate; SHP-7199 not held. A duplicate or a shipment not held |
| CIN-7204 | Waiting disagree: 90.00 by the driver's handheld, 48.75 by the site's gate log. The records disagree |
| CIN-7299 | Not held: two sentences |
| POD-7305 | Signed by an authorised person, rules silent: no list of authorised receivers; the customer's statement recorded. The rules do not cover it |
| POD-7302 | Complete no, 18 against 20; undamaged yes. A disputed fact no |
| POD-7303 | On time yes, exactly at the appointment; undamaged unknown, the photo answers nothing. A disputed fact unknown |
| POD-7304 | On time disagree: 50 minutes before by the delivery event, 1 hour 25 after by the tracker. The records disagree |
| POD-7301 | Delivered yes; signed by an authorised person yes, Rhys Talbot; the customer's statement recorded. Every disputed fact yes |
| POD-7399 | Not held: two sentences |
| Fleet day 30 Nov 2026 | 22 rows: DRV-604 58 h 15 in the 7 days, VEH-705 out of inspection, VEH-714 brake defect, safety points; the K1 load met; DRV-606 a gap, a question; DRV-609 disagree; DRV-640 rules silent; DRV-603's 10 h 00, VEH-703 due on the day, DRV-604's 11 h 00 rest and DRV-607's 20 minutes all met. A safety point first |
| Fleet day 29 Nov 2026 | Every row met; DRV-611 exactly 56 h 00. Nothing to act on |
| Fleet day 28 Nov 2026 | DRV-613 a gap of 1 h 15, no rule turns on it. A driver's log to query |
| Fleet day 27 Nov 2026 | VEH-716 disagree: due 10 Dec 2026 by the fleet record, 26 Nov 2026 by the station's certificate. A record to settle first |
| Fleet day 1 Dec 2026 | Not held: two sentences |

## What the engine cannot do here

- **A kind's count shows a zero for each mark it lists** (`app.js`, `tally`, line 248), so each kind lists only the marks worth a zero: safety point, disagree and rules silent for a shipment exception; overcharged, duplicate, disagree and rules silent for a carrier invoice; no, disagree and rules silent for a delivery dispute; safety point, question, disagree and rules silent for a driver and vehicle check. The "total" row of an invoice is counted as "1 total".
- **The count's words are one setting for the whole desk**, so "1 rules silent" keeps the mark's own words.
- **A mark has one colour for a kind, whatever the row says** (`lib/cases.js`, `lookConfig`, line 576), so on a fleet day the dangerous goods load whose rule is met is red like the three safety points that are not.
- **The fleet day's summary carries the system's own count**, "3 safety points not met, 1 question, 1 record to settle, 1 rule silent across 7 drivers and 7 vehicles", because the agent's Output asks for that sentence word for word. The desk's count above the rows counts marks, so it reads "4 flagged for safety": the fourth is the load whose rule is met.
- **While a draft is being edited, the summary is shown again above the box** on a desk with no long writing card (`app.js`, line 1132).
- **A container number and a driving time such as 13 h 00 can break across lines in the agent's rows** (`app.js`, `withIds`, line 187). In the case's own text and the head the desk writes them with no-break spaces.
- **Labels in the case's own text are at most 19 letters, with no hyphen and no digit** (`app.js`, line 623), so events, invoice lines and duty records sit under headings of their own.
- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.
- **A case not held still shows the buttons of its kind.** The person sends it back or removes it.
- **The answer box of a waiting case has one label for every kind**: "What was settled or answered".

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e). That version is not published yet. The settings use `routing` with decisions, marks, mark tones, mark hints and row labels for each kind, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.rowFilter`, `draft.summaryAboveRows`, `case.flags`, `case.foldOnPhone`, `desk.documentLinkLabel`, `intake.fields[].options`, and `waitingStatuses` with the reply settings.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/logistics/desks/freight-fleet/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
EXCEPTION_TRIAGE_AGENT_ID=<id of Shipment Exception Triage> \
INVOICE_AUDIT_AGENT_ID=<id of Carrier Invoice Audit> \
POD_REVIEW_AGENT_ID=<id of Proof of Delivery Dispute Review> \
FLEET_CHECK_AGENT_ID=<id of Driver Hours and Vehicle Check> \
KATONIC_AGENT_ID=<any of the four, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `Shipment exception`, `Carrier invoice`, `Delivery dispute` or `Driver and vehicle check`. If a kind's variable is empty, drafting such a case fails and says which variable to set. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply: the instruction repeats the agent's sections word for word, so change the agent and write the instruction again. The desk's instruction adds one line: the second cell of each row starts with a capital letter, for example "Promised time" or "Line 1 SHP-7121 base".

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `SHP-7102:`, `CIN-7204:`, `POD-7305:` or `Fleet day 30 Nov 2026:`, the date written with no-break spaces as in the title). Each follows its agent's Output section and the right answers of the invented operator's scenario list, and every id, date, time, figure and sentence of the system in it is what the operator returns for 30 Nov 2026, built by a script from the operator's own replies. Each full reply says it comes from the stand-in and that nothing was saved.

```bash
DESK_CONFIG=../katonic-agent-catalog/logistics/desks/freight-fleet/desk.config.json PORT=8692 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:8692`, `PORT=8691`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the operator's freight system sends it to `POST /api/intake` with the intake token: when an exception is raised on a shipment, when a carrier invoice arrives, when a customer disputes a delivery, and each morning at 05:00 for the day's fleet plan. Their events carry an id or a date, not the desk's fields, so a small adapter is needed. It is not written here.

## How it was tested

On 30 November 2026 the desk was run against the stand-in through fifteen scenarios in a headless browser, on the engine's `main` at commit 4510e5e, with the desk on port 8691 and a recording proxy for the stand-in on 8692: the shape of the canned replies and of the four instructions, set against the agents' own instructions and tests; the twenty-three demo cases in the order of the queue, with their rows, marks, proposals and the button each proposal marks, each row set against the operator's own measure and each case against the freight section of the invented operator's scenario list; the Safety point chips and the safety point rows; which agent and which instruction each kind used; a question to the agent; a send-back with a note and an edit of a draft; every decision on a case it fits, with the two waits and what came back; decisions a kind does not offer, refused by the server; the register and its export; filters, the row filter and search; a case entered by hand, with an invalid form and four eyes; the themes; a phone-width window at 390 and 360; a reload; and that the desk called nothing but the platform's chat.

The first full run passed all 15 scenarios (585 checks). The design review then changed the settings: the shipment's events and the invoice's lines read under headings of their own, without labels that wrapped; the day not held names its date once; values in the case text start with a capital; the count keeps a mark of several words on one line, says "answered no" and "not answered", and lists fewer zeros, with the safety point first; the fleet day's head says "Safety points:" before naming them; and the day not held is titled "tomorrow's plan". The final run passed all 15 scenarios (585 checks), with no console error, page error or failed request, and left both ports free.

A person has not yet looked at the desk. The look so far is the test's own screenshots at 1440 and 390 wide, in light and in dark, read at full size by the builder.

Not yet done: a run against real agents on a platform.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the four instructions |
| `cases.json` | The twenty-three demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
