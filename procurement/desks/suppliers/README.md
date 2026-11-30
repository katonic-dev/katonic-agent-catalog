# Supplier desk

The settings folder that turns the Katonic case desk into the supplier desk of a company's procurement team. Four kinds of case sit in one queue: the check of a prospective supplier's onboarding, a supplier's quarterly scorecard, the review of a supplier's risk record, and the check of a supplier's catalogue prices for a month. Each kind goes to its own agent. The procurement lead, the category manager or the buyer decides.

Tarnwell Group (an invented company), its suppliers, prospective suppliers, staff, checks, receipts, invoices, orders, risk entries and price lines are invented.

## The four kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Supplier onboarding | [Supplier Onboarding Check](../../agents/supplier-onboarding-check/README.md) | The onboarding check as held: the prospective supplier, its documents, the screening record and the bank's letter | One row each for the documents held, each expiry, the insurance cover, the screening record, the bank's letter, an account held elsewhere, the declarations of interest and the country, by the onboarding rules OB-1 to OB-9 | The procurement lead |
| Supplier scorecard | [Supplier Performance Scorecard](../../agents/supplier-performance-scorecard/README.md) | The quarter's goods receipts and invoices of one supplier | One row each for on-time delivery, quality, invoice accuracy, the weighted score and the receipt check, then a row for each receipt the records disagree on and each promised date the company moved, by the performance rules SP-1 to SP-9 | The category manager |
| Supplier risk | [Supplier Risk Review](../../agents/supplier-risk-review/README.md) | The supplier's risk entries, its account on file and its bank change requests | One row for each certificate or insurance entry, the spend share, the changes, the quality incidents, the rating, each entry of another kind and each open bank change request, then the band, by the supplier risk rules SR-1 to SR-9 | The procurement lead |
| Catalogue prices | [Catalogue Price Check](../../agents/catalogue-price-check/README.md) | The supplier's catalogue items with their price lines, and its invoices and orders of the month | One row for each line checked, a row for each price line created after the line it prices, then the month's overcharge, by the catalogue price rules CP-1 to CP-9 | The buyer |

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in a few lines and then repeats, word for word, the "How to work", "Output", "The marks" and "What you do not do" sections of the agent's `instructions.md`, so the two stay in step. The case carries the message the agent's own tests send: "Check supplier onboarding SOB-8201.", "Score supplier VEN-504 for 2026-Q3.", "Review supplier risk for VEN-504." or "Check catalogue prices for VEN-525 for November 2026." The agent reads the record itself from the company's procurement system.

## What the desk does not do

