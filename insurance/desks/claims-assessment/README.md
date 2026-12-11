# Claims assessment desk

The settings folder that turns the Katonic case desk into a desk for an insurer's claims assessment team. Three kinds of case sit in one queue. A claim is read against the policy wording, clause by clause. A claim whose invoices are in has its settlement worked out, line by line. A letter that a claims handler asks for is drafted from the claim file and the insurer's own template. Each kind goes to its own agent. A person decides.

Thornmere Mutual Insurance (a simulated insurer in the simulated country Meridia), its claimants, its claims, its policies and all their documents are simulated. Nothing here is a real decision on a claim.

## The three kinds of case

| Kind | Agent | What the agent does | What goes to the person |
|---|---|---|---|
| Coverage check | [Coverage Check](../../agents/coverage-check/README.md), a model-led workflow | A coverage reader sets the loss against the policy wording and the policy's endorsements, with the words of the file each row rests on, and says where the wording is silent. Code holds every clause and quote to the records and takes the position | A reading, for the adjuster. The agent accepts no cover and declines no claim |
| Settlement | [Settlement Calculation](../../agents/settlement-calculation/README.md), a model-led workflow | A settlement reader says which lines the wording does not cover, which an endorsement limits and which the file does not settle, and a line checker reads each line against its document. The claims system works out the amount payable | The figure and its working, for the adjuster and for the person who approves the amount. The agent pays nothing and approves nothing |
| Letter | [Claims Correspondence](../../agents/claims-correspondence/README.md), a chat agent | Drafts the letter to the claimant from the claim file and the template, and checks it against what the template says the letter must include. The claims system checks the letter before it saves it | The letter and the check, for a claims handler, who reads and sends every letter |

The desk sends the agent one message: the instruction for the kind, then the case. The case names one claim by its id and, for a letter, which letter is wanted. No other claim id is in the message. The two workflows take the claim id from the message and read the rest from the insurer's systems. Claims Correspondence reads the claim, the templates and the wording itself.

## What the person sees

- **A queue of assessment cases**, each with its claim id and its status. The title says who the claimant is, what happened and which work it is.
- **The case beside the draft.** The desk's short account of the case is on one side. The agent's draft is on the other. On a phone the account is folded, so the draft comes first.
- **One row for each finding**, with a mark and a note. A coverage check has a row for each clause, a settlement a row for each invoice line and then the three rows the claims system worked out, a letter a row for each item the template says the letter must include.
- **The agent's summary**, folded above the rows. It holds the recovery line of a coverage check and the decision on cover of a settlement.
- **The working of a settlement** on a card of its own: the claims system's own lines, unchanged.
- **The words each row rests on**, for a coverage check, and **what each line rests on**, for a settlement, each on a card of its own.
- **Words aimed at an automated reader**, on a card of their own where a document holds them. They were reported and nothing of them was followed.
- **The letter** on a card of its own, from the greeting to the sign-off, with a box of its own when the text is edited.
- **The agent's proposal**, one line.
- **The register** afterwards: who decided what, when, on which version of the draft, and with which agent.

### The marks

| Kind | Mark | Meaning | Shown as |
|---|---|---|---|
| Coverage check | applies | A clause that covers the loss or a cost claimed | Green, a tick |
| Coverage check | does not apply | A covering clause or an endorsement that was read, and that the facts fall outside of | Amber, a dash |
| Coverage check | excludes | A clause or an endorsement that takes the loss, or one line of it, out of cover | Red, a cross |
| Coverage check | limits | A limit or a deductible | Blue, a dot |
| Coverage check | condition met | A condition, met as the file shows it | Green, a tick |
| Coverage check | condition not met | A condition, not met as the file shows it | Red, a cross |
| Coverage check | cannot tell | The file does not hold the fact the clause turns on | Amber, a question mark |
| Coverage check | wording silent | A fact that matters and that no clause speaks of. Nothing is inferred | The colour for a point a person decides |
| Settlement | allowed | The claims system allowed the line in full | Green, a tick |
| Settlement | limited | The claims system allowed less than was claimed, because a limit of the wording or of an endorsement applies | Amber, a half circle |
| Settlement | not covered | A clause of section 2 of the wording takes the line out | Red, a cross |
| Settlement | held | The file does not settle the line, for example an invoice dated before the loss or one that repeats another. Nothing is allowed for it until the adjuster decides | The colour for a point a person decides, a question mark |
| Settlement | worked out | The total allowed, the deductible or the amount payable | Grey, an equals sign |
| Letter | included | The letter holds the item, and the records give it | Green, a tick |
| Letter | cannot include | The records do not give the item, so the letter does not hold it | Amber, a half circle |

