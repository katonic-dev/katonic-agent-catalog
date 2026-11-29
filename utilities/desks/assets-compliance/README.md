# Assets and compliance desk

The settings folder that turns the Katonic case desk into the assets and compliance desk of a utility. Three kinds of case sit in one queue: the condition review of an inspection round for the asset manager, the quarterly reliability return for the regulatory manager, and the check of a new connection application for the connections engineer. Each kind goes to its own agent. A person decides.

Quillmoor Utilities (an invented utility), its assets, its outages, its reliability returns, its regulator (the Meridia Energy and Water Commission) and its applicants are invented. Nothing here raises a work order, files a return or approves a connection.

## The three kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Inspection round | [Asset Condition Review](../../agents/asset-condition-review/README.md) | The round as the inspector closed it | Sets out for each asset what the inspection, tests, failures and work orders show, the system's health index and the one condition rule (AC-1 to AC-6) the system applies | The asset manager |
| Reliability return | [Reliability Return Preparation](../../agents/reliability-return-preparation/README.md) | The return as held | Sets out the twelve lines of the format RRF-1, every figure as the system sums it, the interruptions left out with the reason, and what the records do not hold | The regulatory manager, who signs and files the return |
| Connection application | [New Connection Application Check](../../agents/new-connection-application-check/README.md) | The application as received | Sets the application against the checklist CL-1 to CL-6: the documents, the load against the transformer's headroom, and whether the premises is already connected | The connections engineer |

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in the agent's own words ("Review the condition of the inspection round named in the case below", "Prepare the reliability return named in the case below", "Check the new connection application named in the case below"), and the case ends with the message the agent's own tests send, for example "Review the condition of inspection round INS-311." The agent reads the record itself from the utility's systems.

## What the desk does not do

A decision on this desk is a record of what a person decided, and nothing more. It raises no work order, books no test, changes no asset record, files no return, signs no return, changes no outage record, approves or refuses no connection, quotes no charge, books no network study and changes neither an application nor the network model. The desk calls no change operation of the utility. "Ready to file" records the regulatory manager's decision; the manager signs and files the return. The person who entered a case cannot decide it.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above, and within a kind the case a person must see first at the top. Each line has the title (the id and a few words), when (the round closed, the return is due, or the application was received) and the status.
- **A chip of its own** in the queue and in the head of the case: "Life support", in blue like its mark, where an asset of the round serves a usage point registered for life support (or one is at the address of an application), as the system's read gives it; "Priority customer", in blue, where an asset serves a priority customer; "Past due", in red, for a return past its due date, with the system's days. The head names each customer, its premises and the asset that serves it.
- **The case beside the draft.** The desk's account of the case on one side, the agent's draft on the other. On a phone the account is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the agent's proposal in one line. A row's lines carry the labels of its kind: "The records show", "Rule", "Source" for a round; "The return asks", "Figure", "Source" for a return; "The application shows", "Source" for an application.
- **A row of its own for each life-support or priority customer** an asset of a round serves, right after that asset's row, marked "Life support" or "Priority customer" in blue, with no rule and the usage point as the source. The asset's own mark is on the asset's row only.
- **No card for long writing.** None of the three agents writes a letter, a notice or a narrative: the Output section of each ends with the table and the proposal.
- **The register** afterwards: who decided what, when, on which version, with the note.

### The marks

