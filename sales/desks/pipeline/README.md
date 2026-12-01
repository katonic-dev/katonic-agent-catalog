# Pipeline desk

The settings folder that turns the Katonic case desk into the pipeline desk of a company's sales team. Three kinds of case sit in one queue: an account owner's stalled deal list, an owner's forecast for the quarter running, and the renewal of a maintenance subscription. Each kind goes to its own agent. The sales director or the renewals manager decides. Product and Policy Q&A, the fourth agent of the group, is answered in chat and has no desk.

Tarnwell Group (an invented company), its account owners, customers, opportunities, activities, quotas, calls, subscriptions, usage records and support cases are invented.

## The three kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Stalled deals | [Stalled Deal List](../../agents/stalled-deal-list/README.md) | The owner and the open opportunities with their stage and close date, on the company's date | One row for each open opportunity in order of close date: the last activity and the days since it against the stage's limit, a close date passed, a late record, the activities against the calendar, a deal on hold, by the stalled deal rules SD-1 to SD-9 | The sales director |
| Forecast | [Forecast Preparation](../../agents/forecast-preparation/README.md) | The owner, the quarter, the quota, closed won, commit, best case and pipeline, and the call | One row each for the quota, closed won, commit, the commit stages, best case and pipeline, the forecast and gap, and the call against the forecast, by the forecast rules FO-1 to FO-9 | The sales director |
| Renewal | [Renewal Preparation](../../agents/renewal-preparation/README.md) | The subscription with its account, sites, renewal type, term, usage, price and support cases | One row each for the term and notice, the renewal type, the usage, the price after the capped uplift, the support cases and the usage record, by the renewal rules RW-1 to RW-9 | The renewals manager |

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in a few lines and then repeats, word for word, the "How to work", "Output", "The marks" and "What you do not do" sections of the agent's `instructions.md`, so the two stay in step. The case carries the message the agent's own tests send: "List the stalled deals of EMP-3040.", "Prepare the forecast of EMP-3040 for 2026-Q4." or "Prepare the renewal of SUB-2301." The agent reads the record itself from the company's sales system.

Each of the three agents is built as a workflow of fixed steps whose first Code step takes one pattern from the message: an employee id, an employee id and a quarter, or a subscription id. So no instruction holds an id or a quarter of that pattern, and each case's account names only its own owner and its own quarter, or its own subscription. A forecast case names the person who submitted the call by name only, without the employee id.

## What the desk does not do

A decision on this desk records that the sales director or the renewals manager accepts, sends back or sets aside the agent's draft, and nothing more. It contacts no owner and no customer, changes no deal's stage, close date or forecast category, submits no forecast, changes no call, renews no subscription, changes no price and sends no renewal quote. The desk calls no change operation of the company. "Accept the list" records that the sales director follows up with the owner. "Accept the forecast" records that the sales director submits the team's forecast. "Back to the owner" records that the owner is to look at the call again, and the case waits. "Renew as it stands" and "Renew with a review" record that the renewals manager prepares the renewal quote in the sales system, after the review where there is one. The person who entered a case cannot decide it.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above, and within a kind in the order of the scenario list: the five owners, or the five subscriptions, then the forecast of a quarter that is not running, then the id not held. Each line has the title (the kind, the record and the person or the customer), when (Monday's run, the quarter running, the notice date, or entered by hand) and the status.
- **A chip of its own**, one for each case, the first that fits: "Control point" in blue, "Records disagree" in the brand colour, "Rules silent" in amber. In the queue and in the head of the case, which names the records in a few words. Control point: the stalled deals of EMP-3351 (ACT-1621 recorded 11 days after its date), the forecast of EMP-3351 (the call submitted by Wilhelmina Corrow, not the owner) and SUB-2303 (the usage record changed by the account's owner after it closed). Records disagree: the stalled deals of EMP-3352 (the activities and the calendar's CAL-4412), the forecast of EMP-3352 (the quota record and the quota letter) and SUB-2304 (the record and clause 4 of the signed contract). Rules silent: the stalled deals of EMP-3353 (OPP-1505 on hold), the forecast of EMP-3353 (OPP-1551 over three years) and SUB-2305 (month to month). The chip names records only and accuses no one. A closed case shows no chip.
- **The case beside the draft.** On a phone the case is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the proposal in one line. Each part of the count is a button: pressing "1 stalled" shows only those rows, and "Show all rows" brings the rest back. A row's lines read "The records show" and "Rule".
- **The register** afterwards: case, kind, decision, who, when, the note and the draft version.

### The marks

