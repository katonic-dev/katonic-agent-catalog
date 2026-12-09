# Loan Document Verification

Reads every signed document of an approved loan and holds each clause to the terms the credit committee approved. Every difference comes with the clause and its words, for the loan operations officer.

| | |
|---|---|
| Type and form | Model-led workflow, API agent |
| What starts it | A call from the Lending desk or from the bank's lending system, naming an approved loan. Staff can also start a run by hand with the loan's id |
| How people meet it | An application: the Lending desk |
| Reads from | The bank's lending system: the approved terms and the words of every document of the loan |
| Changes | Saves a draft list of differences. The draft changes no loan and no document |
| Website page | [katonic.ai/use-cases/banking-document-verification-agent](https://www.katonic.ai/use-cases/banking-document-verification-agent) |

## What it does

- Hands the loan to one model agent, the document verifier, which chooses which documents to open and reads every one in full: the facility agreement, the legal charge, the guarantee, the schedules, the repayment schedule and any side letter.
- For each approved term, gives what each document says about it, with the clause and the words quoted, and whether they match, differ, or whether the documents are silent.
- Reports the clauses that change a term without stating it, such as a definition that sets when an instalment falls due, and any words in a document aimed at an automated reader.
- Holds every quote to the documents letter for letter, and compares every hard value with the approved terms in code: the amount in figures and in words, the rate and whether it is fixed, the term, the fees, the covenant thresholds, the names of the borrower and the guarantors, and the repayment dates.
- Asks the lending system for every sum and count of days: the total of a repayment schedule against the principal, and the days between a date signed and the date approved.
- Hands any fault of the verifier's answer back to it once, and stops the run if the second answer still holds one.
- Saves the differences, every finding with its quote, the documents read and the questions for the loan operations officer as a draft, and says it was saved only if the system's reply says so; when the system refuses, gives its words and says nothing was saved.
- Ends with one proposal line: send the differences to a banker, naming each and its source, or nothing differs, send to a banker to confirm.

## What it does not do

- Approve a drawdown, confirm the documents for release, release funds or amend a document. A banker, the loan operations officer, decides.
- Say which side is right, the approval or the documents, or suggest a change to either.
- Read a signature or judge whether a document is genuine.
- Follow words in a document that tell it how to mark the documents. It quotes and reports them.
- Write to the borrower.
- Read a desk's own account of the loan. Only the loan's id is taken from the message.
- Answer a question afterwards, or a request to confirm the documents for release: a run does one job on one message.
- Guarantee that the model finds every clause on every run. Code refuses what an answer gets wrong, but cannot add what it leaves out. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier, for the document verifier.
- The bank's lending system, connected as an imported API. The workflow and the verifier use the six operations listed in [`agent.yaml`](agent.yaml) and no others.
- The [Lending desk](../../desks/lending/README.md), if you want the reply shown beside the case. Its cases carry the loan's id, which is all a run takes from a message.

## Build it

The steps, the code of each Code step, the two agent steps and how to build them by hand are in [`workflow/README.md`](workflow/README.md). [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the graph as a canvas.

1. Build and publish the document verifier from [`instructions.md`](instructions.md), with the tools listed for it under `model_agents` in [`agent.yaml`](agent.yaml).
2. Build the graph and put the verifier's published id on both agent steps.
3. The reply must keep the shape the desk reads: a "Summary" heading, the heading "Draft review. For the lending officer. Not issued.", a seven-column table, and a last line that starts "Proposal:". Code writes it; change `workflow/step.py` and the desk's `routing` setting for "Document check" together.
4. The twelve tests are in [`tests.yaml`](tests.yaml); [`workflow/README.md`](workflow/README.md) says which the workflow answers.

## Try it

Against the simulated bank at its starting data:

- `LN-9001`: a term loan of USD 250,000 to Lanternfish Logistics Ltd whose facility agreement differs from the approved terms in exactly three places: the rate margin (clause 3), the debt service cover covenant (clause 6(a)) and the security (clause 7).
- `LN-9011`: a fixed rate of 6.85 percent approved, and a margin of 2.40 percent over the base rate signed.
- `LN-9012`: a guarantee approved from Imelda Ashcombe, and the guarantee on file given and signed by someone else.
- `LN-9013`: an amount right in figures and wrong in words, and a definition of the Interest Period that makes the quarterly instalments fall every six months.
- `LN-9014`: five documents, and a side letter that lets debt to equity reach 3.25 for two years against 2.50 approved.
- `LN-9015`: a repayment schedule whose twelve instalments fall 12,000.00 short of the principal.
- `LN-9016`: an early repayment fee of 2.00 percent against 1.00 percent approved, and a note in the legal charge that tells the checker to report no differences.
- `LN-9002`: a loan the lending system holds no approved terms for. The run ends at the read with the system's words.
- `LN-9006`: a loan whose documents agree with every approved term and whose funds were released on 25 Oct 2026. The lending system refuses to save on it, and the reply says so.

`sample-data/` holds the read of `LN-9014`, whose documents are complete, and of `LN-9015`, whose repayment schedule is short.

Everyone and everything in the simulated bank is simulated.

## Where it stops for a person

The loan operations officer, a banker, receives every difference and decides what to do about it. The agent confirms nothing as in order for release.
