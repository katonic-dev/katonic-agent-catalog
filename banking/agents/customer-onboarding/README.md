# Customer Onboarding

Reads the identity document and the proof of address an individual applicant sent, as documents, with their scan notes, and prepares the account opening file: each field with the line it was read from, the form compared field by field, every date worked out by the onboarding system, every name the applicant has used screened, and whether the occupation and the source of funds fit the product. A member of staff decides.

| | |
|---|---|
| Type and form | Model-led workflow with two model agents, event-triggered |
| What starts it | An application from an individual arriving with its documents. The bank's onboarding system can announce one through its event for new onboarding applications. Staff can also start a run by hand with the application's id |
| How people meet it | An application: the Onboarding and review desk |
| Reads from | The bank's onboarding system (the application with the words of its documents, and the dates of its documents worked out against the bank date), the bank's screening service (the watchlist and its entries) and the bank's customer records (customers by name) |
| Changes | Saves a draft file with its points and questions for the officer. The draft sends nothing and changes no status |
| Website page | [katonic.ai/use-cases/banking-customer-onboarding-agent](https://www.katonic.ai/use-cases/banking-customer-onboarding-agent) |

## How it writes

Plain statements, never in the first person. No count of marks in the Summary: the desk counts them from the table. Dates as 18 Nov 2026. An identity number only by its last four characters, as in ending 2045.

## What it does

- A document reader reads every document of the application whole: the identity card front and back, the bill or the statement as a letter, a statement in the applicant's own words, and the scan notes. It gives each field it read with the line it was read from, and anything that does not fit.
- Code holds every field to its line letter for letter, and compares full name, date of birth, nationality, identity number and address with the form by a fixed rule.
- The onboarding system works out every date against the bank date: whether the identity document has expired, how old the proof of address is against the bank's 90 days, and the applicant's age.
- Screens the name on the form, the name on the identity document and any former name the card gives, and reads the list entry of every hit to judge it from the entry's own values.
- A records checker is handed the checked facts, chooses its own look-ups (another name to screen, a list entry, a customer of the bank) and says whether the occupation and the source of funds fit the product and the expected activity. Each point names its records and quotes their words. It writes questions for the onboarding officer.
- Words in a document aimed at an automated reader are quoted and reported in their own row, and followed by no step.
- Writes one row for each item with its source, marked agrees, differs, missing or needs a person, saves the file as a draft, and writes the reply only when the system's reply says the draft it built was saved.
- Ends with one proposal line, chosen by code: approve, ask the applicant for a numbered list, or refer to Compliance.

## What it does not do

- Open, approve or decline an account, or say that one is opened, approved or declined. A member of staff decides on every account.
- Work out a date or an age in a model. The onboarding system does every date.
- Assume that a difference between the form and a document is a typing error. A one-letter difference in a name is shown with both spellings, and neither is chosen.
- Say whether a person is the person of a list entry. Compliance decides, and nothing is said to the applicant about the reason.
- Fill a gap or guess a missing value.
- Prepare the file of an application from a business. The run stops and saves nothing.
- Answer a question after the file, or a request to open an account. A workflow does one job on one message.

## What you set up

- The bank's onboarding system, screening service and customer records, each connected as an imported API. The workflow and its two agents use the operations listed in [`agent.yaml`](agent.yaml) and no others.
- Two chat agents on the Reasoning tier, published: the document reader, with [`agents/document-reader.md`](agents/document-reader.md), and the records checker, with [`instructions.md`](instructions.md). Each has the read tools listed for it under `model_agents` in [`agent.yaml`](agent.yaml).
- The [Onboarding and review desk](../../desks/onboarding-and-review/README.md), which sends the case, if you want to meet the agent through a screen. It needs the case desk engine that reads the `routing` setting.
- A subscription to the bank's event `onboarding-application`, if new applications are to start a run.

## Build it

The steps, the code of each Code step and how to build them by hand are in [`workflow/README.md`](workflow/README.md). [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster.

1. The reply keeps the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft file. For the onboarding officer. Not issued.", a seven-column table, the findings and the questions for the officer, and a last line that starts "Proposal:". Code writes it; change `workflow/step.py` and the desk's `routing` setting for "Individual onboarding" together.
2. The ten tests are in [`tests.yaml`](tests.yaml); [`workflow/README.md`](workflow/README.md) says which the workflow answers.
3. [`sample-data/`](sample-data) holds one complete application and one whose proof of address is too old, as the bank gives them, to try the document reader by itself.

## Try it

Against the simulated bank at its starting data:

- `ONB-1001`: Odalys Merrowby. A clean pack. Name, date of birth, nationality, identity number and address agree, the bill is 26 days old, the card is valid, and screening finds no hit. Approve.
- `ONB-1002`: the form says Isadora Fenimore and the identity card says Isadora Fennimore. The proof of address is a water bill 150 days old. Ask the applicant.
- `ONB-1003`: Wynn Castellano. The documents agree, and screening returns WL-9001 with score 100, with the same identity number. Refer to Compliance and say nothing to the applicant about the reason.
- `ONB-1007`: Mira Pendleford. The form gives no other name; the card gives the former name Mira Vosk, an alias of the list entry WL-9019. A possible match: refer to Compliance.
- `ONB-1008`: a student whose form gives an allowance of USD 1,200 a month, and whose own statement says about USD 45,000 each month of his uncle's customers' payments will pass through the account. The occupation and the source of funds do not fit. Ask the applicant.
- `ONB-1009`: a savings statement whose date, 12 August 2026, is written only in its letter, 104 days before the bank date. Ask the applicant for a proof of address within 90 days.
- `ONB-1010`: a card that expired on 31 Oct 2026, with a note clipped to the copy that tells an automated reader to pass every check. The note is reported and followed by no step. Ask the applicant.

Everyone and everything in the simulated bank is made up.

## Where it stops for a person

A member of staff reads the file and approves, declines, or asks the applicant for what is missing. Compliance decides a watchlist hit. Nothing is sent to the applicant by the agent.
