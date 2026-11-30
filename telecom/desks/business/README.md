# Business desk

The settings folder that turns the Katonic case desk into a desk for a telecom operator's business customers. Three kinds of case sit in one queue. A business customer's requirement gets a draft quote, for the account manager and the pricing desk. A tender gets a draft response, for the bid manager. A contract's month gets a draft service level report, for the service manager. Each kind goes to its own agent. A person decides.

Larkstone Telecom (an invented operator), its business customers, their sites, requirements, tenders and contracts, the approved answers, the certificates, the tickets and the outages are invented. Nothing here makes or sends a quote, submits a tender, sends a report or gives a customer a credit.

## The three kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Quote | [Enterprise Quote Preparation](../../agents/enterprise-quote-preparation/README.md) | The customer's requirement and the site lines keyed from it | Sets each line beside the serviceability record of its address and the system's price, reads the customer's text for what the lines do not show, and gives the system's totals | The account manager and the pricing desk. The agent gives no discount, prices nothing of its own and sends nothing |
| Tender | [Tender Response](../../agents/tender-response/README.md) | The tender with its questions | One row for each question, with the approved answer or certificate that answers it, or why none does, and an answer only from an approved source in date | The bid manager. The agent writes nothing from general knowledge and submits nothing |
| Service report | [Service Level Report](../../agents/service-level-report/README.md) | The contract and the month's outages and tickets | One row for each of SL-1 to SL-4 and one for each outage, read against SL-5 and SL-6, with the system's figures and evidence | The service manager. The agent works out no service credit and sends nothing |

The desk sends the agent one message: the instruction for the kind, then the case. The instruction opens with the request the agent's own tests use ("Prepare the quote for the requirement named in the case below", "Prepare the response to the tender named in the case below", "Prepare the service level report of the contract and the month named in the case below"). The case names the record by its id, and a service report names its month. The agent reads the requirement, the tender, the contract and the month itself from the operator's business system.

Each of the three agents is a workflow of fixed steps. Whether the desk's call can start a published workflow by its id is not yet proved for this pack (see [`../../BUILD-PLAN.md`](../../BUILD-PLAN.md), "The desks"): until it is, this desk is tested against the stand-in only.

## What the person sees

- **A queue of business cases**, in the order the work is due: the service reports of October 2026, due by 30 Nov 2026, then the tenders by their closing day, then the quotes as they arrived. Each line has the case title, a line of when it is due or arrived, and the kind. A report with a target missed carries a red chip, "Target missed"; a quote with a discount asked, a quote the price rules do not cover, a report with an outage the terms do not settle and a tender with questions without a source carry an amber chip.
- **The case beside the draft.** The desk's account of the case is on one side: for a quote, the customer's text and the keyed lines; for a tender, the questions; for a report, the contract and the month's outages. The agent's draft is on the other. On a phone the account is folded, so the draft comes first.
- **A quote as one row for each site line**, then one row for each thing asked for that is not a site line, each with what was asked, the serviceability and the system's monthly price with its working.
- **A tender response as one row for each question**, with its source, the system's sentence on whether the source is in date, and "no source" where nothing answers. **Each answer on a card of its own** under the rows, numbered as its question is.
- **A service level report as four rows for SL-1 to SL-4**, always in order, then one row for each outage of the month. Where an outage is excluded, the availability row holds both figures, the first measure and the measure with the exclusions.
- **The agent's summary**, folded above the rows, and **the agent's proposal**, one line.
- **The register** afterwards: who decided what, when, on which version of the draft, and with which agent.

### The marks

