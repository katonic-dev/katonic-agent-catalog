# Customer care desk

The settings folder that turns the Katonic case desk into a desk for a telecom operator's customer care team. Three kinds of case sit in one queue. A complaint is set against the operator's complaints code, with a draft of the final response, for the complaints officer. A disputed charge on a bill is set against the records and the operator's adjustment rules, for billing staff. A call or a chat that has ended gets a draft case note, for the care agent who took the contact. Each kind goes to its own agent. A person decides.

Larkstone Telecom (an invented operator in the invented country Meridia), its customers, its accounts, its lines, its complaints, its bills, its disputes, its contacts and its transcripts are invented. Nothing here is a real person, a real complaint, a real bill or a real decision.

## The three kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Complaint | [Complaint Handling](../../agents/complaint-handling/README.md) | The complaint with the customer's own words, the dates as the care system counts them and the contacts on the account | Says whether the record is a complaint under the complaints code, CC-1 to CC-9, and gives its category, the timeline with a source for every entry, where each date stands by the system's count, any clause that bears on it, the draft response and the entry for the complaints log | The complaints officer |
| Bill dispute | [Bill Dispute Investigation](../../agents/bill-dispute-investigation/README.md) | The dispute with the customer's own words, the bill line by line, the billing system's figures and the contacts on the account | Sets out point by point what the records show, eight rows that every investigation has and one for each adjustment rule, ADJ-1 to ADJ-8, that bears, and proposes an outcome under the rules. It says of no customer that what they say is untrue | Billing staff. The billing supervisor takes what the rules give to the supervisor |
| Contact note | [Contact Summary](../../agents/contact-summary/README.md) | The contact with its transcript, turn by turn, and the notes already on the case | Writes the draft case note: why the customer made contact, what was agreed and what is still to do, each with the turn it rests on | The care agent who took the contact |

The desk sends the agent one message: the instruction for the kind, then the case. The case holds the plain request the agent's own tests send, with the id: "Prepare the draft response to complaint CMP-1501.", "Investigate bill dispute DSP-4201." or "Prepare the case note of transcript TRN-1401." The agent reads the complaint and the complaints code from the operator's care system, the dispute and the adjustment rules from its billing system, or the transcript from its customer system, itself.

## What the desk does not do

A decision on the desk records what a person decided, in the register. It does nothing in the operator's care system, billing system or customer system.

- **"Send the response" does not call the operator's `send_complaint_response`.** It records the complaints officer's decision that the response, as the officer completed it, is to be sent. The officer sends it from the care system. No letter leaves the desk.
- **"Save the note to the case" does not call the operator's `save_case_note_to_case`.** Neither does "Correct and save". Each records that the care agent confirms the note. The care agent saves it to the case in the customer system.
- **"Credit in full", "Credit in part" and "No credit" do not call the operator's `record_dispute_outcome`.** Each records billing staff's decision. The desk credits nothing, changes no bill and tells the customer nothing: billing staff record the outcome in the billing system, with the rule it rests on, and tell the customer in writing. The billing system itself refuses a credit on a charge that is out of time from anyone but the billing supervisor. The desk does not check that.
- "Ask the customer" sends nothing to the customer. Billing staff ask, and add the answer to the case.
- **The desk offers no remedy and promises nothing to a customer.** It has no decision that gives a refund, a credit, a waiver or an amount, and it does not call `record_complaint_remedy`. The draft response leaves every decision as a line for the complaints officer to complete. A promise a care agent made in a contact is recorded as said and is not confirmed by saving the note: whether it stands is for the care team's lead.
- "Pass to the ombudsman's contact" sends nothing to anyone. It records that the complaint goes to the operator's contact for the ombudsman, in the regulatory affairs team.

The desk calls no change operation of the operator in this pack.

## What the person sees

