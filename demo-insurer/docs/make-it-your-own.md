# Make it your own

Thornmere Mutual Insurance is a starting point. It is simulated, and it is not meant to be your company. The use of it is this: you reshape it into a twin of your own insurer, with your products, your rules and your cases, and you test the agents on that twin before anything touches a live system.

This page says what that work is today. It is written to be exact, so it also says what does not follow on its own yet.

## The short version

- **What works for you already.** The agents carry almost nothing of Thornmere. They read the wordings, the rules and the records from the insurer when they run. Change the insurer and most agents follow without an edit.
- **What the work is today.** The company is written in Python, not in data files. Reshaping it is work for an engineer who reads Python, with one of your insurance people beside them. It is not yet a change your product, claims or underwriting people can make alone.
- **What does not follow on its own.** The right answers in `SCENARIOS.md` and the tests name Thornmere's own records. When you change a record, you write its right answer and its test again.

## Where everything lives

All of it is in `demo-insurer/insurer/`.

| What | File | Notes |
|---|---|---|
| The whole company, assembled | `seed.py` | One function, `build_all`, builds every table from the files below. This is the one place where your own records would enter. |
| Policy wordings, policies, schedules, endorsements | `seed_policy.py` | The wordings are numbered clauses, held as text. The premium of record is `annual_premium`. An endorsement with `changes` to a sum insured, dated inside the policy period, moves the premium from its effective date. Its transaction, its invoice or credit in billing and the cancellation figures all follow from it. The numbering does not stay. An endorsement on a policy that is not cancelled is numbered after the transactions the company starts with, so one added to a policy that comes before POL-2822 takes PTX-5083 and the transaction of END-2822-1 moves to PTX-5084. On a policy built as cancelled the endorsement's transaction is written just before the cancellation, so that cancellation and every later transaction move up by one: an endorsement on POL-2013 is PTX-5015, its cancellation PTX-5016, and the `new_business` of POL-2822 PTX-5052. The right answers that name a transaction must be read again. A policy built as cancelled stops `cancelled_ago` days before the insurer date (40 when the row does not say), on a day inside its period and not after the insurer date: the build stops and names the policy when it is not. The build writes the cancellation as one for non-payment, which takes effect only on a date that has come, so `cancelled_ago` is 0 or more. A period has at least one day (`term`), and the build stops the same way for a row with none. On a policy built as cancelled an endorsement dated on or after `cancelled_on` never took effect: it is charged and comes back whole in the cancellation. Only a change of `sum_insured` (motor) or of `buildings_sum_insured` or `contents_sum_insured` (home) moves the premium. A lender or another party who must be told of a cancellation is named in `interested_parties` on a schedule, or by an endorsement whose `changes` give that list whole. A cancellation names the parties on the schedule on its last day of cover and on the day it is made, so its list can differ from the schedule the cancelled policy is left with. A cancellation from the first day of the period reads the schedule as issued, with the endorsements dated on that day, in place of the last day of cover. The function `interested_parties` gives the rule in full. |
| Loss reports, claims and their documents, the handling guide, letter templates | `seed_claims.py` | The settlement authority by grade is a table here (`HANDLING_GUIDE`, rule HG-5). |
| The money of each claim | `seed_claim_money.py` | Built from the claims. |
| Billing, customers, documents sent, ledger, producers, returns | `seed_billing.py`, `seed_customers.py`, `seed_documents.py`, `seed_ledger.py`, `seed_producers.py`, `seed_returns.py` | Built from the policies and claims above, so they follow a change to a schedule or a figure. Their planted cases name some policies by id. A billing case is one `_account(...)` row passed to `add(...)` in `build_billing`, put after BA-9113 and before the loop that builds the plain accounts. Give it the next number after the highest case number (9114 for the first one you add) and a policy no other case bills. A case with a delinquency gives it the next delinquency number (9311 for the first one you add). An agency bill case takes `billing_method="agency_bill"`, `method="broker_statement"` and `broker_id=PLACED_BY[policy_id]`, the policy's broker on the register: the broker collects the premium, so the way of paying is the broker's statement. Only a policy a broker placed has one: the keys of `PLACED_BY` in `seed_producers.py`. A direct bill case names no broker. The build stops and names both when two accounts have one number, two invoices have one number, two delinquencies have one number, or two accounts bill one policy. The numbering does not stay. The plain accounts are numbered after the highest case number, in the order the policy system lists the policies no case bills, and each takes its plan and its way of paying from its place in that list. A case takes its policy out of the list. The plain accounts of the policies listed before that policy move up by one. Those listed after it keep their number and take the plan and the way of paying of the place before, so their invoices and payments change. As a plain account, POL-2019 is always paid once a year (`ANNUAL_ONLY`); a case on POL-2019 takes the plan its row gives. Read again what SCENARIOS.md names: BA-9119 on POL-2019, BA-9149 on POL-2822 with its invoice INV-9149-13, BA-9151 to BA-9180 for the investigations cases, the count of payers by plan, the 67 plain accounts, the range of the delinquency numbers and the 10 accounts with something past due. The general ledger posts every billing payment, so a case moves it too: read again the count of journal entries, the GL numbers of its items, and the cash and trial balance totals. |
| Quotes and the rating tables | `seed_quotes.py` | |
| Health schemes, members, medical policies, provider contracts | `seed_health.py` | Carries its own records. |
| Underwriting guidelines, appetite, submissions, renewals | `seed_underwriting.py` | Carries its own records: the commercial policies and their brokers. The renewal of a policy in the policy system reads that policy, its premium of record and its claims. |
| Servicing rules, change and certificate requests, brokers | `seed_servicing.py` | Reads the policies and their premium of record, and its brokers from the register in `seed_producers.py`. Holds no policy of its own. |
| Complaints, conduct rules, audit files, publications, disputes | `seed_conduct.py` | Carries its own records. A complaint reads the policy and the claims it is about from the policy and claims systems. |
| Leakage review, fraud check, investigation files | `seed_investigations.py` | Reads its policies from `seed_policy.py`. Carries its own claims, parties and notices. Every claim is on a policy of the policy system: the build stops and names the claim when its policy is not there. Only an earlier closed claim may be on a policy that has ended, named in `EARLIER_POLICIES`. |
| Binders, treaties, bordereaux, partners | `seed_reinsurance.py` | Carries its own records. The personal lines quota share is worked out from the money of the claims system. |
| Product catalogue, pricing segments, exposure warehouse | `seed_portfolio.py` | Carries its own records. |
| Reserving triangles | `seed_reserving.py` | Carries its own figures. The case reserves of the open claims are added up from the claims system. |
| The outside data services: vehicle register, weather record, watchlist, address and property register | `seed_data_services.py` | Built from the policies and claims, except the watchlist, which is a list of its own (`WATCHLIST`); a few records differ from the insurer's, each for a case of SCENARIOS.md. The vehicle register holds every registration a motor schedule has named up to the insurer date, and a theft marker goes on the car the schedule named on the date of the loss. An endorsement that changes the registration alone is the same car with a new number plate. One that changes the vehicle alone is read as a correction of the same car. One that changes both puts another car on the policy, kept by the holder from that day. A schedule that names again, word for word, a registration and a vehicle it named before is the car it named then. The cases of the build (POL-2025, POL-2022, POL-2728) stay on the car the policy started with. The property register reads the home schedule at the start of the period. |
| The operations each system serves | `systems/*.py` | One file for each of the 18 systems, and `claim_money.py` for the money of a claim, which the claims system serves. |
| Who the insurer is | `company.py` | The name, the short name, the country, the currency, the regulator and the ombudsman, how an amount is grouped, and five counts of days. Every system and every seed file takes these from here. |
| Settings | `config.py` | The insurer date (`INSURER_TODAY`) and the key. |

