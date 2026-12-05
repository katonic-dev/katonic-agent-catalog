# Fraud desk

The settings folder that turns the Katonic case desk into a desk for a telecom operator's fraud work. Two kinds of case sit in one queue. A request to move a number to another SIM is set against the operator's identity procedure, one row for each step, for the member of staff who decides the swap. The scam reports of one period of seven days are classed and set against the blocking procedure, with a draft blocking request for each sender the procedure allows one for, for the fraud team. Each kind goes to its own agent. A person decides.

Larkstone Telecom (a simulated operator), its customers, its accounts, its lines, its SIM swap requests and its scam reports are simulated. Nothing here is a real person, a real request or a real decision.

**Nobody is accused anywhere on this desk.** A row says what the records show. A check of a SIM swap says where the request stands against each step. It does not say that a person is not who they say they are. A scam report that names the number of one of the operator's own lines says whose line the number is, and nothing on who placed a call or sent a message.

## The two kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| SIM swap | [SIM Swap Check](../../agents/sim-swap-check/README.md) | The request as it was received, with its documents | Sets the request against the identity procedure, ID-1 to ID-7: what the request, its documents, the account and the system's own comparisons and counts show, and whether what each step asks for is present | A member of staff. The fraud team looks first at a request the check sends to it |
| Scam reports | [Scam Report Triage](../../agents/scam-report-triage/README.md) | The reports of the period, as the customers made them | Classes each report from its wording, sets each sender against the blocking procedure with the system's counts, and drafts a blocking request for each sender the procedure allows one for | The fraud team |

The desk sends the agent one message: the instruction for the kind, then the case. The case holds the request the agent's workflow is sent: "Check SIM swap request SWP-1704 against the identity procedure." or "Prepare the scam report triage for the period to 28 Nov 2026." The workflow takes the request's id, or the last day of the period, from that message, and reads the request or the reports itself from the operator's fraud system.

The pack's third fraud agent, [Fraud Detection](../../agents/fraud-detection/README.md), is not a kind on this desk. It is not behind a desk: its workflow sends the night's draft referral list to the fraud team. Its reply is one list for the whole night, with a column of its own for the proposed step, and is not a case to decide one at a time.

## What the desk does not do

A decision on the desk records what a person decided, in the register. It does nothing in the operator's fraud system.

- **"Approve the swap" does not call the operator's `decide_sim_swap`.** Neither does "Refuse". The member of staff records the decision in the fraud system, and no SIM is changed from here.
- **"Submit the blocking request" does not call the operator's `submit_blocking_request`.** The fraud team submits each request in the fraud system. Nothing is blocked from here.
- "Ask the customer" sends nothing to the customer. The member of staff asks, and adds the answer to the case.

The desk calls no change operation of the operator in this pack.

## What the person sees

- **A queue of cases.** SIM swap requests come first, in the order they were received, each with the day and the time it was received. Then the scam reports. A request that the check sends to the fraud team carries an amber chip, "Fraud desk first", once its draft is in.
- **The case beside the draft.** The desk's account of the case is on one side: the request with its documents, or the reports of the period. The agent's draft is on the other. On a phone the account is folded, so the draft comes first.
- **A SIM swap check as one row for each step**, ID-1 to ID-7, always in the procedure's order. The step on a change of address or of contact number has one row for each change inside its days.
- **Scam reports as one row for each sender**, with the system's count, the category and what the blocking procedure says of it.
- **Each blocking request on a card of its own** under the rows: the sender, the category, the system's count and every report with its id, its date and its wording. A request has a box of its own when the text is edited.
- **The agent's summary**, folded above the rows.
- **The agent's proposal**, one line.
- **The register** afterwards: the case, its kind, the decision, who decided, when, and the reason or the note.

### The queue and the time a request has waited

