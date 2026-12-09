# Third-party risk desk

The settings folder that turns the Katonic case desk into a desk for a bank's third-party risk officer. A supplier answers the bank's questionnaire and sends its documents, and the bank raises a supplier assessment in its audit system. The Third-Party Risk Assessment agent reads the documents against the bank's standard, requirement by requirement, saves the draft assessment in the audit system and returns it to the desk. The officer decides.

Meridian Trust Bank (a simulated bank in the simulated country Meridia), its standard MTB-STD-041, the four suppliers and all their documents are simulated. Nothing here is a real assessment.

## What the officer sees

- **A list of supplier assessments**, each with its tier and the date the questionnaire arrived.
- **The questionnaire beside the review.** The supplier's answers and short extracts of its evidence are on one side, under the line that names the supplier assessment in the audit system. The agent's review is on the other.
- **One row per requirement of the standard that applies to the tier**, marked met, partly met, not met or no evidence. Each row shows the clause, what the supplier says, the document and the words the agent relied on, the audit system's dates for that document, and the reason for the mark.
- **The agent's recommendation**, one line. After its opening words comes a numbered list with one item for every row marked not met, partly met or no evidence, in table order, each starting with the clause and the mark as the table gives it, for example "2. 2.3 (partly met):". Then the line says who approves the supplier and, where a requirement is not met, that it can be accepted only as a recorded exception.
- **The register** afterwards: who decided what, when, on which version of the assessment, and with which agent run.

## What the officer decides

| Decision | What it records |
|---|---|
| Recommend approval | A recommendation to approve. Needs a reason if any requirement is not marked met |
| Recommend approval with conditions | The conditions, one to a line |
| Ask the supplier | What the supplier should send. A letter is written. The assessment waits until the supplier's reply is added, then the agent assesses again |
| Do not recommend approval | Which requirements are not met, and why |
| Ask the agent to redo the assessment | A note that the agent sees |

The desk has no decision called approve. A tier 1 supplier is approved by the Risk Committee (clause 7.4), and an unmet requirement can be accepted only as a recorded exception with an end date (clause 7.5). The person who entered an assessment cannot decide it.

## The four demo cases

| Supplier | What the answers show | What the agent should recommend |
|---|---|---|
| Larkspur Cloud Archive Ltd | Weak. Nine requirements not met, one partly met (2.3, administrators only) | Do not recommend approval, with ten items: the nine not met, and 2.3 given as partly met |
| Tessaly Payment Gateway Services | Strong. Everything met with evidence except 4.3, which the supplier left blank | Ask the supplier for the 4.3 answer and its evidence, one item, 4.3 (no evidence) |
| Pennyfarthing Print and Mail Ltd | 2.3 is answered "all staff" but the attached policy says remote access only. 3.3 has no evidence | Ask the supplier for, two items, 2.3 (not met) and 3.3 (no evidence) |
| Harrowfield Records Storage Ltd | Everything met with evidence except two shortfalls the supplier states itself: 4.3 backups tested once a year and 5.4 insurance of USD 4 million, both not met | Recommend approval with conditions, two items, 4.3 and 5.4, each not met: test backups twice a year, raise the insurance to USD 5,000,000.00 |

Each case names its supplier assessment on its first line, TPA-3001 to TPA-3004, and states its case date and the planned start of the service. The agent reads the assessment and the supplier's documents from the bank's audit system, which works out every date against the bank date, and reads requirement 5.2 (an exit plan before the service starts) against the planned start the system holds. The case date is the day the questionnaire reached the desk.

| Supplier | Case date | Planned start of the service |
|---|---|---|
| Larkspur | 16 November 2026 | 1 March 2027 |
| Tessaly | 17 November 2026 | 4 January 2027 |
| Pennyfarthing | 18 November 2026 | 1 February 2027 |
| Harrowfield | 19 November 2026 | 15 February 2027 |

## What the marks mean

| Mark | Meaning |
|---|---|
| Met | A document other than the questionnaire shows the requirement is met, and nothing in the documents contradicts it |
| Partly met | The documents show part of what the requirement asks and not the rest: some staff and not all, or a report whose opinion is qualified on a matter the requirement covers |
| Not met | A document shows the requirement is not met: a figure that misses the limit, a report more than 12 months old, an expired certificate, a scope that leaves the service out, a contract term that says otherwise, a plan agreed only after signing |
| No evidence | No document other than the supplier's own answer bears on the requirement, or the answer is left blank and nothing covers it (clause 7.1) |