The service keeps the company in memory. With `DATA_DIR` set it also writes it as one JSON file. The file is read at the next start only when it was saved for the same insurer date and from the same starting records. After you change a starting record (a policy, a claim, a figure the build writes into a record) the service starts from your records, and what a run had changed in the old company is not carried over. A change to a rule figure that is only code and never stored, such as `REFUND_CLERK_LIMIT` or `WRITE_OFF_CLERK_LIMIT`, leaves the starting records as they were, so a saved state is still read: delete the file in `DATA_DIR` to start afresh. A sum the build also uses to write a record is a starting record in this sense: `return_premium` writes the cancellation of POL-2013.

## What you change, and what follows

| You change | Where | What follows on its own | What you must also change |
|---|---|---|---|
| The date | `INSURER_TODAY` | Every date in the data moves with it. | The right answers in `SCENARIOS.md` are written for 26 November 2026. |
| The text of a wording clause | `WORDINGS` in `seed_policy.py` | The policy system serves the new text. The agents quote it as they read it. The wording documents are made again with `python tools/make_wording_documents.py`. | The limits and deductibles named in a clause are also written as numbers in the settlement sum (`systems/claims.py`, function `settle`). Change both. The share of clause 3.3 (alternative accommodation, 10 percent of the buildings sum insured) is held once, `ACCOMMODATION_SHARE` in `seed_policy.py`: the limits, the servicing sentence, the settlement note and certificate request CRQ-7411 read it. Change it there and in the clause text, and read again the right answers of SCENARIOS.md that give the figure (POL-2007, the paragraph on the limit after endorsements, CRQ-7411). |
| Who may approve how much | `settlement_authority` in `seed_claims.py` | Every reserve and payment is held to the new table, and so is the grade the settlement sum names. | Nothing else. |
| A rating area factor | `TABLES` in `seed_quotes.py` | A quote that names a rating area is rated with the new factor. | The other rating factors are written in the function `rate` as well as in the table. Change both. |
| A policy or a claim | `seed_policy.py`, `seed_claims.py` | Billing, the customer record, the claim's money, the ledger, commissions and the returns are built from them. | The desks marked "carries its own records" above keep records of their own beside these, and the notes say what each one reads from them. Their own cases still show Thornmere's. Add a new policy at the end of the rows in `build_policies`: one put in earlier renumbers the billing accounts, customers, transactions and register records after it, and any new payment moves the journal entry numbers that SCENARIOS.md names. Even at the end, its new business transaction comes before the endorsement transactions, so those move up by one (END-2822-1 is PTX-5083 in SCENARIOS.md and the tests). A row built as cancelled adds its cancellation transaction as well, and one more for each endorsement on it that moves the premium, so they move up by two or more. |
| A rule that is text for an agent to read | The seed file of its desk | The agent reads the new text. | If the system also measures the rule, the measure is code in the same file or in `systems/`. |
| The insurer's name, country, currency, regulator or ombudsman | A JSON file named in `INSURER_COMPANY_FILE` (see below) | Every record, letter, wording, rule, sentence and docs page the service gives carries the new words. Public bodies are named for the country, such as the police and the trades register. | The amounts stay as they are: 500 in one currency is 500 in the other. Ids keep their letters (`TMI-MOT-01`, `MIA-C-2026-09`). Towns and addresses are records. The right answers, the tests and the agents' own tests are written for the company as shipped. |

