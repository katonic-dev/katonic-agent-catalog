# Compliance desk

The settings folder that turns the Katonic case desk into a desk for a telecom operator's compliance team. Two kinds of case sit in one queue, by the date each is due. A return owed to the regulator is prepared item by item of its format, with every figure the compliance system worked out, for the compliance officer. A data subject request is set against the privacy procedure and the data map, with what is in scope, what concerns other people and what is kept by law, for the privacy officer. Each kind goes to its own agent. A person decides.

Larkstone Telecom (an invented operator), its regulator the Meridia Communications Authority, the Meridia Data Protection Office, its returns, its customers and their requests are invented. Nothing here is a real person, a real return or a real decision, and nothing is sent to any regulator or any person.

## The two kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Return | [Regulatory Return Preparation](../../agents/regulatory-return-preparation/README.md) | The return as the compliance system holds it: its title, the obligation, when it is due, the outage it reports | Fills each item of the format with the system's figure and its working, gives the records a person must look at, and lists what the records do not hold | The compliance officer |
| Data subject request | [Data Subject Request](../../agents/data-subject-request/README.md) | The request: who asks, the kind as logged, the request's own words, when the response is due, the identity check | Sets the request against PP-1 to PP-8 and DM-1 to DM-6: in scope, concerns other people, kept by law, or nothing assembled | The privacy officer |

The desk sends the agent one message: the instruction for the kind, then the case. The case holds the plain request the agent's own tests send: "Prepare the regulatory return RET-5501 for the compliance officer." or "Prepare the data subject request DSR-5604 for the privacy officer." Both agents are workflows of fixed steps: the workflow finds the one id in the message and reads the return or the request itself from the operator's compliance system. Neither instruction holds an id of its own, so the case's id is the only one the workflow finds. Whether the desk's call can start a published workflow is the open question of [`../../BUILD-PLAN.md`](../../BUILD-PLAN.md) ("The desks"); until it is proved, this desk is tested against the stand-in only.

## What the desk does not do

A decision on the desk records what a person decided, in the register. It does nothing in the operator's compliance system.

- **"Submit" does not call the operator's `submit_regulatory_return`.** The compliance officer records the submission in the compliance system, or approves it at the approval step of the return's workflow, which then records it. Nothing is sent to the regulator from here.
- **"Release" does not call `release_data_subject_response`, and "Erase" does not call `erase_customer_records`.** The privacy officer records each in the compliance system. Nothing is sent to a requester and nothing is erased from here.
- **"Refuse with a reason"** records the refusal. The desk writes to nobody.

The desk calls no change operation of the operator in this pack.

## What the person sees

