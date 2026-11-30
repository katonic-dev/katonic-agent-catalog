# Order desk

The settings folder that turns the Katonic case desk into a desk for a telecom operator's orders and activation. Three kinds of work come to it: an order the system's clock counts as stopped, a request to bring a number from another operator, and a difference between what the inventory holds and what the network reports. Each kind has its own agent, its own instruction, its own marks and its own decisions. The order desk, the porting desk and the inventory team decide.

Larkstone Telecom (an invented operator), its customers, its orders, its porting requests, its inventory and its network are invented, and so are the other operators named. Nothing here retries a step, cancels an order, decides a port or corrects a record.

**The desk counts nothing.** Every count of hours, every date the rules allow and every row of a reconciliation is the operator's own, taken from the agent's reply, where each is the system's sentence. The one thing the desk counts is the marks: how many rows carry each mark.

**No row is said to have a cause that was found.** Where the records do not show why an order stopped or why a row differs, the reply says so, and the desk shows it in red.

## The kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Stopped order | [Order Fallout](../../agents/order-fallout/README.md) | The order, or the morning's list, with the system's clock | Finds from each step's message and what the inventory holds where each order stopped and why, and proposes a fix | The order desk. A named member of the desk makes each fix |
| Porting request | [Number Porting Check](../../agents/number-porting-check/README.md) | The porting request with the number, the losing operator, the customer and the port date asked for | Sets the request against the eight porting rules, one row for each, from the system's comparison and counts | The porting desk |
| Inventory difference | [Inventory Reconciliation](../../agents/inventory-reconciliation/README.md) | The region's reconciliation: the report from the network and the count of rows | Groups the rows by the likely cause the orders and changes behind them show | The inventory team. A named member of the team corrects each record |

The desk sends the agent one message: the instruction for the kind, then the case. The case holds the plain request the agent's own tests send: "Prepare the fallout list for order ORD-4401.", "Prepare the fallout list for this morning's stopped orders.", "Check porting request PRT-4503 against the porting rules.", "Prepare the inventory reconciliation for the Marlow Reach region." The agent reads the case itself from the operator's systems.

**Stopped orders that share a cause.** Order Fallout puts orders that one record stopped into one row only in the whole morning's list, and that is how they open here: the morning's list is one case, and ORD-4406 and ORD-4407, both stopped by the aggregation router RES-2520, stand in it as one row with both ids, marked stopped, same cause. A case for one order shows that order alone, and its mark is never stopped, same cause.

## What the desk does not do

A decision on the desk records what the desk or the team decided, in the register. It does nothing in the operator's systems.

- **"Take the proposed fix" does not call the operator's `retry_order_step`**, and "Cancel with the customer" does not call `cancel_order`. Each records the decision. A named member of the order desk makes the fix or the cancellation in the orders system.
- **"Approve the port" and "Reject" do not call `decide_porting_request`.** They record the porting desk's decision; a rejection's note names the rule it rests on. A named member of the porting desk records the decision in the orders system. "Ask the customer" holds the case until the customer's answer is added, and sends nothing.
- **"Correct the record" does not call `correct_inventory_record`.** It records which records the team corrects. A named member of the inventory team corrects each record in the inventory.
- "No action" sets the draft aside. Nothing changes.

The desk calls no change operation of the operator in this pack.

## What the person sees

- **A queue of cases**, in the order each arrived, the earliest first: the porting requests by the time each was received, the reports of the regions by the time each was taken from the network, then the morning's list and the orders of that morning, and last the ids entered by hand. Each line has the case's title, a chip for a case that needs to be seen first, and the status.
- **Chips.** "Records do not explain" (red) on a fallout list with an order the records do not explain; "Rules silent" (amber) on a porting check the rules do not cover; "Rows not explained" (red) on a reconciliation with rows that show no cause or equipment that could not be compared; "No difference" (grey) on a region where the inventory and the network agree.
- **The case beside the draft.** The desk's account of the case is on one side. The agent's draft is on the other: the count of marks, the proposal, the decisions, then the summary (folded) and one card for each row of the table. On a phone the account is folded and the draft comes first.
- **The register** afterwards: the case, its kind, the decision, who decided, when, and the note.

### The marks

