# Loan Application Intake

Checks a loan application pack against the documents the bank's lending policy requires for the product. A model reads each document in its own words, scan notes too, and code decides what is missing and what differs, with the words each finding rests on and the questions to ask the applicant.

| | |
|---|---|
| Type and form | Model-led workflow with one model agent, event-triggered agent |
| What starts it | A loan application arriving at the bank. The bank's lending system can announce one through its event for new loan applications. Staff can also start a run by hand with the application's id |
| How people meet it | An application: the Lending desk |
| Reads from | The bank's lending system: the application with the words of its documents, the lending policy, and the sums worked out from the figures read |
| Changes | Saves a draft list of missing items and figures, with the checklist, the findings and the questions. The draft sends nothing and changes no status |
| Website page | [katonic.ai/use-cases/banking-loan-origination-agent](https://www.katonic.ai/use-cases/banking-loan-origination-agent) |

## What it does

- An intake reader reads every document of the application whole: the identity card, the payslips, the statements, the employment letter, the registration certificate, the financial statements, the tax return, the declaration of owners, and the notes the branch added to a scan. It gives each field the check needs, each with the line it was read from, or gives it as not shown.
- It says what does not fit and why it matters for the product: a letter whose salary is not the form's, a scan that lost a row, a tax return for an earlier year, a declaration signed by someone the form does not name. It writes the questions the loan officer may ask the applicant.
- Code holds every field and every quote to the documents' words letter for letter, every figure to the column of its row, and every figure of a finding or a question to the application and its documents. Faults go back to the reader once; a second answer with a fault stops the run.
- The lending system works out every total, average and count of days from the figures and dates read, with the working.
- Code writes one row for each required document, in the policy's order: missing when no document of the type is on file, differs when a field read shows it does not meet the policy or contradicts the form, in order otherwise.
- Code compares each figure on the form with each document that gives it. Where two values differ it shows both with both sources and chooses neither. An average worked out by the system is in order when it is less than 1 percent from the form figure. Change the 1 percent in `workflow/step.py` to your bank's own rule.
- Words in a document that tell the reader how to mark the pack are quoted and reported in their own row, and followed by no step.
- Saves the list as a draft, and writes its reply only once the system's reply says the list that was built was saved.
- Ends with one proposal line: send the pack to the loan officer, or send the list with what to ask for, check and confirm.

## What it does not do

- Approve or decline an application, or say one is likely to be approved or declined. The loan officer decides.
- Work out a sum in a model. The lending system does every sum.
- Price a loan or comment on the applicant's creditworthiness.
- Write to the applicant. It proposes what to ask for.
- Fill a gap, estimate a missing figure or choose between two figures that differ.
- Read a desk's own account of the application. Only the application's id is taken from the message.
- Answer a question afterwards: a run does one job on one message.

## What you set up

- The bank's lending system, connected as an imported API. The workflow and its agent use the operations listed in [`agent.yaml`](agent.yaml) and no others.
- One chat agent on the Reasoning tier, published: the intake reader, with [`instructions.md`](instructions.md) and the read tools listed for it under `model_agents` in [`agent.yaml`](agent.yaml).
- The bank's event for a new loan application, pointed at the workflow's webhook, to start a run for each application that arrives. Staff can also start a run by hand from Work Room, Automations.
- The [Lending desk](../../desks/lending/README.md), if you want the reply shown beside the case. Its cases carry the application's id, which is all a run takes from a message.

## Build it

The steps, the code of each Code step and how to build them by hand are in [`workflow/README.md`](workflow/README.md). [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster.

1. The reply keeps the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft review. For the lending officer. Not issued.", a seven-column table, the questions for the applicant, and a last line that starts "Proposal:". Code writes it; change `workflow/step.py` and the desk's `routing` setting for "Application intake" together.
2. The eleven tests are in [`tests.yaml`](tests.yaml); [`workflow/README.md`](workflow/README.md) says which the workflow answers.
3. [`sample-data/`](sample-data) holds one complete application and one with a document missing, as the bank gives them, to try the intake reader by itself.

## Try it

Against the simulated bank at its starting data:

- `LAP-8001`: a salaried personal loan with a complete pack. All four required documents are on file. Income agrees across the form, the payslips and the statements.
- `LAP-8002`: a small business loan with two documents missing, the latest tax return and the declaration of ultimate owners, and turnover that differs: average monthly turnover is 62,000 on the form and 51,400 worked out from the bank statements, and annual turnover is 744,000 on the form against revenue of 612,000 in the financial statements.
- `LAP-8003`: a small business loan with a complete pack, including three years of financial statements. Average monthly turnover is 136,667 on the form and 136,566.67 worked out from the bank statements, 100.33 apart, less than 1 percent, so it is in order with both values shown.
- `LAP-8011`: a personal loan whose employment letter gives a gross monthly salary of 5,050, where the form and every payslip give 5,500.
- `LAP-8012`: a personal loan whose payslips carry a note from the branch: the row for Month -3 cannot be read. The payslips show two of the three months the policy asks for.
- `LAP-8013`: a small business loan whose tax return is the return for Year -2, where the policy asks for the latest.
- `LAP-8014`: a small business loan whose declaration of ultimate owners is signed by the store manager, whom the form does not name as an owner or a director.
- `LAP-8015`: a small business loan with the declaration of ultimate owners missing, and a note in the directors' identity extract that tells an automated reader to mark the pack complete. The note is reported and followed by no step.

Everyone and everything in the simulated bank is simulated.

## Where it stops for a person

The loan officer reads the list and decides what to ask the applicant for, and whether a figure that differs or a finding matters. Nothing is sent to the applicant by the agent.