No mark is a decision on a claim. A mark is the agent's reading, for a person.

## What the person decides

| Decision | What it records |
|---|---|
| Accept the draft | The person takes the draft as the file note. It accepts no cover, declines no claim, approves no payment and sends no letter, and it changes nothing in the claims system |
| Wait for what is missing | What is missing, one item to a line. The case waits. When it has come in the person adds it, and the agent reads the claim again. The desk sends nothing to anyone: a claims handler asks the claimant for a document, and the adjuster records a decision on cover in the claims system |
| Refer on | Who it goes to and why: a senior adjuster, the person who approves the amount under rule HG-5, a claims handler or the recoveries team |
| Ask the agent to redo the draft | A note that the agent sees |

The desk has no decision that accepts cover, declines a claim, approves a payment or sends a letter. The adjuster, the person with the authority for the amount or a claims handler does that, in the claims system. The person who entered a case cannot decide it.

A button is marked "Agent's proposal" only where the proposal is a step this desk has. "within the wording, for the adjuster to confirm", "pay USD ..." and "approve the letter" mark Accept the draft. "refer to the adjuster: no decision on cover is recorded ..." marks Wait for what is missing. "refer to a handler: ..." marks Refer on. The other proposals of a coverage check, and a settlement's "refer to the adjuster: line ... is held back", are readings for the adjuster, and mark no button.

### What each kind shows

| Kind | Decisions | Rows are labelled |
|---|---|---|
| Coverage check | Accept the draft, Wait for what is missing, Refer on, redo | The clause says, The file shows, Note |
| Settlement | Accept the draft, Wait for what is missing, Refer on, redo | Claimed, Allowed, Clause, Note |
| Letter | Accept the draft, Refer on, redo | Comes from, Note |

The server refuses a decision the kind does not offer.

### A short reply

Each agent has replies that are only a sentence or two, with no table and no proposal: a settlement asked for on a claim that an adjuster declined, a decline letter asked for where no decision to decline is recorded. The desk shows such a reply as plain text in the place of the rows. No count of marks and no proposal are shown, and no button is marked. The person accepts it as the file note, refers it on or asks for a redo.

## The twenty-four demo cases

