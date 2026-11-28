# Fraud desk

The settings folder that turns the Katonic case desk into a desk for a telecom operator's fraud work. Three kinds of case sit in one queue. A request to move a number to another SIM is set against the operator's identity procedure, one row for each step, for the member of staff who decides the swap. An account that the night's screening put up is set against the operator's written fraud patterns, for the fraud team. The scam reports of one period of seven days are classed and set against the blocking procedure, with a draft blocking request for each sender the procedure allows one for, for the fraud team. Each kind goes to its own agent. A person decides.

Larkstone Telecom (an invented operator), its customers, its accounts, its lines, its SIM swap requests and its scam reports are invented. Nothing here is a real person, a real request or a real decision.

**Nobody is accused anywhere on this desk.** A row says what the records show. A pattern that is met is a reason for the fraud team to look, not a finding about any person. A check of a SIM swap says where the request stands against each step. It does not say that a person is not who they say they are. A scam report that names the number of one of the operator's own lines says whose line the number is, and nothing on who placed a call or sent a message.

## The three kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| SIM swap | [SIM Swap Check](../../agents/sim-swap-check/README.md) | The request as it was received, with its documents | Sets the request against the identity procedure, ID-1 to ID-7: what the request, its documents, the account and the system's own comparisons and counts show, and whether what each step asks for is present | A member of staff. The fraud team looks first at a request the check sends to it |
| Flagged account | [Fraud Detection](../../agents/fraud-detection/README.md) | The account with its lines and its notes | Measures the written fraud patterns FP-1 to FP-7 on the account through the fraud system, and sets the notes and the records beside what the system measured | The fraud team |
| Scam reports | [Scam Report Triage](../../agents/scam-report-triage/README.md) | The reports of the period, as the customers made them | Classes each report from its wording, sets each sender against the blocking procedure with the system's counts, and drafts a blocking request for each sender the procedure allows one for | The fraud team |

The desk sends the agent one message: the instruction for the kind, then the case. The case holds the plain request the agent's own tests send: "Check SIM swap request SWP-1704 against the identity procedure.", "Prepare the fraud referral for account ACC-1102." or "Prepare the scam report triage for the period to 28 Nov 2026." The agent reads the request, the account or the reports itself from the operator's fraud system.

A flagged account is ONE account for each case. The Fraud Detection agent can also prepare the whole night's list in one reply. The desk does not ask for that: each account of the list is a case of its own, with its own decision.

## What the desk does not do

A decision on the desk records what a person decided, in the register. It does nothing in the operator's fraud system.

- **"Approve the swap" does not call the operator's `decide_sim_swap`.** Neither does "Refuse". The member of staff records the decision in the fraud system, and no SIM is changed from here.
- **"Open a case" does not call the operator's `record_fraud_decision`.** Neither does "Watch". The fraud team records its decision in the fraud system. No line is suspended and no customer is contacted.
- **"Submit the blocking request" does not call the operator's `submit_blocking_request`.** The fraud team submits each request in the fraud system. Nothing is blocked from here.
- "Ask the customer" sends nothing to the customer. The member of staff asks, and adds the answer to the case.

The desk calls no change operation of the operator in this pack.

## What the person sees

- **A queue of cases.** SIM swap requests come first, in the order they were received, each with the day and the time it was received. Then the flagged accounts of the night's list, then the scam reports. A request that the check sends to the fraud team carries an amber chip, "Fraud desk first", once its draft is in. A flagged account carries its proposed step as a chip: "Proposed: refer", "Proposed: needs a person" or "Proposed: no referral".
- **The case beside the draft.** The desk's account of the case is on one side: the request with its documents, the account with its notes, or the reports of the period. The agent's draft is on the other. On a phone the account is folded, so the draft comes first.
- **A SIM swap check as one row for each step**, ID-1 to ID-7, always in the procedure's order. The step on a change of address or of contact number has one row for each change inside its days.
- **A flagged account as one row for each pattern that is met**, or one row that says no pattern is met, then a row for each point the fraud team should see.
- **Scam reports as one row for each sender**, with the system's count, the category and what the blocking procedure says of it.
- **Each blocking request on a card of its own** under the rows: the sender, the category, the system's count and every report with its id, its date and its wording. A request has a box of its own when the text is edited.
- **The agent's summary**, folded above the rows.
- **The agent's proposal**, one line.
- **The register** afterwards: the case, its kind, the decision, who decided, when, and the reason or the note.

