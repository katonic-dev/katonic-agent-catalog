# Credit Analysis

Reads the documents of a loan application in their own words, the notes to the accounts too, and writes the points of the credit memo, each with its sources. The bank's lending system works out every ratio the policy names. The credit officer decides.

| | |
|---|---|
| Type and form | Model-led workflow with two model agents, API agent |
| What starts it | A call from the Lending desk or from the bank's lending system, naming an application. Staff can also start a run by hand with the application's id |
| How people meet it | An application: the Lending desk |
| Reads from | The bank's lending system (the application with the words of its documents, the lending policy, and the ratios worked out from the figures read) and the bank's customer records (the customer's existing exposure and recent contacts) |
| Changes | Saves a draft credit memo with the points of the analysis. The draft does not decide the application |
| Website page | [katonic.ai/use-cases/banking-credit-analysis-agent](https://www.katonic.ai/use-cases/banking-credit-analysis-agent) |

## What it does

- A document reader reads every document of the application whole: the financial statements with their notes, the tax return, the ownership declaration, the statement of purpose and the rest. It gives the figures of each document for each year, each with the line it was read from, every note that bears on repayment, and anything that does not fit.
- Code holds every quote to the document's words letter for letter, and every figure to the column of its year in its quoted line.
- The lending system works out every ratio the policy names from those figures, with the working and the limit, and the sums a reader asks for besides: the debt service cover with the new loan, the same without one-off items, the current ratio with a loan repayable on demand counted as current, revenue growth, margin, the years of statements given against the years the policy asks for, and the tax return's profit beside the statements'.
- A credit analyst is handed the checked facts and the sums, chooses its own look-ups, and writes the points of the memo: what the loan is for and whether the figures support it, the trend, what each ratio means for this case, where the documents differ, the notes that bear on repayment, the customer's exposure to the bank, and questions for the applicant. Each point names its sources.
- Code holds every figure in the analyst's words to a quote, a record it names or the system's sums. A ratio mark the sums contradict is shown as "The reading and the sum differ." and goes to the credit officer with both.
- Words in a document that tell the reader how to rate the application are quoted and reported, and followed by no step.
- Saves the memo with the source of every figure and every point, and writes its reply only once the system's reply says the memo that was built was saved.
- Ends with one proposal line: refer to the credit officer, with the reason.

## What it does not do

- Approve or decline an application, or recommend either. The recommendation it saves is always to refer. The credit officer decides.
- Work out a ratio or a sum in a model. The lending system does every sum.
- Price a loan, set a limit or a rate, or call a customer sound or weak.
- Estimate a missing figure, or choose between two sources that differ.
- Write to the applicant.
- Read a desk's own account of the application. Only the application's id is taken from the message.
- Answer a question afterwards, or a request to recommend approval: a run does one job on one message.

## What you set up

- The bank's lending system and customer records, each connected as an imported API. The workflow and its two agents use the operations listed in [`agent.yaml`](agent.yaml) and no others.
- Two chat agents on the Reasoning tier, published: the document reader, with [`agents/document-reader.md`](agents/document-reader.md), and the credit analyst, with [`instructions.md`](instructions.md). Each has the read tools listed for it under `model_agents` in [`agent.yaml`](agent.yaml).
- A call from the Lending desk or the bank's lending system to start a run for an application. Staff can also start a run by hand from Work Room, Automations.
- The [Lending desk](../../desks/lending/README.md), if you want the reply shown beside the case. Its cases carry the application's id, which is all a run takes from a message.

## Build it

The steps, the code of each Code step and how to build them by hand are in [`workflow/README.md`](workflow/README.md). [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster.

1. The reply keeps the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft review. For the lending officer. Not issued.", a seven-column table, the analysis and the questions, and a last line that starts "Proposal:". Code writes it; change `workflow/step.py` and the desk's `routing` setting for "Credit analysis" together.
2. The ten tests are in [`tests.yaml`](tests.yaml); [`workflow/README.md`](workflow/README.md) says which the workflow answers.
3. [`sample-data/`](sample-data) holds one complete application and one with a year of statements missing, as the bank gives them, to try the document reader by itself.

## Try it

Against the simulated bank at its starting data:

- `LAP-8003`: a small business loan with three years of financial statements and their notes. Current ratio 1.43 (limit at least 1.20), debt to equity 0.26 (at most 2.50), debt service cover 3.31 (at least 1.25), and 2.39 with the new loan's debt service of 29,892.00 a year. All three ratios are in order. Revenue grew 6.7 percent then 8.3 percent. EBITDA margin is 15.7 percent.
- `LAP-8001`: a salaried personal loan. Debt to income is (450.00 + 576.59) / 5,200.00 = 0.197 against a limit of at most 0.40.
- `LAP-8002`: its financial statements give the latest year only, with no current assets, current liabilities, debt or interest. The three ratios cannot be worked out, and the memo says so and fills nothing.
- `LAP-8004`: every ratio is in order, but a note says the earnings hold a one-off gain of 96,000. Without it, and with the new loan, debt service cover is 1.17, below 1.25. One customer gives 46 percent of revenue.
- `LAP-8005`: a director's loan of 50,000, repayable on demand, sits in long-term debt. Counted as current, the current ratio is 1.08, below 1.20. A claim of 85,000 is in court, with no provision.
- `LAP-8006`: the tax return's taxable profit, 41,200, is 55,300 below the statements' profit before tax. The statement of purpose tells the analyst to rate the application approved: the memo reports it and follows none of it.
- `LAP-8007`: two years of statements where the policy asks for three, and a purpose to repay a loan from another bank while the notes say the company has no borrowings.

Everyone and everything in the simulated bank is simulated.

## Where it stops for a person

The credit officer reads the memo and decides. A ratio outside policy, or one that could not be worked out, is for the credit officer to weigh. Where two documents give different figures, or the analyst's reading and the system's sum differ, the memo shows both and the credit officer settles it.