| Kind | Mark | Shown as |
|---|---|---|
| Stalled deals | active | Quiet: grey, a tick. Days exactly at the stage's limit are active |
| Forecast | given, met, stands | Quiet: grey, a tick. A call exactly 10.0% above or below the forecast stands |
| Renewal | met, within | Quiet: grey, a tick. A notice date of today is in time, and usage of exactly 50.0% is not low use |
| Every kind | nothing found | Quiet: grey, a dash |
| Forecast | not met | Red, a cross: a committed deal at an earlier stage than negotiate |
| Stalled deals | stalled, close date passed | Amber, an exclamation mark: a deal to follow up, not a broken rule |
| Forecast | differs | Amber, an exclamation mark: a call to take back to the owner, not a broken rule |
| Renewal | low use, capped, review, passed | Amber, an exclamation mark: a level to act on, not a broken rule |
| Every kind | control point | Blue, an exclamation mark: a record the rules name for a second look. It says nothing about any person |
| Every kind | disagree | The brand colour, a not-equal sign: two records differ and a person settles it |
| Every kind | rules silent | Amber, a question mark: nothing is guessed |

A mark that is not a failure is never red with a cross, and no mark is green. No demo case has the mark passed: the sales system gives it where a renewal's notice date has gone by, and none has.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Stalled deals | Accept the list | The list is accepted; the sales director follows up with the owner |
| Forecast | Accept the forecast | The forecast is accepted; the sales director submits the team's forecast |
| Forecast | Back to the owner | What the owner must look at again. The case waits; what came back is added and the agent prepares the forecast again |
| Renewal | Renew as it stands | The renewals manager prepares the renewal quote in the sales system |
| Renewal | Renew with a review | The renewals manager prepares the renewal quote after a review of the usage or the open cases |
| Every kind | Settle a record first | The record to settle and who settles it. The case waits; what was settled is added and the agent drafts again |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has. On a stalled deal list, "nothing stalled" and "deals to follow up" each mark "Accept the list". On a forecast, "the call stands on the records" marks "Accept the forecast", and "back to the owner, the call differs from the records" marks its own button. On a renewal, "renew as it stands" and "renew with a review" each mark their own button. On every kind, "a control point first" and "the records disagree" mark "Settle a record first", and "the rules do not cover it" marks no button: the person who decides records the ruling in the note. Every decision takes a note. The server refuses a decision the kind does not offer.

## The nineteen demo cases

In the order of the queue. Every figure is what the invented company returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| Stalled deals, EMP-3040 | Four open opportunities, all active; OPP-1514 10 days since ACT-1601, exactly the limit of 10 for negotiate, not stalled. Nothing stalled |
| Stalled deals, EMP-3041 | OPP-1502's close date of 25 Nov 2026 has passed; OPP-1542 12 days since ACT-1605, more than 10 for negotiate. Deals to follow up |
| Stalled deals, EMP-3351 | OPP-1503 control point: ACT-1621, a call dated 18 Nov 2026, recorded on 29 Nov 2026 at 17:30, 11 days after its date. A control point first |
| Stalled deals, EMP-3352 | OPP-1512 disagree: 13 days by ACT-1610, stalled; 4 days by the calendar's CAL-4412, active; neither chosen. The records disagree |
| Stalled deals, EMP-3353 | OPP-1505 on hold at the customer's request, rules silent. The rules do not cover it |
| Stalled deals, EMP-3399 | Not held: two sentences |
| Forecast, EMP-3040, 2026-Q4 | Forecast USD 108,000.00, gap USD 42,000.00; the call USD 118,800.00, 10.0% above, exactly the limit, stands. The call stands on the records |
| Forecast, EMP-3041, 2026-Q4 | OPP-1502 in commit at propose, not met; forecast USD 66,742.00; the call 19.9% above, differs. Back to the owner |
| Forecast, EMP-3351, 2026-Q4 | The call submitted by Wilhelmina Corrow (EMP-3350), not the owner: control point. A control point first |
| Forecast, EMP-3352, 2026-Q4 | Quota USD 140,000.00 by the record and USD 160,000.00 by the letter; the gap USD 16,745.00 and USD 36,745.00. The records disagree |
| Forecast, EMP-3353, 2026-Q4 | OPP-1551 over three years: forecast USD 140,336.00 with the whole value, USD 82,736.00 with the first year; the call differs one way and stands the other. The rules do not cover it |
| Forecast, EMP-3040, 2027-Q1 | The system's sentence: a forecast is prepared for the quarter running, 2026-Q4; 2027-Q1 is not it. Nothing saved |
| Forecast, EMP-3399, 2026-Q4 | Not held: two sentences |
| SUB-2301 | Notice date 2 Dec 2026; usage 24 of 48, exactly 50.0%, not low use; new price USD 29,721.60. Renew as it stands |
| SUB-2302 | Notice date 30 Nov 2026, today, in time; 31.3%, low use; the index 6.4% capped at 5.0%, USD 20,160.00; two cases open. Renew with a review |
| SUB-2303 | Usage record control point: changed by Rollo Fenwick (EMP-3353), the account's owner, from 36 to 42 on 25 Nov 2026, after it closed. A control point first |
| SUB-2304 | Notice date 31 Dec 2026 by the record, 30 Nov 2026 by the signed contract's clause 4; neither chosen. The records disagree |
| SUB-2305 | Month to month since 30 Jun 2026, rules silent. The rules do not cover it |
| SUB-2399 | Not held: two sentences |

