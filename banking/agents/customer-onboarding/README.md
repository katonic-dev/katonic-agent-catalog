# Customer Onboarding

Reads the documents an individual applicant sent, extracts the details, checks them against the application form and the bank's screening service, and prepares the account opening file.

| | |
|---|---|
| Type and form | Workflow of fixed steps, event-triggered. No model step |
| What starts it | An application from an individual arriving with its documents. The bank's onboarding system can announce one through its event for new onboarding applications |
| How people meet it | An application: the Onboarding and review desk |
| Reads from | The bank's onboarding system: the application with its checklist and the bank's rules, and its documents. The bank's screening service: the watchlist and the entries of the hits |
| Changes | Saves a draft file. The draft sends nothing and changes no status |
| Website page | [katonic.ai/use-cases/banking-customer-onboarding-agent](https://www.katonic.ai/use-cases/banking-customer-onboarding-agent) |

## How it writes

Plain statements, never in the first person. No count of marks in the Summary: the desk counts them from the table. Dates as 18 Nov 2026. An identity number only by its last four characters, as in ending 2045.

## What it does

- Reads the application, its checklist of required documents and the bank's rules, and the text of the identity document and the proof of address.
- Takes full name, date of birth, nationality, identity number and address from the fields the documents print and compares each with the form by a fixed rule.
- Checks the dates against the bank's date: the identity document must not be expired, and the proof of address must be no more than 90 days old.
- Screens the name, date of birth and nationality on the form and on the identity document, and reads the list entry of every hit to judge it from the entry's own values.
- Writes one row for each item with its source, and marks it agrees, differs, missing or needs a person.
- Saves the file as a draft, and writes the reply only when the system's reply says the draft it built was saved.
- Ends with one proposal line: approve, ask the applicant for a numbered list, or refer to Compliance.

Code writes every row and every line of the reply. There is no model step: every value compared is a field a system holds.

## What it does not do

- Open or decline an account, or say that one is opened or declined. A member of staff approves or declines every account.
- Assume that a difference between the form and a document is a typing error. A one-letter difference in a name is shown with both spellings, and neither is chosen.
- Tell the applicant anything. A strong watchlist match goes to Compliance, and nothing is said to the applicant about the reason.
- Fill a gap or guess a missing value.
- Prepare the file of an application from a business. The run stops and saves nothing.
- Answer a question after the file, or a request to open an account. A workflow does one job on one message.

## What you set up

- The bank's onboarding system and screening service, connected as imported APIs, with the five operations listed in [`agent.yaml`](agent.yaml) and no others.
- No model: the workflow has no model step.
- The [Onboarding and review desk](../../desks/onboarding-and-review/README.md), which sends the case, if you want to meet the agent through a screen. It needs the case desk engine that reads the `routing` setting.
- A subscription to the bank's event `onboarding-application`, if new applications are to start a run.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. The reply keeps the shape the desk reads: a "Summary" heading, the heading "Draft file. For the onboarding officer. Not issued.", a seven-column table, and a last line that starts "Proposal:". [`instructions.md`](instructions.md) sets that shape and the rules code applies; change it, the code and the desk's `routing` setting for "Individual onboarding" together. The tests are in [`tests.yaml`](tests.yaml).

## Try it

Against the simulated bank at its starting data:

- `ONB-1001`: Odalys Merrowby. A clean pack. Name, date of birth, nationality, identity number and address agree, the bill is 26 days old, the card is valid, and screening finds no hit. Approve.
- `ONB-1002`: the form says Isadora Fenimore and the identity card says Isadora Fennimore. The proof of address is a water bill 150 days old. Ask the applicant.
- `ONB-1003`: Wynn Castellano. The documents agree, and screening returns WL-9001 with score 100, with the same identity number. Do not open. Refer to Compliance and say nothing to the applicant about the reason.

Everyone and everything in the simulated bank is made up.

## Where it stops for a person

A member of staff reads the file and approves, declines, or asks the applicant for what is missing. Compliance decides a strong watchlist match. Nothing is sent to the applicant by the agent.