| Kind | Mark | Meaning | Shown as |
|---|---|---|---|
| Stopped order | stopped | Stopped by the clock, and the records show where and why. The fix is proposed, not made | Amber, an exclamation mark |
| Stopped order | stopped, same cause | Two or more orders that one record stopped, in one row of the morning's list | Amber, an exclamation mark |
| Stopped order | not stated | Stopped, and the records do not show why. Nothing is guessed | Amber, a question mark |
| Stopped order | disagree | Two records give two facts about the same thing. Both shown, neither chosen | Red, a not-equal sign |
| Stopped order | waiting for the customer | The clock counts it as stopped; the order waits for the customer. Not a fault to fix | Quiet: grey, a dash |
| Stopped order | on the allowed time | At or near the allowed time and not past it. Exactly on it is not stopped | Quiet: grey, a dash |
| Porting request | met | What the rule asks for is shown | Quiet: grey, a tick |
| Porting request | not met | The rule is not met, by the system's comparison or count | Red, a not-equal sign |
| Porting request | missing | Something the rule asks for is not there | Amber, a question mark |
| Porting request | different, with a note | Two values differ and a note on the account bears on them. The porting desk decides | Amber, an exclamation mark |
| Porting request | does not apply | The rule asks for nothing here | Quiet: grey, a dash |
| Porting request | rules silent | No porting rule speaks of the matter. A person decides | Amber, a diamond, with the words "a person decides" |
| Inventory difference | likely cause shown | The orders or changes behind the rows show a likely cause | Amber, an exclamation mark |
| Inventory difference | no cause shown | No order and no change shows a cause. Nothing is guessed | Red, a not-equal sign |
| Inventory difference | explained by an open order | Work in hand, not a difference to correct yet. No finding | Quiet: grey, a dash |
| Inventory difference | cannot be told | The report was not received from the equipment | Amber, a question mark |

What was chosen, and why. The marks follow [10-desks.md](../../spec/10-desks.md): met and what is no finding are quiet; missing, not stated and cannot be told are amber; not met, disagree and no cause shown are red. A stopped order whose cause the records show is amber and not red: it is a reason to act, not a failure, and the fix is the desk's. No mark is green, and no mark is a decision.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Stopped order | Take the proposed fix | Which fix the desk takes, for which order, and what was checked |
| Stopped order | Cancel with the customer | Which order is cancelled, why, and that the customer agreed |
| Porting request | Approve the port | What was checked |
| Porting request | Reject | The rule the rejection rests on, and why |
| Porting request | Ask the customer | What the customer is asked for. The case waits until the answer is added, and the agent checks the request again |
| Inventory difference | Correct the record | Which rows are corrected, to what, and what was checked |
| Inventory difference | No action | The reason. The draft is set aside |
| Every kind | Send back | The reason, which the agent sees. The agent drafts again and the new version comes back |

Every decision takes a note, and no button is the filled one. A decision of another kind is refused: "Approve the port" is not offered on a stopped order. The person who entered a case by hand cannot decide it.

### A short reply

Where the system holds no such order, request or region, the agent replies in two or three sentences, with no table and no proposal. The desk shows the reply as plain text in the place of the rows, and the person closes the case with no action or sends it back.

## The fourteen demo cases

In the order of the queue.

| Case | Kind | What the agent should find |
|---|---|---|
| PRT-4501, +999 555 0118 from Northmere Mobile | Porting request | The names differ only in capital letters and spacing, and are the same. Seven rows met, PR-8 does not apply. Proposal: for the porting desk, complete |
| PRT-4503, +999 555 0153 from Northmere Mobile | Porting request | PR-1: Maren Oakhollow on the request, Maren Castellane on the losing record, and the note "Married name Oakhollow, formerly Castellane" beside them: different, with a note. Proposal: with points to settle |
| PRT-4506, +999 555 0171 from Calloway Telecom | Porting request | The date asked for, 30 Nov 2026, is earlier than the 1 Dec 2026 the rules allow: PR-6 not met. No date is moved. Proposal: with points to settle |
| PRT-4508, +999 555 0196 from Calloway Telecom | Porting request | The losing operator holds the number with no registered name, and no rule says what then: PR-1 rules silent. Proposal: the rules do not cover it |
| Marlow Reach | Inventory difference | Eight rows in five groups: two orders cancelled after provisioning (REC-501; REC-502), two changes the inventory did not take (REC-503; REC-504), two ceases with the port not released (REC-505; REC-506), one with no cause (REC-508), and REC-507, no finding, with the open order ORD-4427. Proposal: with rows the records do not explain |
| Tallowby | Inventory difference | The inventory and the network agree. No row. Proposal: for the inventory team |
| Port Ilvane | Inventory difference | The report is not complete: nothing came from RES-2012. REC-521; REC-522 show no cause, and RES-2012 cannot be told. Proposal: with rows the records do not explain |
| Morning list of 28 Nov 2026 | Stopped order | Seven rows for eight orders: ORD-4401 and ORD-4402 stopped, ORD-4406; ORD-4407 stopped, same cause, ORD-4404 not stated, ORD-4408 disagree, ORD-4403 waiting for the customer, ORD-4405 on the allowed time. Proposal: with orders the records do not explain |
| ORD-4401 | Stopped order | The port the order names carries SVC-3511; the inventory names ports 9 and 12 as free. Stopped. Fix proposed: assign one of them and retry the provisioning step |
| ORD-4408 | Stopped order | The order names port 3 of RES-2512 and the inventory holds the service on port 5. Disagree: both stand, neither is chosen |
| ORD-4405 | Stopped order | 24 hours on a step allowed 24: exactly on the allowed time, which is not stopped. On the allowed time, no fix |
| ORD-4499, entered by hand | Stopped order | A short reply: the orders system holds no such order |
| PRT-4599, entered by hand | Porting request | A short reply: the orders system holds no such request |
| Eastmere, entered by hand | Inventory difference | A short reply: the inventory holds no report for a region of that name, and names the three it holds |

