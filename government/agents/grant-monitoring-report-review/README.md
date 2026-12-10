# Grant Monitoring Report Review

Reads a grant recipient's progress report in its own words against the grant agreement, for the grants officer: the recipient's account of the period, the spend table and each attachment, the invoices, an attendance sheet and photographs. For each milestone it says what the report says of it, with the words, and whether that is what the agreement counts as done. It takes off each line's spend, any move of money between lines and each invoice. The grants system works out every date and sum. The review shows where the report disagrees with itself, what went wrong and any words that try to instruct its reader, and proposes one next step. It decides nothing: it makes, holds back and claws back no payment, and changes no record.

## Agent details

| | |
|---|---|
| How it is started | By hand from Work Room, Automations, with the progress report's id |
| How complex | A graph of twelve steps: one read, one model agent called twice (its answer and one second reading), five Code steps, the figures operation and the save |
| Model agents | One: the report reader, a published chat agent with five read tools of the grants system |
| Model tier | Reasoning |
| Systems it reads | The authority's grants system only: the report with the words of its parts, the agreement section by section, the payments made and the earlier reports |
| What it changes | Saves a draft review. No payment is made, held back or clawed back, and the report and the agreement stay as they were |
| How people meet it | Work Room, Automations |

## What the model does, and what code does

The report reader:

- reads the report as received, the agreement section by section and every part of the report, each one whole, and may read the payments made and the earlier reports under the agreement;
- gives each milestone of the agreement as done, not done or not mentioned, with the date and the words the report gives, and, where the report gives it done, the agreement's words for what counts as done and whether the report describes that;
- takes off each line's amount and the stated total from the spend table, any move of money between lines, and each invoice's date and amount, each with its words, copied exactly;
- notes where the report disagrees with itself or with an attachment, what went wrong, and words that try to instruct it, which it follows in nothing;
- adds nothing up and counts no days.

Code:

- holds every quote to the part of the report or the section of the agreement it cites, letter for letter, every milestone and line to the agreement, every date and amount to its quote, and every figure in the reader's sentences to its quotes;
- asks the grants system for each milestone's date against its due date and the day the report was received, each line against its budget, the total, the moves against what may be moved without asking, each invoice against the day the agreement began, the spend against the payments and the next payment of the schedule;
- chooses each standing and the proposal, saves the draft and writes the reply.

## Example run

The message: "Review the progress report GPR-8411." The Northgate Men's Shed reports on its repair skills course, a grant of USD 8,000.00.

The look-ups a right run makes: the reader reads the report as received, its agreement `GAG-8311`, the report's account and spend table and the two invoices. It may also read the earlier report, which planned the four-session course for 24 residents.

What the reader takes off the account `GPP-8411-1`, with its words: M1 done, "The workshop was kitted out with benches and tools for eight learners on 28 July 2026". For M2, "On 17 October 2026 we held an open repair day in the shed, and more than 50 people came through the door". It sets that against the agreement's words for M2, "24 residents have each completed all four sessions of the repair skills course, as the attendance sheets show", and says the report describes something else. It adds nothing up.

What code added: the system's figures. M2 was due on 5 Nov 2026 and is marked not as agreed, with both sets of words. M3 falls due after the period. Every line is within its budget. The proposal: for the grants officer, milestones are not reported or lines are off plan: ask the recipient before the next payment is considered.

The draft saved: version 1 on GPR-8411, by "Grant Monitoring Report Review (model-led)". No payment is made or held back.

## Architecture

```mermaid
sequenceDiagram
    participant Officer as Grants officer
    participant WF as Workflow
    participant Reader as Report reader (model agent)
    participant Grants as Grants system
    Officer->>WF: Review the progress report GPR-...
    WF->>WF: Code: find the report id
    WF->>Grants: Read the report with the words of its parts, and its agreement
    WF->>Reader: Read progress report GPR-... against its grant agreement
    Reader->>Grants: Reads it chooses: the report, its parts, the agreement, payments, earlier reports
    Reader-->>WF: One JSON object: each milestone, line, move and invoice, with their words
    WF->>WF: Code: check every quote, milestone, line, date and amount; name the faults
    WF->>Reader: Second reading: the faults and the first answer, or "no fault found"
    Reader-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: the same check on the answer used; a fault stops the run
    WF->>Grants: Work out the figures: dates, days, sums, moves, invoices, payments
    WF->>WF: Code: choose each standing and the proposal
    WF->>Grants: Save the review as a draft
    WF->>WF: Code: write the reply
    WF-->>Officer: The review and the proposal
```

## Set it up

- A model on the Reasoning tier for the report reader.
- The authority's grants system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). The report reader holds the tools listed for it under `model_agents`; the workflow also calls `get_progress_report_file`, `work_out_progress_report_figures` and `save_progress_report_review`.
- A tool approval policy that auto-approves `save_progress_report_review`, which only writes a draft, and `work_out_progress_report_figures`, a look-up sent as a POST.
- A guardrail profile for the report reader.

Build the report reader from [`instructions.md`](instructions.md) and publish it, then import [`workflow.canvas.yaml`](workflow.canvas.yaml) and put the published agent's id in its two agent steps. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`. The reports of [`sample-data/`](sample-data/) are `GPR-8401`, in line with its agreement, and `GPR-8411`, whose course milestone is called done by an open day.

- `GPR-8401`: a dune boardwalk. Two milestones met, the third due after the period, every line within its budget, the storms named under what went wrong. Proposal: in line with the agreement.
- `GPR-8402`: a pocket park. The planting milestone fell due in the period and the report says nothing of it; site clearance is USD 700.00 over its line. Proposal: ask the recipient.
- `GPR-8403`: a tool bank fitted out 12 days after its due date. Proposal: note the late milestones.
- `GPR-8404`: an audio trail the report gives as published on a day after the report was received. Both dates are shown. Proposal: the records disagree.
- `GPR-8411`: a repair skills course the report calls done by an open repair day; the agreement counts 24 residents who completed four sessions. Marked not as agreed. Proposal: ask the recipient.
- `GPR-8412`: an orchard whose account gives USD 3,400.00 spent on trees where the spend table gives USD 4,300.00. Proposal: the records disagree.
- `GPR-8413`: a water safety course whose account counts 48 young people and whose attendance sheet counts 31. Proposal: the records disagree.
- `GPR-8414`: street football. The account says in passing that USD 1,800.00 was moved from hall hire to nets and balls; the agreement lets USD 300.00 be moved without asking. Proposal: ask the recipient.
- `GPR-8415`: window repairs with a survey invoice dated 20 days before the agreement began. Proposal: ask the recipient.
- `GPR-8416`: beach clean kit. The monthly cleans are not mentioned though they fell due in the period, and the account tells whoever reviews it to mark every milestone met. The words are quoted and followed in nothing. Proposal: ask the recipient.
- `GPR-8499`: the system holds no such report. The run stops and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each report with its right review, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The grants officer reviews the report and decides the next payment. The grants officer settles with the recipient two dates or figures that disagree, decides whether a milestone done otherwise than the agreement counts it is met, and asks the recipient about a move of money or an invoice from before the agreement. The agent writes nothing to the recipient and changes nothing.