- **A queue of cases.** Complaints come first, in the order of the date the final response is due, with that date on each line ("Due 13 Dec 2026"). The bill disputes follow, each with the day it was opened ("Opened 24 Nov 2026"). The contact notes come last, in the order the contacts ended, with the day and the time on each line. Once its draft is in, a case can carry one chip: "Due today" where the final response is due on the system's date, "Acknowledgement late" or "Response late" where the system says so, "Senior officer" for a complaint the agent proposes for the senior complaints officer, "Supervisor" for a dispute the agent proposes for the billing supervisor, "Rules silent" for a dispute no adjustment rule covers, "Goodwill open" where the goodwill rule is open, and "Point to settle" for a case note with a point the care agent must settle first.
- **The case beside the draft.** The complaint with the customer's words, the dispute with its bill, or the contact with its transcript, is on one side. The agent's draft is on the other. On a phone the case is folded, so the draft comes first.
- **A complaint as one row for each finding**: the category, each entry of the timeline with its date as the title of the row, the three dates of the code (acknowledgement, final response, ombudsman) with the system's sentence in full, and then any clause that applies, any point the code is silent on and any point where the customer's account and a record disagree.
- **The draft response on a card of its own** under the table, and the entry for the complaints log on a second card. The card of the response says that it is not sent. Each has a box of its own when the text is edited, so the complaints officer completes the lines the draft leaves open.
- **A bill dispute as eight rows that are always there**, in one order: what the customer says, the usage, the tariff or rating rule, any second billing, the earlier bills, the contacts, the age of the charge and the amount against the limit. Then one row for each adjustment rule that bears, with the rule's own words. The last two of the eight give the billing system's sentence in full.
- **A contact note as one row for each point**: why the customer made contact, what was agreed, what is still to do, and any further finding, each with its turn.
- **The case note on a card of its own** under the table, in its three parts.
- **The agent's summary**, folded above the rows.
- **The agent's proposal**, one line.
- **The register** afterwards: the case, its kind, the decision, who decided, when, and the reason or the note.

### The queue

The design asks for complaints in the order of the date the final response is due, as the care system gives it. The engine lists the newest case first and cannot sort by a field of the case. Its one sort by date is its own due date, which it works out itself from a date of receipt and the real clock, and labels "Due" or "Overdue": that would count the days a second time, beside the care system, and would call CMP-1503 overdue the day after the operator date. So the due date on each queue line is the last day the care system gives, and the demo cases are listed in order by hand in `cases.json`: complaints by that last day, earliest first, then the complaint whose final response was already given and the one the system does not hold; then the bill disputes, by the day each was opened and then by id (all six were opened on 24 Nov 2026); then the contact notes by the time the contact ended, earliest first. The design names an order for complaints only. The disputes stand before the contact notes because a dispute waits for a decision about money, and a draft note waits only for the care agent who took the contact. A case that arrives later goes to the top of the list, whatever its due date.

### The marks

| Kind | Mark | Meaning | Shown as |
|---|---|---|---|
| Complaint | recorded | A record gives the fact: the category as read, an entry of the timeline, the first day for the ombudsman | Quiet: grey, a dot, a thin edge |
| Complaint | in time | The acknowledgement or the final response was given in time, by the system's status | Quiet: grey, a tick, a thin edge |
| Complaint | not yet due | The last day has not come. Nothing is late | Quiet: grey, a dash, a thin edge |
| Complaint | due today | The last day is the system's date of today. It is due and it is not late | Amber, an exclamation mark |
| Complaint | late | The last day has passed, by the system's count | Red, a cross |
| Complaint | applies | The clause on a medical or safety device bears on the complaint, by the customer's own words | Amber, an exclamation mark |
| Complaint | disagree | The customer's account and a record say different things. Both are shown and neither is chosen | Red, a not-equal sign |
| Complaint | missing | Something the response needs is not held, such as a contact the customer speaks of | Amber, a question mark |
| Complaint | code silent | No clause of the complaints code covers what the customer asks | Amber, a diamond, with the words "Code silent: a person decides" |
| Complaint | not a complaint | The record is a question, or a report of a fault with no dissatisfaction expressed | Quiet: grey, a dash, a thin edge |
| Bill dispute | supports the charge | What the records show on the point is in line with the charge, or gives nothing against it | Quiet: grey, a dot, a thin edge |
| Bill dispute | does not support the charge | What the records show on the point goes against the charge | Amber, an exclamation mark |
| Bill dispute | in time | The charge is disputed inside the days the rules allow, by the system's count | Quiet: grey, a tick, a thin edge |
| Bill dispute | out of time | The charge is older than the rules allow, by the system's count | Red, a cross |
| Bill dispute | within the limit | The disputed amount is within the credit limit, by the system's figure. Exactly on the limit is within it | Quiet: grey, a tick, a thin edge |
| Bill dispute | over the limit | The disputed amount is over the credit limit. A larger credit goes to the billing supervisor | Amber, an exclamation mark |
| Bill dispute | disagree | What the customer says and a record say different things. Both are shown and neither is chosen | Red, a not-equal sign |
| Bill dispute | worth a look | A point a person should read: an earlier contact about the same charge, a goodwill rule that is open | Amber, an exclamation mark |
| Bill dispute | missing | A record that is needed is not held | Amber, a question mark |
| Bill dispute | rules silent | No adjustment rule covers the point | Amber, a diamond, with the words "Rules silent: a person decides" |
| Contact note | reason | Why the customer made contact | Quiet: grey, a dot, a thin edge |
| Contact note | agreed | Something both sides agreed, by the turns | Quiet: grey, a dot, a thin edge |
| Contact note | to do | Something one side said it will do after the contact | Quiet: grey, a dot, a thin edge |
| Contact note | nothing | The point has nothing. The row says so and names no turn | Quiet: grey, a dash, a thin edge |
| Contact note | worth a look | The care agent promised money, a credit, a refund, a waiver or an exception. It is recorded as said | Amber, an exclamation mark |
| Contact note | unclear | A value the point turns on could not be made out at that turn | Amber, a question mark |
| Contact note | not agreed | Something was asked for or promised, and what it needs, such as a time, was not agreed | Amber, a question mark |
| Contact note | disagree | The transcript and the case say different things. Both are shown and neither is chosen | Red, a not-equal sign |

