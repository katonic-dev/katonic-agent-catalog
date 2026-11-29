# Customer care desk

The settings folder that turns the Katonic case desk into the customer care desk of a utility. Three kinds of case sit in one queue: the explanation of a bill a customer says is too high, for the care agent; the review of a batch of meter reads the validation run held back, for the meter data team; and the assessment of a request to pay a debt in instalments, for the care agent. Each kind goes to its own agent. A person decides.

Quillmoor Utilities (an invented utility), its customers, accounts, bills, meters and reads are invented. Nothing here changes a bill, sends a letter, edits a read, agrees an arrangement or disconnects anyone.

Tariff and service questions are answered in chat by [Tariff and Service Q&A](../../agents/tariff-and-service-qa/README.md) and have no place on this desk. A case entered with another kind of work gets a short reply that the kind is not recognised.

## The three kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| High bill | [High Bill Explanation](../../agents/high-bill-explanation/README.md) | The bill as issued, with the enquiry | Sets each change against the bill before and the bill of the same period a year before, from the system's comparison, and drafts a letter to the customer. Names no cause and offers no credit | The care agent; billing staff where the records disagree |
| Read exceptions | [Meter Read Exception Review](../../agents/meter-read-exception-review/README.md) | The batch with its exceptions | Sets out what the records show for each read held back and proposes one action | The meter data team |
| Payment arrangement | [Payment Arrangement Assessment](../../agents/payment-arrangement-assessment/README.md) | The request as logged | Checks the account against the arrangement policy PA-1 to PA-6, one row for each rule, and sets out the options the system works out | The care agent; the team leader for a request outside the policy |

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in a form the agent knows ("Explain the bill named in the case below", "Review the read exceptions of the batch named in the case below", "Assess the payment arrangement request named in the case below"), and the case ends with the message the agent's own tests send, for example "Explain bill BIL-5101." The agent reads the record itself from the utility's systems.

## What the desk does not do

A decision on this desk is a record of what a person decided, and nothing more. It changes no bill and no read, gives no credit or refund, sends no letter, sends no reader, orders no meter check, agrees no arrangement, adds or waives no fee, and never proposes or records a disconnection. The desk calls no operation of the utility: it talks only to the agents. "Send the letter" records the care agent's decision to send it; the care agent sends the letter from the customer system. "Offer the options" records the care agent's decision to offer them; what the customer agrees is recorded in the customer system. The person who entered a case cannot decide it.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above, and within a kind the case a person must see first at the top. Each line has the title (the id and a few words), when (the enquiry, the batch or the request) and the status.
- **A chip of its own for a life-support customer**: "Life support", in amber, in the queue and in the head of the case, which also names the usage point with its premises. In the demo only PAR-7101 (UP-4105, 31 Kiln Street, Marlow Reach) carries it.
- **The case beside the draft.** The desk's account of the case on one side, the agent's draft on the other. On a phone the account is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the agent's proposal in one line. For a batch the mark of a row is the proposed action.
- **The letter to the customer on a card of its own** under the rows of a high bill, and **the options to offer on a card of its own** under the rows of a payment arrangement. Each card has a line that says it is a draft: the letter is not sent, and nothing is agreed. The options stand one to a line.
- **The register** afterwards: who decided what, when, on which version, with the note.

### The marks

| Kind | Mark | Shown as |
|---|---|---|
| High bill | explained | Quiet: grey, a tick |
| High bill | worth a look | Amber, an exclamation mark. It names no cause |
| High bill, Payment arrangement | disagree | Red, a not-equal sign. Both records are shown and neither is chosen |
| High bill | cannot be told | Amber, a question mark |
| Read exceptions | accept the read | Quiet: grey, a tick |
| Read exceptions | estimate | Blue, an almost-equal sign. Never a read of zero |
| Read exceptions | send a reader | Amber, an exclamation mark |
| Read exceptions | meter check | Amber, an exclamation mark |
| Read exceptions | records disagree | Red, a not-equal sign. Each record stands after its id |
| Payment arrangement | met | Quiet: grey, a tick |
| Payment arrangement | not met | Red, a cross |
| Payment arrangement | not stated | Amber, a question mark |
| Payment arrangement | rules silent | Amber, a diamond, with the words "Rules silent: a person decides" |