A SIM swap is the desk's time-bound kind, and a person wants to see how long each request has waited. The engine cannot show that: the only count of time it can draw on a queue line is a due date, which it labels "Due" or "Overdue", and the identity procedure sets no term for deciding a swap. So the queue shows the day and the time each request was received, and the head of the case says "Received 27 Nov 2026 at 09:40".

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
| SIM swap | inside the limit | The network's look-up says the SIM changed within the 24 hours of the step | Red |
| Scam reports | request drafted | A blocking request for the sender is under the table. A draft: nothing is blocked | Quiet: grey, a dot, a thin edge |
| Scam reports | below the minimum | The sender does not reach the minimum, by the system's count | Quiet: grey, a dash |
| Scam reports | not a scam | Unwanted marketing from a real business. It goes to the marketing complaints route | Quiet: grey, a dash |
| Scam reports | own line | The reports name the number of one of the operator's own lines | Amber, an exclamation mark |
| Scam reports | shared wording | Single reports from several senders share a wording | Amber, an about-equal sign |
| Scam reports | worth a look | A sender whose wording is the same as another sender's, a sender of its own; or a sender whose reports fall in more than one category | Amber, an exclamation mark |
| Scam reports | categories silent | No category covers the report | Amber, a diamond, with the words "Categories silent: a person decides" |
| Scam reports | missing | The report holds no wording, so it cannot be classed | Amber, a question mark |

"Own line" is amber and never red: red would read as a finding about the line's holder, and the record says only whose line the number is. The words "a person decides" stand on both marks that say the rules are silent (procedure and categories). No mark is green, and no mark is a decision. A mark is the agent's reading, for a person.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| SIM swap | Approve the swap | The member of staff's decision to approve, with a line on what was checked |
| SIM swap | Refuse | The decision to refuse, with the reason: the step of the procedure, not a view of the person |
| SIM swap | Ask the customer | What the customer is asked for, one item to a line. The case waits. When the customer has answered, the person adds it and the agent checks again |
| Scam reports | Submit the blocking request | Which of the drafted requests are to be submitted, and what was checked |
| Scam reports | No action | The reason. The draft is set aside |
| Both | Send back | The reason, which the agent sees. The agent drafts again and the new version comes back |

Every decision takes a note, and no button is the filled one: approving a swap and submitting a blocking request are never one press. The server refuses a decision the kind does not offer. The person who entered a case by hand cannot decide it.

No button is marked "Agent's proposal". A proposal of a SIM swap check names the next step, such as "pass SWP-1704 to the fraud desk before any approval" or "look at SWP-1701-D1 before deciding SWP-1701, the check read the document from its text only": where every step is present, it names the documents the member of staff still looks at, and it never proposes to approve. The scam reports proposals name who the draft is for ("for the fraud desk to decide what is blocked"). None of them is a step of this desk.

Send back is offered on both kinds, as a link under the buttons, so that a draft the person does not accept can go back to the agent.

### A short reply

Where the fraud system holds no request with the id, the agent replies in two sentences, with no table and no proposal. The desk shows the reply as plain text in the place of the rows. A SIM swap has no decision for that, so the person removes the case from the desk with a reason ("Remove from the desk", in the menu of the case), and the register keeps the removal. Where the system holds no report for a period, the scam reports agent replies in the same way, and the person closes the case with no action.

## The eleven demo cases

In the order of the queue.

