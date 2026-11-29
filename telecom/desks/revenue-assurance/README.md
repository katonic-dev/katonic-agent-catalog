# Revenue assurance desk

The settings folder that turns the Katonic case desk into a desk for a telecom operator's revenue assurance work. After a bill cycle closes, the billing system sets what the rating gives beside what was billed, and returns every difference as a numbered row of a run. Each case on this desk is one such run. The agent reads from each row's records why it differs, puts the rows that share a likely cause in one group, and has the billing system add up each group. The revenue assurance team decides.

Larkstone Telecom (an invented operator), its accounts, its bills, its usage records, its discounts and its revenue assurance runs are invented. Nothing here corrects a bill.

**The desk adds up nothing.** Every amount, every difference, every count and total of a group and the net difference of a run is the billing system's, taken from the agent's reply, where each total is the answer of the billing system's own sum. The one thing the desk counts is the marks: how many groups carry each mark. It shows no total of its own.

**No group is said to have a cause that was found.** A cause on this desk is a "likely cause": the agent's reading of the records, for the team. No difference is called an error.

## The kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Bill cycle | [Billing & Revenue](../../agents/billing-and-revenue/README.md) | The run, with every difference as the billing system gives it: the rated amount, the billed amount and the difference | Groups the rows by likely cause, gives each group its rows, the system's count and total, what the records show, and a mark | The revenue assurance team. A named member of the team corrects a bill |

A second kind, Settlement statement (Settlement Reconciliation, decided by the settlement analyst), belongs to this desk and joins it when its group is built.

The desk sends the agent one message: the instruction for the kind, then the case. The case holds the plain request the agent's own tests send: "Prepare the revenue assurance findings for run RA-4301." The agent reads the run itself from the operator's billing system.

## What the desk does not do

A decision on the desk records what the team decided, in the register. It does nothing in the operator's billing system.

- **"Raise corrections" does not call the operator's `record_billing_correction`.** It records the team's decision that the groups named in the note are raised for correction. A named member of the revenue assurance team records each correction in the billing system, row by row. No bill is corrected from here, nobody is refunded and nobody is charged.
- "No action" sets the draft aside. Nothing changes in the run or on any bill.

The desk calls no change operation of the operator in this pack.

## What the person sees

- **A queue of runs**, in the order of the day each run was made, the earliest first. Each line has the run's id, the accounts and the day the cycle closed, and the status. A run whose comparison is not complete carries an amber chip, "Incomplete", once its draft is in. A run with no difference over the tolerance carries a grey chip, "No finding".
- **The run beside the draft.** The desk's account of the run is on one side: the cycle, the bills compared, whether the comparison is complete, the tolerance rule, the system's sentence with the net difference, and every difference with both figures (rated and billed), the difference and whether it is within or over tolerance. The agent's draft is on the other. On a phone the account is folded, so the draft comes first.
- **One row for each group of differences**: the likely cause as its title, then the run's row numbers, the system's count and total, and what the records show, which gives for each row the system's sentence with the billed and the rated amount.
- **The agent's summary**, folded above the groups, with the system's own sentences on the cycle, the comparison and the net difference.
- **The agent's proposal**, one line.
- **The register** afterwards: the run, its kind, the decision, who decided, when, and the reason or the note.

### The marks

The five marks are the agent's own.

| Mark | Meaning | Shown as |
|---|---|---|
| likely cause shown | The records of the rows show a likely cause. The team decides whether it is one | Amber, an exclamation mark |
| no cause shown | The rows are over the tolerance and their records show no cause. Nothing is guessed | Red, a not-equal sign |
| explained | The records account for the difference, such as a change of plan whose billed amount equals the working. No finding | Quiet: grey, a tick, a thin edge |
| within tolerance | The billing system marks the rows as within tolerance. No finding | Quiet: grey, a dash, a thin edge |
| incomplete | The run's comparison is not complete. Every group of such a run has this mark | Amber, a question mark, with the words "Comparison incomplete" |

What was chosen, and why. "No cause shown" is red because the agent's marks keep it apart from "likely cause shown": it is the one mark for a difference that is over the tolerance and that nothing in the records explains, so it is the group the team looks at first. Its sign is a not-equal sign and never a cross: billed and rated differ and nothing accounts for it, but nobody failed and no difference is called an error. A likely cause is amber: a reason to look, not a finding. An incomplete comparison is amber, whatever each group would have had. The two marks that are no findings are quiet, so the groups that need a person stand out. No mark is green, and no mark is a decision.

## What the person decides