The forecast of a quarter that is not running (EMP-3040 for 2027-Q1) is not in the desk table of the pack's specification. It is here because it shows the system's set reply, as the procurement desks show theirs.

## What the engine cannot do here

- **One chip per case**, the first flag that fits, so a case whose rows hold two of control point, disagree and rules silent would show only the first. No demo case holds two.
- **A kind's count shows a zero for each mark it lists**, so each kind lists only the marks worth a zero: stalled, close date passed, control point, disagree and rules silent for a stalled deal list; not met, differs, control point, disagree and rules silent for a forecast; low use, capped, review, control point, disagree and rules silent for a renewal.
- **The count's words are one setting for the whole desk**, so a mark has the same words in the count on every kind.
- **The buttons follow the order of the desk's whole list of decisions, not the kind's own list**, so the decisions are listed in the order each kind should show them.
- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.
- **A case not held still shows the buttons of its kind.** The person sends it back or removes it. So does the forecast of a quarter that is not running.
- **The answer box of a waiting case has one label for every kind**: "What was settled or completed".
- **The register shows the desk's own decision only**: what the sales director or the renewals manager then does in the sales system is not read back.

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e), as the procurement desks. The settings use `routing` with decisions, marks, mark hints and row labels for each kind, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.rowFilter`, `draft.summaryAboveRows`, `case.flags` with three chips, `case.foldOnPhone`, `desk.documentLinkLabel`, `intake.fields[].options`, and `waitingStatuses` with the reply settings.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/sales/desks/pipeline/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
STALLED_DEAL_LIST_AGENT_ID=<id of Stalled Deal List> \
FORECAST_PREPARATION_AGENT_ID=<id of Forecast Preparation> \
RENEWAL_PREPARATION_AGENT_ID=<id of Renewal Preparation> \
KATONIC_AGENT_ID=<any of the three, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `Stalled deals`, `Forecast` or `Renewal`. If a kind's variable is empty, drafting such a case fails and says which variable to set. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply: the instruction repeats the agent's sections word for word, so change the agent and write the instruction again.

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `Stalled deals, EMP-3040:`, `Forecast, EMP-3040, 2026-Q4:` or `SUB-2301:`). Each full reply is the reply the agent's workflow form writes: its `step.py` was run against the invented company at 30 Nov 2026, read the case, built the draft, had it saved by a fresh copy of the company and wrote the reply in the Output shape of the agent's instructions; then its Saved line was put in the stand-in's words, that nothing was saved. Every id, date, figure and sentence of the system in it is what the company returns. The short replies are the two sentences the instructions set for an id not held, and the system's sentence for a quarter that is not running.

```bash
DESK_CONFIG=../katonic-agent-catalog/sales/desks/pipeline/desk.config.json PORT=8822 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:8822`, `PORT=8821`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the company's sales system sends it to `POST /api/intake` with the intake token, from its clocks: each Monday a stalled deal list for each owner, each Friday a forecast for each owner, each day a renewal for each subscription coming up. Their events carry an id, not the desk's fields, so a small adapter is needed. It is not written here.

## How it was tested

On 1 December 2026 the desk was run against the engine's stand-in platform through the desk's own API, on the engine's `main` at commit 4510e5e, with the desk and the stand-in each on a free local port: the nineteen demo cases in the order of the queue, each drafted by the agent its kind names, with its rows, marks, proposal and chip set against its canned reply, the button each proposal marks, and the decisions each kind offers; a decision of every kind on a case it fits (accept the list, accept the forecast, back to the owner with what came back and the draft again, renew as it stands, renew with a review, settle a record first, send back with the draft again as the redo, a removal); decisions a kind does not offer, refused by the server; the register; and a case entered by hand, with four eyes and a form with no kind. All 280 checks passed. Before that, a script set every canned reply against the scenario list and against the agents' own test checks (260 checks), with no fault. The company's own tests keep the settings in step: [`test_desk_sales_pipeline.py`](../../../demo-company/tests/test_desk_sales_pipeline.py) holds each canned reply to the reply the workflow's `step.py` writes against the company, each case to its agent's test message with one id for the workflow's first step, and each instruction to the agent's sections word for word.

Not run: a headless browser through the screens (no browser automation was at hand), so the themes, the phone-width window, the row filter, search and the look of the marks and chips have not been seen; and a run against real agents on a platform. A person has not yet looked at the desk.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the three instructions |
| `cases.json` | The nineteen demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