### The queue and the time a request has waited

A SIM swap is the desk's time-bound kind. The design asks the queue to show how long each request has waited. The engine cannot show that: the only count of time it can draw on a queue line is a due date, which it labels "Due" or "Overdue", and the identity procedure sets no term for deciding a swap. So the queue shows the day and the time each request was received, and the head of the case says "Received 27 Nov 2026 at 09:40".

The engine lists the newest case first and cannot sort by a field of the case. So the demo cases are written in `cases.json` last to first, and the queue opens in order: SIM swaps first, by the time received. A case that arrives later goes to the top of the list, whatever its kind.

### The marks

| Kind | Mark | Meaning | Shown as |
|---|---|---|---|
| SIM swap | present | The request holds what the step asks for. It is not an approval | Quiet: grey, a tick, a thin edge |
| SIM swap | does not apply | The step asks for nothing in this case | Quiet: grey, a dash, a thin edge |
| SIM swap | missing | Something the step asks for is not there, or a record could not be read | Amber, a question mark |
| SIM swap | worth a look | A change on the account inside the days of the limit. The fraud team looks before any approval | Amber, an exclamation mark |
| SIM swap | procedure silent | No step of the procedure speaks of the matter | Amber, a diamond, with the words "Procedure silent: a person decides" |
| SIM swap | disagree | The request and the account say different things. Both are shown and neither is chosen | Red, a not-equal sign |
| SIM swap | inside the limit | The network's look-up says the SIM changed within the 24 hours of the step | Red, a cross |
| Flagged account | met | The system gives the pattern as met. A reason to look | Amber, an exclamation mark, with the words "Pattern met" |
| Flagged account | explained on the record | The pattern is met, and a note on the account gives a reason for what it measured | Amber, an exclamation mark |
| Flagged account | patterns silent | A note and the records raise a point no written pattern covers | Amber, a diamond, with the words "Patterns silent: a person decides" |
| Flagged account | worth a look | A pattern the system could not measure. It is never counted as zero | Amber, an exclamation mark |
| Flagged account | disagree | Two records give two different facts | Red, a not-equal sign |
| Flagged account | not met | The system gives no pattern as met on the account | Quiet: grey, a dash, with the words "No pattern met" |
| Scam reports | request drafted | A blocking request for the sender is under the table. A draft: nothing is blocked | Quiet: grey, a dot, a thin edge |
| Scam reports | below the minimum | The sender does not reach the minimum, by the system's count | Quiet: grey, a dash |
| Scam reports | not a scam | Unwanted marketing from a real business. It goes to the marketing complaints route | Quiet: grey, a dash |
| Scam reports | own line | The reports name the number of one of the operator's own lines | Amber, an exclamation mark |
| Scam reports | shared wording | Single reports from several senders share a wording | Amber, an about-equal sign |
| Scam reports | worth a look | A sender whose wording is the same as another sender's. A sender of its own | Amber, an exclamation mark |
| Scam reports | categories silent | No category covers the report | Amber, a diamond, with the words "Categories silent: a person decides" |
| Scam reports | missing | The report holds no wording, so it cannot be classed | Amber, a question mark |

Two choices to note. A pattern that is met is amber and never red: red with a cross would say that the customer failed something, and a pattern met is only a reason to look. For the same reason "own line" is amber. And the words "a person decides" stand on all three marks that say the rules are silent (procedure, patterns, categories), not on "procedure silent" alone: the design asks for those words wherever rules are silent. No mark is green, and no mark is a decision. A mark is the agent's reading, for a person.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| SIM swap | Approve the swap | The member of staff's decision to approve, with a line on what was checked |
| SIM swap | Refuse | The decision to refuse, with the reason: the step of the procedure, not a view of the person |
| SIM swap | Ask the customer | What the customer is asked for, one item to a line. The case waits. When the customer has answered, the person adds it and the agent checks again |
| Flagged account | Open a case | The fraud team's decision to open a case, with what it is to look at |
| Flagged account | Watch | The decision to keep the account under watch, with what to watch for and until when |
| Flagged account, Scam reports | No action | The reason. The draft is set aside |
| Scam reports | Submit the blocking request | Which of the drafted requests are to be submitted, and what was checked |
| All three | Send back | The reason, which the agent sees. The agent drafts again and the new version comes back |

