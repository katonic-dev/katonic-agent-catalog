# Change desk

The settings folder that turns the Katonic case desk into a desk for a telecom operator's change work. Two kinds of case sit in one queue. A change request is set against the operator's nine change rules, one row for each rule, for the change board. An approved change gets its notices of planned work: who is told, by which notice term, the last day each notice may go, and the text of each notice, for the service manager. Each kind goes to its own agent. A person decides.

Larkstone Telecom (an invented operator), its network, its changes, its customers, its contracts and all their documents are invented. Nothing here approves a change or sends a notice.

## The two kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Change review | [Change Request Review](../../agents/change-request-review/README.md) | The change request with its method of procedure and its rollback plan | Sets the request against the change rules CR-1 to CR-9: what the request, its documents and the system's own measures show, and whether each rule is met | The change board. The agent approves nothing, rejects nothing and moves no window |
| Planned work notices | [Planned Work Notification](../../agents/planned-work-notification/README.md) | The approved change and what it affects | Lists every party a notice is owed to, with its notice term and the last day its notice may go, and writes each notice from the operator's template | The service manager, who checks and sends every notice. The agent sends nothing |

The desk sends the agent one message: the instruction for the kind, then the case. The instruction opens with the request the agent's own tests use ("Check the change request named in the case below against the change rules", "Prepare the notices of planned work for the change named in the case below"). The case names the change by its id. The agent reads the request, the rules, the planned work and the templates themselves from the operator's change system.

## What the person sees

- **A queue of change cases**, in the order of the planned start. Each line has the change id, the kind, the work in a few words, the planned start and the status. A case with a notice term already missed carries a red chip, "Term missed".
- **The case beside the draft.** The desk's account of the case is on one side: for a review, the request with its method of procedure and its rollback plan; for notices, the approved change and what it affects. The agent's draft is on the other. On a phone the account is folded, so the draft comes first.
- **A change review as nine rows**, one for each rule CR-1 to CR-9, always in the rules' order. Each row says what the request shows and names the records it comes from: the request, a document, a window, a freeze, another change.
- **Planned work notices as one row for each party**, with the service, the notice term and the last day to send.
- **Each notice on a card of its own** under the rows, numbered as its row is. The card starts with the line that says who the notice is for, which template it uses and how it goes. A notice has a box of its own when the text is edited.
- **The agent's summary**, folded above the rows.
- **The agent's proposal**, one line.
- **The register** afterwards: who decided what, when, on which version of the draft, and with which agent.

### The marks

| Kind | Mark | Meaning | Shown as |
|---|---|---|---|
| Change review | met | The rule is met, by the system's measure or by what the document or the request shows | Quiet: grey, a tick, a thin edge |
| Change review | not met | The rule is not met | Red, a cross |
| Change review | not stated | The request does not give what is needed to tell, or the system says its measure cannot be told | Amber, a question mark |
| Change review | disagree | A document and the request say different things. Both are shown and neither is chosen | Red, a not-equal sign |
| Change review | rules silent | No change rule covers the request | Amber, with the words "Rules silent: a person decides" |
| Planned work notices | inside the term | A notice is due and its last day has not passed | Quiet: grey, a tick, a thin edge |
| Planned work notices | term missed | A notice is due and its last day has passed. The notice is still written | Red, a cross |
| Planned work notices | no notice needed | The service keeps a path during the work and its contract asks for no notice of that | Quiet: grey, a dash |
| Planned work notices | not stated | No contract or no notice term is held for the service | Amber, a question mark |

A mark that is not a failure is never red, and no mark is green: the rows that need a person stand out because the others are quiet. No mark is a decision. A mark is the agent's reading, for a person.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Change review | Put to the board as complete | The person puts the review to the change board as complete. It approves nothing and rejects nothing. The review as put to the board can be downloaded |
| Change review | Back to the requester | What the requester must supply or settle, one item to a line. The case waits. When the requester has answered, the person adds it and the agent reads the request again |
| Change review | To the change manager | What the change manager is asked to decide, and why |
| Planned work notices | Send the notices | The service manager's decision that the notices, as drafted or as edited, are to be sent, with a line on what was checked |
| Planned work notices | No notice needed | Why no notice is sent for this change |
| Both | Send back to the agent | A note that the agent sees. The agent drafts again |

