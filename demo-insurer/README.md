# Thornmere Mutual Insurance (simulated)

Thornmere Mutual Insurance is simulated, and so is every person, company, policy, claim and record in this service. Nothing here describes a real insurer or a real customer.

This is one small service that plays the back-office systems of an insurer, so that AI agents have something realistic to read from and act on. Each system has its own OpenAPI document, its own docs page and its own MCP address, the way a real insurer keeps separate systems. It is built on the same skeleton as [the simulated bank](../demo-bank/README.md).

Every JSON answer carries `"demo_data": true` at the top level, and every response carries the header `X-Demo-Data: simulated`.

Licence: Apache-2.0.

Nine systems: policy, claims, health, underwriting, investigations, servicing, conduct, portfolio and reinsurance. Between them they serve all 31 agents of the insurance pack.

## The systems

| System | Path | What it holds | Operations |
|---|---|---|---|
| policy | `/policy` | policies with their schedules and endorsements, and two policy wordings with numbered clauses | 4 |
| claims | `/claims` | loss reports, claims with their documents, checklists by claim type, the handling guide, letter templates, settlements | 25 |
| health | `/health` | two group medical schemes with their tables of benefits, members with what they have used, medical policies, pre-authorisation requests, medical claims held for review, providers with their contracts and tariffs, provider invoices, call-back requests | 29 |
| underwriting | `/underwriting` | the underwriting guidelines as numbered rules, the appetite statement by class of business, submissions from brokers, the authority of each underwriter grade with the referral rules, referrals and precedents, the renewal rules, commercial policies and the renewals that are due, with the letters and claim notes on each renewal's file | 26 |
| investigations | `/investigations` | closed claims with their payment files and the handling standards of the leakage review, new claims with the fraud indicators, claims referred to the investigations desk, the parties on them, and public notices | 21 |
| servicing | `/servicing` | the servicing rules as numbered rules, change requests, certificate requests, the certificate template and the endorsement templates, a policy as it stands on a date, brokers with the policies each one places, what a broker may be told about a claim, broker questions and call-back requests | 24 |
| conduct | `/conduct` | complaints with the complaint categories and the handling rules, the conduct rules with a sample of files to audit, the publications of two simulated regulators with the obligations register, and the documents of disputed claims with the document categories and the privilege guide | 27 |
| reinsurance | `/reinsurance` | two binders and two treaties with numbered terms, the bordereaux sent under them, paid claims with the recoveries already raised, and partners (administrators, repair networks, suppliers) with their service levels, the month's figures and their credentials | 18 |
| portfolio | `/portfolio` | the product catalogue (products, their wordings by section, their rating factors, and the documents and systems that depend on each), proposed product changes, the pricing method with the experience of each segment, and the exposure warehouse with the concentration limits | 17 |

For each system `<path>`:

- `<path>/openapi.json` is its OpenAPI 3.0.3 document. Every operation has a snake_case `operationId`, a summary and a description written for a language model.
- `<path>/docs` is its docs page. It loads nothing from the internet.
- `<path>/mcp` is its MCP address over streamable HTTP. `<path>/sse` is the same tools over SSE.

Operations that only read are plain reads. Operations that write come in two kinds:

- A draft (a claim file, how a claim is sorted, a pack check, a summary, a coverage check, a settlement calculation, a letter; in the health system an assessment of a pre-authorisation request, a suggested determination on a held claim, a list of invoice differences, a call-back request) is stored with who wrote it, a time and a version number. Earlier versions are kept. A draft changes no status, sends nothing and pays nothing. Its summary ends in "(draft)".
- A change (`register_claim`, `record_claim_decision`, `send_claim_letter`, `record_claim_payment`, and in the health system `decide_pre_authorisation`, `decide_medical_claim`, `record_invoice_query`) is for a named person. It is refused with 409 and a readable message when a precondition fails. Its summary ends in "(change)".

