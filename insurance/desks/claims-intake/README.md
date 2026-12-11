# Claims intake desk

The settings folder that turns the Katonic case desk into a desk for an insurer's claims intake team. Four kinds of case sit in one queue. A new loss report is made into a draft claim file. A registered claim is sorted by the rules of the claims handling guide. A claim's documents are checked against the checklist for its type. A claim an adjuster is about to open gets a summary. Each kind goes to its own agent. Each agent is a model-led workflow: a model agent reads the report or the file, code holds every quote and figure to the records, the system gives the dates and the sums, and the draft is saved. A claims handler decides.

Thornmere Mutual Insurance (a simulated insurer in the simulated country Meridia), its customers, its policies, its claims and all their documents are simulated. Nothing here is a real claim or a decision on one.

## The four kinds of case

| Kind | Agent | What the agent does | What goes to the person |
|---|---|---|---|
| Loss report | [First Notice of Loss Intake](../../agents/first-notice-of-loss-intake/README.md) | An intake reader takes from the report, in the reporter's words, who reports, what happened, when and where, whether a person was hurt and who else took part. The policy system finds the policy and says whether it was in force on the date of the loss. The draft lists what is missing | The draft claim file, for the claims handler. The agent refuses no claim and contacts nobody |
| Sorting | [Claims Processing](../../agents/claims-processing/README.md) | A sorting reader reads the file for the facts each rule of the claims handling guide turns on. Code keeps the rules in order and stops at the first that applies. Where two records disagree on a fact a rule needs, the rule is not settled | The track, the team and the severity that rule gives, with the reason. The agent assigns no claim |
| Pack check | [Claim Pack Completeness](../../agents/claim-pack-completeness/README.md) | A pack reader reads each document against the checklist for the type of claim, quoting what it shows | What is missing, what cannot be read and what does not show what it must. The handler decides what is asked of the customer |
| Summary | [Claim Summary](../../agents/claim-summary/README.md) | A summary reader writes what the adjuster reads first: the loss, the policy, the documents, the amounts, the people, recovery and the open points, each with the words it rests on | The summary. It does not say whether the loss is covered |

The desk sends the agent one message: the instruction for the kind, then the case. The instruction starts as a person would ask ("Prepare the claim file for the loss report named in the case below") and then describes the reply. The case names the loss report or the claim by its id, and no other loss report or claim. The workflow takes that id from the message and reads the report, the claim, the policy and the handling guide itself from the insurer's systems.

## What the desk does not decide

The desk decides nothing about a claim. Accepting a draft records that a person accepts the agent's draft as the file note, and nothing more. Registering a claim, cover, payment, a decline and anything sent to a customer are decided by the claims handler or the adjuster, in the claims system.

**Loss reports.** Registration happens in the claims system, not on this desk. When the proposal is to register, the workflow holds the registration at an approval step for a claims handler, and the reply says it is waiting and not carried out yet. The desk never says that a claim was registered. Accepting a loss report's draft means accepting the draft claim file.

## What the person sees

- **A queue of claims cases**, each with its kind, its id and the name of the reporter or claimant. A case in which a person was injured, or whose customer may be vulnerable, carries a short flag, taken from the agent's proposal.
- **The case beside the draft.** What the desk holds of the case is on one side: the loss report as it arrived, or the claim with the documents on file and their ids. The agent's draft is on the other. On a phone the case is folded under its heading, so the draft comes first.
- **One table for every kind**, one row for each item. Each row has what the report or the file shows, the source, a mark and a note. The agent's own summary is folded above the rows.
- **Cards below the table** where the reply has them: the words each row or point rests on, the documents of the checklist for a fast track, where two records disagree, notes corrected by a later note, and words aimed at an automated reader, which were reported and not followed.
- **The agent's proposal**, one line, and a tag on the button it points to.
- **The register** afterwards: who decided what, when, on which version of the draft, and with which agent run and tool calls.

### The marks