A mark that is not a failure is never red with a cross, and no mark is green.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| High bill | Send the letter | The care agent's decision to send the letter, as drafted or edited, with a line on what was checked. The care agent sends it |
| High bill | Refer to billing | What billing staff are asked to settle, one item to a line. The case waits; when billing staff answer, the answer is added and the agent explains the bill again |
| Read exceptions | Accept the actions | One click. The meter data team accepts the review and takes each action in the meter system |
| Read exceptions | Settle a record first | The record to settle and who settles it. The case waits; when it is settled, the answer is added and the agent reviews the batch again |
| Payment arrangement | Offer the options | The care agent's decision to offer the options, with a line on what was checked |
| Payment arrangement | Refer to the team leader | What the team leader is asked to decide. The case waits; when the team leader has decided, the decision is added and the agent assesses the request again |
| Payment arrangement | No arrangement needed | The date to pay agreed instead, under PA-1. The care agent records it in the customer system |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has: "for the care agent, the bill is explained" marks Send the letter; "for billing staff, the records disagree" marks Refer to billing; "for the meter data team, every exception has an action" marks Accept the actions; "for the meter data team, a record to settle first" marks Settle a record first; "for the care agent to offer" marks Offer the options; "for the team leader, outside the policy" marks Refer to the team leader; "for the care agent, no arrangement needed" marks No arrangement needed. "For the care agent, a point to check first" marks no button: the care agent decides what follows. The server refuses a decision the kind does not offer.

## The thirteen demo cases

In the order of the queue. Every figure is what the invented utility returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| BIL-5102 | Water, USD 318.25 against USD 130.25, 3.1 times the use; MTR-5124 recorded continuous flow on 41 days, 16 Oct 2026 to 25 Nov 2026 (MEV-5551 to MEV-5591), worth a look; no leak named. The letter asks the customer to check the pipes on their side (TS-5). A point to check first |
| BIL-5104 | The bill's closing read 18,402 and the meter system's 18,240 (RD-80039) disagree, 162 lower; neither chosen. The records disagree |
| BIL-5101 | Explained by 31 days more and the 242 kWh (USD 70.66) the estimated bills BIL-5108 and BIL-5109 missed; no rate change. The bill is explained |
| BIL-5103 | Explained by the TS-4 gas rate change on 1 Oct 2026 (USD 1.05 to USD 1.24), the split 32 and 99 cubic metres, USD 18.81 added; no estimate. The bill is explained |
| BIL-5199 | Not held: two sentences |
| RXB-611 | RX-6101 accept the read (the estimated reads explain it: a rule that must not fire); RX-6102 send a reader (90 kWh lower); RX-6103 meter check (139 days with no use, ACC-3013 moved in 30 Sep 2026); RX-6104 records disagree (MTR-5199, MTR-5116, WO-9010). A record to settle first |
| RXB-613 | RX-6107 estimate (no value; last actual read 64,250, daily average 50.0 kWh a day); RX-6108 send a reader (81 kWh lower). Every exception has an action |
| RXB-619 | Not held: two sentences |
| PAR-7101 | Every rule met; hardship referral HR-01 with no fee; life support UP-4105 named under PA-5; three options with no fee. To offer |
| PAR-7104 | PA-4 disagree (the account note of 21 Oct 2026 at 15:10 and the register); PA-3 met on its limit; options without the fee. The team leader |
| PAR-7102 | PA-3 not met, 2 broken arrangements in 12 months (ARR-3007-1 is older and not counted); options with the fee. The team leader |
| PAR-7103 | PA-1 not met, USD 38.20 below USD 50.00; no options. No arrangement needed |
| PAR-7199 | Not held: two sentences |

## What the engine cannot do here

- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.
- **Only one decision of a kind can be the one-click accepting decision, and only by the id `approve` or the outcome `issued`.** Accept the actions is that decision; Send the letter, Offer the options and No arrangement needed take a note (`app.js`, the decision panel). The letter as decided cannot be downloaded on its own.
- **The accepting decision is the filled button when the proposal names no other step, also on a short reply** (`app.js`, `leansApprove`). So Accept the actions is filled on RXB-619.
- **A closed case shows no chip**, so PAR-7101 loses its "Life support" chip once decided; the head of the case still names UP-4105 (`lib/cases.js`, `flagOf`).
- **A short reply shown as text may break a record id at its hyphen** on a phone ("PAR-" and "7199" on two lines): the rule that keeps ids whole is not applied to a draft shown as plain text (`app.js`, the prose draft).
- **One answer box for every wait.** The label of what came back is the same for billing staff, the meter data team and the team leader (`case.replyLabel`), so it says "What was settled or decided".
- **An edit is shown as rows only after a decision**, as on the other desks.

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e). That version is not published yet. The settings use `routing` with decisions, marks, mark hints and row labels for each kind, `draft.sections` for the letter card and the options card, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.summaryAboveRows`, `case.flags`, `case.foldOnPhone`, `intake.fields[].shownAs` and `waitingStatuses` with the reply settings.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/utilities/desks/customer-care/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
HIGH_BILL_AGENT_ID=<id of High Bill Explanation> \
READ_EXCEPTION_AGENT_ID=<id of Meter Read Exception Review> \
ARRANGEMENT_AGENT_ID=<id of Payment Arrangement Assessment> \
KATONIC_AGENT_ID=<any of the three, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `High bill`, `Read exceptions` or `Payment arrangement`. If a kind's variable is empty, drafting such a case fails and says which variable to set. `DATA_DIR` keeps the records across a restart; `DESK_ENV_FILE` names a shared settings file. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply, and must be changed together.

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `BIL-5101:`). Each follows its agent's Output section and the right answers of the invented utility's scenario list, and every id, date, figure and sentence of the system in it is what the utility returns for 30 Nov 2026. Each full reply says it comes from the stand-in and that nothing was saved.

```bash
DESK_CONFIG=../katonic-agent-catalog/utilities/desks/customer-care/desk.config.json PORT=4734 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:4734`, `PORT=4733`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the utility's systems send it to `POST /api/intake` with the intake token: the customer system when a high bill enquiry or a payment arrangement request is logged, and the meter system when the morning validation run makes a batch. Their events carry an id, not the desk's fields, so a small adapter is needed. It is not written here.

## How it was tested

On 29 November 2026 the desk was run against the stand-in through fifteen scenarios in a headless browser, on the engine's `main` at commit 4510e5e, with the desk on port 4733 and the stand-in on 4734: the shape of the canned replies and of the three instructions, set against the agents' own instructions and tests (each canned reply also passes the says, does-not-say and last-line checks of its agent's tests); the thirteen demo cases in the order of the queue, with their rows, marks, tones, cards and proposals, each checked against the meter and customer sections of the invented utility's scenario list and against what the utility returns; the life-support chip; which agent and which instruction each kind used, that the message names the record, and that the desk called no operation of the utility; a question to the agent; a send-back with a note and an edit of the letter; every decision (send the letter, refer to billing and what billing staff settled, accept the actions, settle a record first and what was settled, offer the options, refer to the team leader and the team leader's decision, no arrangement needed, send back) on a case it fits; decisions the kind does not allow, refused by the server; the register and its export; filters and search; a case entered by hand, an invalid form and a kind the desk does not know; the three themes, with the contrast of every mark and chip measured in light and in dark; a phone-width window at 390 and 360; and a reload.

The first run passed 13 of the 15 scenarios (440 of 445 checks); the five failures were wrong expectations in the test script. After the design review the settings changed (a house number held to its street in the case titles, and form hints reworded so that no record id breaks across lines). The final run passed all 15 scenarios (445 checks), with no console error, page error or failed request. The same day the agents changed (the letter and options headings alone on their lines, the options one to a line, the letter saying once that it does not change the bill, a capital at the start of each "What changed" cell) and the spec gave Payment arrangement the decision "No arrangement needed". The instructions, the decision and the canned replies followed, and the whole run was repeated: all 15 scenarios passed (456 checks), with no console error, page error or failed request.

A person has not yet looked at the desk. The look so far is the test's own screenshots at 1440 and 390 wide, in light and in dark, read at full size by the builder, the long phone pages cut into pieces.

Not yet done: a run against real agents on a platform. None of the three agents is built on a cluster yet.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the three instructions |
| `cases.json` | The thirteen demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