The tones follow the design: a mark that says a rule is met or a thing is recorded is quiet, a point for a person is amber, and disagree and late are red. These choices were made here, where the design names no tone or leaves it open.

- **Due today is amber.** It is not late, so it is not red. It is not quiet either: the response must go on that day.
- **Applies is amber.** The clause on a safety device is not a failure. It is the reason the complaint goes to the senior complaints officer on the day received.
- **Not yet due and not a complaint are quiet.** Neither is a failure and neither is a pass. A record that is not a complaint goes to the care team, and that is the proposal, not the mark.
- **Agreed is quiet with a dot, not a tick.** It says that both sides agreed in the turns. It does not say that what was agreed is allowed.
- **To do is quiet.** It records what one side said it will do. It is not a point for the care agent to settle.
- **Nothing is quiet with a dash.** A point with nothing is a plain fact of the contact.
- **Does not support the charge is amber, not red.** A row against the charge is not a failure of the customer or of the case. It is the row billing staff must read before they credit anything. Red on this desk means a time limit that was missed or two accounts that differ. A dispute that goes straight through to a credit in full (DSP-4202) has four such rows, and in red it would look like the worst case in the queue.
- **Out of time is red.** It is a time limit missed by the system's own count, as late is for a complaint, and it sends the dispute to the billing supervisor.
- **Disagree is red for a dispute too**, as for the other two kinds: one mark has one tone on the desk. The row chooses neither account and says nothing against the customer.
- **Over the limit is amber.** It is no failure. It says who decides.
- **Supports the charge is quiet with a dot, not a tick.** It says what the records show on one point. It is no decision that the charge stands.

No mark is green, and no mark is a decision. A mark is the agent's reading, for a person.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Complaint | Send the response | The complaints officer's decision that the response, as completed, is to be sent, with what was decided on each point |
| Complaint | Pass to the ombudsman's contact | Why the complaint is passed, with the outside body and its reference where the record gives them |
| Bill dispute | Credit in full | Billing staff's decision to credit the disputed charge in full, with the rule it rests on and what was checked |
| Bill dispute | Credit in part | The decision to credit part of the charge: which part, the rule and why |
| Bill dispute | No credit | The decision that no credit is given, with the rule and why: what the records show, not a view of the customer |
| Bill dispute | Ask the customer | What the customer is asked for, one item to a line. The case waits. When the customer has answered, the person adds it and the agent investigates again |
| Contact note | Save the note to the case | The care agent confirms the note as drafted. The confirmed note can be downloaded |
| Contact note | Correct and save | The care agent confirms the note as corrected, with what was corrected or settled |
| Contact note | Discard | The reason. The draft is set aside and no note goes to the case |
| All three | Send back | The reason, which the agent sees. The agent drafts again and the new version comes back |