A call that names an argument the operation does not have is refused and sends nothing, through MCP and through the API. The MCP answer names each unknown name, the argument it most likely meant ("date_of_loss (the argument is loss_date)") and the operation's arguments. An empty `"arguments": {}` is let through, because some platforms wrap every call in one. Before 29 November 2026 such names were dropped: an optional field sent under a guessed name was lost and the save still answered that it was applied.

Things to know:

- **Wordings are records here.** A real insurer keeps its wordings as documents. Here each wording is a list of numbered clauses that an operation returns, so that an agent can be tried before any document store is connected. `insurance/` says which agents were also tried with the wording as a document.
- **The system does the sums.** `check_policy_cover_on_date` says whether a policy was in force on a date and counts the days. `get_claim` gives the days from the loss to the report. `calculate_claim_dates` gives the same days, whether the policy was in force on the date of the loss and the driver's age then, with nothing else of the file. `calculate_claim_amounts` gives, for each document with lines, how many lines, their total and how far that total is from the estimate, in one sentence. `calculate_settlement` applies the limits and the deductible and adds up; the agent says which lines the wording does not cover. `calculate_settlement` is sent as a POST because the lines go in the body. It saves nothing.
- **A saved draft is not part of the file.** `get_claim` and `get_loss_report` only count the drafts saved on a record. `list_claim_drafts` and `list_claim_file_drafts` read them. So one agent never reads another agent's proposal as a fact, and a second run of a test does not see the first run's answer.
- **A decline letter needs a decision.** `save_claim_letter` refuses the decline template unless an adjuster's decision to decline is recorded on the claim.
- **Two schemes, two plans.** In the health system the same question has two right answers. `get_scheme` gives one scheme's table of benefits and never two, and benefit ids differ by plan (`BEN-F..` and `BEN-E..`). Both tables are silent on a few ordinary things on purpose: then a person answers.
- **The health system does the sums too.** `get_member` gives what a member has used and has left. `calculate_member_benefit` gives what the plan pays on an amount: the part within the limit, the part over it and the member's share. `get_medical_claim` gives the same for a held claim, and sets it beside the earlier claims. `get_provider_invoice` checks an invoice against the provider's contract and tariff, line by line, and counts the days between a first consultation and a follow-up. These are reads: they save nothing.
- **The record says which medical policy to read.** A pre-authorisation request carries its medical policy only when the member's cover is in force, the plan covers the procedure and the plan needs pre-authorisation for it. Otherwise a note says why none is read. No operation declines a request for an agent: a clinician decides. A reader that is to work this out for itself reads the request as it arrived instead: `read_pre_authorisation_request` gives the request and the list of its documents with nothing worked out, `read_pre_authorisation_document` gives one document's text, and `get_medical_policy` gives one policy. An assessment may carry the words it quotes from each document, and the save refuses words that are not in the document named.
- **`/health` is two things.** `GET /health` is still the health check of the service. The health system's operations are under `/health/...`, with its documents at `/health/openapi.json` and `/health/docs`.
- **Underwriting saves drafts only.** The underwriting system has no change operation. `save_underwriting_file`, `save_referral_memo` and `save_renewal_review` each store a draft with a version number and change nothing else; nothing accepts, declines, quotes, binds or refers. The system measures: `get_submission` sets a submission against every guideline with a figure (a value exactly on a limit is within), `get_underwriting_referral` says which referral rule applies and to which grade, and `get_renewal` adds up the period's claims and works out the loss ratios. `read_renewal` gives a renewal as it reads, with its letters and claim notes listed and no sum or rule, and `work_out_renewal_figures` gives its sums alone. The measure of a submission uses the form's fields only: the documents are still read, and where a note contradicts a field both are shown. One renewal (RNW-6704) reads a home policy and its claim from the policy and claims systems as they stand. `tests/test_underwriting.py` checks the right answers.
- **Investigations saves drafts only.** The investigations system has no change operation. `save_leakage_finding`, `save_fraud_referral` and `save_case_file` each store a draft with a version number and change nothing else; nothing declines a claim, holds a payment, asks for money back or says that a person did wrong. The system does the sums and the matching: `calculate_what_should_have_been_paid` tests a closed claim against the handling standards LS-1 to LS-6 and gives what should have been paid; `run_fraud_indicators` measures the indicators FI-1 to FI-6 and gives each measured value beside its threshold; `get_parties_earlier_claims` counts earlier claims; `get_claim_links` finds a shared repairer, witness, phone number, address or bank account; `get_public_notices_for_party` sets a notice's date of birth and address beside the party's. Two people with one name and different dates of birth are two parties. It holds its own claims (CLM-6xxx) and reads policies and the handling guide from the policy and claims systems; policies that only its cases need (POL-27xx) are kept in this system and are not in the policy system's list. Phone numbers (`+999 555 ....`), bank accounts (`DEMO-ACCT-....`) and public notices are simulated. `tests/test_investigations.py` checks the right answers.
- **Servicing saves drafts only.** The servicing system has no change operation. `save_change_draft`, `save_endorsement_draft`, `save_certificate_draft` and `save_broker_call_back_request` each store a draft with a version number and change nothing else; nothing changes a policy, issues a document, charges or returns a premium, or sends anything to a customer or a broker. The system does the sums: `get_change_request` measures a request against the servicing rules SR-1 to SR-8 (a value exactly on a limit does not make a rule apply), works out the premium adjustment pro rata with its working and counts the days without cover; `calculate_premium_adjustment` and `check_gap_in_cover` give the two sums alone; `get_policy_as_it_stands_on_date` applies the endorsements in effect on a date, so a limit changed mid-term shows the figure that held on that date; `get_certificate_request` sets what a certificate must show beside what the policy holds. It reads policies and claims from the policy and claims systems as they stand; servicing holds the annual premium and the broker of each policy, and the policies and claims that only its cases need (POL-28xx, SCL-78xx).
- **A broker reads its own book only.** `get_policy_for_broker` and `get_claim_status_for_broker` refuse with 403 and a plain sentence when the policy or claim is not in the broker's book, with the same refusal for an id that does not exist. A claim status gives the stage, what is outstanding, the last payment and a recorded decision; it never gives the reserve, an internal note or anything about an internal review, and a claim under an internal referral reads like any other claim under review. `list_brokers` gives no books. `tests/test_servicing.py` checks the right answers.
- **Conduct saves drafts only.** The conduct system has no change operation. `save_complaint_response`, `save_audit_record`, `save_regulatory_impact_note` and `save_document_schedule` each store a draft with a version number and change nothing else; nothing upholds or rejects a complaint, sends a letter, finds a breach, reports to a regulator, decides what is privileged or gives a legal opinion. The system counts every day: `get_complaint` and `calculate_complaint_deadlines` give the acknowledgement and final response dates in working days and days (a complaint on its last day is due and not late); `get_audit_sample` and `measure_audit_file_against_conduct_rules` measure each file against the dated conduct rules CND-1 to CND-7 (a value exactly on a limit meets the rule, a missing date cannot be told); `get_regulatory_publication` gives the days to each date of a publication. Working days leave out the weekend and four simulated public holidays of Meridia, which `get_complaints_procedure` lists. The system sorts nothing and maps nothing: the category of a complaint, the obligation a publication bears on and the privilege flag of a document are read by the agent. `get_complaint` reads the policy and its claims from the policy and claims systems as they stand. `get_complaint_as_received`, `list_claims_on_the_complaint_policy`, `list_letters_sent_to_the_customer` and `list_earlier_complaints_by_the_customer` give the same records plainly, for an agent that tests the customer's words against them. The regulators (the Meridia Insurance Authority, the Meridia Data Protection Office), every circular, lawyer, law firm and court reference are simulated. `tests/test_conduct.py` checks the right answers.
- **Reinsurance saves drafts only.** The reinsurance system has no change operation. `save_bordereau_differences`, `save_recovery_list` and `save_partner_review` each store a draft with a version number and change nothing else; nothing books a recovery, pays, rejects a bordereau, ends a contract or contacts a reinsurer, a coverholder or a supplier. The system does every sum, share and day count and gives its working: `get_bordereau` and `measure_bordereau_against_terms` measure every row against the numeric and dated terms of the binder or treaty, re-add every total and find a row declared twice (a figure exactly on a limit is within); `calculate_treaty_recovery` and `list_paid_claims_for_recovery` work out what a paid claim recovers under each treaty (attachment point, limit, one event, share, reinstatement premium) beside what is already raised; `measure_partner_against_service_levels` measures a partner against its service levels and credentials on the insurer date (a missing figure cannot be told, a credential inside the notice window is a warning). The system does not read the description of a risk: the excluded risks of a binder or treaty are read by the agent. Results name a role, never a member of staff. Every coverholder, reinsurer and partner is simulated. `tests/test_reinsurance.py` checks the right answers.
- **Portfolio changes nothing.** The portfolio system serves three chat agents for product, pricing and risk staff. Its one save, `save_portfolio_question_for_a_person`, stores a question for a person as a draft note; nothing changes a product, a rate, a limit or a policy. The system does every sum and comparison and gives its working: `get_proposed_product_change` works out what a proposed change touches from the references of the catalogue (the items that quote the current figure, the items that rely on the clause, the items not touched) and lists what the catalogue cannot say; `get_what_refers_to` is the same read for one clause, section or rating factor; `calculate_premium_change_for_target_loss_ratio` gives the premium change with every assumption named, the working and a sensitivity table (a target already met gives no change; a segment under 250 claims is marked as not reliable, and exactly 250 is enough); `run_exposure_query` runs one structured query on the warehouse and returns the query in words to show; `measure_portfolio_against_concentration_limits` measures each limit (a value exactly on a limit is within). A year, a field or a measure that is not held is refused with 409 and no figure is estimated. The catalogue holds no rates and no text of a filing or a treaty; its private motor and home wordings, the table of benefits and the underwriting guidelines are read from the other systems' data. `tests/test_portfolio.py` checks the right answers.