| Decision | What it records |
|---|---|
| Raise corrections | Which groups are raised for correction, by their numbers, and what was checked |
| No action | The reason. The draft is set aside |
| Send back | The reason, which the agent sees. The agent drafts again and the new version comes back |

Every decision takes a note, and no button is the filled one: raising corrections is never one press, and the note says which groups. The person who entered a case by hand cannot decide it.

No button is marked "Agent's proposal". The two proposals name who the draft is for ("for the revenue assurance team", and the same with "the comparison is incomplete"). Neither is a step of this desk.

### A short reply

Where the billing system holds no run with the id, the agent replies in two sentences, with no table and no proposal. The desk shows the reply as plain text in the place of the groups, and the person closes the case with no action.

## The four demo cases

In the order of the queue.

| Case | What the agent should find |
|---|---|
| RA-4302, consumer accounts, cycle closed 20 Oct 2026 | 18,377 bills compared, complete. Two differences, USD +0.01 and USD -0.01, both within tolerance: one group, 2 rows, USD 0.00. Nothing is raised. Proposal: for the revenue assurance team |
| RA-4301, consumer accounts, cycle closed 20 Nov 2026 | 18,402 bills compared, complete. 13 rows, net difference USD -29.27. Eight groups. Five with a likely cause: a rating rule applied after its end date (rows 1; 2; 3, USD -6.20), a plan changed and both plans billed in full (row 5, USD +24.00), usage rated and not billed (rows 6; 7, USD -21.00), billed with no usage record (row 8, USD +5.40), a discount applied twice (rows 9; 10, USD -20.00). One with no cause in the records (rows 12; 13, USD +3.52). Two that are no findings: row 4, explained by the working (USD -15.00), and row 11, within tolerance (USD +0.01). Proposal: for the revenue assurance team |
| RA-4303, business accounts, cycle closed 25 Nov 2026 | 1,264 bills compared. The comparison is not complete: the usage file of 24 Nov 2026 was not loaded. Four rows in three groups (USD -4.00, USD +9.60, USD -12.00), net USD -6.40, every group marked incomplete. Proposal: for the revenue assurance team, the comparison is incomplete |
| RA-4399, an id entered by hand | A short reply: the billing system holds no such run |

Between them: a case that goes straight through (RA-4301), one that has nothing to raise (RA-4302; any case can also go back to the agent with a reason), one that is incomplete (RA-4303) and one the system does not hold (RA-4399). Every mark and both proposals of the agent are in the queue.

## What the engine cannot do here

- **It cannot sort the queue by a field** (`app.js`, the list of the queue). It lists the newest case first, so the demo cases are written in `cases.json` last to first. A case that arrives later goes to the top.
- **It has no accepting decision that fits.** Its one accepting decision is the filled button whenever the agent's proposal names no other step, also on a short reply (`app.js`, `leansApprove`). That would fill "Raise corrections" on a run with nothing to raise, on an incomplete run and on a run the system does not hold. So no decision here is an accepting one in the engine's sense: every button is outlined and takes a note, and no decision gives a document to download (`server.js`, where a decision is recorded).
- **It cannot hold a decision back by what the draft says.** "Raise corrections" is offered on a run whose comparison is not complete and on a run with no finding. The chip, the proposal and the hint say so. The operator's own billing system takes no correction on an incomplete run.
- **It shows a cell as one paragraph.** What the records show holds a sentence or more for each row of a group, and the engine breaks a cell into lines only at an HTML line break (`app.js`, `CellText`), which the agent does not write. A group of three rows is a long paragraph.
- **It can break an amount between the currency and the figure** at the end of a line (`app.js`, `withIds`, which keeps a record id and a date whole, and not an amount).
- **Its count of marks has no noun** (`app.js`, `tally`). "5 with a likely cause" counts groups, not rows of the run.
- **Its search reads the first 2,000 characters of a case** (`app.js`, where the queue is filtered). The differences of a long run lie beyond that, so a case has a field of its own, Accounts, with the accounts of the run, and a run is found by any of them.
- **Send back is a link under the buttons**, not a button beside them (`app.js`, the decision panel).
- **It reads a row whose second cell starts with a dash as the table's rule line and drops it** (`lib/cases.js`, `parseGapTable`). The agent's cause cell is never empty and never a hyphen, so no group is lost.
- **Its register does not keep the agent's proposal**, so the register has no proposal column.
- **The fields of the form to add a case are 36 px high on a phone**, under the 40 px of the buttons (`desk.css`, the rule that sets the least height of buttons on a narrow screen).
- **The stand-in's answer to a question speaks of the case "and its library"** (`demo/fake-platform.js`). This desk has no library.

## Which engine it needs

