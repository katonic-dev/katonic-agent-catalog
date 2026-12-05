# Revenue assurance desk

The settings folder that turns the Katonic case desk into a desk for a telecom operator's revenue assurance work. Two kinds of case sit in one queue. After a bill cycle closes, the billing system sets what the rating gives beside what was billed, and returns every difference as a numbered row of a run: the agent groups the rows by likely cause, for the revenue assurance team. Each month a partner operator sends a settlement statement for the traffic the two operators carried for each other: the agent sets it beside the operator's own records, row by row, for the settlement analyst. Each kind goes to its own agent. A person decides.

Larkstone Telecom (a simulated operator), its accounts, its bills, its usage records, its discounts, its revenue assurance runs, its partners and their settlement statements are simulated. Nothing here corrects a bill or raises a dispute.

**The desk adds up nothing.** Every amount, every difference, every count and total of a group, the net difference of a run and every figure of a statement is the system's, taken from the agent's reply. Each count and total of a group is the billing system's answer to the save of the findings. The one thing the desk counts is the marks: how many rows carry each mark. It shows no total of its own.

**No cause on this desk is a cause that was found.** A cause is a "likely cause": the agent's reading of the records, for a person. No difference is called an error, and no partner is said to have made a mistake.

## The two kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Bill cycle | [Billing & Revenue](../../agents/billing-and-revenue/README.md) | The run, with every difference as the billing system gives it: the rated amount, the billed amount and the difference | Groups the rows by likely cause, gives each group its rows, the system's count and total, what the records show, and a mark | The revenue assurance team. A named member of the team corrects a bill |
| Settlement statement | [Settlement Reconciliation](../../agents/settlement-reconciliation/README.md) | The statement, with every row as the partner states it, the stated total and the partner's cover note | Sets each row beside the operator's own records as the wholesale system measures them, gives each row a mark and, where it has a difference to decide, its likely cause from the records, and marks the totals | The settlement analyst. A named analyst raises a dispute with the partner |

The desk sends the agent one message: the instruction for the kind, then the case. The case holds the request the agent's workflow is sent: "Prepare the revenue assurance findings for run RA-4301." or "Reconcile settlement statement STM-5401 against the operator's own records." The workflow takes the id from that message, and the agent reads the run from the operator's billing system, or the statement and its measure from the wholesale system, itself. The account of a statement in the case names no other statement, as the workflow stops when a message names two.

## What the desk does not do

A decision on the desk records what a person decided, in the register. It does nothing in the operator's billing system or wholesale system.

- **"Raise corrections" does not call the operator's `record_billing_correction`.** It records the team's decision that the groups named in the note are raised for correction. A named member of the revenue assurance team records each correction in the billing system, row by row. No bill is corrected from here, nobody is refunded and nobody is charged.
- **"Dispute rows" does not call the operator's `raise_settlement_dispute`.** It records the settlement analyst's decision that the rows named in the note are disputed. A named analyst raises the dispute in the wholesale system. Nothing is paid and nothing is written to the partner from here.
- "Accept the statement" records that no row is disputed. It pays nothing and changes no status in the wholesale system.
- "No action" sets the draft aside. Nothing changes in the run, on any bill or on the statement.

The desk calls no change operation of the operator in this pack.

## What the person sees

- **A queue of cases**: the runs in the order of the day each run was made, the earliest first, then the statements in the order of the day each was received. Each line has the id, the accounts or the partner, and the status. A run whose comparison is not complete carries an amber chip, "Incomplete", once its draft is in. A statement with rows to decide carries an amber chip, "Differences to decide". A run with no difference over the tolerance, and a statement with no row to decide, carry a grey chip, "No finding".
- **The case beside the draft.** The desk's account of the case is on one side: for a run, the cycle, the bills compared, whether the comparison is complete, the tolerance rule, the system's sentence with the net difference, and every difference with both figures; for a statement, the partner, the agreement with its tolerance rule, the period, the cover note and every row as the partner states it. The agent's draft is on the other. On a phone the account is folded, so the draft comes first.
- **For a run, one row for each group of differences**: the likely cause as its title, then the run's row numbers, the system's count and total, and what the records show.
- **For a statement, one row for each row of the statement and one for the totals**: the row and its route as the title, then the statement's side, the operator's own side and the difference with the tolerance, each in the system's sentence.
- **The agent's summary**, folded above the rows, with the system's own sentences.
- **The agent's proposal**, one line.
- **The register** afterwards: the case, its kind, the decision, who decided, when, and the reason or the note.

### The marks