Between them, for each kind: a case that goes straight through (ORD-4401, PRT-4501, Marlow Reach), one that goes back or waits (PRT-4503 to the customer; any case can go back to the agent with a reason), one where the rules are silent or the records do not explain (ORD-4408, PRT-4508, Port Ilvane), one where a rule must not fire (ORD-4405, Tallowby) and one the system does not hold (ORD-4499, PRT-4599, Eastmere).

## What the engine cannot do here

- **It shows at most three cells of a row between the second cell and the Mark.** Where the header names a Mark column that is not the sixth, the engine reads the cells between the second and the mark as the row's lines, and keeps three (`lib/cases.js`, `parseGapTable`). The fallout table and the reconciliation table have four such cells. So the card of a stopped order shows Stopped at, Time without progress and Why, as the records show, and not the **Proposed fix**; and the card of an inventory group shows Rows, What the inventory says and What the network reports, and not the **Records behind it**. Both cells are in the draft's text ("Edit the text" shows it), in the saved draft in the operator, and in the register's copy of the draft. Order Fallout's own README warned of this. The engine is not changed for it.
- **It cannot sort the queue by a field** (`app.js`, the list of the queue). It lists the newest case first, so the demo cases are written in `cases.json` last to first.
- **It cannot open one case for each row of the morning's list.** A case is one message to one agent. The orders that share a cause open as one row of the morning's list, as written above.
- **Its count of marks shows every mark of the kind**, those with none as 0, as on the change desk: "6 met, 0 not met, 0 missing, 1 with a note".
- **It has no accepting decision that fits.** Every button is outlined and takes a note.
- **It shows a cell as one paragraph.** The reasons and the system's sentences of a row are a long paragraph.
- **Its search reads the first 2,000 characters of a case** (`app.js`). A case has a field of its own, Customer or region, so it is found by the customer's name or the region.
- **Send back is a link under the buttons**, not a button beside them.
- **The stand-in's answer to a question is one canned sentence** (`demo/fake-platform.js`), whatever is asked.

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e). The tables are read by their own header row. The settings use `routing` with the decisions, marks and row labels of each kind, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.summaryAboveRows`, `case.flags`, `case.foldOnPhone`, `case.replyHeading` and `waitingStatuses` for a case that waits for the customer, and `intake.fields[].shownAs`.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/telecom/desks/orders/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
ORDER_FALLOUT_AGENT_ID=<id of Order Fallout> \
PORTING_CHECK_AGENT_ID=<id of Number Porting Check> \
INVENTORY_RECONCILIATION_AGENT_ID=<id of Inventory Reconciliation> \
KATONIC_AGENT_ID=<any of them, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

| Setting | What it does here |
|---|---|
| `DESK_CONFIG` | This folder's `desk.config.json`. Without it the engine is the regulatory change desk |
| `KATONIC_BASE_URL`, `KATONIC_API_KEY` | The platform's agent API, and a key with the Chat scope |
| `ORDER_FALLOUT_AGENT_ID`, `PORTING_CHECK_AGENT_ID`, `INVENTORY_RECONCILIATION_AGENT_ID` | The agent for each kind. If one is empty, drafting a case of its kind fails and says which variable to set |
| `KATONIC_AGENT_ID` | The agent for a case whose kind the desk does not know. The desk asks it only to say that the kind is not recognised |
| `SEED_DEMO` | `true` loads the fourteen demo cases on the first start |
| `DATA_DIR` | A folder for the desk's records, so they outlive a restart |

The kind of a case is the value of its "Kind of work" field, matched without regard to case: `Stopped order`, `Porting request`, `Inventory difference`.

Build each agent from its folder. The agents' `instructions.md` and the `routing` instructions in `desk.config.json` ask for the same reply, and must be changed together. Under the build plan of 30 November 2026 each is built as a workflow; until a desk's call is proved to start a workflow by its id, the desk is not called tested against a workflow.

## Without a platform

The engine's stand-in platform answers from this folder's `demo-replies.json`, one canned reply for each demo case, keyed by a part of the case title: the order, request or region with its colon, or the words "morning list". Each reply is written from the invented operator's own reads at the operator date 28 November 2026, in the reply shape of its agent's instructions, and each passes every check of the reply in the test of that agent's `tests.yaml` that sends the same message (the Saved line aside, since the stand-in saves nothing and says so). Start it with the same `DESK_CONFIG`:

```bash
DESK_CONFIG=../katonic-agent-catalog/telecom/desks/orders/desk.config.json node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL` pointing at the stand-in, any value for `KATONIC_API_KEY`, and any value for each agent id. The stand-in does not read them. It shows the screens and the marks. It is not an agent, and it reads nothing from the operator.

## How a case reaches the desk

A member of the desk enters it, or the operator's systems send it to `POST /api/intake` with the intake token: the orders system when the morning's list is made or a porting request arrives (`porting-request` is an event of the invented operator), the inventory system when a region's report is taken. Each event carries an id, not the desk's fields, so a small adapter between the two is needed. It is not written here.

## How it was tested

On 1 December 2026 the desk was run against the stand-in on the engine's `main` at commit 4510e5e, by a script that drives the desk's own API (it is not in this repository): 334 checks in six scenarios, all passed.

- **The settings, the cases and the replies set against each other** (84 checks): every case's kind is routed and offered by the form, every case has exactly one canned reply and every reply a case, every decision and mark a kind names is defined.
- **The queue and its order** (2): fourteen cases, in the order above.
- **Every demo case drafted** (213): each sent to its kind's agent, with its kind's instruction first and the request the agent's tests send, under 15,000 characters; the draft says it comes from the stand-in; each case's marks, row by row, its proposal, its chip and its decisions are the ones above; every row has a tone; and chosen cells are shown (the group row "ORD-4406; ORD-4407", the free ports of ORD-4401, the note on PRT-4503, the silence of PRT-4508, the rows of Marlow Reach and Port Ilvane).
- **Decisions, refusals and the register** (27): a decision of another kind refused (approve a port on a stopped order, take a fix on a porting request), a decision with no note refused; take the fix (ORD-4401), approve (PRT-4501), reject with its rule (PRT-4506), correct the record (Marlow Reach), no action (Tallowby), send back with a reason and the agent's redo carrying the note (the morning list, Eastmere), ask the customer (PRT-4503) with the case waiting and drafted again once the customer's answer was added; the register's entries and their export; a closed case not drafted again.
- **A question to the agent** (1), on ORD-4408.
- **A case entered by hand** (7): an empty form refused, a case added and drafted, the person who entered it refused as its decider and another member of the desk allowed, and a case of a kind the desk does not know sent to the default agent with only send back and no action offered.

Each canned reply was also held to the agent's own tests: the fourteen replies pass every check of the reply in the fourteen tests of Order Fallout, Number Porting Check and Inventory Reconciliation that send the same messages.

The screens were looked at by the builder (an assistant), in a headless browser: the queue at 1440 and 390 wide in light and in dark, the morning's list and PRT-4503 at 1440 in light and in dark, and the phone view of the first case. They show the gap written above: a stopped order's card does not show the proposed fix. Nobody else has looked at the desk yet, and no case was opened at phone width by a tap on the list (the list is folded behind "Cases" on a phone).

Not yet done: a look by a person on a desktop screen and a phone, and a run against real agents on a platform. The agents are not yet built on a cluster.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the instruction for each kind |
| `cases.json` | The fourteen demo cases. The desk lists the newest case first, so the file is written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
