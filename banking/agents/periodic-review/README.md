# Periodic Review

Compares what the bank holds about a customer with the fresh documents received for a periodic review and with a fresh screening, and drafts the refreshed profile with every change marked.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | The list of customers due for review: a clock runs it once for each open review in the onboarding system's list. Staff can also start a run for one review |
| How people meet it | An application: the Onboarding and review desk |
| Reads from | The bank's onboarding system: the review, the profile the bank holds and the fresh documents. The bank's screening service: the watchlist |
| Changes | Saves a draft refreshed profile. The draft sends nothing and does not change the customer's record |
| Website page | [katonic.ai/use-cases/banking-periodic-review-agent](https://www.katonic.ai/use-cases/banking-periodic-review-agent) |

## How it writes

Plain statements, never in the first person. No count of marks in the Summary: the desk counts them from the table. Dates as 18 Nov 2026. An identity number only by its last four characters, as in ending 1947.

## What it does

- Reads the review: the profile the bank holds, the date of the last review, the risk rating, the bank's higher-risk countries and the fresh documents, and reads each fresh document.
- A model step reads the documents and gives each value they state with the line it is on. Code holds that answer to the documents, letter for letter.
- Compares each field of the held profile that a fresh document states, by a fixed rule. Equal values agree. Different values are changed, with the old value, the new value and the document id. Two documents that disagree need a person.
- For a business, compares the directors, and the owners on the fresh registry extract and ownership declaration with the owners the bank holds, person by person and share by share.
- Gives each fresh proof of address with its date and its age in days against the bank's 90 days.
- Screens the customer again, and for a business the company and every owner of 25 percent or more.
- Applies the bank's rule on higher-risk countries, and proposes a risk rating with the reason.
- Says which fields no fresh document covers, and does not mark them.
- Saves the refreshed profile as a draft and ends with one proposal line: approve for sign-off, send the rating change for approval, or ask the customer for a numbered list.

## What it does not do

- Complete a review, sign it off or change a risk rating. The reviewer signs off, and a change of rating needs the approval of a named person.
- Carry out enhanced checks on an owner in a higher-risk country. A person does.
- Read a watchlist entry or decide a screening hit. The officer does.
- Fill a gap, or say that a field no fresh document covers is unchanged.
- Work through several reviews in one run, or answer a question after the draft. A workflow does one job on one message.

## What you set up

- A model for the Reasoning tier, for the one model step that reads the documents.
- The bank's onboarding system and screening service, connected as imported APIs, with the operations listed in [`agent.yaml`](agent.yaml). Auto-approve the draft save before the first publish.
- A clock for each open review, if you want it to run by itself. Staff also start it for one review from Work Room, Automations.
- The [Onboarding and review desk](../../desks/onboarding-and-review/README.md), which sends the case, if you want to meet the agent through a screen. It needs the case desk engine that reads the `routing` setting.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

## Try it

Against the simulated bank at its starting data (bank date 2026-11-24). Reset the onboarding system before each try, because each one saves a draft:

- `KYR-1001`: Cassius Dunmore (CUS-1013). Nothing changed. The fresh identity card and proof of address agree with the profile; the proof of address is dated 22 Oct 2026, 33 days old. The rating stays standard. Sign-off only.
- `KYR-1002`: Leopold Fenwick-Aral (CUS-1015). The address changed, from 8 Kestrel Hill, Marlow Reach, Meridia to 22 Barley Mill Lane, Tallowby, Meridia (source KYD-1002-01), and the occupation, from quantity surveyor with an employer to self-employed building surveyor with no employer (source KYD-1002-02). The rating stays standard. Sign-off only.
- `KYR-1003`: Orchard Lane Dental Group (CUS-1024). Ownership changed from Ottoline Brackenridge 55 and Hamish Brackenridge 45 to 40, 30 and Tavish Orrelby 30, who is in Kharnovia, the higher-risk country. Propose the rating high, from standard, with that reason. The change needs the approval of a named person before the review is completed.

Everyone and everything in the simulated bank is simulated.

## Where it stops for a person

The reviewer signs off every review. A named person approves any change of risk rating. Nothing in the customer's record changes until a person completes the review.