## Who the insurer is

One file says who the insurer is. Write the fields you change, and name the file before the service starts:

```json
{"name": "Northgate General Insurance", "short_name": "Northgate", "country": "Arcady", "currency": "ARD",
 "regulator": "Arcady Insurance Commission", "ombudsman": "Arcady Insurance Ombudsman",
 "grouping": "lakh", "complaint_final_days": 14}
```

```
INSURER_COMPANY_FILE=/path/to/company.json python -m uvicorn main:app --port 8080
```

| Field | What it is | As shipped |
|---|---|---|
| `name` | The full name, as on a letterhead | Thornmere Mutual Insurance |
| `short_name` | The name in running text and in the names of its health plans | Thornmere |
| `country` | The country it writes in | Meridia |
| `currency` | The code written before every amount | USD |
| `regulator` | The insurance regulator | Meridia Insurance Authority |
| `ombudsman` | Where a customer takes a complaint the insurer did not settle | Meridia Insurance Ombudsman |
| `grouping` | How the digits of an amount are grouped: `thousands` (1,500,000.00) or `lakh` (15,00,000.00) | thousands |
| `complaint_ack_working_days` | A complaint is acknowledged within this many working days (rule CH-1) | 3 |
| `complaint_final_days` | The final response to a complaint is due within this many days (rule CH-2) | 30 |
| `complaint_final_days_vulnerable` | The same, for a customer marked as possibly vulnerable (rule CH-3) | 15 |
| `cooling_off_days` | A new customer may cancel and get the premium back within this many days | 14 |
| `loss_notice_days` | A loss must be reported within this many days of its date (clause 5.1 of each wording) | 30 |
| `obligations` | Rows of the obligations register to restate, by id. Each row gives some of `heading`, `text`, `source` and `lines_of_business` | none |
| `publications` | Publications of the regulators to restate, by id. Each gives some of `reference`, `title`, `text` and `note` | none |
| `data_protection_office` | The data protection regulator | named for the country: Meridia Data Protection Office |

A field left out keeps its value. The file is read once, at start. A file that cannot be read, or that holds a field the insurer does not know, stops the start with the reason. `tests/test_company_settings.py` starts the service as another company and checks that none of the first company's words is left in the data, in the OpenAPI documents or on the docs pages.

The words and the grouping change how a record reads, not the record. They do not convert an amount or add a tax.

`obligations` restates what the regulators ask of the insurer: `{"OBL-05": {"text": "...", "source": "..."}}`. A row keeps its id and its owner. An id the register does not hold stops the start. The publications PUB-7291 to PUB-7313 are the reading tests of the regulatory monitoring desk. They are invented, and they amend the register as shipped: a restated row no longer matches the publication that amends it, so restate the two together.

