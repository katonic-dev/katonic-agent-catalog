# Port and terminal desk

The settings folder that turns the Katonic case desk into the port and terminal desk of a container terminal. Four kinds of case sit in one queue: the readiness check of a vessel call when its pre-arrival notice comes in, the review of a day's berth and yard plan, the check of a dangerous goods declaration, and the review of a customer's dispute of a demurrage or detention charge, with the reply to the customer. Each kind goes to its own agent. An officer or a manager decides.

Ilvane Ports and Logistics (an invented operator), its vessels, shipping lines, shippers, customers, containers, declarations, plans and disputes are invented.

## The four kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Vessel call | [Vessel Call Readiness](../../agents/vessel-call-readiness/README.md) | The call as held, with its notice and documents | Sets the call against the berth and call rules BR-1 to BR-9, one row for each rule, then one safety point row for each container the dangerous goods manifest lists | The harbour master's office |
| Berth and yard plan | [Berth and Yard Plan Review](../../agents/berth-and-yard-plan-review/README.md) | The day's plan as built at 05:30 | One row for each measure of the plan rules PL-1 to PL-5: each berth, the crane split, each block at or above the threshold, the reefer plugs, each dangerous goods pair given a row and each container of a class the table does not hold | The terminal planning manager |
| Dangerous goods declaration | [Dangerous Goods Declaration Check](../../agents/dangerous-goods-declaration-check/README.md) | The declaration as received | The dangerous goods in a row of their own, first, then one row for each rule SG-1 to SG-9 | The dangerous goods officer |
| Charge dispute | [Demurrage and Detention Review](../../agents/demurrage-and-detention-review/README.md) | The dispute, the invoice and the claim | One row for each container and charge, each hold, closure or holiday not counted, the invoice and the claim, and a reply to the customer | The commercial manager |

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in a few lines and then repeats, word for word, the "How to work", "Output", "The marks" and "What you do not do" sections of the agent's `instructions.md`, so the two stay in step. The case carries the message the agent's own tests send, for example "Check readiness for vessel call VC-5101.", "Review the berth and yard plan for 30 Nov 2026.", "Check dangerous goods declaration DGD-5201." or "Review demurrage and detention case DND-5301." The agent reads the record itself from the operator's terminal system.

## What the desk does not do

A decision on this desk records that an officer or a manager accepts, sends back or sets aside the agent's draft, and nothing more. It clears no vessel, allocates no berth, changes no plan, moves no call or container, assigns no crane, accepts or refuses no dangerous goods, files no declaration, waives, credits or charges nothing, issues no invoice, settles no dispute and sends nothing to a customer. The desk calls no change operation of the operator, `send_dispute_reply` included. "Ready for the call" records that the harbour master's office clears the call and allocates the berth in the terminal system; "Accept the review" records that the terminal planning manager changes the plan there; "Accept the check" records that the dangerous goods officer accepts or refuses the goods there; "Approve the reply" records the commercial manager's approval, and the commercial manager then sends the reply from the terminal system (the workflow's own send step is not the desk's). The person who entered a case cannot decide it.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above, and within a kind the case to see first at the top: the nearest arrival, the newest plan, the nearest call the goods go with, and the oldest claim. Each line has the title (the id and a few words), when (arrives, built, call arrives, claim of, or entered by hand) and the status.
- **A chip of its own**, "Dangerous goods", in amber, in the queue and in the head of a case that holds dangerous goods: a vessel call whose manifest lists them, every declaration, and a plan with a pair closer than the class table's distance. The head names the containers and their classes. In the demo: VC-5101, VC-5104, VC-5103, PLAN-2026-11-30, PLAN-2026-11-29 and the five declarations. A closed case shows no chip.
- **The case beside the draft.** On a phone the case is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the proposal in one line. Each part of the count is a button: pressing "2 in conflict" shows only those rows, and "Show all rows" brings the rest back. A row's lines carry the labels of its kind: "The call shows" and "Source"; "The plan shows" and "Rule"; "The declaration shows" and "Source"; "The records show" and "Rule".
- **A card for the reply** on a charge dispute: "The reply to the customer", under the rows, set for reading, with "Draft. Not sent." beneath its title. "Edit the text" gives the reply a box of its own.
- **The register** afterwards: case, kind, decision, who, when, the note and the draft version.