**A decision on this desk is a record and nothing more.** It closes no request, approves no change, moves no work, sends no notice and touches no equipment. "Put to the board as complete" does not call the change system's `record_change_decision`, and "Send the notices" does not call its `send_planned_work_notice`: the desk calls no change operation of the operator in this pack. The change board's decision and the sending of each notice are recorded in the change system by the people who take them. The person who entered a case cannot decide it.

A button is marked "Agent's proposal" where the proposal is a step this desk has. "for the change board, complete" marks Put to the board as complete. "back to the requester" marks Back to the requester. "for the change manager, the rules do not cover it" marks To the change manager. "for the service manager to check and send" marks Send the notices. "for the service manager, a notice term is missed" marks no button: the service manager decides what follows.

The server refuses a decision the kind does not offer.

### A short reply

Each agent has replies that are only two or three sentences, with no table and no proposal: a change the system does not hold, and notices asked for a change that is not approved. The desk shows such a reply as plain text in the place of the rows. No count of marks and no proposal are shown, and no button is marked.

## The fourteen demo cases

In the order of the queue, which is the order of the planned start.

| Case | Kind | Planned work | What the agent should find |
|---|---|---|---|
| CHG-9005, cooling fan of a radio unit | Change review | 4 Dec 2026, 00:30 to 02:30 | Nine rows met. CR-7: raised exactly 5 working days before, which meets the rule. Proposal: for the change board, complete |
| CHG-9010, optical module at Kestrel Hill | Planned work notices | 4 Dec 2026, 01:00 to 03:00 | Two parties. The term NT-4813 of Kestrel Print Works is missed by 4 days, and its notice is still written. The regional notice is inside its term. Proposal: for the service manager, a notice term is missed |
| CHG-9007, a partner's work on a shared mast | Change review | 8 Dec 2026, 09:00 to 13:00 | Nine rows marked rules silent: the rules are written for the operator's own teams. Proposal: for the change manager, the rules do not cover it |
| CHG-9001, software upgrade of a line terminal | Change review | 10 Dec 2026, 01:00 to 03:00 | Nine rows met. The request is already approved, and the review reads the same. Proposal: for the change board, complete |
| CHG-9001 | Planned work notices | 10 Dec 2026, 01:00 to 03:00 | Three parties, three notices, all inside their terms: two business customers and 140 home lines. Proposal: for the service manager to check and send |
| CHG-9011, move of a customer's access fibre | Planned work notices | 11 Dec 2026, 01:00 to 03:00 | One notice of reduced resilience, not of an outage: the service keeps its first path. Proposal: for the service manager to check and send |
| CHG-9002, software upgrade of an access switch | Change review | 14 Dec 2026, 01:00 to 02:30 | CR-2 not met: the rollback plan holds only "Revert if needed." CR-8 not stated: the request gives no rollback time. Proposal: back to the requester |
| CHG-9003, optical modules on a link | Change review | 15 Dec 2026, 01:00 to 03:00 | CR-5 not met: with CHG-9013 on the same date, both paths of four services are taken. Proposal: back to the requester |
| CHG-9004, re-splicing of a fibre | Change review | 16 Dec 2026, 02:00 to 06:00 | CR-3 not met: the planned end is 60 minutes after the end of the window. CR-8 not met: 90 minutes too long. Proposal: back to the requester |
| CHG-9006, power unit of a line terminal | Change review | 17 Dec 2026, 00:30 to 02:00 | CR-1 disagree: the request names RES-2014 and step 3 of the method of procedure restarts RES-2041. Proposal: back to the requester |
| CHG-9012, power unit of an access switch | Planned work notices | 18 Dec 2026, 00:30 to 02:30 | A short reply: the change is not approved, so no notice is drafted |
| CHG-9008, line card of a router | Change review | 23 Dec 2026, 01:00 to 03:00 | CR-9 not met: the day is inside the year-end freeze. Proposal: back to the requester |
| CHG-9015, software upgrade of a core router | Planned work notices | 7 Jan 2027, 00:30 to 03:00 | Two parties and no notice: one needs no notice, one has no notice term on file (not stated). Proposal: for the service manager to check and send |
| CHG-9999, an id entered by hand | Change review | none | A short reply: the change system holds no such request |

