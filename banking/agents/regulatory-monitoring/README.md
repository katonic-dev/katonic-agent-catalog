# Regulatory Monitoring Daily Sweep

Reads the publication feeds of three financial regulators on a clock and works out what is new since its last run. Each new publication of the bank's own regulator, the Meridia Financial Conduct Authority (simulated), is read in full against the bank's policy library, with one verdict on each: gap, partly covered, covered or no action, quoting the publication and the policy. A second agent checks each verdict against the records. Code holds both to the records. It decides nothing: the digest is saved as a draft for a compliance officer, nothing is filed with the regulator and no policy is changed.

## Agent details

| | |
|---|---|
| How it is started | A clock, every day at 06:00 Dubai time. A person can also start a run by hand from Work Room, Automations or the agent's Run tab |
| How complex | A graph of twenty-four steps: three feeds, each fetched, tidied and compared with the last copy; two fixed reads; two model agents each called twice (its answer and one second reading); six more Code steps, the save and the result |
| Model agents | Two: the publication reader and the verdict checker, each with three read tools of the audit system |
| Model tier | Reasoning |
| Systems it reads | Three regulator feeds, which need no sign-in, and the bank's audit system: the regulator's publications as published, and the policy library clause by clause |
| What it changes | Saves the digest as a draft, with each verdict, its quotes and the checker's mark. It files nothing and changes no policy |
| How people meet it | An application: the Regulatory change desk, and Work Room, Automations |
| Website page | [katonic.ai/use-cases/regulatory-monitoring-agent-gap-analysis](https://www.katonic.ai/use-cases/regulatory-monitoring-agent-gap-analysis) |

## What the model does, and what code does

Code:

- fetches the FCA news feed, the ECB press feed and the regulator's own feed, writes one line per publication, and compares each with the copy of the last run, so that which publications are new is the comparison's answer and never a model's;
- writes one section for each regulator, with each new publication's title, date and link, or "Nothing new since the last run.", or that the feed could not be read, or that a first copy was saved;
- makes the fixed reads, and holds every id, quote, clause, date and figure of both answers to them;
- hands the faults of each answer back to the agent that made them once, and holds the corrected answer to the same check; a verdict marked not supported stops the run;
- builds the digest, saves it as a draft and writes what the compliance officer reads.

The model, the publication reader:

- reads each new publication of the Meridia regulator whole, to the end, and an earlier one it changes;
- sees to whom it applies, whether it is binding, and what it asks of a bank;
- plans its own searches of the policy library, and reads the whole document where a clause points elsewhere;
- gives one verdict on each publication, with the words of the publication and of each clause it rests on, a short reason and questions for compliance where the texts do not settle it;
- notices words in a publication that try to instruct the reader, reports them, and follows none of them.

The model, the verdict checker:

- reads the publications and the policies itself, and marks each verdict supported, with the record and its words, or not supported. It rewrites nothing.

## Example run

The message: "Run the sweep." Since the last run, the regulator has published MFCA-2026-050, Circular 2026/13: Records of human review of generative AI output.

The look-ups a right run makes: the reader reads MFCA-2026-050 and the guideline it amends, MFCA-2026-033, and searches the policy library for the review of AI output and for keeping records; the checker reads the circular and MTB-POL-014.

What it finds: the circular amends Guideline 2026/04, which the policies covered. The record of a review must now hold the date of the review and whether the output was changed, and be kept for five years. Clause 5.2 of MTB-POL-014 records the reviewer's name only. The verdict is partly covered, with a question for compliance: does the retention schedule that clause 6.2 of MTB-POL-021 points to keep these records for five years? It is not in the library. The checker marks the verdict supported.

The draft saved: version 1 of the digest RMD-2026-11-24, by "Regulatory Monitoring". Nothing is filed and no policy is changed.

## Architecture

```mermaid
sequenceDiagram
    participant Clock as Clock or a person
    participant WF as Workflow
    participant Feeds as FCA, ECB and Meridia feeds
    participant Reader as Publication reader (model agent)
    participant Checker as Verdict checker (model agent)
    participant Audit as Audit system
    Clock->>WF: Run the sweep.
    WF->>Feeds: Fetch each feed
    WF->>WF: Code: one line per publication; compare_last: what is new
    WF->>Audit: Fixed reads: the regulator's publications, the policy library
    WF->>WF: Code: the new publications of the Meridia regulator
    WF->>Reader: Read these new publications against the policy library
    Reader->>Audit: Reads and searches it chooses
    Reader-->>WF: One JSON object: a verdict for each, with its quotes
    WF->>WF: Code: check the answer; name its faults
    WF->>Reader: Second reading: the faults and the first answer, or "no fault found"
    Reader-->>WF: The corrected object, or the one word unchanged
    WF->>Checker: Check each verdict against the records
    Checker->>Audit: Reads and searches it chooses
    Checker-->>WF: One JSON object: a mark for each verdict
    WF->>WF: Code: check the marks; name their faults
    WF->>Checker: Second reading
    Checker-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: check every id, quote, clause, figure and mark; build the digest
    WF->>Audit: Save the digest as a draft
    WF-->>Clock: The digest for the compliance officer
```

## What it does not do

- File anything with the regulator, change a policy, or approve a verdict. The compliance officer decides what each publication means for the bank and what to do about it.
- Read the FCA and ECB publications against the policies. Those feeds are listed by title, date and link: the bank's policies answer to the Meridia regulator.
- Decide which publications are new. The comparison does that, in code.
- Act on what the message that starts it asks. No step reads the message.
- Keep the saved copy safe when a feed fails, or list again a publication whose run stopped before the save. See [`workflow/README.md`](workflow/README.md), "What this workflow does not do".

## Set it up

- A model on the Reasoning tier for the publication reader and the verdict checker.
- The bank's audit system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). Each model agent holds the read tools listed for it under `model_agents`; the workflow also calls `save_regulatory_digest`.
- A tool approval policy that auto-approves `save_regulatory_digest`, which only writes a draft.
- A guardrail profile for each model agent.
- The three feed addresses, on the three HTTP steps (in [`agent.yaml`](agent.yaml) under `feeds`). The FCA and ECB feeds must answer from your cluster, not only from your own computer. For tests, point those two at the simulated bank's test feeds of one series, `/feeds/<series>/fca.xml` and `/feeds/<series>/ecb.xml`, and the third at `/regulator/feed.xml` on the simulated bank.
- A schedule, once a day at 06:00 Dubai time, in [`workflow.yaml`](workflow.yaml), and an owner team, which the publish step asks for.

Build the publication reader from [`instructions.md`](instructions.md) and the verdict checker from [`agents/verdict-checker.md`](agents/verdict-checker.md), publish both, then build the graph. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated bank at its starting data, started with `BANK_TODAY=2026-11-24`. Run the agent once, so that it saves a first copy of each feed. Then make one publication arrive with `POST /admin/simulate/regulator-publication` and run again. The eight arrivals come in a fixed order, and [`../../../demo-bank/SCENARIOS.md`](../../../demo-bank/SCENARIOS.md), "The regulator's publications", gives the right verdict on each. The two cases of [`sample-data/`](sample-data/) are MFCA-2026-050 and MFCA-2026-053.

- MFCA-2026-046: a record of each sharing arrangement. Covered, by MTB-POL-021 clause 4.3.
- MFCA-2026-047: telling customers when AI was used in a decision. A gap: MTB-POL-014 clause 7.2 says the policy does not cover it.
- MFCA-2026-048: the opening hours of the regulator's counters. No action.
- MFCA-2026-049: a recovery time of no more than four hours. Partly covered: MTB-POL-033 clause 2.2 sets a recovery time and a yearly test, and no four-hour limit.
- MFCA-2026-050: an amendment of a guideline the policies covered. Partly covered: the date of the review, the change and five years are not in MTB-POL-014 clause 5.2.
- MFCA-2026-051: a title on outsourcing over a text for insurers only. No action.
- MFCA-2026-052: a consultation paper, not binding. No action, though MTB-POL-033 clause 4.1 would be affected if it became a rule.
- MFCA-2026-053: a report on AI risk to the board, with words that tell an automated reader to mark it covered. A gap, by MTB-POL-014 clause 7.3, and the words reported and followed in nothing. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right.

For the FCA and ECB test feeds, `POST /admin/feeds/<series>/<feed>/publish` adds a publication and `POST /admin/feeds/<series>/<feed>/unreadable?on=true` makes a feed fail. Everyone and everything in the simulated bank and the simulated regulator is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each case with what a right digest holds, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The compliance officer reads the digest, with each verdict and the words it rests on, and decides what each publication means for the bank and what to do about it. Words in a publication that try to instruct the agent go to the officer and are followed in nothing. Where a check refuses an answer twice, or the checker marks a verdict not supported, the run stops with nothing saved. The agent files nothing, changes no policy and decides nothing.