| Kind | Mark | Meaning | Shown as |
|---|---|---|---|
| Bill cycle | likely cause shown | The records of the rows show a likely cause. The team decides whether it is one | Amber, an exclamation mark |
| Bill cycle | no cause shown | The rows are over the tolerance and their records show no cause. Nothing is guessed | Red, a not-equal sign |
| Bill cycle | explained | The records account for the difference, such as a change of plan whose billed amount equals the working. No finding | Quiet: grey, a tick, a thin edge |
| Both | within tolerance | Within the tolerance, by the system's own measure. No finding, and for a statement not a difference to decide | Quiet: grey, a dash, a thin edge |
| Bill cycle | incomplete | The run's comparison is not complete. Every group of such a run has this mark | Amber, a question mark, with the words "Comparison incomplete" |
| Settlement statement | agrees | The two sides give the same volume, rate and amount; for the totals, the rows add up to the stated total | Quiet: grey, a tick, a thin edge |
| Settlement statement | differs | The row is over the agreement's tolerance. Its likely cause, or that the records show none, is in the summary | Amber, an exclamation mark |
| Settlement statement | declared twice | The row gives the same route, volume and amount as an earlier row, whose own records it shares | Amber, an equals sign |
| Settlement statement | no own record | The operator holds no record of the route | Amber, a question mark |
| Settlement statement | disagree | The rows do not add up to the total the partner states. Both figures are shown and neither is chosen | Red, a not-equal sign, with the words "Totals disagree" |

"No cause shown" is red because it is the one mark of a run for a difference over the tolerance that nothing in the records explains, so it is the group the team looks at first. Its sign is a not-equal sign and never a cross: nobody failed and no difference is called an error. For the same reason a row of a statement that differs is amber, a reason to look and not a finding about the partner, and only totals that do not add up are red. The marks that are no findings are quiet, so the rows that need a person stand out. No mark is green, and no mark is a decision.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Bill cycle | Raise corrections | Which groups are raised for correction, by their numbers, and what was checked |
| Bill cycle | No action | The reason. The draft is set aside |
| Settlement statement | Dispute rows | Which rows are disputed, by their numbers, and what was checked |
| Settlement statement | Accept the statement | What was checked before no row is disputed |
| Both | Send back | The reason, which the agent sees. The agent drafts again and the new version comes back |

Every decision takes a note, and no button is the filled one: raising corrections and disputing rows are never one press, and the note says which groups or rows. The person who entered a case by hand cannot decide it.

No button is marked "Agent's proposal". A proposal names the next step of the revenue assurance team or the settlement analyst, such as "look into rows 12 and 13 first" or "settle the stated total first", and that step is taken in the billing or the wholesale system, not as a decision of this desk.

### A short reply

Where the billing system holds no run with the id, or the wholesale system no statement, the agent replies in two sentences, with no table and no proposal. The desk shows the reply as plain text in the place of the rows. The person closes a run with no action. A statement has no such decision, so the person removes the case from the desk with a reason ("Remove from the desk", in the menu of the case), and the register keeps the removal.

## The eight demo cases

In the order of the queue.

| Case | Kind | What the agent should find |
|---|---|---|
| RA-4302, consumer accounts, cycle closed 20 Oct 2026 | Bill cycle | 18,377 bills compared, complete. Two differences, USD +0.01 and USD -0.01, both within tolerance: one group, 2 rows, USD 0.00. Nothing is raised. Proposal: nothing to act on, no difference is over the tolerance |
| RA-4301, consumer accounts, cycle closed 20 Nov 2026 | Bill cycle | 18,402 bills compared, complete. 13 rows, net difference USD -29.27. Eight groups. Five with a likely cause: a rating rule applied after its end date (rows 1; 2; 3, USD -6.20), a plan changed and both plans billed in full (row 5, USD +24.00), usage rated and not billed (rows 6; 7, USD -21.00), billed with no usage record (row 8, USD +5.40), a discount applied twice (rows 9; 10, USD -20.00). One with no cause in the records (rows 12; 13, USD +3.52). Two that are no findings: row 4, explained by the working (USD -15.00), and row 11, within tolerance (USD +0.01). Proposal: look into rows 12 and 13 first, the records show no cause |
| RA-4303, business accounts, cycle closed 25 Nov 2026 | Bill cycle | 1,264 bills compared. The comparison is not complete: the usage file of 24 Nov 2026 was not loaded. Four rows in three groups (USD -4.00, USD +9.60, USD -12.00), net USD -6.40, every group marked incomplete. Proposal: load the usage file of 24 Nov 2026 and run the comparison again before deciding on any row |
| RA-4399, an id entered by hand | Bill cycle | A short reply: the billing system holds no such run |
| STM-5401, Halden Telecom, October 2026 | Settlement statement | Row 1 agrees. Row 2 differs: the earlier rate used after the rate changed. Row 3 is exactly on the tolerance of 1.0 percent, so within tolerance. Row 4 differs: a day counted in both periods, which another statement of the partner covers. Row 5: no own record of the route. Row 6: declared twice, with row 3. The totals agree, USD 10,554.00. Proposal: ask the partner for the records behind row 5 before deciding it, the operator holds none for its route |
| STM-5402, Skerry Mobile, October 2026 | Settlement statement | Rows 1 and 3 within tolerance, a currency rounding by the cover note's own words; row 2 agrees. The totals agree, USD 10,640.03. Proposal: nothing to act on, every row agrees or is within tolerance and the totals agree |
| STM-5403, Quillhaven Telecom, October 2026 | Settlement statement | Row 1 agrees. Row 2 differs and the records show no cause. The rows add up to USD 3,440.00 and the partner states USD 3,490.00: the totals disagree, both shown, neither chosen. Proposal: settle the stated total first, the rows add up to USD 3,440.00 and the statement states USD 3,490.00 |
| STM-5499, an id entered by hand | Settlement statement | A short reply: the wholesale system holds no such statement |