| Kind | Mark | Meaning | Shown as |
|---|---|---|---|
| Quote | confirmed | The serviceability record confirms the line and the system prices it | Quiet: grey, a tick |
| Quote | could not be confirmed | The inventory does not find the address | Amber, a question mark |
| Quote | speed above what the address takes | The address's top speed is below the speed asked | Red |
| Quote | not in the catalogue | The customer asks for something the price rules do not offer | Amber |
| Quote | for the pricing desk | A discount is asked for | Amber, with the words "a person decides" |
| Quote | rules silent | The price rules do not price what was asked | Amber, with the words "Rules silent: a person decides" |
| Quote, tender, report | disagree | Two records say different things. Both are shown and neither is chosen | Red, a not-equal sign |
| Tender | answered | An approved source in date answers the question | Quiet: grey, a tick |
| Tender | answered, source on its expiry day | Answered from a source whose expiry day is the operator date | Amber |
| Tender | source expired | The source that answers has expired; no answer is written | Red |
| Tender | close, not the same | A source shares the subject and does not answer | Amber |
| Tender | no source | Nothing answers the question | Amber, a question mark |
| Report | met | The target is met by the system's measure | Quiet: grey, a tick |
| Report | missed | The target is not met | Red |
| Report | not yet due | The report's day has not passed | Quiet: grey, a dash |
| Report | cannot be told | The system cannot measure it | Amber, a question mark |
| Report | counts | The outage counts under SL-1 and SL-2 | Quiet: grey, a dash |
| Report | excluded | A term and a record both leave the outage out | Quiet: grey, a dash |
| Report | terms silent | No term speaks of the cause the notes record | Amber, with the words "Terms silent: a person decides" |

A mark that is not a failure is never red, and no mark is green. No mark is a decision. A mark is the agent's reading, for a person.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Quote | Send to pricing | That the quote goes to the pricing desk. It makes no quote and sends nothing to the customer |
| Quote | Ask the customer | What the account manager asks the customer, one item to a line. The case waits. When the customer has answered, the person adds it and the agent prepares the quote again |
| Tender | Accept the answers | The bid manager's decision that the answers stand, with a line on what was checked. It submits nothing |
| Tender | No bid | Why the operator does not bid |
| Service report | Send the report | That the report, as drafted or as edited, is approved to be sent. The report as approved can be downloaded |
| Every kind | Send back to the agent | A note that the agent sees. The agent drafts again |

**A decision on this desk is a record and nothing more.** It makes no quote, submits no tender, sends no report and grants no credit. "Send to pricing" does not call the business system's `approve_quote`, "Accept the answers" does not call `submit_tender_response`, and "Send the report" does not call `send_service_level_report`: the desk calls no change operation of the operator in this pack. The account manager, the pricing desk, the bid manager and the service manager record their own decisions in the business system. In the Service Level Report workflow, the sending waits for the service manager's approval at its own Approve step. The person who entered a case cannot decide it.

A button is marked "Agent's proposal" where the proposal is a step this desk has. "for the account manager and the pricing desk, complete" and the two proposals "for the pricing desk, ..." mark Send to pricing. "for the account manager, with points that could not be confirmed" marks Ask the customer. "for the bid manager, every question has a source" marks Accept the answers. "for the service manager to check and send" marks Send the report. The other proposals mark no button: the person decides what follows.

The server refuses a decision the kind does not offer.

### A short reply

Each agent has replies that are only two sentences, with no table and no proposal: a requirement, a tender or a contract the system does not hold, and, for a report, a month that is not over. The desk shows such a reply as plain text in the place of the rows. No count of marks and no proposal are shown.

## The eighteen demo cases

In the order of the queue.

