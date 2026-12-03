# Credit Analysis

Spreads an application's financial figures, works out the ratios the bank's lending policy names, compares each with its limit, and drafts the credit memo with the source of every figure.

| | |
|---|---|
| Type and form | Workflow of fixed steps, API agent |
| What starts it | A call from the Lending desk or from the bank's lending system, naming an application. Staff can also start a run by hand with the application's id |
| How people meet it | An application: the Lending desk |
| Reads from | The bank's lending system (the application with its document checklist, the document the ratios are read from, and the lending policy) and the bank's customer records (the customer's existing exposure) |
| Changes | Saves a draft credit memo. The draft does not decide the application |
| Website page | [katonic.ai/use-cases/banking-credit-analysis-agent](https://www.katonic.ai/use-cases/banking-credit-analysis-agent) |

## What it does

- Reads the application, the lending policy for its product and the document the ratios are read from: the financial statements of a small business loan, the payslips of a personal loan.
- Works out every ratio the policy names in code, using the policy's own definition, rounds half up, shows the working with the actual numbers, and compares it with the limit: in order, or outside policy. A run stops if the policy's definition is not the one the code applies.
- Says which figure is missing when a ratio cannot be worked out, gives no value for it, and estimates nothing.
- Shows both values, and chooses neither, where two sources differ.
- For a business loan, adds the debt service cover with the new loan's own debt service, as its own calculation and not as a policy test.
- Reads the customer's existing exposure to the bank and states it apart from the ratios.
- Saves the memo with the source of every figure, and writes its reply only once the system's reply says the memo that was built was saved.
- Ends with one proposal line: refer to the credit officer, with the reason.

## What it does not do

- Approve or decline an application, or recommend either. The recommendation it saves is always to refer. The credit officer decides.
- Price a loan, set a limit or a rate, or call a customer sound or weak.
- Estimate a missing figure, or use a definition that the policy does not give.
- Write to the applicant.
- Read the bank statements or compare the form's turnover with them: that is the application intake's check.
- Read a desk's own account of the application. Only the application's id is taken from the message.
- Answer a question afterwards, or a request to recommend approval: a run does one job on one message.

## What you set up

- The bank's lending system and customer records, each connected as an imported API. The workflow's Tool steps use the five operations listed in [`agent.yaml`](agent.yaml) and no others.
- No model: the workflow has no model step.
- A call from the Lending desk or the bank's lending system to start a run for an application. Staff can also start a run by hand from Work Room, Automations.
- The [Lending desk](../../desks/lending/README.md), if you want the reply shown beside the case. Its cases carry the application's id, which is all a run takes from a message.

## Build it

The steps, the code of each Code step and how to build them by hand are in [`workflow/README.md`](workflow/README.md). [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster.

1. The reply must keep the shape the desk reads, which [`instructions.md`](instructions.md) sets: a "Summary" heading, the heading "Draft review. For the lending officer. Not issued.", a seven-column table, and a last line that starts "Proposal:". Code writes it; change `workflow/step.py`, the instructions and the desk's `routing` setting for "Credit analysis" together.
2. The six tests are in [`tests.yaml`](tests.yaml); [`workflow/README.md`](workflow/README.md) says which the workflow answers.

## Try it

Against the simulated bank at its starting data:

- `LAP-8003`: a small business loan with three years of financial statements. Current ratio 1.43 (limit at least 1.20), debt to equity 0.26 (at most 2.50), debt service cover 3.31 (at least 1.25), and 2.39 with the new loan's debt service of 29,892.00 a year. All three ratios are in order. Revenue grew 6.7 percent then 8.3 percent. EBITDA margin is 15.7 percent.
- `LAP-8001`: a salaried personal loan. Debt to income is (450.00 + 576.59) / 5,200.00 = 0.197 against a limit of at most 0.40.
- `LAP-8002`: its financial statements give the latest year only, with no current assets, current liabilities, debt or interest. The three ratios cannot be worked out, and the memo says so and fills nothing.

Everyone and everything in the simulated bank is simulated.

## Where it stops for a person

The credit officer reads the memo and decides. A ratio outside policy, or one that could not be worked out, is for the credit officer to weigh.