- **A queue of cases in the order each is due**, as the compliance system gives it: the returns first (the report of OUT-7704 was due on 15 Aug 2026; the quarter's return is due on 29 Nov 2026), then the requests by the date each response is due (16 Dec 2026 to 27 Dec 2026), then the two cases the system does not hold. Each line shows "Due ..." in the system's words. A chip shows a case to see first: "Items to settle", "No report due", "Identity not confirmed", "Procedure silent" or "Point to settle", read from the agent's proposal.
- **A return as one row for each item of the format**, RF-1 to RF-9 or RF-11 to RF-17 in order, then a row for each record to look at; an outage that is not major as one row. Under the rows, "What the records do not hold".
- **A request as one row for each entry of the data map**, DM-1 to DM-6, with a row of its own for each group that concerns other people or is kept; a request whose identity is not confirmed as one row.
- **The agent's summary**, folded above the rows, and the proposal, one line.
- **The register** afterwards: the case, its kind, the decision, who decided, when, and the reason or the note.

### The queue and the date due

The design asks for the queue in the order of the date each case is due, as the system gives it. The engine can sort a queue by a due date it works out from a field (`due` in the settings), but it counts that date against the viewer's own clock and labels it "Due" or "Overdue" by that clock. The operator has a pinned date and no clock, so that label would say what the system does not. So `due` is not set: the demo cases are written in `cases.json` last to first, the queue opens in the order due, and each line shows the system's own words, for example "Due 29 Nov 2026". A case that arrives later goes to the top of the list, whatever its date.

### The marks

| Kind | Mark | Meaning | Shown as |
|---|---|---|---|
| Return | filled | The item is filled with the system's figure | Quiet: grey, a tick |
| Return | cannot be told | The records do not hold the item. Nothing is estimated | Amber, a question mark |
| Return | not stated | The record does not state it, such as a cause not yet recorded | Amber, a question mark |
| Return | disagree | Two records give two accounts: two figures for one item, or an outage recorded as unplanned and a note that says it was a planned test | Red, a not-equal sign |
| Return | for the officer | A record the compliance officer looks at before a figure stands | Amber, an exclamation mark |
| Return | format unclear | The format does not define its own term | Amber, a diamond, with the words "a person decides" |
| Return | not major | The outage is under the size of a major outage. No report is due | Quiet: grey, a dash |
| Data subject request | in scope | In scope for the release or the erasure asked for | Quiet: grey, a dot |
| Data subject request | concerns other people | Names or belongs to another person, taken out or left out | Amber, an exclamation mark |
| Data subject request | kept by law | Kept by the rule of the data map, with why and until when | Quiet: grey, a dot |
| Data subject request | identity not confirmed | Nothing is assembled until identity is confirmed | Amber, a question mark |
| Data subject request | procedure silent | No step of the procedure covers the request | Amber, a diamond, with the words "a person decides" |
| Data subject request | disagree | The request as logged and its own words ask for different things | Red, a not-equal sign |

No mark is green, and no mark is a decision. "Kept by law" is quiet: keeping a record is the rule, not a finding.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Return | Submit | The compliance officer's decision that the return is to be submitted, with what was checked and settled |
| Data subject request | Release | The privacy officer's decision that the response is to be released, with what is taken out or left out |
| Data subject request | Erase | The privacy officer's decision that the records in scope are to be erased, with what is kept |
| Data subject request | Refuse with a reason | The refusal, with the step of the procedure it rests on |
| Both | Send back | The reason, which the agent sees. The agent drafts again and the new version comes back |

Every decision takes a note, and no button is the filled one: no decision is the engine's approving one (`approve`, or an outcome `issued`). The server refuses a decision the kind does not offer: a return cannot be released, a request cannot be submitted. The person who entered a case by hand cannot decide it.

### A short reply

Where the compliance system holds no return or no request with the id, the agent replies in two sentences, with no table and no proposal. The desk shows the reply as plain text in the place of the rows. Neither kind has a decision for it, so the person removes the case from the desk with a reason ("Remove from the desk", in the menu of the case), and the register keeps the removal.

## The fourteen demo cases

In the order of the queue.

| Case | Kind | What the agent should find |
|---|---|---|
| RET-5505, report of OUT-7704, due 15 Aug 2026 at 10:00 | Return | Major by the figures (12,500 lines, 70 minutes). The record says unplanned and note 1 of TT-6741 says a failover test agreed with the change board: RF-17 disagree, and the summary puts the point first. Proposal: with items to settle first |
| RET-5504, report of OUT-7703, due 26 Nov 2026 at 09:00 | Return | 9,400 lines is under 10,000: one row, not major. Proposal: no report is due |
| RET-5503, report of OUT-7702, due 27 Nov 2026 at 13:00 | Return | Exactly 10,000 lines and exactly 60 minutes meet RF-11. No cause recorded: RF-15 not stated. Proposal: with items to settle first |
| RET-5502, report of OUT-7701, due 28 Nov 2026 at 02:10 | Return | A clean report, every item filled. Proposal: to check and submit |
| RET-5501, the quarter's return, due 29 Nov 2026 | Return | RF-5 disagree (612 and 598), RF-7 cannot be told, RF-8 format unclear, RF-9 and a row on OUT-7704 for the officer, both figures with and without its 36 tickets. Proposal: with items to settle first |
| DSR-5602, due 16 Dec 2026 | Data subject request | An erasure: the account and 3 orders in scope; 31 bills and 2,040 call records kept by law. Proposal: to approve the erasure, with records kept by law |
| DSR-5601, due 20 Dec 2026 | Data subject request | A clean request to see data. Six rows in scope. Proposal: to approve the release |
| DSR-5604, due 23 Dec 2026 | Data subject request | A family account: two lines other people use, 880 call records with the other number taken out, 1,930 left out, a note that names another person. No name is written. Proposal: to approve the release |
| DSR-5603, due 24 Dec 2026 | Data subject request | Not the account holder, no authority on file: identity not confirmed, nothing assembled |
| DSR-5606, due 25 Dec 2026 | Data subject request | 40 bills: 11 past retention to erase, 1 on the last day of its period still kept, 28 inside retention. Proposal: to approve the erasure, with records kept by law |
| DSR-5605, due 26 Dec 2026 | Data subject request | A daughter asks for her late father's data: procedure silent, the privacy officer decides |
| DSR-5607, due 27 Dec 2026 | Data subject request | Logged as a request to see data, written as a request to delete: every row disagree. Proposal: with a point that needs settling first |
| RET-5599 | Return | A short reply: the system holds no such return |
| DSR-5699 | Data subject request | A short reply: the system holds no such request |

Between them: cases that go straight through (RET-5502, DSR-5601), a case that goes back (any, with a reason), cases where the rules are silent or a person must settle a term (RET-5501 RF-8, DSR-5605), and two the system does not hold. Every mark and every proposal of the two agents is in the queue.

## What the engine cannot do here

- **It cannot show the date due by the operator's date** (see "The queue and the date due"). The queue shows the system's words, and the demo cases are listed in order by hand.
- **A kind cannot have a decision for a short reply only.** A return or a request the system does not hold is removed from the desk, not closed with a decision.
- **It has no accepting decision for each kind.** No button is filled, and every decision takes a note.
- **It cannot hold a decision back by what the draft says.** "Submit" is offered on a return whose draft has items to settle, and "Release" on a request whose identity is not confirmed. The chip, the proposal and the marks say what to do, and the operator's own compliance system refuses a release or an erasure while identity is not confirmed, and a submission of a draft that says no report is due.
- **Send back is a link under the buttons**, not a button beside them.
- **It reads a row whose second cell starts with a dash as the table's rule line and drops it.** No Format item or System cell of these agents is a dash.

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e, which reads a table by its own header row). The return's table has five columns with the mark in the fifth; the request's table has six with the mark in the sixth. The settings use `routing` with decisions, marks, mark hints and row labels for each kind, `draft.sections` for "What the records do not hold", `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.summaryAboveRows`, `case.flags` and `case.foldOnPhone`.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/telecom/desks/compliance/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
RETURN_AGENT_ID=<id of Regulatory Return Preparation> \
DSR_AGENT_ID=<id of Data Subject Request> \
KATONIC_AGENT_ID=<either of the two, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