| Case | Kind | What the agent should find |
|---|---|---|
| CTR-4801, October 2026 | Service report | OUT-7802 excluded under SL-6 on the field technician's note at 10:40; SL-1 99.720 percent, then 99.933 percent, met; SL-3 missed (41 minutes). Proposal: a target was missed |
| CTR-4802, October 2026 | Service report | OUT-7803's notice came 8 days before, so it counts; OUT-7804 excluded under SL-5; SL-1 99.597 percent, then 99.731 percent, missed. Proposal: a target was missed |
| CTR-4803, October 2026 | Service report | Every target met; a first response of exactly 30 minutes meets SL-3. Proposal: to check and send |
| CTR-4804, October 2026 | Service report | A contractor's road works cut the cable: OUT-7806 terms silent; SL-1 99.888 percent, missed. Proposal: with an outage the terms do not settle |
| CTR-4805, October 2026 | Service report | Two notes of TT-6808 give different causes: OUT-7807 disagree; SL-1 99.843 percent, missed. Proposal: with an outage the terms do not settle |
| CTR-4899 | Service report | A short reply: the business system holds no such contract |
| CTR-4801, November 2026 | Service report | A short reply: the month is not over, and nothing is measured |
| TND-4701 | Tender | Nine rows: questions 1, 2 and 4 answered; 3 close, not the same (ANS-04); 5 source expired (CRT-02); 6 answered, source on its expiry day (ANS-07); 7 and 9 no source; 8 disagree (ANS-10 and ANS-11). Four answer cards. Proposal: with questions that have no usable source |
| TND-4702 | Tender | Four rows answered, four answer cards. Proposal: every question has a source |
| TND-4799 | Tender | A short reply: the business system holds no such tender |
| REQ-4601 | Quote | Three lines confirmed; USD 43,200.00, connection charges waived. Proposal: complete |
| REQ-4602 | Quote | Line 2 asks 1 Gbps where the top speed is 300 Mbps: speed above what the address takes; USD 14,360.00 for 1 of 2 lines |
| REQ-4603 | Quote | "Unit 4, Quarry Lane, Dunmere" is not found: could not be confirmed; USD 4,640.00 for 1 of 2 lines |
| REQ-4604 | Quote | "15 percent off, as discussed": a row for the pricing desk; the quote stays at USD 50,400.00. Proposal: a discount is asked for |
| REQ-4605 | Quote | Availability of 99.99 percent is asked: not in the catalogue, the two levels offered named |
| REQ-4606 | Quote | A term of 60 months: no factor and no total; rules silent. Proposal: the price rules do not cover it |
| REQ-4607 | Quote | Line 2 keyed at 100 Mbps, the text says 1 Gbps: disagree; priced as keyed |
| REQ-4699 | Quote | A short reply: the business system holds no such requirement |

Between them: cases that go straight through (REQ-4601, TND-4702, CTR-4803), cases that go back (REQ-4602, REQ-4603, REQ-4605, REQ-4607 to the customer), cases where the rules or the terms are silent (REQ-4606, CTR-4804), and cases the system does not hold (REQ-4699, TND-4799, CTR-4899). Every mark and every proposal of the three agents is in the queue.

## What the engine cannot do here

- **The queue order is set by hand.** The engine lists the newest case first, and sorts by a date only through its due-date setting. So the demo cases are written in `cases.json` last to first, and the queue opens in the order the work is due. A case that arrives later goes to the top.
- **A cell that holds only a hyphen in the second column reads as the table's rule line** (`lib/cases.js`, `parseGapTable`), and the row is lost. So the Site cell of a quote row that is not a site line holds the words "not a site line", in the agent's instructions, the workflow's code and this desk's instruction alike.
- **A kind's accepting decision is the filled button whenever the agent's proposal names no other step** (`app.js`, `leansApprove`). Only the service report has one, "Send the report", so on a report with a target missed or with an outage the terms do not settle, "Send the report" is still the filled button. The quote and the tender kinds have no accepting decision in the engine's sense: their buttons are outlined.
- **Only the accepting decision gives a document to download.** So "Send the report" gives the report as approved; "Send to pricing" and "Accept the answers" give none: the draft stays on the case.
- **A case whose text holds the words "THE QUESTION" is answered by the stand-in as a question**, not with the case's canned reply (`demo/fake-platform.js`). So a tender's questions stand under the heading "WHAT THE BUYER ASKS" in `cases.json`.
- **Send back to the agent is a link under the buttons**, not a button beside them.
- **Kinds that the desk does not know are taken at the form** and drafted with the plain instruction that says the kind is not recognised.

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e, which reads a table by its own header row). The tender's table has five columns with the mark in the fifth. The settings use `routing` with decisions, marks and row labels for each kind, `draft.sections` for the answer cards, `draft.markIcons`, `draft.tallyLabels`, `draft.summaryAboveRows`, `case.flags` and `case.foldOnPhone`.