### The marks

| Kind | Mark | Shown as |
|---|---|---|
| Vessel call, declaration | met | Quiet: grey, a tick |
| Vessel call, declaration | does not apply | Quiet: grey, a dash |
| Vessel call, declaration | not met | Red, a cross: the rule is not kept |
| Vessel call, declaration | safety point | Blue, an exclamation mark: the dangerous goods named in a row of their own. A fact for the people who decide, not a finding; it changes no proposal |
| Berth and yard plan | clear | Quiet: grey, a tick |
| Berth and yard plan | conflict | Red, a cross: an overlap on a berth, or more cranes than the terminal's 10 |
| Berth and yard plan | short | Red, a cross: fewer reefer plugs than reefers |
| Berth and yard plan | at or above threshold | Amber, an exclamation mark: a block at 85.0% or more, a yard finding and not a broken rule |
| Berth and yard plan | safety point | Red, an exclamation mark: a dangerous goods pair closer than the class table's distance |
| Charge dispute | as invoiced | Quiet: grey, a tick |
| Charge dispute | not counted | Quiet: grey, a dash: a day taken out for a hold, a closure or a holiday |
| Charge dispute | claim matches | Quiet: grey, an equals sign |
| Charge dispute | differs from the invoice | Amber, an exclamation mark: the system's figure is not the invoice's. Not a failure, so no cross |
| Charge dispute | claim does not match | Neutral, a not-equal sign: the claim asks another figure. Not a judgement of the customer |
| Every kind | disagree | The brand colour, a not-equal sign: two records differ and a person settles it |
| Every kind | rules silent | Amber, a question mark: nothing is guessed |

A mark that is not a failure is never red with a cross, and no mark is green. The count says "flagged for safety", "in conflict" and "not as invoiced" for three marks, so it reads the same for one row or several.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Vessel call | Ready for the call | The check is accepted; the harbour master's office clears the call and allocates the berth in the terminal system |
| Vessel call | Back to the shipping line | What the line must send or settle. The case waits; the answer is added and the agent checks again |
| Berth and yard plan | Accept the review | The review is accepted; the terminal planning manager changes the plan |
| Berth and yard plan | Settle a record first | The record to settle and who settles it. The case waits |
| Dangerous goods declaration | Accept the check | The check is accepted; the dangerous goods officer accepts or refuses the goods |
| Dangerous goods declaration | Back to the shipper | What the shipper must correct or settle. The case waits |
| Charge dispute | Approve the reply | The commercial manager approves the reply and sends it from the terminal system after approving |
| Charge dispute | Decline the reply | The draft is not to be sent; nothing is sent and the charge is unchanged |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has. The choices of this desk: on a vessel call, "every rule met" marks "Ready for the call", "back to the shipping line for documents" and "the records disagree" mark "Back to the shipping line" (the line confirms which draught holds), and "a rule not met" and "the rules do not cover it" mark no button, as the harbour master's office decides what to do about a late notice, an overlap, an account on hold or a vessel with no previous port; on a plan, "a record to settle first" marks "Settle a record first" and the other four mark "Accept the review"; on a declaration, "every rule met" and "a quantity or segregation rule not met" mark "Accept the check" (the officer accepts or refuses the goods), "back to the shipper" and "the records disagree" mark "Back to the shipper", and "the rules do not cover it" marks no button; on a charge dispute, every proposal marks "Approve the reply", the reply that states both figures and promises none included. Every decision takes a note. The server refuses a decision the kind does not offer.

## The twenty-three demo cases