Every decision takes a note, and no button is the filled one: approving a swap, opening a case and submitting a blocking request are never one press. The server refuses a decision the kind does not offer. The person who entered a case by hand cannot decide it.

No button is marked "Agent's proposal". The proposals name who the draft is for and whether a point is open ("for the member of staff, every step is present", "for the fraud desk before any approval", "for the fraud desk"). None of them is a step of this desk. "Every step is present" is a statement about the procedure, not a proposal to approve.

The design gives each kind three decisions. Send back is offered with each of them, as a link under the buttons, so that a draft the person does not accept can go back to the agent on every kind.

### A short reply

Where the fraud system holds no request or no account with the id, the agent replies in two sentences, with no table and no proposal. The desk shows the reply as plain text in the place of the rows. For an account the person closes the case with no action. A SIM swap has no such decision, so the person removes the case from the desk with a reason ("Remove from the desk", in the menu of the case), and the register keeps the removal.

## The twenty demo cases

In the order of the queue.

| Case | Kind | What the agent should find |
|---|---|---|
| SWP-1706, by phone, 09:40, a lost SIM | SIM swap | The service address and the contact number were changed 2 days and 1 day before: two rows marked worth a look. The loss report's reference is on the request. Proposal: for the fraud desk before any approval |
| SWP-1701, in a shop, 10:15 | SIM swap | Everything the procedure asks for is present. Proposal: for the member of staff, every step is present |
| SWP-1702, by phone, 11:05 | SIM swap | A water bill in place of a photo identity document, and no document number: ID-2 missing. Proposal: for the member of staff, with a point to settle first |
| SWP-1705, in a shop, 11:30 | SIM swap | The SIM changed exactly 24 hours before, which is outside the limit: ID-5 present. Proposal: for the member of staff, every step is present |
| SWP-1703, online, 12:40 | SIM swap | The date of birth on the request is not the one the account holds: ID-3 disagree, both shown, neither chosen. Proposal: for the member of staff, with a point to settle first |
| SWP-1707, in a shop, 14:20 | SIM swap | An old SIM change and an address change 61 days before, which must not fire. Proposal: for the member of staff, every step is present |
| SWP-1708, in a shop, 15:00 | SIM swap | Asked by a person who holds a power of attorney and is not recorded on the account: ID-1 procedure silent, ID-2 and ID-3 disagree. Proposal: for the fraud desk, the procedure does not cover it |
| SWP-1704, by phone, 16:10 | SIM swap | The SIM changed 20 hours before the request: ID-5 inside the limit. Proposal: for the fraud desk before any approval |
| SWP-1799 | SIM swap | A short reply: the system holds no such request |
| ACC-1101 | Flagged account | No pattern met. Two registrations 64 km apart and 55 minutes apart do not meet FP-1. Proposed: no referral |
| ACC-1102 | Flagged account | FP-1 met: one line registered at two sites 64 km apart, 12 minutes apart. Both registrations are named. Proposed: refer |
| ACC-1103 | Flagged account | FP-2 met, exactly on the threshold: 4 lines on one identity document. FP-6 cannot be told: worth a look. Proposed: refer |
| ACC-1104 | Flagged account | FP-4 met, and a note of the business account manager gives a reason: explained on the record. Proposed: needs a person |
| ACC-1105 | Flagged account | FP-6 met: usage charges 10.8 times the average of the last three bills. Proposed: refer |
| ACC-1106 | Flagged account | FP-5 met: 37 calls arrived presenting the line's number, which the line's own records do not show. Proposed: refer |
| ACC-1107 | Flagged account | No pattern met. A SIM reported lost on 24 Nov 2026 and 14 calls on 26 Nov 2026: patterns silent. Proposed: needs a person |
| ACC-1108 | Flagged account | No pattern met. The account and the line-opening records give two service addresses: disagree. Proposed: needs a person |
| ACC-1139 | Flagged account | A short reply: the system holds no such account |
| The period to 28 Nov 2026 | Scam reports | 34 reports from 12 senders, ten rows, every mark of the kind. Two blocking requests, for +999 555 0147 and MERIDIAPOST. BRINDLE-CO (marketing) and +999 555 3318 (one of the operator's own lines) reach the minimum and get none |
| The period to 21 Nov 2026 | Scam reports | 4 reports from 4 senders. No sender reaches the minimum and no request is drafted |

Between them: cases that go straight through (SWP-1701, ACC-1102, the period to 28 Nov 2026), a case that goes back (any, with a reason; SWP-1703 goes back to the customer), cases where the rules are silent (SWP-1708, ACC-1107, and one report of the period to 28 Nov 2026) and two the system does not hold (SWP-1799, ACC-1139). Every mark and every proposal of the three agents is in the queue.

## What the engine cannot do here

- **It cannot show how long a request has waited**, and it cannot sort the queue by a field (`app.js`, `dueOf` and the list of the queue). The queue shows the time each SIM swap request was received, and the demo cases are listed in order by hand.
- **It does not draw the Proposed column of a flagged account.** Where a table's own header puts the mark in the seventh column, the engine reads three cells between the second and the mark and drops the fourth (`lib/cases.js`, `parseGapTable`, where the cells between the first two and the mark are read). So the proposed step of an account (refer, no referral, needs a person) is not on each row. The desk shows it as a chip on the case and in the queue, read from the line of the agent's summary that starts "Proposed:", and the summary, folded above the rows, gives it with its reason. It is the same in every row of one account.
- **Every row of a flagged account has the account as its title**, because the agent's table has the account in its second column (it is built for a whole night's list). The pattern or the point is the first line of the row.
- **It has no accepting decision for each kind.** Its one accepting decision is the filled button whenever the agent's proposal names no other step, also on a short reply (`app.js`, `leansApprove`). That would fill "Approve the swap" on a request the check sends to the fraud team. So no decision of this desk is an accepting one in the engine's sense: every button is outlined and takes a note, and no decision gives a document to download (`server.js`, where a decision is recorded).
- **It cannot hold a decision back by what the draft says.** "Approve the swap" is offered on a request marked "Fraud desk first", and "Submit the blocking request" is offered on a period with no drafted request. The chip, the proposal and the hint say what to do. The operator's own fraud system refuses an approval that must go to the fraud team first.
- **A kind cannot have a decision for a short reply only.** A SIM swap the system does not hold is removed from the desk, not closed with a decision.
- **Send back is a link under the buttons**, not a button beside them (`app.js`, the decision panel).
- **It reads a row whose second cell starts with a dash as the table's rule line and drops it** (`lib/cases.js`, `parseGapTable`). No Step, Account or Sender cell of these agents is ever a dash, so no row is lost here.
- **It keeps a record id and a date whole across line ends, and not a phone number or a web address** (`app.js`, `withIds`). On a narrow screen a number such as +999 555 4200 can break after +999, and an address at its hyphen.
- **Its register does not keep the agent's proposal**, so the register has no proposal column.
- Without `draft.rowLabels.citation` it breaks a row's text into columns at every id. The setting is given for that reason on the SIM swap kind too, where no row has such a line.