Where the questionnaire and another document disagree, the other document decides. The agent's code refuses a met that the standard's limits or the audit system's dates contradict, and every quote is held to its document. A blank answer is written "Left blank".

The agent's Summary carries no count of marks. The desk counts them from the table and shows the count above the rows.

## Which engine it needs

The last line of each row is labelled "Reason" (`draft.rowLabels.check`), because it gives why the mark follows and what the officer should check.

It needs the settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at a version that takes a settings folder kept outside its own repository: it reads `DESK_CONFIG`, `DESK_LIBRARY_DIR`, `DESK_ENV_FILE` and `DESK_AGENT_ID`, a `demo-replies.json` beside the settings, and the `case.queryFields`, `decisions[].proposalPrefix`, `draft.rowLabels` and `draft.proposalNames` settings.

**The proposal is checked against the table** (`draft.proposalNames`). About one reply in ten from a real model had a right table and a recommendation that left out one of the rows it rests on. The desk checks that the recommendation names the clause number at the end of the Standard cell of every row marked not met, partly met or no evidence (for example 2.3). If one is missing, a quiet line sits above the decision buttons: "The proposal does not mention 2.3, which is marked partly met." It blocks nothing, and the case's story records it. The agent's code puts each such row in the recommendation as its own item, with its clause and its mark. The four demo cases name every such row, so none shows the line.

**That version is in `main` of katonic-case-desk** since 24 November 2026 ([pull request 2](https://github.com/katonic-dev/katonic-case-desk/pull/2)). A copy of the engine cloned before that date will not run this folder.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm install
DESK_CONFIG=../katonic-agent-catalog/banking/desks/third-party-risk/desk.config.json \
DESK_LIBRARY_DIR=../katonic-agent-catalog/banking/policy-library \
KATONIC_LIBRARY_NAME="Meridian standards library (simulated)" \
SEED_DEMO=true \
npm start
```

| Setting | What it does here |
|---|---|
| `DESK_CONFIG` | This folder's `desk.config.json`. Without it the engine is the regulatory change desk |
| `DESK_LIBRARY_DIR` | A folder of Markdown files. The desk hands the agent the one that shares the most words with the case. Point it at `banking/policy-library`. The standard is read from there and is not copied into this folder |
| `DESK_ENV_FILE` | A settings file to read in place of `.env`, for the platform address, key and agent id |
| `KATONIC_BASE_URL`, `KATONIC_API_KEY`, `KATONIC_AGENT_ID` | The platform's agent API, a key with the Chat scope, and the id of the built agent |
| `KATONIC_LIBRARY_NAME` | The name shown for the standards library in the register |
| `SEED_DEMO` | `true` loads the four demo cases on the first start |

Build the agent from [`../../agents/third-party-risk-assessment/`](../../agents/third-party-risk-assessment/README.md). It is a model-led workflow on the bank's audit system: the desk's message names the supplier assessment on its first line, and the workflow reads the rest from the audit system. `agent-instructions.md` here is the same text as the agent folder's `instructions.md`, the instructions of its evidence assessor.

## How the standard reaches the agent

The desk reads the Markdown files in `DESK_LIBRARY_DIR` and sends the best match with the case, in one message. For the four demo cases the best match is `MTB-STD-041-third-party-security-and-resilience-standard.md`, because the standard field shares words with its opening lines. The desk matches on the case's `standard` field (`case.queryFields` in the settings), not on its title, so a case is titled with the supplier's name alone. The form fills the standard field in for you; a case with that field empty is given the same standard. A standard field with no words in common with the library finds no passage.

## Without a platform

The engine comes with a stand-in platform, `demo/fake-platform.js`, that plays the agent with canned text. Start it with the same `DESK_CONFIG` and it answers from [`demo-replies.json`](demo-replies.json) in this folder: one written assessment for each of the four demo cases: the workflow's own reply for that supplier assessment at the bank's starting data. Every stand-in reply says on its first line that it is canned text and not a real assessment. A supplier you enter by hand gets a plain line saying the stand-in has nothing for it.

The demo platform shows how the desk works. It does not test the agent. For that, build the agent and point the desk at it.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label |
| `cases.json` | The four demo cases |
| `demo-replies.json` | The canned replies for the engine's demo platform |
| `agent-instructions.md` | The instructions of the agent's evidence assessor (the same text as the agent folder's `instructions.md`) |