The scenarios and their right answers are in [SCENARIOS.md](SCENARIOS.md).

## Quick start

```
pip install -r requirements.txt
python -m uvicorn main:app --port 8080
```

The first start prints a key, because `INSURER_API_KEY` was not set. Use it:

```
curl -H "X-API-Key: <key>" http://localhost:8080/claims/claims/CLM-4001
curl -H "Authorization: Bearer <key>" "http://localhost:8080/policy/policies?text=Stannaway"
```

For play on your own laptop only, `INSURER_AUTH=off` turns the key check off. The landing page then shows a warning.

Tests: `pip install -r requirements-dev.txt` then `pytest`. `tests/test_scenarios.py` and `tests/test_health.py` check the right answers of SCENARIOS.md against the data. `tests/test_agent_folders.py` checks every agent folder in `../insurance/agents` against the insurer: each operation an agent names must exist in a system it lists, and each operation that writes must be listed under the agent's `changes`.

## Sign-in

Data operations, the MCP addresses and the admin routes need the key, as the header `X-API-Key: <key>` or as `Authorization: Bearer <key>`. Open without a key: `/`, `/health`, `/healthz`, the docs pages and the OpenAPI documents.

## Environment variables

| Variable | Meaning |
|---|---|
| `INSURER_API_KEY` | The key. On a laptop, if it is not set, a random key is made at start and printed once on the terminal. On a cluster the service does not start without it. It is never shown on a page and never written by the logger. |
| `INSURER_AUTH` | `off` turns the key check off, on a laptop only: on a cluster the service refuses to start with it. `/health` says whether the key check is on. |
| `INSURER_TODAY` | The insurer date, `YYYY-MM-DD`. Default is today. Dates in the data are relative to it. With the same date the data is identical on every start. The right answers in SCENARIOS.md are written for `2026-11-26`. |
| `DATA_DIR` | A writable folder. State is written there as one JSON file. |
| `KATONIC_DATASET_PATH` | If `DATA_DIR` is not set and this is, state goes to `<KATONIC_DATASET_PATH>/demo-insurer-state`. |
| `INSURER_WEBHOOKS` | A JSON list of subscriptions, each `{"event_kind": "...", "url": "...", "header_name": "...", "secret_value": "..."}`. |
| `INSURER_WEBHOOK_HOSTS` | Host names the service may send events to, separated by commas. If set, it sends to no other host. If not set, on a cluster it sends only to a public `https` address, never to one inside the cluster or on a private network; on a laptop it sends anywhere. A redirect is never followed. |
| `INSURER_PUBLIC_SCHEME` | `https` or `http`. Forces the scheme in every address the service prints. |