"Send the response" always takes a note and is never the filled button. The draft response leaves a line open under each point and one for what the operator will do, so a response is never sent as drafted and never in one press: the complaints officer completes it with "Edit the text" first.

Every decision of a bill dispute takes a note, and none is the filled button: a credit is never given in one press, and the note holds the rule the outcome rests on, as the adjustment rules ask.

"Save the note to the case" is the filled button on a case note with nothing to settle, and takes one press. Where the agent names a point to settle, "Correct and save" carries the mark "Agent's proposal" and no button is filled.

A button is marked "Agent's proposal" where the proposal is a step this desk has. "for the complaints officer to check and send" marks Send the response. "for the care agent to read and confirm" marks Save the note to the case. "for the care agent, with a point to settle before it is saved" marks Correct and save. "for billing staff, credit in full supported by the records" marks Credit in full, and "credit in part supported by the records" marks Credit in part. The other four proposals of a dispute mark no button: the supervisor's and the one where the rules are silent name who decides, and "not supported by the records" is left unmarked because the engine matches a proposal by its first words, and the same words open "not supported by the records, goodwill rule open", where No credit is not the only step. The other three proposals of a complaint mark no button: "for the senior complaints officer" and "for the complaints officer, with a point the code does not cover" name who decides, and "not a complaint, for the care team" is no step of this desk.

The server refuses a decision the kind does not offer. The person who entered a case by hand cannot decide it.

### A short reply

Four replies are only two sentences, with no table and no proposal. The desk shows such a reply as plain text in the place of the rows.

- A complaint that is with the ombudsman or the regulator (CMP-1505): the agent drafts nothing, and the person passes it to the ombudsman's contact.
- A transcript the customer system does not hold (TRN-1499): the person discards the draft, with the reason.
- A complaint the care system does not hold (CMP-1599): the complaint kind has no decision that fits, so the person removes the case from the desk with a reason ("Remove from the desk", in the menu of the case), and the register keeps the removal. The same holds for a record that is not a complaint (CMP-1506), once the care team has it.
- A dispute the billing system does not hold (DSP-4299): the person removes the case from the desk with a reason, in the same way.

## The twenty-three demo cases

In the order of the queue.