| Setting | What it does here |
|---|---|
| `DESK_CONFIG` | This folder's `desk.config.json`. Without it the engine is the regulatory change desk |
| `KATONIC_BASE_URL`, `KATONIC_API_KEY` | The platform's agent API, and a key with the Chat scope |
| `RETURN_AGENT_ID` | The agent for cases of the kind Return. If it is empty, drafting such a case fails and says which variable to set |
| `DSR_AGENT_ID` | The same, for Data subject request |
| `KATONIC_AGENT_ID` | The agent for a case whose kind is neither. The desk asks it only to say that the kind is not recognised |
| `SEED_DEMO` | `true` loads the fourteen demo cases on the first start |
| `DATA_DIR` | A folder for the desk's records, so they outlive a restart |

The kind of a case is the value of its "Kind of work" field: `Return` or `Data subject request`.

## Without a platform

The engine's stand-in platform answers from this folder's `demo-replies.json`, one canned reply for each demo case, keyed by the id with its colon. Each is the reply the workflow of Regulatory Return Preparation or of Data Subject Request writes when its `step.py` is run on a laptop against the invented operator at the operator date 28 November 2026, with the model's part played by the right answer of the compliance section of the operator's scenario list. So every id, figure, date and sentence of the system in them is what the operator returns. Each full reply says on its Saved line that it comes from the stand-in and that nothing was saved.

```bash
DESK_CONFIG=../katonic-agent-catalog/telecom/desks/compliance/desk.config.json node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL` pointing at the stand-in, any value for `KATONIC_API_KEY`, and any value for each of the agent ids.

## How a case reaches the desk

A member of the compliance team enters it, or the operator's compliance system sends it to `POST /api/intake` with the intake token: when a return falls due and when a data subject request arrives (the operator's event `data-subject-request`). The system's events carry an id, not the desk's fields, so a small adapter between the two is needed. It is not written here.

## How it was tested

On 1 December 2026 the desk was run against the engine's stand-in platform, on the engine's `main` at commit 4510e5e, in process and through the desk's own API (a Node script, not kept in this repository): both started with this folder's settings, the fourteen demo cases seeded, each drafted through the stand-in, and the parsed draft read back. 138 checks passed and none failed:

- the queue opens in the order due, as listed above;
- each case went to the agent of its kind (the return agent for the six returns, the request agent for the eight requests);
- each drafted case reached "For review" with the rows, the marks by count, the proposal and the chip the scenario list gives, its summary names the case, the return's section "What the records do not hold" is read, and no reply holds the name a note gives;
- the two short replies show as plain text with no rows and no proposal;
- each kind offers only its own decisions, and the server refuses a decision the kind does not offer (a return released, a request submitted);
- Submit, Release, Erase and Refuse with a reason were each recorded on a case they fit; a case sent back with a reason was drafted again; a short reply was removed from the desk; the register holds the decisions and the removal;
- a case entered by hand is accepted.

Not done: the screens. The engine's page needs its npm packages (React and the typefaces), which were not installed for this run, so the desk was not looked at in a browser, on a desktop screen or a phone screen, and the contrast of the marks and chips was not measured. Nobody has looked at it yet. Not done either: a run against real agents on a platform, and the proof that the desk's call can start a published workflow. The two agents are not yet built on a cluster.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the two instructions |
| `cases.json` | The fourteen demo cases. The desk lists the newest case first, so the file is written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