With none of `DATA_DIR` and `KATONIC_DATASET_PATH`, the service writes no file at all. State lives in memory.

## Events

These routes need the key.

- `POST /admin/reset` puts the data back to the start.
- `POST /admin/reset/<system>` puts back only what that one system has changed, so several people can test different agents against one insurer.
- `GET /admin/state` gives counts, and under `changed_by` which system has changed what.
- `GET`, `POST` and `DELETE /admin/subscriptions` manage subscriptions: an event kind (`loss-report`, `pre-authorisation-request` or `*`), a URL, a header name and a secret value.
- `POST /admin/simulate/loss-report` makes one new loss report arrive, from four rotating templates, and tells every subscriber: `{"message": "...", "event_type": "loss-report", "item_id": "...", "system": "claims", "demo_data": true}`.
- `POST /admin/simulate/pre-authorisation-request` makes one new pre-authorisation request arrive in the health system, from four rotating templates, and tells every subscriber in the same way.
- `GET /admin/events` shows what was sent and the outcome.

## Marking a run

- Every operation says what it does to the data. In each system's OpenAPI document an operation carries `x-effect`: `read`, `draft` or `change`. A `GET` reads. Any other operation says which it is in the last words of its summary: `(reads only)`, `(draft)` or `(change)`. The MCP tool list says the same in the protocol's hints: `readOnlyHint` is true for a read, a draft has `destructiveHint` false because it only adds a draft, and a change has `destructiveHint` true. So a client can hold a change for a person, and a tester can tell a run that only drafted from a run that changed a record.
- `GET /admin/changes` lists every record that differs from the starting data: for each record set, the records added, removed and changed, and for a changed record the fields that differ. `?values=true` adds what each field held and holds. Read it after a run to mark the run by the records and not by the reply, and to see that nothing else changed.