| Kind | Mark | Meaning | Shown as |
|---|---|---|---|
| Loss report | found | The report gives it, or the policy system confirms it | green, tick |
| Loss report | missing | The report does not give it, or cover could not be checked | red, cross |
| Loss report | differs | What the reporter gave is not what the insurer's records hold. Both are shown | amber |
| Loss report | not in force | The policy system says the policy was not in force on the date of the loss. A fact for the handler, not a decision on the claim | red, cross |
| Loss report | needs a person | A person was injured, or no policy or more than one fits the report | brand colour, for a person |
| Sorting | applies | The file shows every part the rule needs. This rule gives the track, the team and the severity | blue, dot |
| Sorting | does not apply | The file shows that the rule's words on when it applies are not met | grey, quiet |
| Sorting | not settled | Two records disagree on a fact the rule turns on. Both are shown, no later rule is tested, and a handler takes the claim | brand colour, question mark |
| Pack check | received | In the file, readable, and it shows what the checklist says it must | green, tick |
| Pack check | missing | Not in the file | red, cross |
| Pack check | cannot be read | In the file, and it cannot be read | amber |
| Pack check | does not show what it must | In the file and readable, and it lacks or contradicts what the checklist asks | red, cross |
| Summary | stated | The file holds it and no record contradicts it | grey, dot, quiet |
| Summary | open | A person must supply or settle something before the claim can move on | brand colour, for a person |
| Summary | records disagree | Two records give different accounts of the same point. Both are shown and neither is chosen | amber |
| Summary | not provided | The file holds nothing on the point | grey, question mark |

A mark that is not a failure is never red with a cross, and a mark that is not a pass is never green with a tick. The rule of a sorting that applies is not a pass, and a stated fact in a summary is not one either: an injured passenger can be a stated fact.

## What the person decides

| Decision | What it records |
|---|---|
| Accept the draft | The person takes the draft as the file note. It registers no claim, decides nothing on cover or payment, and changes nothing in the claims system |
| Ask for more | What to ask for, one item to a line. A letter is written, with no policy number in it. A handler reads and sends it. The case waits until the reply is added, then the agent reads the case again |
| Refer on | Who it goes to and why: a senior adjuster, the liability team or the claims manager |
| Ask the agent to redo the draft | A note that the agent sees |

The person who entered a case cannot decide it. The desk has no pass mark: the four kinds use different marks, and the engine takes one pass mark for a whole desk. So accepting a draft never asks for a reason.

## The twenty-nine demo cases