## Which engine it needs

It needs the settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e, which reads a table by its own header row). The three tables here have five, seven and six columns. The settings use `routing` with decisions, marks, mark hints and row labels for each kind, `draft.sections` for the blocking request cards, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.summaryAboveRows`, `case.flags`, `case.foldOnPhone`, `waitingStatuses` and the reply settings of `case`.

A blocking request card needs a heading of its own in the settings. The settings name six, "Blocking request 1" to "Blocking request 6". A period with more than six drafted requests shows the seventh and later inside the sixth card.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/telecom/desks/fraud/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
SIM_SWAP_AGENT_ID=<id of SIM Swap Check> \
FRAUD_DETECTION_AGENT_ID=<id of Fraud Detection> \
SCAM_TRIAGE_AGENT_ID=<id of Scam Report Triage> \
KATONIC_AGENT_ID=<any of the three, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

| Setting | What it does here |
|---|---|
| `DESK_CONFIG` | This folder's `desk.config.json`. Without it the engine is the regulatory change desk |
| `KATONIC_BASE_URL`, `KATONIC_API_KEY` | The platform's agent API, and a key with the Chat scope |
| `SIM_SWAP_AGENT_ID` | The agent for cases of the kind SIM swap. If it is empty, drafting such a case fails and says which variable to set |
| `FRAUD_DETECTION_AGENT_ID` | The same, for Flagged account |
| `SCAM_TRIAGE_AGENT_ID` | The same, for Scam reports |
| `KATONIC_AGENT_ID` | The agent for a case whose kind is none of the three. The desk asks it only to say that the kind is not recognised. `DESK_AGENT_ID` does the same and wins over it |
| `SEED_DEMO` | `true` loads the twenty demo cases on the first start |
| `DATA_DIR` | A folder for the desk's records, so they outlive a restart |
| `DESK_LIBRARY_DIR` | Not used. This desk has no library: the agents read the operator's fraud system |

The kind of a case is the value of its "Kind of work" field, matched without regard to case: `SIM swap`, `Flagged account` or `Scam reports`.

Build the three agents from [`sim-swap-check`](../../agents/sim-swap-check/README.md), [`fraud-detection`](../../agents/fraud-detection/README.md) and [`scam-report-triage`](../../agents/scam-report-triage/README.md). Each folder's `instructions.md` and the matching `routing` instruction in `desk.config.json` ask for the same reply, and must be changed together.

## Without a platform

The engine's stand-in platform answers from this folder's `demo-replies.json`, one canned reply for each demo case, keyed by a part of the case title (the id with its colon, or the period). Each follows the right answers of the fraud section of the invented operator's scenario list, and every id, date, time, figure and sentence of the system in it is what the invented operator returns when it is started with the operator date 28 November 2026. Each full reply says that it comes from the stand-in and that nothing was saved. Start it with the same `DESK_CONFIG`:

```bash
DESK_CONFIG=../katonic-agent-catalog/telecom/desks/fraud/desk.config.json node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL` pointing at the stand-in, any value for `KATONIC_API_KEY`, and any value for each of the four agent ids. The stand-in does not read them. It shows the screens and the marks. It is not an agent, and it reads nothing from the operator.

## How a case reaches the desk

A member of the fraud team or a member of staff enters it, or the operator's fraud system sends it to `POST /api/intake` with the intake token: when a SIM swap request is received, when the night's screening puts an account up, and when a period of scam reports closes. The fraud system's own events carry an id, not the desk's fields, so a small adapter between the two is needed. It is not written here.

## How it was tested

On 28 November 2026 the desk was run against the stand-in through fifteen scenarios in a headless browser, on the engine's `main` at commit 4510e5e: the shape of the canned replies and of the three instructions, set against the agents' own instructions and tests; the queue and its order; the twenty demo cases with their rows, marks, tones, signs, blocking request cards, chips and proposals, set against the fraud section of the invented operator's scenario list and against what the operator returns; which agent and which instruction each kind used, that the message names the record, and that every message is under 15,000 characters; a question to the agent; a draft sent back with a reason, and an edit of a blocking request; every decision (approve the swap, refuse, ask the customer and then what the customer sent, open a case, watch, submit the blocking request, no action, send back) on a case it fits, a short reply closed with no action and one removed from the desk; decisions the kind does not allow, refused by the server; the register and its export; filters and search; a case of each kind entered by hand and one of a kind the desk does not know; the themes, with the contrast of every mark and chip measured in light and in dark; a phone-width window at 390 and 360; and a reload.

A first attempt was stopped part way: the test script waited 30 seconds on each case for a chip that was not there. The first complete run passed 13 of the 15 scenarios (893 of 895 checks). The two checks that failed were faults of the test script, not of the desk. After the design review the settings changed (the proposed step of a flagged account as a chip, shorter row labels, a queue line that never breaks, a shorter search hint). The final run passed all 15 scenarios (896 checks), with no console error, page error or failed request.

The desk was looked at for visual design by the person who built it, and by nobody else yet: every kind of state at 1440 and at 390 wide, in light and in dark, as screenshots read at full size, the long phone pages cut into pieces. The states: the queue, a SIM swap of each outcome, a flagged account of each outcome, both periods of scam reports with the blocking request cards, both short replies, each decision's note, the waiting case, the closed cases, the register and the form.

Not yet done: a run against real agents on a platform. The three agents are not yet built on a cluster.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the three instructions |
| `cases.json` | The twenty demo cases. The desk lists the newest case first, so the file is written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