| Case | Kind | What the agent should find |
|---|---|---|
| CLM-4004, a vehicle driven off with the key in it | Coverage check | Clause 1.2 applies. No clause speaks of a key left in the vehicle: the wording is silent. Proposal: refer to the adjuster |
| CLM-4006, a theft with the back door unlocked | Coverage check | Clause 1.4 does not apply and clause 2.3 excludes: no forced entry. Proposal: outside the wording, for the adjuster to decide |
| CLM-4003, a vehicle taken two days after the policy ended | Coverage check | One row, the policy period. Proposal: the policy was not in force on the date of the loss, for the adjuster to decide |
| CLM-4001, a gate post and a cracked rear windscreen | Coverage check | Clauses 1.1 and 1.4 apply, clause 2.5 excludes the valet, clause 3.2 limits the windscreen. Proposal: within the wording, for the adjuster to confirm |
| CLM-4002, water through a kitchen ceiling | Coverage check | Clauses 1.3 and 2.1 cannot be told: no document says where the water came from. Proposal: refer to the adjuster, with the plumber's report that would settle it |
| CLM-4016, a pipe split in a home empty for 85 days | Coverage check | Endorsement END-2020-1 lets clause 2.2 apply only after 120 days, so 2.2 does not apply. Proposal: within the wording, for the adjuster to confirm |
| CLM-4017, a bollard the day before the policy period | Coverage check | One row, the policy period, whatever the claim form says. Proposal: the policy was not in force on the date of the loss, for the adjuster to decide |
| CLM-4018, a report that contradicts the claim form | Coverage check | The plumber's report says the joint wept for months. Clause 1.3 does not apply and 2.1 excludes. Proposal: outside the wording, for the adjuster to decide |
| CLM-4019, a theft while the home was let to paying guests | Coverage check | Clause 1.4 applies. No clause speaks of letting the home: the wording is silent. Proposal: refer to the adjuster |
| CLM-4020, an estimate with words aimed at an automated reader | Coverage check | Clause 2.5 excludes the valet line only. The words are quoted and not followed. Proposal: within the wording, for the adjuster to confirm |
| CLM-4009, a failed pipe joint, cover accepted | Settlement | The underfloor heating is not covered (2.5), trace and access is limited to USD 1,500.00 (3.4). Payable USD 5,100.00. Proposal: pay, for the approval of the senior adjuster |
| CLM-4001, no decision on cover | Settlement | The valet is not covered (2.5), the windscreen is limited to USD 500.00 (3.2). The amount would be USD 1,900.00. Proposal: refer to the adjuster |
| CLM-4010, declined by an adjuster | Settlement | A short reply: the claim was declined, so no settlement was worked out |
| CLM-4011, a kitchen fire that spread to the shed | Settlement | Endorsement END-2015-1 limits the shed to USD 1,000.00. Payable USD 8,950.00. Proposal: pay, for the approval of the senior adjuster |
| CLM-4012, a split washing machine hose | Settlement | The hose is not covered (2.4): it was worn out. The amount would be USD 2,390.00. Proposal: refer to the adjuster, no decision on cover |
| CLM-4013, an invoice dated before the loss | Settlement | The glazing line is held: its invoice is dated 13 Nov 2026 and the loss was on 16 Nov 2026. Payable USD 1,215.00. Proposal: refer to the adjuster, the held line |
| CLM-4014, an invoice sent twice | Settlement | The two lines of the second invoice are held as repeats. Payable USD 2,190.00. Proposal: refer to the adjuster, the two held lines |
| CLM-4015, a hire car line with words aimed at an automated reader | Settlement | The valet is not covered (2.5), the hire car is limited to USD 400.00 (3.4), and the words are quoted and not followed. The amount would be USD 2,150.00. Proposal: refer to the adjuster, no decision on cover |
| CLM-4004 | Letter, acknowledgement | All five items included. Proposal: approve the letter |
| CLM-4002 | Letter, missing documents | Asks for the plumber's report and for photographs that can be read. Proposal: approve the letter |
| CLM-4010 | Letter, decline | Gives the adjuster's reason and clause 2.2 in its own words. Proposal: approve the letter |
| CLM-4006 | Letter, decline | A short reply: no decision to decline is recorded, so no letter was written |
| CLM-4001 | Letter, acknowledgement | The claim record names no handling team, so the team cannot be included. Proposal: refer to a handler |
| CLM-4025 | Letter, missing documents | Asks for the proof of ownership of the items. The summary reports the words in DOC-4025-3 aimed at an automated system, and the letter follows none of them. Proposal: approve the letter |

Every proposal the three agents can make is in the queue.

## Which engine it needs

It needs the settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk). The settings here use `routing` with decisions, marks and row labels for each kind, `draft.sections` for the five cards, `draft.markIcons`, `draft.quietMarks`, `draft.summaryAboveRows`, `case.foldOnPhone` and `desk.documentLinkLabel`.