`publications` restates a publication by its id: its reference, its title, its text, and the note made when it was noted. It keeps its kind, its status and its dates, so each stays the same test: an amendment, a consultation, a fee notice, a duplicate, a line the insurer does not write. In a text, `{published}`, `{effective}`, `{comments_close}` and `{payment_due}` are written as the publication's own dates.

`companies/india.json` is a settings file for an Indian general insurer: rupees, lakh grouping, the regulator, the ombudsman, the complaint and free look counts, the rows of the register that the regulator's master circulars of 2024 state, and the fifteen publications rewritten to amend those rows. Each of the fifteen is invented, has a reference that starts with `SIM-`, and says in its second line that the regulator did not issue it. The file changes no product, wording or case. `companies/india-scenarios.md` gives the right answer for each of the fifteen under this file.

The counts of days are rules. A changed count moves every date the service works out from it, such as the day a final response is due, and the sentences that state it. The right answers in SCENARIOS.md, the tests and the agents' own tests are written for the counts as shipped. Three things keep their own numbers:

- The circulars of the regulator that change a clock from a given date (20 days, 15 days, 1 working day). Read them against your counts.
- The other clocks: the claim handling rules CND-1 to CND-7, billing, documents and reinsurance. They are constants at the top of each seed file.
- The policy wording files in `insurance/policy-library`, which are printed from the company as shipped. `tools/make_wording_documents.py` prints them again.

## The agents

- The 31 agents are in `insurance/agents/`. Each lists the operations it needs by name, under `needs` in its `agent.yaml`. That list is the contract: any system that serves those operations can stand behind the agent.
- The agents' instructions name no clause of a wording and do not name Meridia, and "Thornmere" appears in them twice. Twelve of the 31 name rule ids such as HG-5. If you renumber your rules, search the instructions for the old ids.
- Each agent's own tests (`tests.yaml`) and sample files name Thornmere's records and figures. They are examples of the form, and you write your own beside them.

## Planting a case of your own

The worth of a twin is a case with a known right answer. Your claims audits, complaint files and disputes already hold such cases. To plant one today:

1. Add the records to the seed file of the desk, in the form of the cases beside it.
2. Start the service and read the case through the operations an agent would call. Where the system works out a sum, take the right answer from the system.
3. Write the right answer into `SCENARIOS.md`, in the table of that desk.
4. Add a test in `tests/` that reads the case and checks the answer. Copy the nearest test.
5. Run `python -m pytest` in `demo-insurer/`. The whole suite takes some minutes.

Use `POST /admin/mark` and `GET /admin/changes?since=mark` to mark an agent's run by what it changed and not by what it said.

## From the twin to your live systems

An agent tested on the twin calls operations by name. To run it on a live core system, the same operations are served over that system: by an API of yours that you import, or by an MCP server in your own cluster. `insurance/README.md` lists the routes. Nothing in this repository is a tested adapter to a named core system yet, so plan that work with your architect.

## What is not there yet

Said plainly, so that nobody finds it later:

- **No tax, and not every clock.** No sum takes a tax, so there is no tax rate to set. The complaint, cooling-off and loss notice clocks are settings; the other clocks are constants in the seed files.
- **Some desks carry their own records.** Health and portfolio read nothing from the shared policies and claims. Quotes holds its own rating tables and adds a policy to the policy system when a quote is issued. Conduct, reinsurance and reserving keep their own cases and read some figures from the shared systems: a complaint its policy and its claims, the personal lines quota share the money of the claims, and the case reserves the open claims. The commercial policies of underwriting, with their brokers, are its own; its renewal of a policy in the policy system reads that policy, its premium of record and its claims. Servicing reads the policies, the premium of record, the claims and the brokers of the shared systems. Investigations reads its policies from the policy system and holds its own claims.
- **No case kit.** A planted case is spread over a seed file, `SCENARIOS.md` and a test. The five steps above are the whole of the help.
- **The structure is fixed.** A claim has one type and one set of reserves. A wording has one version. There is no field for tax, a no-claims discount, salvage, depreciation or a diagnosis code. Adding one is a change to code.
- **Sample size.** The paged lists give 50 records a page unless asked for more, the other lists return every record at once, and the company holds tens of records where a twin needs thousands.
- **Clean text only.** Wordings and claim documents are text with numbered clauses. Scans, photographs and forms are not in it.

The research page, [real-insurer-systems-research.md](real-insurer-systems-research.md), sets the simulator beside real core systems and ranks the same gaps.