In the order of the queue. Every figure is what the invented operator returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| VC-5102 | BR-1 not met, 18 hours; BR-4 not met, 5 hours of overlap with VC-5110, 1 Dec 2026 01:00 to 06:00; BR-9 not met, TIN-40822, USD 18,400.00, 41 days past due. A rule not met |
| VC-5105 | BR-7 rules silent: the vessel has no previous port. The rules do not cover it |
| VC-5101 | Every rule met; BR-2 exactly on the limit, 300.0 m against 300.0 m; BR-4 met, VC-5111 ends at the hour VC-5101 starts; three safety point rows (DGD-5210, DGD-5211, DGD-5212). Every rule met |
| VC-5104 | BR-3 disagree: 10.8 m by the pre-arrival notice, 11.3 m by the departure report, against 11.0 m; BR-9 met, 29 days past due, not on hold; one safety point row. The records disagree |
| VC-5103 | BR-5 not met, no declaration for ILVU 400567 0; BR-6 not met, the crew list is for VC-5144; BR-8 not met, no waste notice; four safety point rows, the last "declaration none held". Back to the shipping line for documents |
| VC-5199 | Not held: two sentences |
| PLAN-2026-11-30 | Thirteen rows: BER-32 conflict, 5 hours; crane split conflict, 11 cranes 18:00 to 20:00; BLK-A1 88.0% and BLK-A2 exactly 85.0%; reefer plugs disagree, 180 by the plan, 168 by ENG-3001, 172 needed; BLK-D1 pair exactly 12.0 m, clear; BLK-D2 pair 8.0 m, safety point; ILVU 400355 4 class K8, rules silent. A record to settle first |
| PLAN-2026-11-29 | BLK-E1 91.5% at or above threshold; BLK-D1 pair ILVU 400366 2 and ILVU 400377 0, 4.5 m against 6 m, safety point. A dangerous goods point first |
| PLAN-2026-11-28 | BER-33 conflict, 3 hours of overlap; crane split clear, peak 10 exactly on the limit; BLK-E1 84.0%, no row. A berth or crane conflict |
| PLAN-2026-11-27 | BLK-E1 90.0% at or above threshold. Yard findings to act on |
| PLAN-2026-11-26 | Every row clear; BLK-A2 84.0%, no row. Nothing to act on |
| PLAN-2026-12-01 | Not held: two sentences |
| DGD-5202 | SG-4 not met, 10.0 m from a K1 container against 12 m; SG-3 exactly on the limit; SG-5 exactly 12.0 m. A quantity or segregation rule not met |
| DGD-5204 | SG-8 disagree, K3 by the declaration and K4 by the booking; SG-4 disagree, met as K3 and short by 1.0 m as K4. The records disagree |
| DGD-5205 | SG-3, SG-4, SG-5 and SG-9 rules silent: no class K8 in the table; the container is already in BLK-D2. The rules do not cover it |
| DGD-5201 | SG-3, SG-4 and SG-5 do not apply under the limited quantity mark; the figures, 21,000 kg and 4.0 m, raise nothing. Every rule met |
| DGD-5203 | SG-2 not met, no emergency contact; SG-6 not met, the signature box empty. Back to the shipper for a corrected declaration |
| DGD-5299 | Not held: two sentences |
| DND-5304 | DD-5 rules silent on Charter Day: USD 200.00 with the holiday counted, USD 160.00 without; the closure of 13 Nov 2026 not counted. The rules do not cover it |
| DND-5301 | 10 days under the terminal hold not counted, the closure inside it taken out once; 3 chargeable days, USD 240.00 against USD 1,870.00 invoiced; the claim matches. Lower than invoiced |
| DND-5302 | Two containers, USD 350.00 each, USD 700.00 as invoiced; Charter Day not counted; the claim of USD 400.00 does not match, the end of the week counts. As invoiced |
| DND-5303 | Every row disagree: by the gate transaction record USD 340.00, by the gate camera record USD 370.00. The records disagree |
| DND-5399 | Not held: two sentences |

## What the engine cannot do here