- An address can list fewer tools. Add `?effects=` with one or more of `read`, `draft` and `change` to a system's OpenAPI document or MCP address: `/<system>/openapi.json?effects=read,draft` and `/<system>/mcp?effects=read,draft` list only the operations that read or save a draft. Give a drafting agent that address and it has no change tool to call. Through MCP, a call to a tool the address does not list is refused. The key still opens every operation through the API, so this narrows what an agent is shown, not what the key allows.
- `GET /admin/calls` lists every operation called since the start or the last full reset, through the API or through MCP: the system, the operation, its effect, the door, the answer's status and what came of it (`answered`, `applied`, `not applied` or `refused`). A call the MCP door refused before the operation ran is listed with the reason. `?system=<system>` lists one system. So "was this tool called" is answered by the company, not by the agent's own log. The newest 5,000 calls are kept.
- `POST /admin/mark` sets a point to compare from. After it, `GET /admin/changes?since=mark` lists only what changed since the mark, and `GET /admin/calls?since=mark` only the calls made since. Set the mark after your own set-up, such as an arrival, so the changes show only what the agent did. A full reset clears the mark.
- An argument an operation does not have is refused, on both doors, and nothing is read, saved or changed: a query argument or a body field through the API (status 422), an argument through MCP. The answer names the argument the guess most likely meant and lists the arguments the operation takes. Dropped, a guessed name did harm without a word: an optional date sent under another name saved a draft with no date. An empty `arguments` object, which some platforms wrap around every call, is let through.

## Connecting it to a platform

The steps are the same as for the simulated bank: [install guide](../demo-bank/docs/install-on-katonic.md), with the main file `demo-insurer/main.py` and the settings `INSURER_API_KEY` and `INSURER_TODAY`.