| Case | Kind | What the agent should find |
|---|---|---|
| SWP-1706, by phone, 09:40, a lost SIM | SIM swap | The service address and the contact number were changed 2 days and 1 day before: two ID-6 rows marked worth a look. The loss report's reference is on the request: ID-7 present. Proposal: pass SWP-1706 to the fraud desk before any approval, ID-6 finds a change on ACC-1136 inside its days |
| SWP-1701, in a shop, 10:15 | SIM swap | Everything the procedure asks for is present. Proposal: look at SWP-1701-D1 before deciding SWP-1701, the check read the document from its text only |
| SWP-1702, by phone, 11:05 | SIM swap | A water bill in place of a photo identity document, and no document number: ID-2 missing. Proposal: settle ID-2 before SWP-1702 is decided, it is marked missing |
| SWP-1705, in a shop, 11:30 | SIM swap | The SIM changed exactly 24 hours before, which the look-up gives as not within the limit: ID-5 present. Proposal: look at SWP-1705-D1 before deciding SWP-1705, the check read the document from its text only |
| SWP-1703, online, 12:40 | SIM swap | The date of birth on the request is not the one the account holds: ID-3 disagree, both shown, neither chosen. Proposal: settle ID-3 before SWP-1703 is decided, it is marked disagree |
| SWP-1707, in a shop, 14:20 | SIM swap | An old SIM change and an address change 61 days before, outside the days of ID-6. Proposal: look at SWP-1707-D1 before deciding SWP-1707, the check read the document from its text only |
| SWP-1708, in a shop, 15:00 | SIM swap | Asked by a person who holds a power of attorney and is not recorded on the account: ID-1 procedure silent, ID-2 and ID-3 disagree. Proposal: pass SWP-1708 to the fraud desk to decide, no step of the identity procedure covers it |
| SWP-1704, by phone, 16:10 | SIM swap | The SIM changed 20 hours before the request: ID-5 inside the limit. Proposal: pass SWP-1704 to the fraud desk before any approval, the SIM of LIN-1234 changed 20 hours before the request |
| SWP-1799 | SIM swap | A short reply: the system holds no such request |
| The period to 28 Nov 2026 | Scam reports | 34 reports from 12 senders, ten rows, every mark of the kind. Two blocking requests, for +999 555 0147 and MERIDIAPOST. BRINDLE-CO (marketing) and +999 555 3318 (the number of one of the operator's own lines, LIN-1310) reach the minimum and get none. A wording with a web address brings the set sentence on web addresses. Proposal: for the fraud desk to decide what is blocked |
| The period to 21 Nov 2026 | Scam reports | 4 reports from 4 senders, none at the minimum. Three are classed and below the minimum. SCM-1838, a call that rang once and stopped with no word of a call back, fits no category: categories silent. No request is drafted. Proposal: for the fraud desk, no sender reaches the minimum |

Between them: cases that go straight through (SWP-1701, the period to 28 Nov 2026), a case that goes back (any, with a reason; SWP-1703 goes back to the customer), cases where the rules are silent (SWP-1708, and one report in each period) and one the system does not hold (SWP-1799). Every mark and every proposal of the two agents is in the queue, apart from the mark worth a look for a sender whose reports fall in more than one category, which no period of the simulated operator holds.

## What the engine cannot do here

- **It cannot show how long a request has waited**, and it cannot sort the queue by a field (`app.js`, `dueOf` and the list of the queue). The queue shows the time each SIM swap request was received, and the demo cases are listed in order by hand.
- **It has no accepting decision for each kind.** Its one accepting decision is the filled button whenever the agent's proposal names no other step, also on a short reply (`app.js`, `leansApprove`). That would fill "Approve the swap" on a request the check sends to the fraud team. So no decision of this desk is an accepting one in the engine's sense: every button is outlined and takes a note, and no decision gives a document to download (`server.js`, where a decision is recorded).
- **It cannot hold a decision back by what the draft says.** "Approve the swap" is offered on a request marked "Fraud desk first", and "Submit the blocking request" is offered on a period with no drafted request. The chip, the proposal and the hint say what to do. The operator's own fraud system refuses an approval that must go to the fraud team first.
- **A kind cannot have a decision for a short reply only.** A SIM swap the system does not hold is removed from the desk, not closed with a decision.
- **Send back is a link under the buttons**, not a button beside them (`app.js`, the decision panel).
- **It sends a send-back note to the agent inside the message.** The scam reports workflow stops with its refusal when the message holds the word block, unblock, submit or suspend on its own, so a note that sends back a triage is written without those words ("the request for MERIDIA-POST" in place of "submit MERIDIA-POST"). The instruction and the cases of this desk hold none of them.
- **Its message has a limit of 15,000 characters** (`lib/cases.js`, `draftPrompt`). The period to 28 Nov 2026, with its 34 reports, comes to about 14,700. A period with many more reports would need a shorter account in the case, as the agent reads the reports itself.
- **It reads a row whose second cell starts with a dash as the table's rule line and drops it** (`lib/cases.js`, `parseGapTable`). No Step or Sender cell of these agents is ever a dash, so no row is lost here.
- **It keeps a record id and a date whole across line ends, and not a phone number or a web address** (`app.js`, `withIds`). On a narrow screen a number such as +999 555 4200 can break after +999, and an address at its hyphen.
- **Its register does not keep the agent's proposal**, so the register has no proposal column.
- Without `draft.rowLabels.citation` it breaks a row's text into columns at every id. The setting is given for that reason on the SIM swap kind too, where no row has such a line.

## Which engine it needs

It needs the settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at commit 4510e5e of its `main` or later, the change that reads a table by its own header row. The two tables here have five and six columns. The settings use `routing` with decisions, marks, mark hints and row labels for each kind, `draft.sections` for the blocking request cards, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.summaryAboveRows`, `case.flags`, `case.foldOnPhone`, `waitingStatuses` and the reply settings of `case`.

A blocking request card needs a heading of its own in the settings. The settings name six, "Blocking request 1" to "Blocking request 6". A period with more than six drafted requests shows the seventh and later inside the sixth card.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/telecom/desks/fraud/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
SIM_SWAP_AGENT_ID=<id of SIM Swap Check> \
SCAM_TRIAGE_AGENT_ID=<id of Scam Report Triage> \
KATONIC_AGENT_ID=<either of the two, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

| Setting | What it does here |
|---|---|
| `DESK_CONFIG` | This folder's `desk.config.json`. Without it the engine is the regulatory change desk |
| `KATONIC_BASE_URL`, `KATONIC_API_KEY` | The platform's agent API, and a key with the Chat scope |
| `SIM_SWAP_AGENT_ID` | The agent for cases of the kind SIM swap. If it is empty, drafting such a case fails and says which variable to set |
| `SCAM_TRIAGE_AGENT_ID` | The same, for Scam reports |
| `KATONIC_AGENT_ID` | The agent for a case whose kind is neither of the two. The desk asks it only to say that the kind is not recognised. `DESK_AGENT_ID` does the same and wins over it |
| `DESK_ENV_FILE` | A settings file to read in place of `.env`, for the platform address and key, when several desks share one |
| `SEED_DEMO` | `true` loads the eleven demo cases on the first start |
| `DATA_DIR` | A folder for the desk's records, so they outlive a restart |
| `DESK_LIBRARY_DIR` | Not used. This desk has no library: the agents read the operator's fraud system |

The kind of a case is the value of its "Kind of work" field, matched without regard to case: `SIM swap` or `Scam reports`.

Build the two agents from [`sim-swap-check`](../../agents/sim-swap-check/README.md) and [`scam-report-triage`](../../agents/scam-report-triage/README.md). Each folder's `instructions.md` and the matching `routing` instruction in `desk.config.json` ask for the same reply, and must be changed together.

## Without a platform

To try the desk without a Katonic cluster, use the engine's demo platform, `demo/fake-platform.js`. It answers from this folder's `demo-replies.json`, one canned reply for each demo case, keyed by a part of the case title (the id with its colon, or the period). Each full reply is the reply the agent's workflow writes, run against the simulated operator with the model's part played by the right answer of the fraud section of its [scenario list](../../../demo-operator/SCENARIOS.md), so every id, date, time, figure and sentence of the system in it is what the simulated operator returns when it is started with `OPERATOR_TODAY=2026-11-28`. The short reply for SWP-1799 is the two sentences the agent's instructions give for a request the system does not hold. Each full reply says that it is canned and that nothing was saved. Start it with the same `DESK_CONFIG`:

```bash
DESK_CONFIG=../katonic-agent-catalog/telecom/desks/fraud/desk.config.json node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL` pointing at the demo platform, any value for `KATONIC_API_KEY`, and any value for each of the three agent ids. The demo platform does not read them. It shows the screens and the marks. It is not an agent, and it reads nothing from the operator.

## How a case reaches the desk

A member of the fraud team or a member of staff enters it, or the operator's fraud system sends it to `POST /api/intake` with the intake token: when a SIM swap request is received, and when a period of scam reports closes. The fraud system's own events carry an id, not the desk's fields, so a small adapter between the two is needed. It is not part of this folder.

## Check it

With the demo cases loaded, a correct desk shows:

- the eleven cases in the order of the queue, each with the rows, marks, blocking request cards, chip and proposal given in the table of demo cases above;
- for each kind, the agent and the instruction that kind names, and a message that holds the workflow's request with the request's id or the period's last day;
- every decision on a case it fits, the short reply removed from the desk, and a refusal from the server for a decision the kind does not offer;
- the register and its export, filters and search, and a case of each kind entered by hand;
- the same screens in light and in dark, and at phone width.

Against real agents, each case should give what the "What the agent should find" column says, when the simulated operator is started with `OPERATOR_TODAY=2026-11-28`.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the two instructions |
| `cases.json` | The eleven demo cases. The desk lists the newest case first, so the file is written last to first |
| `demo-replies.json` | The demo platform's canned reply for each demo case, and a plain default for any other case |