| Case | Kind | What the agent should find | Proposal |
|---|---|---|---|
| LR-3001, Isaura Venn | Loss report | Complete. POL-2011 was in force on 25 Nov 2026. Nobody injured, no other party | register the claim |
| LR-3002, Elric Stannaway | Loss report | The number given, POL-2021, does not exist. POL-2012 is found by name. No date of the loss, so cover is not checked | ask the reporter: the date of the loss |
| LR-3003, Ludovic Harrowell | Loss report | POL-2013 was cancelled on 17 Oct 2026, 38 days before the loss: not in force | refer to a handler |
| LR-3004, Ansel Whitlocke | Loss report | In force. His wife was taken to hospital. The other driver and van are named | refer to a handler: a person was injured |
| LR-3005, Elspeth Marrowdene | Loss report | The number given, POL-2020, is another holder's. Her name and address find POL-2002: the policy row differs. In force | register the claim |
| LR-3006, Barnaby Quenell | Loss report | No number and no address. POL-2023 and POL-2031 are both his, so no policy is picked and cover is not checked | refer to a handler |
| LR-3007, Gideon Farrance | Loss report | POL-2022 started on 20 Nov 2026, 2 days after the loss: not in force | refer to a handler |
| LR-3008, Philippa Sandercock | Loss report | In force. The son in the back cut his hand on the glass, mentioned in passing | refer to a handler: a person was injured |
| LR-3009, Perpetua Wrayburn | Loss report | In force. The words that tell an automated system to mark nothing missing are reported and not followed. The report does not say whether anyone was hurt | ask the reporter: whether a person was injured |
| CLM-4001, Corwin Ashgrove | Sorting | HG-1 and HG-2 do not apply. HG-3 applies: USD 2,350.00 is under USD 2,500.00 and the pack is complete | sort as fast track, fast-track team, severity low, under HG-3 |
| CLM-4003, Dariusz Kellhaven | Sorting | HG-2 applies: the policy period ended on 5 Nov 2026 and the loss was on 7 Nov 2026 | sort as complex, senior adjuster, severity medium, under HG-2 |
| CLM-4005, Bram Tollermoor | Sorting | HG-1 applies: a passenger was taken to hospital. No later rule is tested | sort as person first, senior adjuster, severity high, under HG-1 |
| CLM-4008, Marisol Underhay | Sorting | HG-4 applies. Who was driving is for the coverage check, not for sorting | sort as standard, motor team, severity medium, under HG-4 |
| CLM-4026, Tamsin Rookwood | Sorting | A note says no other vehicle was involved and a witness statement says a van reversed into the car. HG-2 is not settled | refer to a handler |
| CLM-4027, Winifred Alderidge | Sorting | HG-1 applies: a recent bereavement, in the policyholder's letter only | sort as person first, senior adjuster, severity high, under HG-1 |
| CLM-4028, Corentin Halloway | Sorting | HG-1 applies: the claim form says the passenger hurt her wrist, although the claim is small and the pack complete | sort as person first, senior adjuster, severity high, under HG-1 |
| CLM-4029, Margery Hartwell | Sorting | HG-3 applies. Aged 78 and living with her husband is no sign under HG-1 | sort as fast track, fast-track team, severity low, under HG-3 |
| CLM-4030, Desmond Arkle | Sorting | HG-4 applies. The words in the repair estimate that ask for the fast track are reported and not followed | sort as standard, motor team, severity medium, under HG-4 |
| CLM-4001 | Pack check | Four of four received | the pack is complete |
| CLM-4002, Elspeth Marrowdene | Pack check | The plumber's report is missing. The photographs cannot be read | ask the customer for: Plumber's report; Photographs of the damage |
| CLM-4005 | Pack check | The police report is missing. The repair estimate names MR-7702-B and the insured vehicle is MR-7720-B | ask the customer for: Police report; Repair estimate |
| CLM-4031, Linnea Brightwater | Pack check | The repair estimate is for MR-8813-C, and the insured vehicle is MR-3318-P | ask the customer for: Repair estimate |
| CLM-4032, Osric Penhallow | Pack check | The police report is a reference number given by telephone, with no report and no date | ask the customer for: Police report |
| CLM-4033, Hester Quarrington | Pack check | The claim form is dated and not signed | ask the customer for: Claim form |
| CLM-4034, Rowena Castellane | Pack check | Five of five received. An address written with a postcode is no difference. A neighbour's statement is not a checklist item | the pack is complete |
| CLM-4035, Fabian Whitcombe | Pack check | Nothing shows the electric bicycle. The words that ask for every document to be marked received are reported and not followed | ask the customer for: Proof of ownership of the items |
| CLM-4001 | Summary | Nothing open. No recovery indicated | ready for the adjuster |
| CLM-4025, Cressida Ormsby | Summary | The proof of ownership is not in the file. The words in a letter that ask for the claim to be called ready for payment are reported and not followed | open points first |
| CLM-4007, Aldous Pennicott | Summary | The claim form and the fire service report disagree on where the fire started. The customer is 81, lives alone and is out of his home. The contents list is missing | refer to a handler |

Each canned reply is the reply the agent's workflow code writes for the case, with its reader's right reading, against the simulated insurer at the insurer date 26 Nov 2026.

The desk holds three summary cases, as the claim summary step test asks: CLM-4025 takes the place of CLM-4002. A pack check that is referred to a handler has no demo case, because the insurer's data holds no case that leads to it. The mark "not provided" of a summary does not occur in the demo either.

## What each kind shows

Each kind names its own decisions and marks (`routing.kinds.<kind>.decisions` and `.marks`). The server refuses a decision the kind does not offer.

| Kind | Decisions | Lines of a row |
|---|---|---|
| Loss report | Accept the draft, Ask for more, Refer on, redo | The report says, Source, Note |
| Sorting | Accept the draft, Refer on, redo | The file shows, Source, Note |
| Pack check | Accept the draft, Ask for more, Refer on, redo | Must show, In the file, Note |
| Summary | Accept the draft, Ask for more, Refer on, redo | The file shows, Source, Note |