| Case | Kind | Queue line | What the agent should find |
|---|---|---|---|
| CMP-1503, length of the minimum term | Complaint | Due 28 Nov 2026 | Sales and contract. The final response is due on the operator date: marked due today, not late. Her account and the shop's note of 20 Oct 2026 disagree: both shown, neither chosen. Proposal: for the complaints officer to check and send |
| CMP-1502, dropped calls at home | Complaint | Due 13 Dec 2026 | Service quality. Acknowledged on the second working day, with Charter Day passed over: in time, never late. A fall alarm depends on the line: CC-8 applies. Proposal: for the senior complaints officer |
| CMP-1504, early termination fee | Complaint | Due 18 Dec 2026 | Customer service, second category billing. The acknowledgement is late by 5 working days. His account and the note of the call of 10 Nov 2026 disagree, and the transcript of the call would settle it. Proposal: for the complaints officer to check and send |
| CMP-1507, fibre fault and lost working time | Complaint | Due 24 Dec 2026 | Service quality. She asks for USD 200.00 for lost working time: code silent, the amount recorded as asked and none offered. Proposal: for the complaints officer, with a point the code does not cover |
| CMP-1501, charge for a Roam Pass | Complaint | Due 26 Dec 2026 | Billing. A plain case: the contact of 3 Nov 2026, then the complaint with the bill BIL-4121. Nothing late and no finding. Proposal: for the complaints officer to check and send |
| CMP-1506, fibre in Mill Lane | Complaint | Due 27 Dec 2026 | A question, not a complaint: one row and no response. Proposal: not a complaint, for the care team |
| CMP-1505, late payment fee | Complaint | Answered 16 Oct 2026 | A short reply: the complaint is with the Communications Ombudsman of Meridia since 9 Nov 2026, and nothing is drafted |
| CMP-1599 | Complaint | No due date held | A short reply: the care system holds no such complaint |
| DSP-4201, International calls, zone A | Bill dispute | Opened 24 Nov 2026 | The usage records show 8 calls, and their amount equals the line: ADJ-3 bears. What the customer says and the records disagree, and neither is chosen. Proposal: for billing staff, not supported by the records |
| DSP-4202, Data Boost 10 GB | Bill dispute | Opened 24 Nov 2026 | One purchase record, PUR-5203, billed on two lines: ADJ-1, credit in full of the second line, USD 8.00, within the limit. Proposal: for billing staff, credit in full supported by the records |
| DSP-4203, Roaming data, Velmora (zone 2) | Bill dispute | Opened 24 Nov 2026 | The Roam Pass was bought 19 hours 20 minutes after the usage began, so under ADJ-7 it does not cover it and ADJ-3 bears. ADJ-6 is open: worth a look. Proposal: for billing staff, not supported by the records, goodwill rule open |
| DSP-4204, Premium text messages | Bill dispute | Opened 24 Nov 2026 | 124 days after the bill date: out of time, 34 days over. An earlier contact about the same charge, CON-1381, is shown and not counted from. Proposal: for the billing supervisor, outside the time limit |
| DSP-4205, Early termination charge | Bill dispute | Opened 24 Nov 2026 | The line was ceased 16 days after its minimum term ended, so the tariff's own term does not allow the charge: ADJ-1. USD 50.00 is exactly on the limit, which is within it. Proposal: for billing staff, credit in full supported by the records |
| DSP-4206, Quizline weekly games, sold by Brindle Media | Bill dispute | Opened 24 Nov 2026 | Four lines of a third party's charge, USD 19.96, each with the seller's own record. No adjustment rule covers it: rows 2 to 6 and one more are rules silent. Proposal: for billing staff, the adjustment rules do not cover it |
| DSP-4299 | Bill dispute | No dispute held | A short reply: the billing system holds no such dispute |
| TRN-1406, crackling on calls | Contact note | 24 Nov 2026, 11:24 | Nothing agreed and nothing to do. The case is on LIN-1336 and the customer names the number of LIN-1337: disagree, neither chosen. Proposal: with a point to settle |
| TRN-1403, a late payment fee | Contact note | 25 Nov 2026, 15:38 | A credit was agreed, and its amount could not be made out at turn 8: unclear. No amount is written. Proposal: with a point to settle |
| TRN-1402, leaving early | Contact note | 26 Nov 2026, 10:18 | The care agent said the early termination fee of USD 50.00 will be waived: recorded as said, worth a look. Proposal: with a point to settle |
| TRN-1405, slow home fibre | Contact note | 26 Nov 2026, 19:48 | A call back was promised and no time was agreed: not agreed. No time is invented. Proposal: with a point to settle |
| TRN-1401, a home move | Contact note | 27 Nov 2026, 10:10 | A clean call: the move agreed for 12 Dec 2026, and two things to do. Proposal: for the care agent to read and confirm |
| TRN-1404, roaming and the billing address | Contact note | 27 Nov 2026, 13:23 | Two matters in one chat. The change of the billing address was agreed, and nothing was agreed on roaming. Proposal: for the care agent to read and confirm |
| TRN-1407, a shop's opening | Contact note | 28 Nov 2026, 09:30 | A question answered: three rows, nothing agreed and nothing to do, on no line. Proposal: for the care agent to read and confirm |
| TRN-1499 | Contact note | No contact held | A short reply: the customer system holds no such transcript |

Between them: cases that go straight through (CMP-1501, DSP-4202, TRN-1401), cases that go back (any, with a reason; DSP-4203 goes back to the customer, and TRN-1403 is corrected by the care agent), cases where the rules are silent (CMP-1507, DSP-4206), one with an outside body (CMP-1505) and three the systems do not hold (CMP-1599, DSP-4299, TRN-1499). Every mark of the three agents but "missing" and "over the limit" is in the queue, and every proposal but "credit in part supported by the records".

## What the engine cannot do here