Between them: cases that go straight through (CHG-9001, CHG-9005, CHG-9011), cases that go back (CHG-9002, CHG-9003, CHG-9004, CHG-9006, CHG-9008), one where the rules are silent (CHG-9007) and one the system does not hold (CHG-9999). Every mark and every proposal of the two agents is in the queue.

## What the engine cannot do here

- **The queue order is set by hand.** The engine lists the newest case first. It can sort by a date in a case only through its due-date setting, which sorts by the day and not the time, and labels each case "Due" or "Overdue" (`app.js`, `dueOf`). A planned start is not a due date. So the demo cases are written in `cases.json` last to first, and the queue opens in the order of the planned start. A case that arrives later goes to the top, whatever its planned start.
- **A kind's accepting decision is the filled button whenever the agent's proposal names no other step, also on a short reply** (`app.js`, `leansApprove`). For notices that would fill "Send the notices" on a change that is not approved, on a change with no notice and on a change with a term missed. So the notices kind has no accepting decision in the engine's sense: "Send the notices" is an outlined button like the other, and it takes a line on what was checked. For a change review the gap stays: on the short reply for a change the system does not hold (CHG-9999), "Put to the board as complete" is the filled button.
- **Only the accepting decision gives a document to download** (`server.js`, where a decision is recorded: the outcome the engine calls issued). So "Put to the board as complete" gives the review to download, and "Send the notices" gives no document: the notices as decided stay on the case, each on its card.
- **Send back to the agent is a link under the buttons**, not a button beside them (`app.js`, the decision panel). The spec lists it with the other decisions of the notices kind.
- **An edit is shown as rows and cards only after a decision.** After "Edit the text", "Show as a table" shows the version on file with the line "You have edited the draft", not the edit (`app.js`, where the rows and the cards are read from the saved version).
- **A notice card shows the "For" line as the first paragraph of the notice.** The engine cannot set a line of a card apart from the rest.
- **One thing comes from the agent, not the engine.** Where no party gets a notice (CHG-9015), the agent's proposal is still "for the service manager to check and send", so "Send the notices" carries the mark "Agent's proposal" on a case with no notice.

## Which engine it needs

It needs the settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e, which reads a table by its own header row). The change review's table has five columns with the mark in the fifth, and an engine older than that shows it as text. The settings here use `routing` with decisions, marks and row labels for each kind, `draft.sections` for the notice cards, `draft.markIcons`, `draft.tallyLabels`, `draft.summaryAboveRows`, `case.flags`, `case.foldOnPhone`, `intake.fields[].shownAs` and `desk.documentLinkLabel`.

A notice card needs a heading of its own in the settings. The settings name eight, "Notice 1" to "Notice 8". A change with more than eight notices shows the ninth and later inside the eighth card.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/telecom/desks/change/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
CHANGE_REVIEW_AGENT_ID=<id of Change Request Review> \
PLANNED_WORK_AGENT_ID=<id of Planned Work Notification> \
KATONIC_AGENT_ID=<either of the two, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

