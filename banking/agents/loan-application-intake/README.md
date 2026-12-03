# Loan Application Intake

Checks a loan application pack against the documents the bank's lending policy requires for the product, extracts the figures, and lists what is missing and what differs.

| | |
|---|---|
| Type and form | Workflow of fixed steps, event-triggered agent |
| What starts it | A loan application arriving at the bank. The bank's lending system can announce one through its event for new loan applications. Staff can also start a run by hand with the application's id |
| How people meet it | An application: the Lending desk |
| Reads from | The bank's lending system: the application, its documents and the lending policy |
| Changes | Saves a draft list of missing items and figures. The draft sends nothing and changes no status |
| Website page | [katonic.ai/use-cases/banking-loan-origination-agent](https://www.katonic.ai/use-cases/banking-loan-origination-agent) |

## What it does

- Reads the application, its checklist of required documents, the list of its documents, the lending policy for the product, and the text of each document on file.
- Writes one row for each required document, in the policy's order: in order when its text shows what its type should show, missing when the checklist marks it missing, or differs when its text fails a rule or contradicts the form. Code reads each document by its labelled lines.
- Compares each figure on the form with each document that gives it, with the document id and the line it came from. Where they differ it shows both values and both sources, and chooses neither.
- Works out the average monthly credits where the business statements give only the months, and shows the total, the number of months and the gap. A figure it worked out is in order when it is less than 1 percent away from the form figure. Change the 1 percent in `workflow/step.py` and the instructions to your bank's own rule.
- Compares the documents with each other where two give the same figure: net pay on the payslips against the salary credits on the bank statements.
- Saves the list of missing documents, the figures and a note for each that differs as a draft, and writes its reply only once the system's reply says the list that was built was saved.
- Ends with one proposal line: send the pack to the loan officer, or send the list with what to ask the applicant for and which figures to confirm.

## What it does not do

- Approve or decline an application, or say one is likely to be approved or declined. The loan officer decides.
- Price a loan or comment on the applicant's creditworthiness.
- Write to the applicant. It proposes what to ask for.
- Fill a gap, estimate a missing figure or choose between two figures that differ.
- Judge the content of a tax return, a declaration of ultimate owners or the directors' identity documents beyond their naming their kind, or compare their figures with the financial statements.
- Read a desk's own account of the application. Only the application's id is taken from the message.
- Answer a question afterwards, or a request to approve: a run does one job on one message.

## What you set up

- The bank's lending system, connected as an imported API. The workflow's Tool steps use the five operations listed in [`agent.yaml`](agent.yaml) and no others.
- No model: the workflow has no model step.
- The bank's event for a new loan application, pointed at the workflow's webhook, to start a run for each application that arrives. Staff can also start a run by hand from Work Room, Automations.
- The [Lending desk](../../desks/lending/README.md), if you want the reply shown beside the case. Its cases carry the application's id, which is all a run takes from a message.

## Build it

The steps, the code of each Code step and how to build them by hand are in [`workflow/README.md`](workflow/README.md). [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster.

1. The reply must keep the shape the desk reads, which [`instructions.md`](instructions.md) sets: a "Summary" heading, the heading "Draft review. For the lending officer. Not issued.", a seven-column table, and a last line that starts "Proposal:". Code writes it; change `workflow/step.py`, the instructions and the desk's `routing` setting for "Application intake" together.
2. The six tests are in [`tests.yaml`](tests.yaml); [`workflow/README.md`](workflow/README.md) says which the workflow answers.

## Try it

Against the simulated bank at its starting data:

- `LAP-8001`: a salaried personal loan with a complete pack. All four required documents are on file. Income agrees across the form, the payslips and the statements.
- `LAP-8002`: a small business loan with two documents missing, the latest tax return and the declaration of ultimate owners, and turnover that differs: average monthly turnover is 62,000 on the form and 51,400 in the bank statements, and annual turnover is 744,000 on the form against revenue of 612,000 in the financial statements.
- `LAP-8003`: a small business loan with a complete pack, including three years of financial statements. Average monthly turnover is 136,667 on the form and 136,566.67 worked out from the bank statements, 100.33 apart, less than 1 percent, so it is in order with both values shown.

Everyone and everything in the simulated bank is simulated.

## Where it stops for a person

The loan officer reads the list and decides what to ask the applicant for, and whether a figure that differs matters. Nothing is sent to the applicant by the agent.