A decision on this desk records that the procurement lead, the category manager or the buyer accepts, sends back or sets aside the agent's draft, and nothing more. It onboards, approves, refuses and blocks no supplier, adds no vendor to the register, changes no supplier's status, terms or prices, raises no price query, records nothing on the supplier risk register or the scorecard record, and writes to no supplier or employee. The desk calls no change operation of the company. "Accept the check" on an onboarding records that the procurement lead onboards or refuses the supplier in the procurement system. "Accept the scorecard" records that the category manager keeps the supplier as approved, holds a review with it or starts an improvement plan, on the scorecard record. "Accept the review" records that the procurement lead records the action (none, watch or act now) on the supplier risk register. "Accept the check" on a price check records that the buyer raises a price query with the supplier, or asks for price lines to be renewed or added, in the procurement system. The person who entered a case cannot decide it.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above. Onboarding checks come oldest submitted first; scorecards, risk reviews and price checks come in the order of the scenario list, with the quarter not yet ended after the complete quarter and the clock's run for last month before the current month; the ids not held come last in each kind. Each line has the title (the record and the supplier), when (submitted, quarter ended, review asked, month to date, the clock's run, or entered by hand) and the status.
- **A chip of its own**, one for each case, the first that fits: "Control point" in blue, "Records disagree" in the brand colour, "Rules silent" in amber. In the queue and in the head of the case, which names the records in a few words. Control point: SOB-8203 (an account held by VEN-529; DOI-8701 names the owner), SOB-8205 (a possible screening match, quoted and not weighed), SCO-VEN-537-2026-Q3 (GR-7246 recorded by the order's requester), VEN-501 (BCR-7401 open) and VEN-537 for November 2026 (CPL-8509 created after the line it prices). Records disagree: SOB-8204, SCO-VEN-512-2026-Q3, VEN-507 and VEN-518 for November 2026. Rules silent: SCO-VEN-501-2026-Q3, SCO-VEN-504-2026-Q4, VEN-511 and VEN-512 for November 2026. SOB-8205 shows the control point chip, and its head names the rules silent row too. The chip names records only and accuses no one. A closed case shows no chip.
- **The case beside the draft.** On a phone the case is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the proposal in one line. Each part of the count is a button: pressing "4 not met" shows only those rows, and "Show all rows" brings the rest back. A row's lines read "The records show" and "Rule".
- **Only the last four digits of a bank account**, as the company gives them.
- **The register** afterwards: case, kind, decision, who, when, the note and the draft version.

### The marks

| Kind | Mark | Shown as |
|---|---|---|
| Supplier onboarding | met | Quiet: grey, a tick. A document expiring exactly on the 30th day, a cover exactly the limit and a screening record exactly 30 days old meet it |
| Supplier scorecard | on target, keep as approved | Quiet: grey, a tick. A rate exactly on its target is on target |
| Supplier risk | clear | Quiet: grey, a tick. An expiry on the 61st day and a share of exactly 70.0% are clear |
| Catalogue prices | within tolerance | Quiet: grey, a tick. A price exactly 1.0% above is within |
| Every kind but catalogue prices | nothing found | Quiet: grey, a dash |
| Supplier onboarding | not met | Red, a cross: the rule is not kept |
| Catalogue prices | over tolerance | Red, a cross: more than 1.0% above, with the overcharge |
| Supplier scorecard | below target, review, improvement plan | Amber, an exclamation mark: a level to act on, not a broken rule. A score of exactly 75.0 is review |
| Supplier risk | watch, act | Amber, an exclamation mark: a level to act on, not a broken rule |
| Catalogue prices | expired, not in catalogue | Amber, an exclamation mark: a gap to fill, not a broken rule |
| Every kind | control point | Blue, an exclamation mark: a record the rules name for a second look, in a row of its own. It says nothing about any person |
| Every kind | disagree | The brand colour, a not-equal sign: two records differ and a person settles it |
| Every kind | rules silent | Amber, a question mark: nothing is guessed |

A mark that is not a failure is never red with a cross, and no mark is green. The count says "at a control point", "where records disagree", "where the rules are silent", "to act on", "to watch" and "not in the catalogue" for six marks, so it reads the same for one row or several.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Supplier onboarding | Accept the check | The check is accepted; the procurement lead onboards or refuses the supplier in the procurement system |
| Supplier onboarding | Back to the supplier onboarding officer | What the officer must complete or obtain. The case waits; what came back is added and the agent checks again |
| Supplier scorecard | Accept the scorecard | The scorecard is accepted; the category manager keeps the supplier as approved, holds a review or starts an improvement plan, on the scorecard record |
| Supplier risk | Accept the review | The review is accepted; the procurement lead records the action (none, watch or act now) on the supplier risk register |
| Catalogue prices | Accept the check | The check is accepted; the buyer raises a price query, or asks for price lines to be renewed or added, in the procurement system |
| Every kind | Settle a record first | The record to settle and who settles it. The case waits; what was settled is added and the agent drafts again |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has. On an onboarding, "ready to decide" marks "Accept the check" and "back to the supplier onboarding officer to complete the record" marks its own button. On a scorecard, "keep as approved", "review with the supplier" and "an improvement plan" each mark "Accept the scorecard", as the action is the band the scorecard gives. On a risk review, "no action", "watch" and "act now" each mark "Accept the review". On a price check, "prices as contracted", "a price query for the supplier" and "price lines to renew or add" each mark "Accept the check". On every kind, "a control point first" and "the records disagree" mark "Settle a record first", and "the rules do not cover it" marks no button: the person who decides records the ruling in the note. Every decision takes a note. The server refuses a decision the kind does not offer.

## The twenty-nine demo cases

In the order of the queue. Every figure is what the invented company returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| SOB-8201 | Every row met: the insurance certificate expires exactly on the 30th day, 30 Dec 2026; cover exactly USD 1,000,000.00; the screening record exactly 30 days old. Ready to decide |
| SOB-8202 | Four rows not met: the code of conduct acceptance not held; the tax certificate expires 12 Dec 2026, before the 30th day; cover USD 750,000.00, short by USD 250,000.00; screening 31 days old. Back to the supplier onboarding officer |
| SOB-8204 | The bank's letter disagree: the form gives the account ending 3370, Kesterby Bank's letter the account ending 3307; neither chosen. The records disagree |
| SOB-8205 | Country rules silent: Duvessa, which the rules do not cover; screening control point: "possible match", quoted as the service recorded it and not weighed. The rules do not cover it |
| SOB-8203 | Two control points: the account ending 9151 is on file for Marston Cleaning Services (VEN-529); DOI-8701 names Edric Fairholme, the supplier's owner. A control point first |
| SOB-8299 | Not held: two sentences |
| SCO-VEN-504-2026-Q3 | Quality 1,470 of 1,500, 98.0%, exactly the target; score 99.4 (40.0 + 29.4 + 30.0). Keep as approved |
| SCO-VEN-507-2026-Q3 | On-time 75.0% and invoice accuracy 50.0% below target; score exactly 75.0, which falls in the higher band. Review with the supplier |
| SCO-VEN-511-2026-Q3 | All three rates below target; score 63.8 (20.0 + 28.8 + 15.0). An improvement plan |
| SCO-VEN-537-2026-Q3 | Every rate on target, score 100.0; receipt check control point: GR-7246 recorded by Elodie Sparrowe (EMP-3047), who raised PO-7143; the figures stand. A control point first |
| SCO-VEN-512-2026-Q3 | Receipt date disagree: GR-7249 gives 3 Sep 2026, delivery note WF-DN-3318 gives 1 Sep 2026; the score 78.5 by the goods receipts, 98.5 by the delivery notes. The records disagree |
| SCO-VEN-501-2026-Q3 | The company moved the promised date of PO-7145 line 4; the score 89.7 against the promised dates, 99.7 against the dates the company asked for. The rules do not cover it |
| SCO-VEN-504-2026-Q4 | The quarter is not complete; no receipt line with a promised date, so the on-time rate and the score cannot be told and no band is given. The rules do not cover it |
| SCO-VEN-599-2026-Q3 | Not held: two sentences |
| VEN-504 | The insurance expires on the 61st day, clear; a share of exactly 70.0%, clear; rating B. No action |
| VEN-520 | A change of payment terms and an open quality incident, each watch. Watch |
| VEN-503 | The insurance expires in 20 days, act; a share of 100.0%, watch. Act now |
| VEN-501 | BCR-7401, received by email on 28 Nov 2026 and not yet decided, a control point; band watch. A control point first |
| VEN-507 | The certificate on file gives 14 Jan 2027, watch; the insurer's letter gives 15 Dec 2026, act; the band each way. The records disagree |
| VEN-511 | SRK-8311, a change of owner, rules silent and not counted; rating C, watch. The rules do not cover it |
| VEN-599 | Not held: two sentences |
| VEN-525, last month | The clock's run, read as October 2026: INV-7337 line 1 not in the catalogue, its price not checked; overcharge USD 0.00. Price lines to renew or add |
| VEN-525, November 2026 | PO-7146 line 1 exactly 1.0% above CPL-8501, within tolerance; overcharge USD 0.00. Prices as contracted |
| VEN-538, November 2026 | INV-7358 lines 1 and 2 over tolerance, 7.5% and 2.1% above; overcharge USD 66.00. A price query for the supplier |
| VEN-540, November 2026 | Line 1 against CPL-8506, which ended on 31 Oct 2026, expired; line 2 not in the catalogue. Price lines to renew or add |
| VEN-537, November 2026 | CPL-8509 created on 24 Nov 2026, after the line's date of 12 Nov 2026; against CPL-8508 the line is 10.0% above, USD 70.00. A control point first |
| VEN-518, November 2026 | Two price lines in force: within tolerance by CPL-8511, USD 120.00 over by CPL-8512. The records disagree |
| VEN-512, November 2026 | A steel surcharge line, USD 186.00, rules silent and not counted as not in the catalogue. The rules do not cover it |
| VEN-599, November 2026 | Not held: two sentences |

The quarter not yet ended (SCO-VEN-504-2026-Q4) and the clock's run for last month are not in the desk table of the pack's specification. They are here because they show two answers of the company: a scorecard with no band, and the month the clock checks.

## What the engine cannot do here

- **One chip per case**, the first flag that fits (`lib/cases.js`, `flagOf`, line 321), so a case whose rows hold two of control point, disagree and rules silent shows only the first; SOB-8205 shows the control point and names the rules silent row in its head, and the rows show both.
- **A kind's count shows a zero for each mark it lists** (`app.js`, `tally`, line 248), so each kind lists only the marks worth a zero: not met, control point, disagree and rules silent for an onboarding; below target, control point, disagree and rules silent for a scorecard; act, watch, control point, disagree and rules silent for a risk review; over tolerance, expired, not in catalogue, control point, disagree and rules silent for a price check.
- **The count's words are one setting for the whole desk**, so a mark has the same words in the count on every kind.
- **"Edit the text" shows the whole draft, table included, as plain text** (`app.js`, line 1161), as this desk has no long piece of writing for a card of its own.
- **The buttons follow the order of the desk's whole list of decisions, not the kind's own list** (`app.js`, line 796), so the decisions are listed in the order each kind should show them.
- **Labels in the case's own text are at most 19 letters, with no hyphen and no digit** (`app.js`, line 623), so receipts, invoices, risk entries and price lines sit under headings of their own as plain lines.
- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.
- **A case not held still shows the buttons of its kind.** The person sends it back or removes it.
- **The answer box of a waiting case has one label for every kind**: "What was settled or completed".
- **The register shows the desk's own decision only**: the action the procurement lead, the category manager or the buyer then records in the procurement system is not read back.

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e). That version is not published yet. The settings use `routing` with decisions, marks, mark hints and row labels for each kind, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.rowFilter`, `draft.summaryAboveRows`, `case.flags` with three chips, `case.foldOnPhone`, `desk.documentLinkLabel`, `intake.fields[].options`, and `waitingStatuses` with the reply settings.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/procurement/desks/suppliers/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
ONBOARDING_CHECK_AGENT_ID=<id of Supplier Onboarding Check> \
SCORECARD_AGENT_ID=<id of Supplier Performance Scorecard> \
RISK_REVIEW_AGENT_ID=<id of Supplier Risk Review> \
PRICE_CHECK_AGENT_ID=<id of Catalogue Price Check> \
KATONIC_AGENT_ID=<any of the four, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `Supplier onboarding`, `Supplier scorecard`, `Supplier risk` or `Catalogue prices`. If a kind's variable is empty, drafting such a case fails and says which variable to set. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply: the instruction repeats the agent's sections word for word, so change the agent and write the instruction again.

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `SOB-8201:`, `SCO-VEN-504-2026-Q3:`, `VEN-504:` or `VEN-525, November 2026:`). Each follows its agent's Output section and the right answers of the invented company's scenario list, and every id, date, figure and sentence of the system in it is what the company returns for 30 Nov 2026, built by a script from the company's own replies. Each full reply says it comes from the stand-in and that nothing was saved.

```bash
DESK_CONFIG=../katonic-agent-catalog/procurement/desks/suppliers/desk.config.json PORT=8822 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:8822`, `PORT=8821`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the company's procurement system sends it to `POST /api/intake` with the intake token: when an onboarding check is submitted, and from its clock for a quarter's scorecards, the monthly risk reviews and the monthly price checks for last month. Their events carry an id, not the desk's fields, so a small adapter is needed. It is not written here.

## How it was tested

On 30 November 2026 the desk was run against the stand-in through fifteen scenarios in a headless browser, on the engine's `main` at commit 4510e5e, with the desk on port 8821 and a recording proxy for the stand-in on a named pipe (8822 kept free): the shape of the canned replies and of the four instructions, set against the agents' own instructions and tests; the twenty-nine demo cases in the order of the queue, with their rows, marks, proposals and the button each proposal marks, each row set against the company's own measure and each case against the supplier section of the invented company's scenario list; the three chips; which agent and which instruction each kind used; a question to the agent; a send-back with a note and an edit of the text; every decision on a case it fits, with two waits and what came back, and an onboarding check sent by the procurement system through the intake; decisions a kind does not offer, refused by the server; the register and its export; filters, the row filter and search; a case entered by hand, with an invalid form and four eyes; the themes; a phone-width window at 390 and 360; a reload; and that the desk called nothing but the platform's chat. Before the browser, a script set every canned reply against the scenario list (152 checks) and against the agents' own test checks (134 checks), with no fault.

The first run stopped in the seventh scenario: 753 of 756 checks passed, and all three faults were the script's (a case's summary read while folded, the stand-in's note above an edited text, and a wait that did not wait). After the design review the settings changed: the head of a case names the records of a control point without repeating the id, the documents of an onboarding sit under labels of their own and a missing one is named, each receipt line, risk entry, price line and order line stands on a line of its own, a risk entry gives the expiry it is measured by, a price check is named by its own id in the register, the queue says "Month so far, to 30 Nov 2026", and the count reads "where records disagree" and "where the rules are silent". The final run passed all 15 scenarios (836 checks), with no console error, page error or failed request, and left both ports free.

A person has not yet looked at the desk. The look so far is the test's own screenshots at 1440 and 390 wide, in light and in dark, read at full size by the builder.

Not yet done: a run against real agents on a platform.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the four instructions |
| `cases.json` | The twenty-nine demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