| Kind | Mark | Shown as |
|---|---|---|
| Inspection round | replace | Red, an exclamation mark. An action for the asset manager, not a failed check, so no cross |
| Inspection round | refurbish | Amber, an exclamation mark |
| Inspection round | monitor | Quiet: grey, a dot, a thin edge |
| Inspection round | inspection overdue | Amber, an exclamation mark |
| Inspection round | cannot be told | Amber, a question mark: a record to settle |
| Inspection round | life support | Blue, a dot: a usage point registered for life support that the asset serves. Not a mark of the asset |
| Inspection round | priority customer | Blue, a dot: a priority customer that the asset serves. Not a mark of the asset |
| Reliability return | from the records | Quiet: grey, a dot |
| Reliability return | excluded | Blue, a dash: left out of the indices and reported on its own line, not a fault |
| Reliability return | missing | Red, a cross: an interruption the records do not let be counted |
| Reliability return | not stated | The brand colour, a question mark: a line a person fills, such as the signatory |
| Connection application | met | Quiet: grey, a tick |
| Connection application | not met | Red, a cross |
| Connection application | not stated | Amber, a question mark |
| Connection application | disagree | Red, a not-equal sign. Both accounts are shown and neither is chosen |

A mark that is not a failure is never red with a cross, and no mark is green.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Inspection round | Accept the review | The asset manager accepts the review, with a line on what was checked |
| Inspection round | Settle a record first | The record to settle and who settles it, one item to a line. The case waits; when it is settled, the answer is added and the agent reviews the round again |
| Reliability return | Ready to file | The regulatory manager marks the return ready to file, with a line on what was checked. The manager signs and files it |
| Reliability return | Records missing | The records to find and who settles them. The case waits; the answer is added and the agent prepares the return again |
| Connection application | Application complete | Complete against the checklist, with a line on what was checked. No connection is approved |
| Connection application | Network study needed | What the study must look at. No study is booked and nothing is refused |
| Connection application | Back to the applicant | What the applicant must send or settle. The case waits; the answer is added and the agent checks the application again |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has: "the round is reviewed" marks Accept the review; "a record to settle first" marks Settle a record first; "to check and file" marks Ready to file; "records are missing" marks Records missing; "complete" marks Application complete; "a network study is needed" marks Network study needed; "back to the applicant" marks Back to the applicant. Every decision takes a note, so no button is filled in advance (see the gaps below). The server refuses a decision the kind does not offer.

## The twelve demo cases

In the order of the queue. Every figure is what the invented utility returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| INS-311 | TX-622 replace (AC-1, index 4, oil test rising to 14.2 ppm); PL-3307 monitor with WO-9001; WM-804 replace under AC-4 (4 bursts in 36 months, AC-3 set aside); GOV-902 inspection overdue by 47 days; TX-624 cannot be told (no oil test); TX-621 monitor, AC-1 does not fire. A row of its own after its asset for UP-4105 (life support, TX-622), UP-4117 (life support, PL-3307) and UP-4121 (priority customer, WM-804). A record to settle first |
| INS-312 | TX-651, PL-3312 and WM-805 all monitor under AC-3. The round is reviewed |
| INS-319 | Not held: two sentences |
| REL-302 | OUT-7021 missing (no customer count, no device); SAIDI 19.32, SAIFI 0.25, CAIDI 76.82 without it; 77 days past the due date. Records are missing |
| REL-301 | 845 customer interruptions, 42,829 customer minutes, SAIDI 36.39, SAIFI 0.72, CAIDI 50.69; OUT-7016 planned and OUT-7015 momentary excluded; OUT-7014 exactly 3 minutes counts. To check and file |
| REL-309 | Not held: two sentences |
| NC-8102 | CL-5 not met: 250 kVA against 80 kVA of headroom on TX-612, over by 170 kVA. A network study |
| NC-8104 | CL-6 disagree: the model holds UP-4116 at 11 Brook End (UP-4127 is water and does not count). Back to the applicant |
| NC-8103 | CL-4 not met: no electrical contractor's certificate. Back to the applicant |
| NC-8105 | 114 kVA exactly on the headroom of TX-653: met. Complete |
| NC-8101 | Every item met. Complete |
| NC-8199 | Not held: two sentences |

## What the engine cannot do here

- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.
- **The one-click accepting decision is filled even on a reply that names a record the system does not hold** (`app.js`, `leansApprove` and the choice of the approving decision). So no decision here is one-click: each takes a note, and no document is offered to download, since only the outcome the engine calls issued gives one.
- **A queue title is cut after two lines** (`case.listTitleLines` knows only 2). The round titles in the queue are shortened ("Marlow Reach round, with the Beacon Hill governor"); the case holds the round's own title.
- **A case shows one chip**, the first flag that fits. INS-311 shows "Life support"; its priority customer is named in the head and in its row, not in a second chip.
- **The figure of a return line is its second labelled line**, under what the format asks, as the agent's columns come.

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e). That version is not published yet. The settings use `routing` with decisions, marks, mark tones, mark hints and row labels for each kind, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.summaryAboveRows`, `case.flags`, `case.foldOnPhone`, `intake.fields[].shownAs` and `options`, and `waitingStatuses` with the reply settings.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/utilities/desks/assets-compliance/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
ASSET_CONDITION_AGENT_ID=<id of Asset Condition Review> \
RELIABILITY_RETURN_AGENT_ID=<id of Reliability Return Preparation> \
CONNECTION_CHECK_AGENT_ID=<id of New Connection Application Check> \
KATONIC_AGENT_ID=<any of the three, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `Inspection round`, `Reliability return` or `Connection application`. If a kind's variable is empty, drafting such a case fails and says which variable to set. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply, and must be changed together.

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `INS-311:`). Each follows its agent's Output section and the right answers of the invented utility's scenario list, and every id, date, figure and sentence of the system in it is what the utility returns for 30 Nov 2026. Each full reply says it comes from the stand-in and that nothing was saved.

```bash
DESK_CONFIG=../katonic-agent-catalog/utilities/desks/assets-compliance/desk.config.json PORT=4736 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:4736`, `PORT=4735`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the utility's systems send it to `POST /api/intake` with the intake token: the assets system when an inspection round closes, the outage system when a quarter ends, and the network system when a connection application arrives. Their events carry an id, not the desk's fields, so a small adapter is needed. It is not written here.

## How it was tested

On 29 November 2026 the desk was run against the stand-in through fifteen scenarios in a headless browser, on the engine's `main` at commit 4510e5e, with the desk on port 4735 and the stand-in on 4736: the shape of the canned replies and of the three instructions, set against the agents' own instructions and tests; the twelve demo cases in the order of the queue, with their rows, marks, rules, figures, tones and proposals, each checked against the assets, outage and network sections of the invented utility's scenario list and against what the utility returns; the life-support and past-due chips; which agent and which instruction each kind used; a question to the agent; a send-back with a note and an edit of the text; every decision on a case it fits, with the three waits and what came back; decisions the kind does not allow, refused by the server; the register and its export; filters and search; a case entered by hand, an invalid form (also on a phone) and a kind the desk does not know; the themes, with the contrast of every mark and chip measured in light and in dark; a phone-width window at 390 and 360; and a reload.

The first run passed 14 of the 15 scenarios (417 of 418 checks); the one failure was a wrong expectation in the test script. After the design review the settings changed (shorter queue titles, plain labels in the case text, a question box that fits every kind, and no filled button on any case). The final run passed all 15 scenarios (410 checks), with no console error, page error or failed request. Later the same day the round's read began to give the life-support and priority customers each asset serves, and Asset Condition Review began to name each in a row of its own; the instruction, the canned reply of INS-311 and the chips (now from the read) followed, and the whole run was repeated: all 15 scenarios passed (414 checks). Then the customer rows gained marks of their own, "life support" and "priority customer", with no rule; the instruction, the canned reply and the marks followed, and the whole run was repeated again: all 15 scenarios passed (415 checks), and the count on INS-311 reads one mark per row.

A person has not yet looked at the desk. The look so far is the test's own screenshots at 1440 and 390 wide, in light and in dark, read at full size by the builder, the long phone pages cut into pieces.

Not yet done: a run against real agents on a platform. None of the three agents is built on a cluster yet.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the three instructions |
| `cases.json` | The twelve demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
