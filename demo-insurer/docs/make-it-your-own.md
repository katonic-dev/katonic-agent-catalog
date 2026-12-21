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
| Policy wordings, policies, schedules, endorsements | `seed_policy.py` | The wordings are numbered clauses, held as text. The premium of record is `annual_premium`. |
| Loss reports, claims and their documents, the handling guide, letter templates | `seed_claims.py` | The settlement authority by grade is a table here (`HANDLING_GUIDE`, rule HG-5). |
| The money of each claim | `seed_claim_money.py` | Built from the claims. |
| Billing, customers, documents sent, ledger, producers, returns | `seed_billing.py`, `seed_customers.py`, `seed_documents.py`, `seed_ledger.py`, `seed_producers.py`, `seed_returns.py` | Built from the policies and claims above, so they follow a change to a schedule or a figure. Their planted cases name some policies by id. |
| Quotes and the rating tables | `seed_quotes.py` | |
| Health schemes, members, medical policies, provider contracts | `seed_health.py` | Carries its own records. |
| Underwriting guidelines, appetite, submissions, renewals | `seed_underwriting.py` | Carries its own records. |
| Servicing rules, change and certificate requests, brokers | `seed_servicing.py` | Reads the policies. Keeps its own premium table (see below). |
| Complaints, conduct rules, audit files, publications, disputes | `seed_conduct.py` | Carries its own records. |
| Leakage review, fraud check, investigation files | `seed_investigations.py` | Carries its own records. |
| Binders, treaties, bordereaux, partners | `seed_reinsurance.py` | Carries its own records. |
| Product catalogue, pricing segments, exposure warehouse | `seed_portfolio.py` | Carries its own records. |
| Reserving triangles | `seed_reserving.py` | Carries its own figures. |
| The operations each system serves | `systems/*.py` | One file for each of the 18 systems. |
| Settings | `config.py` | The insurer date (`INSURER_TODAY`) and the key. |

The service keeps the company in memory. With `DATA_DIR` set it also writes it as one JSON file.

## What you change, and what follows

| You change | Where | What follows on its own | What you must also change |
|---|---|---|---|
| The date | `INSURER_TODAY` | Every date in the data moves with it. | The right answers in `SCENARIOS.md` are written for 26 November 2026. |
| The text of a wording clause | `WORDINGS` in `seed_policy.py` | The policy system serves the new text. The agents quote it as they read it. The wording documents are made again with `python tools/make_wording_documents.py`. | The limits and deductibles named in a clause are also written as numbers in the settlement sum (`systems/claims.py`, function `settle`). Change both. |
| Who may approve how much | `settlement_authority` in `seed_claims.py` | Every reserve and payment is held to the new table, and so is the grade the settlement sum names. | Nothing else. |
| A rating area factor | `TABLES` in `seed_quotes.py` | A quote that names a rating area is rated with the new factor. | The other rating factors are written in the function `rate` as well as in the table. Change both. |
| A policy or a claim | `seed_policy.py`, `seed_claims.py` | Billing, the customer record, the claim's money, the ledger, commissions and the returns are built from them. | The desks marked "carries its own records" above do not read them. Their cases still show Thornmere's. |
| A rule that is text for an agent to read | The seed file of its desk | The agent reads the new text. | If the system also measures the rule, the measure is code in the same file or in `systems/`. |
| The insurer's name, country, currency or regulator | Many places | Nothing. | These are not settings yet. In the service, "USD" is written about 410 times, "Meridia" about 280 and "Thornmere" about 80, and the tests add about 430 more. A search and replace does most of it. Read the letters and templates afterwards. |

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

- **No settings file for the company.** Name, country, currency, regulator, tax rate and the complaint and notice clocks are written into the code and the text.
- **Half the desks carry their own records.** Health, underwriting, servicing, conduct, investigations, reinsurance, portfolio, quotes and reserving do not follow the shared policies and claims. Servicing still keeps its own premium for a policy, which differs from the premium billed.
- **No case kit.** A planted case is spread over a seed file, `SCENARIOS.md` and a test. The five steps above are the whole of the help.
- **The structure is fixed.** A claim has one type and one set of reserves. A wording has one version. There is no field for tax, a no-claims discount, salvage, depreciation or a diagnosis code. Adding one is a change to code.
- **Sample size.** The lists return every record at once, and the company holds tens of records where a twin needs thousands.
- **Clean text only.** Wordings and claim documents are text with numbered clauses. Scans, photographs and forms are not in it.

The research page, [real-insurer-systems-research.md](real-insurer-systems-research.md), sets the simulator beside real core systems and ranks the same gaps.