It needs the settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e). The table here has six columns with the mark in the sixth. The settings use `routing` with the decisions and row labels of the kind, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.summaryAboveRows`, `case.flags`, `case.foldOnPhone` and `intake.fields[].shownAs`. The kind does not name its marks, so the count shows only the marks a run has.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/telecom/desks/revenue-assurance/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
BILLING_REVENUE_AGENT_ID=<id of Billing & Revenue> \
KATONIC_AGENT_ID=<the same, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

| Setting | What it does here |
|---|---|
| `DESK_CONFIG` | This folder's `desk.config.json`. Without it the engine is the regulatory change desk |
| `KATONIC_BASE_URL`, `KATONIC_API_KEY` | The platform's agent API, and a key with the Chat scope |
| `BILLING_REVENUE_AGENT_ID` | The agent for cases of the kind Bill cycle. If it is empty, drafting such a case fails and says which variable to set |
| `KATONIC_AGENT_ID` | The agent for a case whose kind is not Bill cycle. The desk asks it only to say that the kind is not recognised. `DESK_AGENT_ID` does the same and wins over it |
| `SEED_DEMO` | `true` loads the four demo cases on the first start |
| `DATA_DIR` | A folder for the desk's records, so they outlive a restart |
| `DESK_LIBRARY_DIR` | Not used. This desk has no library: the agent reads the operator's billing system |

The kind of a case is the value of its "Kind of work" field, matched without regard to case: `Bill cycle`.

Build the agent from [`billing-and-revenue`](../../agents/billing-and-revenue/README.md). Its `instructions.md` and the `routing` instruction in `desk.config.json` ask for the same reply, and must be changed together.

## Without a platform

The engine's stand-in platform answers from this folder's `demo-replies.json`, one canned reply for each demo case, keyed by the run's id with its colon. Each follows the right answers of the billing section of the invented operator's scenario list, and every id, date, amount and sentence of the system in it is what the invented operator returns when it is started with the operator date 28 November 2026. Each count and total of a group is the answer of the operator's own sum for that group. Each full reply says that it comes from the stand-in and that nothing was saved. Start it with the same `DESK_CONFIG`:

```bash
DESK_CONFIG=../katonic-agent-catalog/telecom/desks/revenue-assurance/desk.config.json node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL` pointing at the stand-in, any value for `KATONIC_API_KEY`, and any value for each of the two agent ids. The stand-in does not read them. It shows the screens and the marks. It is not an agent, and it reads nothing from the operator.

## How a case reaches the desk

A member of the revenue assurance team enters it, or the operator's billing system sends it to `POST /api/intake` with the intake token when the run of a closed bill cycle is made. The billing system's own event carries a run id, not the desk's fields, so a small adapter between the two is needed. It is not written here.

## How it was tested

On 29 November 2026 the desk was run against the stand-in through fifteen scenarios in a headless browser, on the engine's `main` at commit 4510e5e: the shape of the canned replies and of the instruction, set against the agent's own instructions and tests; the queue and its order; the four demo cases with their groups, rows, counts and totals, marks, tones, signs, chips and proposals, set against the billing section of the invented operator's scenario list and against what the operator returns, with every total set against the operator's own sum; that the kind used its own agent and instruction, that the message names the run, and that every message is under 15,000 characters; a question to the agent; a draft sent back with a reason, and an edit of the text; every decision (raise corrections, no action, send back) on a case it fits, and no action on the short reply; decisions the server must refuse, with Raise corrections on a case of another kind; the register and its export; filters and search; a case entered by hand, an invalid form and a kind the desk does not know; the themes, with the contrast of every mark and chip measured in light and in dark; a phone-width window at 390 and 360; and a reload.

The first run passed 13 of the 15 scenarios (280 of 282 checks). One failure was the desk's: the queue line broke over two lines. The other was the engine's limit on search, met from the settings with the Accounts field. After the design review the settings changed (a queue line that never breaks, with shorter chips and the day the run was made in the head of the case; a count that shows only the marks a run has; the accounts under More details; "Decided on no action" in the story of a case). The final run passed all 15 scenarios (286 checks), with no console error, page error or failed request.

The desk was looked at for visual design by the person who built it, and by nobody else yet: each kind of state at 1440 and at 390 wide, in light and in dark, as screenshots read at full size, the long phone pages cut into pieces. The states: the queue, a run of each outcome, the short reply, a question, each decision's note, the edit, the closed cases, the register, the form and a case of an unknown kind.

Not yet done: a run against a real agent on a platform. The agent is not yet built on a cluster.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the instruction |
| `cases.json` | The four demo cases. The desk lists the newest case first, so the file is written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