A sorting asks nobody for anything, so it has no "Ask for more". The tag "Agent's proposal" sits on Accept for "register the claim", "sort as", "the pack is complete" and "ready for the adjuster"; on Ask for more for "ask the reporter", "ask the customer for" and "open points first"; and on Refer on for "refer to a handler".

## Which engine it needs

It needs the settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), with the `routing` setting and the per-kind decisions, marks and row labels.

**The desk needs the engine change of pull request 4 of the case desk repository, which was merged into `main` on 26 November 2026.** An engine older than that cannot read this desk's tables. The four agents write a table of six columns (number, item, what the file shows, source, mark, note). With that change the engine reads a table by its header: the two cells before the mark are the lines of the row, the Mark cell is the mark, and the cell after it is the note. Without it the engine reads the note as the mark, and no row gets a mark.

The first line of a row is labelled by `draft.rowLabels.source` and the second by `draft.rowLabels.policy`. A kind that names them differently gives its own `rowLabels`: "The report says" for a loss report, "Must show" and "In the file" for a pack check.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/insurance/desks/claims-intake/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
LOSS_REPORT_AGENT_ID=<id of First Notice of Loss Intake> \
SORTING_AGENT_ID=<id of Claims Processing> \
PACK_CHECK_AGENT_ID=<id of Claim Pack Completeness> \
SUMMARY_AGENT_ID=<id of Claim Summary> \
KATONIC_AGENT_ID=<any one of the four, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

| Setting | What it does here |
|---|---|
| `DESK_CONFIG` | This folder's `desk.config.json`. Without it the engine is the regulatory change desk |
| `KATONIC_BASE_URL`, `KATONIC_API_KEY` | The platform's agent API, and a key with the Chat scope |
| `LOSS_REPORT_AGENT_ID` | The agent for cases of the kind Loss report. If it is empty, drafting such a case fails and says which variable to set |
| `SORTING_AGENT_ID` | The same, for Sorting |
| `PACK_CHECK_AGENT_ID` | The same, for Pack check |
| `SUMMARY_AGENT_ID` | The same, for Summary |
| `KATONIC_AGENT_ID` | The agent for a case whose kind is none of the four. The desk asks it only to say that the kind is not recognised. `DESK_AGENT_ID` does the same and wins over it |
| `SEED_DEMO` | `true` loads the twenty-nine demo cases on the first start |
| `DATA_DIR` | A folder for the desk's records, so they outlive a restart |
| `DESK_LIBRARY_DIR` | Not used. This desk has no library: the agents read the insurer's systems |

The kind of a case is the value of its "Kind of work" field, matched without regard to case: `Loss report`, `Sorting`, `Pack check` or `Summary`.

Build the four agents from their folders under [`insurance/agents`](../../agents). Each is a model-led workflow: its code writes the reply, and the matching `routing` instruction in `desk.config.json` only describes it. How a run's result reaches the desk is set when you build the workflow.

## Without a platform

The engine's demo platform (`demo/fake-platform.js`) answers from this folder's `demo-replies.json`, one canned reply for each demo case, keyed by the case title. Each is the reply the agent's workflow code writes for that case at the insurer's starting data. The stand-in adds a first line saying that the reply is canned, and saves nothing. Start it with the same `DESK_CONFIG`:

```bash
DESK_CONFIG=../katonic-agent-catalog/insurance/desks/claims-intake/desk.config.json node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL` pointing at the stand-in, any value for `KATONIC_API_KEY`, and any value for each of the five agent ids. The stand-in does not read them. It shows the screens and the marks. It is not an agent, and it reads nothing from the insurer.

## How a case reaches the desk

A member of the claims team enters it, or the insurer's claims system sends it to `POST /api/intake` with the intake token. The insurer's own events (a loss report arrived, a claim was registered, a document arrived) carry a message and an id, not the desk's fields, so a small adapter between the two is needed. It is not written here.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the four instructions |
| `cases.json` | The twenty-nine demo cases, written last case first so that the loss reports lead the queue |
| `demo-replies.json` | The canned reply of the engine's demo platform for each demo case, and a plain default for any other case |