An answer card needs a heading of its own in the settings. The settings name ten, "Answer 1" to "Answer 10". A tender with more questions shows the eleventh answer and later inside the tenth card.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/telecom/desks/business/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
QUOTE_AGENT_ID=<id of Enterprise Quote Preparation> \
TENDER_AGENT_ID=<id of Tender Response> \
SERVICE_REPORT_AGENT_ID=<id of Service Level Report> \
KATONIC_AGENT_ID=<any of the three, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

| Setting | What it does here |
|---|---|
| `DESK_CONFIG` | This folder's `desk.config.json` |
| `KATONIC_BASE_URL`, `KATONIC_API_KEY` | The platform's agent API, and a key with the Chat scope |
| `QUOTE_AGENT_ID` | The agent for cases of the kind Quote |
| `TENDER_AGENT_ID` | The same, for Tender |
| `SERVICE_REPORT_AGENT_ID` | The same, for Service report |
| `KATONIC_AGENT_ID` | The agent for a case whose kind is none of the three |
| `SEED_DEMO` | `true` loads the eighteen demo cases on the first start |
| `DATA_DIR` | A folder for the desk's records, so they outlive a restart |

The kind of a case is the value of its "Kind of work" field: `Quote`, `Tender` or `Service report`. Each folder's `instructions.md` and the matching `routing` instruction in `desk.config.json` ask for the same reply, and must be changed together.

## Without a platform

The engine's stand-in platform answers from this folder's `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (`REQ-4604 quote:`, `TND-4701 tender:`, `CTR-4801 report, October 2026:`). Each full reply is the reply the agent's workflow writes: it was produced by each folder's `workflow/step.py` against the invented operator started with the operator date 28 Nov 2026, with the right answers of the laptop tests, so every id, figure, date and sentence of the system in it is what the operator returns. Its Saved line says that the stand-in saved nothing. Start it with the same `DESK_CONFIG`:

```bash
DESK_CONFIG=../katonic-agent-catalog/telecom/desks/business/desk.config.json node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL` pointing at the stand-in and any value for the key and the agent ids.

## How a case reaches the desk

A member of the business desk enters it, or the operator's business system sends it to `POST /api/intake` with the intake token: when a requirement arrives, when a tender is registered, and each month when a contract's report is due. The system's own events carry an id, not the desk's fields, so a small adapter between the two is needed. It is not written here.

## How it was tested

On 1 December 2026 the desk was run against the stand-in on a clean clone of the engine's `main` at commit 4510e5e, by a script that starts the stand-in and the desk in one process and drives the desk's API: the eighteen demo cases seeded and drafted, each set against the business section of the invented operator's scenario list (the number of rows, each row's mark, the proposal, the chip, the answer cards, the short replies with no table and no proposal); which agent each kind used; that each kind's message names its record and is under 15,000 characters; every decision on a case it fits (send to pricing, ask the customer and then what the customer sent, accept the answers, no bid, send the report and its download, send back, on a full reply and on a short one); a decision of another kind refused by the server; a question to the agent; a case entered by hand, an invalid form, and a kind the desk does not know; and the register and its export. The first run passed 141 of 164 checks. Of the faults, three were in the settings and the folders and were mended: a quote row that is not a site line had a hyphen in its Site cell, which the engine reads as the table's rule line; a tender's case text held the words "THE QUESTION", which the stand-in takes for a question; and the test script's own expectations of the flags and of an unknown kind were wrong. The final run passed all 164 checks.

The desk was then looked at in a browser by the person who built it, and by nobody else yet: the queue and a service report at 1440 wide in the dark theme and in the light theme, a tender and a quote at 1440 wide, and the queue with a report at a phone width of 390, where the case's account is folded and the page does not scroll sideways. The engine's own browser test of every state, theme and contrast, as the other desks of this pack had, was not run.

Not yet done: a run against real agents on a platform. The three agents are not yet built on a cluster, and whether the desk can start a workflow by its id is not yet proved.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the three instructions |
| `cases.json` | The eighteen demo cases. The desk lists the newest case first, so the file is written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