- **It cannot sort the queue by a date in the case** (`app.js`, `dueOf` and the list of the queue). The demo cases are listed in order by hand, as "The queue" above says, the bill disputes too.
- **It marks a button as the agent's proposal by the first words of the proposal line** (`app.js`, `proposedDecision`). Two proposals of a dispute start with the same words, "not supported by the records", so neither marks a button.
- **It cannot hold a decision back by who is signed in or by what the draft says.** "Credit in full" is offered on a charge that is out of time (DSP-4204), which only the billing supervisor may credit, and on a dispute the system does not hold. The chip "Supervisor", the proposal and the hint say who decides.
- **It has one accepting decision for a kind, and that decision is the filled button whenever the agent's proposal names no other step, also on a short reply** (`app.js`, `leansApprove`). For a complaint that would fill "Send the response" on a record that is not a complaint and on a complaint that is with the ombudsman. So the complaint kind has no accepting decision in the engine's sense: "Send the response" is an outlined button that takes a note. For a contact note the gap stays: on the short reply for a transcript the system does not hold (TRN-1499), "Save the note to the case" is the filled button.
- **Only the accepting decision gives a document to download** (`server.js`, where a decision is recorded: the outcome the engine calls issued). So a confirmed case note can be downloaded, and a response to send and a corrected note cannot: each stays on the case, on its card.
- **A kind cannot have a decision for a short reply only**, and it cannot hold a decision back by what the draft says. "Send the response" is offered on a record that is not a complaint.
- **Send back is a link under the buttons**, not a button beside them (`app.js`, the decision panel).
- **It reads a row whose second cell starts with a dash as the table's rule line and drops it** (`lib/cases.js`, `parseGapTable`). No Point cell of these agents is ever a dash, so no row is lost. A dash in the Turn cell of a row of nothing is the fourth cell and is drawn.
- **It shows every mark of the kind in the count above the rows, also those with none** (`app.js`, `tally`). A complaint and a bill dispute have ten marks each, so the count is two lines long.
- **An edit is shown as rows and cards only after a decision.** After "Edit the text", "Show as a table" shows the version on file, not the edit (`app.js`, where the rows and the cards are read from the saved version).
- **It keeps a record id and a date whole across line ends, and not a phone number** (`app.js`, `withIds`). On a narrow screen a number such as +999 555 2277 can break after +999.
- **It does not keep a date whole in a short reply.** A reply with no table is drawn as plain text (`app.js`, where the draft is shown as prose), so "9 Nov 2026" can break after the 9.
- **Its register does not keep the agent's proposal**, so the register has no proposal column.
- Without `draft.rowLabels.citation` it breaks a row's text into columns at every id. The setting is given for that reason alone: no row has such a line.

## Which engine it needs

It needs the settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e, which reads a table by its own header row). All three tables here have five columns with the mark in the fifth, and an engine older than that shows them as text. The settings use `routing` with decisions, marks, mark hints and row labels for each kind, `draft.sections` for the response card, the log entry card and the case note card, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.summaryAboveRows`, `case.flags`, `case.foldOnPhone`, `waitingStatuses` with the reply settings of `case`, and `desk.documentLinkLabel`.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/telecom/desks/customer-care/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
COMPLAINT_AGENT_ID=<id of Complaint Handling> \
BILL_DISPUTE_AGENT_ID=<id of Bill Dispute Investigation> \
CONTACT_SUMMARY_AGENT_ID=<id of Contact Summary> \
KATONIC_AGENT_ID=<any of the three, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

| Setting | What it does here |
|---|---|
| `DESK_CONFIG` | This folder's `desk.config.json`. Without it the engine is the regulatory change desk |
| `KATONIC_BASE_URL`, `KATONIC_API_KEY` | The platform's agent API, and a key with the Chat scope |
| `COMPLAINT_AGENT_ID` | The agent for cases of the kind Complaint. If it is empty, drafting such a case fails and says which variable to set |
| `BILL_DISPUTE_AGENT_ID` | The same, for Bill dispute |
| `CONTACT_SUMMARY_AGENT_ID` | The same, for Contact note |
| `KATONIC_AGENT_ID` | The agent for a case whose kind is none of the three. The desk asks it only to say that the kind is not recognised. `DESK_AGENT_ID` does the same and wins over it |
| `SEED_DEMO` | `true` loads the twenty-three demo cases on the first start |
| `DATA_DIR` | A folder for the desk's records, so they outlive a restart |
| `DESK_LIBRARY_DIR` | Not used. This desk has no library: the agents read the operator's care system, billing system and customer system |

The kind of a case is the value of its "Kind of work" field, matched without regard to case: `Complaint`, `Bill dispute` or `Contact note`.

Build the three agents from [`complaint-handling`](../../agents/complaint-handling/README.md), [`bill-dispute-investigation`](../../agents/bill-dispute-investigation/README.md) and [`contact-summary`](../../agents/contact-summary/README.md). Each folder's `instructions.md` and the matching `routing` instruction in `desk.config.json` ask for the same reply, and must be changed together. In the log entry of a complaint, the lines "Acknowledgement:" and "Final response:" give the system's status first, then the last day. The chips "Due today", "Acknowledgement late" and "Response late" are read from those two lines.

## Without a platform

The engine's stand-in platform answers from this folder's `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (the id with its colon, for example `CMP-1504:`). Each follows the right answers of the care section, the part of the billing section on disputed charges and the contacts section of the invented operator's scenario list, and every id, date, time, figure and sentence of the system in it is what the invented operator returns when it is started with the operator date 28 November 2026. Each full reply says that it comes from the stand-in and that nothing was saved. Start it with the same `DESK_CONFIG`:

```bash
DESK_CONFIG=../katonic-agent-catalog/telecom/desks/customer-care/desk.config.json node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL` pointing at the stand-in, any value for `KATONIC_API_KEY`, and any value for each of the four agent ids. The stand-in does not read them. It shows the screens and the marks. It is not an agent, and it reads nothing from the operator.

## How a case reaches the desk

A member of the care team enters it, or the operator's systems send it to `POST /api/intake` with the intake token: the care system when a complaint is logged, the billing system when a bill dispute is opened, and the customer system when a call or a chat ends. Their own events carry an id, not the desk's fields, so a small adapter between the two is needed. It is not written here. The line shown in the queue for a complaint, the last day for the final response, is the care system's figure for the day the case arrived: the adapter sends it.

## How it was tested

On 29 November 2026 the desk was run against the stand-in through fifteen scenarios in a headless browser, on the engine's `main` at commit 4510e5e: the shape of the canned replies and of the three instructions, set against the agents' own instructions and tests; the queue and its order; the twenty-three demo cases with their rows, marks, tones, signs, cards, chips and proposals, set against the care section, the part of the billing section on disputed charges and the contacts section of the invented operator's scenario list, and against what the operator returns; which agent and which instruction each kind used, that the message names the record, and that every message is under 15,000 characters; a question to the agent; a draft sent back with a reason; a response completed by the complaints officer and a case note corrected by the care agent, each kept as a new version; every decision (send the response, pass to the ombudsman's contact, credit in full, credit in part, no credit, ask the customer and then what the customer sent, save the note to the case, correct and save, discard, send back) on a case it fits, the short replies, and cases removed from the desk; that no decision sent anything to the agent or the operator; decisions the kind does not allow, refused by the server; the register and its export; filters and search; a case of each kind entered by hand, an invalid form, and a kind the desk does not know; the themes, with the contrast of every mark and chip measured in light and in dark; a phone-width window at 390 and 360; and a reload.

The desk was built in two passes on that day. With the first two kinds, the first run passed 12 of the 15 scenarios (839 of 850 checks), and after the design review the final run passed all 15 (851 checks). The eleven checks that failed were faults of the test script. The settings changed after the review: a shorter line in the queue, so that it never breaks beside the chips, and shorter labels in the account of a contact. With Bill dispute added, the first run passed 14 of the 15 scenarios (1,213 of 1,216 checks): the three that failed were one fault of the test script, which read the words of the rule ADJ-3 as a verdict. The final run passed all 15 scenarios (1,216 checks), with no console error, page error or failed request.

The desk was looked at for visual design by the person who built it, and by nobody else yet: every kind of state at 1440 and at 390 wide, in light and in dark, as screenshots read at full size, the long phone pages cut into pieces. The states: the queue, a complaint of each outcome, a bill dispute of each outcome, a contact note of each outcome, the short replies, the response being completed, each decision's note, the case that waits for the customer, the closed cases, the register and the form.

Not yet done: a run against real agents on a platform. The three agents are not yet built on a cluster.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the three instructions |
| `cases.json` | The twenty-three demo cases. The desk lists the newest case first, so the file is written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
