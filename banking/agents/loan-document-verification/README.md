# Loan Document Verification

Compares the signed contract and the security documents of an approved loan with the terms the credit committee approved, and marks every difference.

| | |
|---|---|
| Type and form | Workflow of fixed steps, API agent |
| What starts it | A call from the Lending desk or from the bank's lending system, naming an approved loan. Staff can also start a run by hand with the loan's id |
| How people meet it | An application: the Lending desk |
| Reads from | The bank's lending system: the approved terms and the loan's documents |
| Changes | Saves a draft list of differences. The draft changes no loan |
| Website page | [katonic.ai/use-cases/banking-document-verification-agent](https://www.katonic.ai/use-cases/banking-document-verification-agent) |

## What it does

- Reads the approved terms, the list of the loan's documents and each document: the facility agreement, the schedules and the resolutions (up to three documents).
- Writes one row for each approved term, in the order of the approved terms: in order, differs, or missing.
- Gives both values on every row: the approved value, and the whole sentence of the facility agreement that deals with the term, with the document id and the clause number.
- Compares every figure in code. A figure that is not the approved one is marked differs, with the gap as one subtraction, for example 3.75 - 3.25 = 0.50 percentage points.
- Gives a term in the contract that the approved terms do not mention its own row, marked differs.
- Names the other documents on the security row, with whether the facility agreement refers to each.
- Saves the differences as a draft, and says it was saved only if the system's reply says so; when the system refuses, gives its words and says nothing was saved.
- Ends with one proposal line: send the differences to a banker, naming each term and its clause, or nothing differs, send to a banker to confirm.

One model step reads the facility agreement: for each approved term it points to the sentence that deals with it and gives a mark. Code holds that answer to the text letter for letter and to the figures, and writes every row and line of the reply.

## What it does not do

- Approve a loan, confirm that the contract is in order for release, or release funds. A banker decides.
- Say which side is right, the approval or the contract, or suggest a change to either.
- Compare a schedule or a resolution with the security term. It names each and says whether the contract refers to it.
- Read a signature or judge whether a document is genuine.
- Write to the borrower.
- Read a desk's own account of the loan. Only the loan's id is taken from the message.
- Answer a question afterwards, or a request to confirm the contract for release: a run does one job on one message.
- Guarantee the same marks on every run where the words decide them (the repayment, the security, the law). The list is a draft for the banker. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier, for the one model step.
- The bank's lending system, connected as an imported API. The workflow's Tool steps use the four operations listed in [`agent.yaml`](agent.yaml) and no others.
- The [Lending desk](../../desks/lending/README.md), if you want the reply shown beside the case. Its cases carry the loan's id, which is all a run takes from a message.

## Build it

The steps, the code of each Code step, the model's prompt and how to build them by hand are in [`workflow/README.md`](workflow/README.md). [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster.

1. The reply must keep the shape the desk reads, which [`instructions.md`](instructions.md) sets: a "Summary" heading, the heading "Draft review. For the lending officer. Not issued.", a seven-column table, and a last line that starts "Proposal:". Code writes it; change `workflow/step.py`, the instructions and the desk's `routing` setting for "Document check" together.
2. The six tests are in [`tests.yaml`](tests.yaml); [`workflow/README.md`](workflow/README.md) says which the workflow answers.

## Try it

Against the simulated bank at its starting data:

- `LN-9001`: an approved term loan of USD 250,000 to Lanternfish Logistics Ltd whose signed contract differs from the approved terms in exactly three places. The rate margin is 3.25 percent approved and 3.75 percent in the contract (clause 3). The debt service cover covenant is 1.30 approved and 1.50 in the contract (clause 6(a)). The security is a first-ranking charge over the five delivery vehicles listed in Schedule A approved, and a general charge over all present and future assets in the contract (clause 7). Everything else agrees: the amount, the term, the repayment, the fees, the debt to equity covenant and the law.
- `LN-9002`: a loan the customer records hold but the lending system has no approved terms for. The run ends at the read with the system's words and compares nothing.
- `LN-9006`: a loan whose contract agrees with every approved term and whose funds were released on 25 Oct 2026. The lending system refuses to save on it, and the reply says so.

Everyone and everything in the simulated bank is simulated.

## Where it stops for a person

A banker receives every difference and decides what to do about it. The agent confirms nothing as in order for release.