| Setting | What it does here |
|---|---|
| `DESK_CONFIG` | This folder's `desk.config.json`. Without it the engine is the regulatory change desk |
| `KATONIC_BASE_URL`, `KATONIC_API_KEY` | The platform's agent API, and a key with the Chat scope |
| `CHANGE_REVIEW_AGENT_ID` | The agent for cases of the kind Change review. If it is empty, drafting such a case fails and says which variable to set |
| `PLANNED_WORK_AGENT_ID` | The same, for Planned work notices |
| `KATONIC_AGENT_ID` | The agent for a case whose kind is neither of the two. The desk asks it only to say that the kind is not recognised. `DESK_AGENT_ID` does the same and wins over it |
| `DESK_ENV_FILE` | A settings file to read in place of `.env`, for the platform address and key, when several desks share one |
| `SEED_DEMO` | `true` loads the fourteen demo cases on the first start |
| `DATA_DIR` | A folder for the desk's records, so they outlive a restart |
| `DESK_LIBRARY_DIR` | Not used. This desk has no library: the agents read the operator's change system |

The kind of a case is the value of its "Kind of work" field, matched without regard to case: `Change review` or `Planned work notices`.

Build the two agents from [`change-request-review`](../../agents/change-request-review/README.md) and [`planned-work-notification`](../../agents/planned-work-notification/README.md). Each folder's `instructions.md` and the matching `routing` instruction in `desk.config.json` ask for the same reply, and must be changed together.

## Without a platform

The engine's stand-in platform answers from this folder's `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (the change id and the kind, for example `CHG-9004 review:`). Each follows the right answers in the change section of the invented operator's scenario list, and every id, date, time, figure and sentence of the system in it is what the invented operator returns when it is started with the operator date 28 November 2026. Each full reply says that it comes from the stand-in and that nothing was saved. Start it with the same `DESK_CONFIG`:

```bash
DESK_CONFIG=../katonic-agent-catalog/telecom/desks/change/desk.config.json node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL` pointing at the stand-in, any value for `KATONIC_API_KEY`, and any value for each of the three agent ids. The stand-in does not read them. It shows the screens and the marks. It is not an agent, and it reads nothing from the operator.

## How a case reaches the desk

A member of the change desk enters it, or the operator's change system sends it to `POST /api/intake` with the intake token: when a change request is submitted, and when a change is approved and its notices are due. The change system's own events carry a change id, not the desk's fields, so a small adapter between the two is needed. It is not written here.

## How it was tested

On 28 November 2026 the desk was run against the stand-in through fourteen scenarios in a headless browser, on the engine at commit 4510e5e: the shape of the canned replies and of the two instructions, set against the agents' own instructions; the fourteen demo cases in the order of the planned start, with their rows, marks, tones, notice cards and proposals, each checked against the change section of the invented operator's scenario list; which agent and which instruction each kind used, and that the message names the change; a question to the agent; a send-back with a note and an edit of a notice; every decision (put to the board, back to the requester and then what the requester sent, to the change manager, send the notices, no notice needed, send back to the agent) on a case it fits, and on the two short replies; a decision the kind does not allow, refused by the server; the register and its export; filters and search; a case of each kind entered by hand and one of a kind the desk does not know; the three themes, with the contrast of every mark measured in light and in dark; a phone-width window at 390 and 360; and a reload.

The first run passed 8 of the 14 scenarios (424 of 434 checks). The ten checks that failed were wrong expectations in the test script, and one of them led to a change here: a field key with an underscore. After the design review the settings changed (a field for the planned start, so that the queue line never breaks; no accepting decision for the notices kind, so that "Send the notices" is never the filled button; the review as the document to download). The final run passed all 14 scenarios (440 checks), with no console error, page error or failed request.

A person has not yet looked at the desk. The look so far is the test's own screenshots at 1440 and 390 wide, in light and in dark, read at full size by the builder for each kind of state: the queue, a review of each outcome, notices of each outcome, both short replies, each decision's note, the waiting case, the closed cases, the register and the form.

Not yet done: a run against real agents on a platform. The two agents are not yet built on a cluster.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the two instructions |
| `cases.json` | The fourteen demo cases. The desk lists the newest case first, so the file is written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