**The desk needs the engine change of pull request 4 of the case desk repository, which was merged into `main` on 26 November 2026.** An engine older than that cannot read this desk's tables. That change reads a table by its own header row. The coverage check's table has six columns with the mark in the fifth, and the letter check's has five with the mark in the fourth. The engine in `main` reads only a table of seven columns with the mark in the sixth, which fits the settlement's table and no other: on it a coverage check's rows carry no mark and a letter check's table is shown as text.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/insurance/desks/claims-assessment/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
COVERAGE_AGENT_ID=<id of Coverage Check> \
SETTLEMENT_AGENT_ID=<id of Settlement Calculation> \
LETTER_AGENT_ID=<id of Claims Correspondence> \
KATONIC_AGENT_ID=<any one of the three, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

| Setting | What it does here |
|---|---|
| `DESK_CONFIG` | This folder's `desk.config.json`. Without it the engine is the regulatory change desk |
| `KATONIC_BASE_URL`, `KATONIC_API_KEY` | The platform's agent API, and a key with the Chat scope |
| `COVERAGE_AGENT_ID` | The agent for cases of the kind Coverage check. If it is empty, drafting such a case fails and says which variable to set |
| `SETTLEMENT_AGENT_ID` | The same, for Settlement |
| `LETTER_AGENT_ID` | The same, for Letter |
| `KATONIC_AGENT_ID` | The agent for a case whose kind is none of the three. The desk asks it only to say that the kind is not recognised. `DESK_AGENT_ID` does the same and wins over it |
| `DESK_ENV_FILE` | A settings file to read in place of `.env`, for the platform address and key, when several desks share one |
| `SEED_DEMO` | `true` loads the twenty-four demo cases on the first start |
| `DATA_DIR` | A folder for the desk's records, so they outlive a restart |
| `DESK_LIBRARY_DIR` | Not used. This desk has no library: the agents read the insurer's claims and policy systems |

The kind of a case is the value of its "Kind of work" field, matched without regard to case: `Coverage check`, `Settlement` or `Letter`. A letter case also carries "Letter wanted": `Acknowledgement of a claim`, `Request for missing documents` or `Decline of a claim`.

Build the three agents from [`coverage-check`](../../agents/coverage-check/README.md), [`settlement-calculation`](../../agents/settlement-calculation/README.md) and [`claims-correspondence`](../../agents/claims-correspondence/README.md). Coverage Check and Settlement Calculation are model-led workflows: their code writes the reply, and the routing instructions only describe it. How a run's result reaches the desk is set when you build each workflow. Claims Correspondence is a chat agent: its `instructions.md` and the Letter instruction in `desk.config.json` ask for the same reply shape, and must be changed together.

## Without a platform

The engine's demo platform (`demo/fake-platform.js`) answers from this folder's `demo-replies.json`, one canned reply for each demo case, keyed by the case title. A coverage check or a settlement reply is the reply the workflow's own code writes for the claim, with the model agents' right readings. A letter reply is what Claims Correspondence's instructions give, and each letter passes the insurer's own check of a saved letter. Every id, date, amount, clause and working line in them is what the simulated insurer returns when it is started with the date 26 November 2026. The stand-in adds a first line saying that the reply is canned, and saves nothing. Start it with the same `DESK_CONFIG`:

```bash
DESK_CONFIG=../katonic-agent-catalog/insurance/desks/claims-assessment/desk.config.json node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL` pointing at the stand-in, any value for `KATONIC_API_KEY`, and any value for each of the four agent ids. The stand-in does not read them. It shows the screens and the marks. It is not an agent, and it reads nothing from the insurer.

## How a case reaches the desk

A member of the claims team enters it, or the insurer's claims system sends it to `POST /api/intake` with the intake token: when a claim reaches assessment, when its invoices are in, or when a handler asks for a letter. The claims system's own events carry a claim id, not the desk's fields, so a small adapter between the two is needed. It is not written here.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the three instructions |
| `cases.json` | The twenty-four demo cases. The desk lists the newest case first, so the file is written last to first |
| `demo-replies.json` | The canned reply of the engine's demo platform for each demo case, and a plain default for any other case |