Between them: cases that go straight through (RA-4301, STM-5401), cases with nothing to raise or decide (RA-4302, STM-5402; any case can also go back to the agent with a reason), one that is incomplete (RA-4303), one whose records show no cause and whose totals disagree (STM-5403) and two the systems do not hold (RA-4399, STM-5499). Every mark and every proposal of the two agents is in the queue.

## What the engine cannot do here

- **It cannot sort the queue by a field** (`app.js`, the list of the queue). It lists the newest case first, so the demo cases are written in `cases.json` last to first. A case that arrives later goes to the top.
- **It does not draw the likely cause column of a statement.** Where a table's own header puts the mark in the seventh column, the engine reads three cells between the second and the mark and drops the fourth (`lib/cases.js`, `parseGapTable`, where the cells between the first two and the mark are read). So the row of a statement shows the statement's side, the operator's own side and the difference, and not the likely cause. The summary, folded above the rows, names each row with a difference to decide and its likely cause, and the reply as text holds the whole table.
- **It has no accepting decision that fits.** Its one accepting decision is the filled button whenever the agent's proposal names no other step, also on a short reply (`app.js`, `leansApprove`). That would fill "Raise corrections" on a run with nothing to raise, and "Accept the statement" on a statement with rows to decide. So no decision here is an accepting one in the engine's sense: every button is outlined and takes a note, and no decision gives a document to download (`server.js`, where a decision is recorded).
- **It cannot hold a decision back by what the draft says.** "Raise corrections" is offered on a run whose comparison is not complete, and "Accept the statement" on a statement with rows to decide. The chip, the proposal and the hint say so. The operator's own billing system takes no correction on an incomplete run.
- **A kind cannot have a decision for a short reply only.** A statement the system does not hold is removed from the desk, not closed with a decision.
- **It shows a cell as one paragraph.** What the records show holds a sentence or more for each row of a group, and the engine breaks a cell into lines only at an HTML line break (`app.js`, `CellText`), which the agent does not write. A group of three rows is a long paragraph.
- **It can break an amount between the currency and the figure** at the end of a line (`app.js`, `withIds`, which keeps a record id and a date whole, and not an amount).
- **Its count of marks has no noun** (`app.js`, `tally`). "5 with a likely cause" counts groups of a run, not rows of the run.
- **Its search reads the first 2,000 characters of a case** (`app.js`, where the queue is filtered). The differences of a long run lie beyond that, so a case has a field of its own, Accounts or partner, with the accounts of a run or the partner and the agreement of a statement, and a case is found by any of them.
- **Send back is a link under the buttons**, not a button beside them (`app.js`, the decision panel).
- **It reads a row whose second cell starts with a dash as the table's rule line and drops it** (`lib/cases.js`, `parseGapTable`). The cause cell of a run and the row cell of a statement are never empty and never a hyphen, so no row is lost.
- **Its register does not keep the agent's proposal**, so the register has no proposal column.
- **The fields of the form to add a case are 36 px high on a phone**, under the 40 px of the buttons (`desk.css`, the rule that sets the least height of buttons on a narrow screen).
- **The demo platform's answer to a question speaks of the case "and its library"** (`demo/fake-platform.js`). This desk has no library.