- **A container number breaks across lines in the agent's rows and the reply.** The engine keeps a record id, a date and an amount whole, but not a container number of four capitals, six digits and a check digit (`app.js`, `withIds`, line 187). In the case's own text and in the head the desk writes container numbers with no-break spaces, so there they stay whole; the agent's text is read as written. A search by container number therefore finds a case only by its title or its other fields.
- **Labels in the case's own text are at most 19 letters, with no hyphen** (`app.js`, line 623), so the case text says "Arrival notice", "Manifest" and "Engineering record".
- **The search reads only the first 2,000 characters of a case's fields** (`app.js`, line 1394).
- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.
- **A kind's count shows a zero for each mark it lists** (`app.js`, `tally`, line 248), so each kind lists only the marks worth a zero: not met, disagree and rules silent for a vessel call and a declaration; conflict, safety point, disagree and rules silent for a plan; differs from the invoice, disagree and rules silent for a charge dispute.
- **The count's words are one setting for the whole desk**, so "1 rules silent" keeps the mark's own words.
- **A case not held still shows the buttons of its kind.** The person sends it back or removes it.
- **The reply card shows the agent's text until the decision.** After "Edit the text" the card still shows the version the agent wrote; the edited reply is kept as a new version and shown once decided, and the page says so.
- **The answer box of a waiting case has one label for every kind**: "What was sent or settled".

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e). That version is not published yet. The settings use `routing` with decisions, marks, mark tones, mark hints and row labels for each kind, `draft.sections` with one card, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.rowFilter`, `draft.summaryAboveRows`, `case.flags`, `case.foldOnPhone`, `desk.documentLinkLabel`, `intake.fields[].options`, and `waitingStatuses` with the reply settings.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/logistics/desks/port-terminal/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
VESSEL_CALL_AGENT_ID=<id of Vessel Call Readiness> \
PLAN_REVIEW_AGENT_ID=<id of Berth and Yard Plan Review> \
DG_CHECK_AGENT_ID=<id of Dangerous Goods Declaration Check> \
DISPUTE_REVIEW_AGENT_ID=<id of Demurrage and Detention Review> \
KATONIC_AGENT_ID=<any of the four, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `Vessel call`, `Berth and yard plan`, `Dangerous goods declaration` or `Charge dispute`. If a kind's variable is empty, drafting such a case fails and says which variable to set. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply: the instruction repeats the agent's sections word for word, so change the agent and write the instruction again. The desk's instruction adds one line: the second cell of each row starts with a capital letter, for example "Crane split" or "The invoice".

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `VC-5101:`, `PLAN-2026-11-30:`, `DGD-5204:` or `DND-5303:`). Each follows its agent's Output section and the right answers of the invented operator's scenario list, and every id, date, time, figure and sentence of the system in it is what the operator returns for 30 Nov 2026, built by a script from the operator's own replies. Each full reply says it comes from the stand-in and that nothing was saved.

```bash
DESK_CONFIG=../katonic-agent-catalog/logistics/desks/port-terminal/desk.config.json PORT=8672 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:8672`, `PORT=8671`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the operator's terminal system sends it to `POST /api/intake` with the intake token: when a pre-arrival notice comes in, when the day's plan is built, when a dangerous goods declaration comes in and when a customer disputes a charge. Their events carry an id, not the desk's fields, so a small adapter is needed. It is not written here.

## How it was tested

On 30 November 2026 the desk was run against the stand-in through fifteen scenarios in a headless browser, on the engine's `main` at commit 4510e5e, with the desk on port 8671 and a recording proxy for the stand-in on 8672: the shape of the canned replies and of the four instructions, set against the agents' own instructions and tests; the twenty-three demo cases in the order of the queue, with their rows, marks, proposals and the button each proposal marks, each row set against the operator's own measure and each case against the terminal section of the invented operator's scenario list; the reply cards; the Dangerous goods chips and the safety point rows; which agent and which instruction each kind used; a question to the agent; a send-back with a note and an edit of a reply; every decision on a case it fits, with the three waits and what came back; decisions a kind does not offer, refused by the server; the register and its export; filters, the row filter and search; a case entered by hand, with an invalid form and four eyes; the themes; a phone-width window at 390 and 360; a reload; and that the desk called nothing but the platform's chat.

The first run passed 12 of 15 scenarios (574 of 580 checks): two replies to customers did not yet say "we", one check read a folded summary, and the search check missed that the search reads the case text. Before and after the design review the settings changed: the case text's labels fit the engine's label rule, the plan's calls are listed by berth, the queue shows the date only so the line does not break, the count reads "flagged for safety", "in conflict" and "not as invoiced", container numbers in the case and the head no longer break across lines, the reply card's hint is one line shorter, the form's examples name a vessel and a line the operator holds, the plan of 30 Nov 2026 is titled like the others, figures and their units stay together in the case text, and the search box's hint fits. The final run passed all 15 scenarios (580 checks), with no console error, page error or failed request, and left both ports free.

A person has not yet looked at the desk. The look so far is the test's own screenshots at 1440 and 390 wide, in light and in dark, read at full size by the builder.

Not yet done: a run against real agents on a platform; container numbers kept whole in the agent's own text, which waits on the engine (see above).

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the four instructions |
| `cases.json` | The twenty-three demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
