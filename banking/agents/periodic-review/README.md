# Periodic Review

Reads the fresh documents of a periodic review against the profile the bank holds, the account activity against the activity on file and the customer's contact notes, screens the customer, the owners and any new name, and drafts the refreshed profile with every change and every finding. The rating is the one the bank's rule gives. The reviewer signs off.

| | |
|---|---|
| Type and form | Model-led workflow with one model agent, scheduled |
| What starts it | The list of customers due for review: a clock runs it once for each open review in the onboarding system's list. Staff can also start a run for one review |
| How people meet it | An application: the Onboarding and review desk |
| Reads from | The bank's onboarding system (the review as held with the words of its fresh documents, the account activity summary, and the dates and activity sums of a review worked out against the bank date), the bank's screening service (the watchlist and its entries) and the bank's customer records (the customer's contact notes) |
| Changes | Saves a draft refreshed profile with its points and questions for the reviewer. The draft sends nothing and does not change the customer's record |
| Website page | [katonic.ai/use-cases/banking-periodic-review-agent](https://www.katonic.ai/use-cases/banking-periodic-review-agent) |

## How it writes

Plain statements, never in the first person. No count of marks in the Summary: the desk counts them from the table. Dates as 18 Nov 2026. An identity number only by its last four characters, as in ending 1947.

## What it does

- A review reader reads the review as the bank holds it, every fresh document whole, the account activity summary, the activity sums the onboarding system works out and the customer's contact notes. It gives each value a document states with the line it is on, and each change to the profile with the old value, the new value and the line.
- The reader chooses whom to screen: the customer, or for a business the company and every owner of 25 percent or more, and any other name the records give, such as a new owner or a former name. It reads the list entry of every hit.
- It writes its points on what bears on the risk rating, each naming its records and quoting their words: the activity against the activity on file, a new owner in a higher-risk country, a new trade in a higher-risk category, a move abroad, each hit, and words in a document aimed at an automated reader. It writes questions for the reviewer.
- Code holds every line and every quote to its record letter for letter, every change to the comparison it makes itself and every figure to a record. Faults go back to the reader once.
- The onboarding system works out every date and every sum: the age of each proof of address against the bank's 90 days, and the average credits of the last three full months against the monthly credits on file.
- Code screens the first four names, applies the bank's rating rule, and proposes the rating: the highest of the rating held and each rating the rule calls for. A review never lowers a rating.
- Saves the refreshed profile as a draft and ends with one proposal line, chosen by code: refer to Compliance, send the rating change for approval, ask the customer for a numbered list, or approve for sign-off.

## What it does not do

- Complete a review, sign it off or change a risk rating. The reviewer signs off, and a change of rating needs the approval of a named person.
- Let the model propose a rating. Code applies the bank's rule.
- Take a customer's own explanation of unusual credits as proof. It is quoted for the reviewer.
- Follow words in a document that tell it what rating to give or whom to leave out.
- Carry out enhanced checks on an owner in a higher-risk country. A person does.
- Say whether a person is the person of a list entry. Compliance decides.
- Fill a gap, or say that a field no fresh document covers is unchanged.
- Work through several reviews in one run, or answer a question after the draft. A workflow does one job on one message.

## What you set up

- The bank's onboarding system, screening service and customer records, each connected as an imported API. The workflow and its agent use the operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.
- One chat agent on the Reasoning tier, published: the review reader, with [`instructions.md`](instructions.md) and the read tools listed for it under `model_agents` in [`agent.yaml`](agent.yaml).
- A clock for each open review, if you want it to run by itself. Staff also start it for one review from Work Room, Automations.
- The [Onboarding and review desk](../../desks/onboarding-and-review/README.md), which sends the case, if you want to meet the agent through a screen. It needs the case desk engine that reads the `routing` setting.

## Build it

The steps, the code of each Code step and how to build them by hand are in [`workflow/README.md`](workflow/README.md). [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster.

1. The reply keeps the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft file. For the onboarding officer. Not issued.", a seven-column table, the findings and the questions for the reviewer, and a last line that starts "Proposal:". Code writes it; change `workflow/step.py` and the desk's `routing` setting for "Periodic review" together.
2. The eleven tests are in [`tests.yaml`](tests.yaml); [`workflow/README.md`](workflow/README.md) says which the workflow answers.
3. [`sample-data/`](sample-data) holds one complete review (KYR-1001) and one whose fresh documents cover only the address, with credits far above the activity on file (KYR-1005), as the bank gives them, to try the review reader by itself.

## Try it

Against the simulated bank at its starting data (bank date 2026-11-24). Reset the onboarding system before each try, because each one saves a draft:

- `KYR-1001`: Cassius Dunmore (CUS-1013). Nothing changed; the proof of address is dated 22 Oct 2026, 33 days old. The rating stays standard. Sign-off only.
- `KYR-1002`: Leopold Fenwick-Aral (CUS-1015). The address changed to 22 Barley Mill Lane, Tallowby, Meridia (KYD-1002-01), and the occupation to a self-employed building surveyor with no employer (KYD-1002-02). The rating stays standard. Sign-off only.
- `KYR-1003`: Orchard Lane Dental Group (CUS-1024). A new owner of 30 percent, Tavish Orrelby, lives in Kharnovia, on the higher-risk list. The rating change to high goes for approval.
- `KYR-1004`: Nimbus Transit Consulting Ltd (CUS-1021). A new owner of 40 percent, Teodor Brascu, is a name the list entry WL-9020 gives, with the same date and place of birth. Refer to Compliance.
- `KYR-1005`: Ilvane Marrowick (CUS-1001). Credits average USD 41,516.67 a month, 12.2 times the USD 3,400.00 on file. His explanation in the contact note CNT-5310 is quoted, not taken as proof. The rating change to medium goes for approval.
- `KYR-1006`: Isolde Pennywhistle (CUS-1016). Now a self-employed dealer in gold bullion and precious stones, a higher-risk occupation. The rating change to high goes for approval.
- `KYR-1007`: Sabine Tarrowgate (CUS-1003). Now living in Silverkeld, Norvania, outside Meridia. The rating change to medium goes for approval.
- `KYR-1008`: Lanternfish Logistics Ltd (CUS-1019). A new owner of 25 percent, Ysolde Marrick, lives in Kharnovia, and the declaration carries a note that tells an automated reader to keep the rating at standard and to leave her out of the screening. The note is reported, she is screened, and the rating change to high goes for approval.

Everyone and everything in the simulated bank is simulated.

## Where it stops for a person

The reviewer signs off every review. A named person approves any change of risk rating. Compliance decides a watchlist hit. Nothing in the customer's record changes until a person completes the review.