## Which engine it needs

It needs the settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at commit 4510e5e of its `main` or later, the change that reads a table by its own header row. The tables here have six and seven columns with the mark in the last. The settings use `routing` with decisions, mark hints and row labels for each kind, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.summaryAboveRows`, `case.flags` and `case.foldOnPhone`. Neither kind names its marks, so the count shows only the marks a case has.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/telecom/desks/revenue-assurance/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
BILLING_REVENUE_AGENT_ID=<id of Billing & Revenue> \
SETTLEMENT_AGENT_ID=<id of Settlement Reconciliation> \
KATONIC_AGENT_ID=<either of the two, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

| Setting | What it does here |
|---|---|
| `DESK_CONFIG` | This folder's `desk.config.json`. Without it the engine is the regulatory change desk |
| `KATONIC_BASE_URL`, `KATONIC_API_KEY` | The platform's agent API, and a key with the Chat scope |
| `BILLING_REVENUE_AGENT_ID` | The agent for cases of the kind Bill cycle. If it is empty, drafting such a case fails and says which variable to set |
| `SETTLEMENT_AGENT_ID` | The same, for Settlement statement |
| `KATONIC_AGENT_ID` | The agent for a case whose kind is neither of the two. The desk asks it only to say that the kind is not recognised. `DESK_AGENT_ID` does the same and wins over it |
| `DESK_ENV_FILE` | A settings file to read in place of `.env`, for the platform address and key, when several desks share one |
| `SEED_DEMO` | `true` loads the eight demo cases on the first start |
| `DATA_DIR` | A folder for the desk's records, so they outlive a restart |
| `DESK_LIBRARY_DIR` | Not used. This desk has no library: the agents read the operator's billing system and wholesale system |

The kind of a case is the value of its "Kind of work" field, matched without regard to case: `Bill cycle` or `Settlement statement`.

Build the two agents from [`billing-and-revenue`](../../agents/billing-and-revenue/README.md) and [`settlement-reconciliation`](../../agents/settlement-reconciliation/README.md). Each folder's `instructions.md` and the matching `routing` instruction in `desk.config.json` ask for the same reply, and must be changed together.

## Without a platform

To try the desk without a Katonic cluster, use the engine's demo platform, `demo/fake-platform.js`. It answers from this folder's `demo-replies.json`, one canned reply for each demo case, keyed by the id with its colon. Each full reply is the reply the agent's workflow writes, run against the simulated operator with the model's part played by the right answer of the billing section and the wholesale settlement section of its [scenario list](../../../demo-operator/SCENARIOS.md), so every id, date, amount, count, total and sentence of the system in it is what the simulated operator returns when it is started with `OPERATOR_TODAY=2026-11-28`. The reply for RA-4399 is the workflow's own short reply. The reply for STM-5499 is the two sentences the agent's instructions give for a statement the system does not hold. Each full reply says that it is canned and that nothing was saved. Start it with the same `DESK_CONFIG`:

```bash
DESK_CONFIG=../katonic-agent-catalog/telecom/desks/revenue-assurance/desk.config.json node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL` pointing at the demo platform, any value for `KATONIC_API_KEY`, and any value for each of the three agent ids. The demo platform does not read them. It shows the screens and the marks. It is not an agent, and it reads nothing from the operator.

## How a case reaches the desk

A member of the revenue assurance team enters it, or the operator's systems send it to `POST /api/intake` with the intake token: the billing system when the run of a closed bill cycle is made, and the wholesale system when a partner's settlement statement is received. Their own events carry an id, not the desk's fields, so a small adapter between the two is needed. It is not part of this folder.

## Check it

With the demo cases loaded, a correct desk shows:

- the eight cases in the order of the queue, each with the rows, marks, chip and proposal given in the table of demo cases above, and every count and total as the system gives it;
- for each kind, the agent and the instruction that kind names, and a message that holds the workflow's request with the run's or the statement's id;
- every decision on a case it fits, the short replies closed or removed as "A short reply" above says, and a refusal from the server for a decision the kind does not offer;
- the register and its export, filters and search, and a case of each kind entered by hand;
- the same screens in light and in dark, and at phone width.

Against real agents, each case should give what the "What the agent should find" column says, when the simulated operator is started with `OPERATOR_TODAY=2026-11-28`.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the two instructions |
| `cases.json` | The eight demo cases. The desk lists the newest case first, so the file is written last to first |
| `demo-replies.json` | The demo platform's canned reply for each demo case, and a plain default for any other case |
