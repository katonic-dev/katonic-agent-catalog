### Requests in the analytics queue

A request arrives in the analytics queue as the words its requester wrote. The system holds a fixed list of request types with the size of each, and the dashboard inventory with the tables each reads. The cases are the requests DTRQ-501 to DTRQ-503. Analytics Request Triage works here: a model picks the type and an existing report, and the system measures the picks, gives the data needed and sizes the type.

`get_triage_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_triage_question` gives the request's words and the two closed lists, and names no person; `get_triage_review` takes the model's answer as JSON text and measures it. `get_triage_rules` gives the rules, the rule on the words a pick rests on and the request types with their sizes.

#### The triage rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| DT-AT-1 | Request type: The type is one of the fixed list, picked with the words of the request it rests on. | None. |
| DT-AT-2 | Existing report: A dashboard of the inventory that may answer the request, picked with the words of the request it rests on, or none. | No report is an answer, not a pick off the list. |
| DT-AT-3 | Data needed: Where a dashboard is picked, the tables it reads, each certified or not. Where none is, the data is to scope. | None. |
| DT-AT-4 | Size: The size of the type, from the fixed list. Where the type is not proposed, the request is not sized. | The size comes from the fixed list of types, never from the model. |

#### Analytics Request Triage

Table heading `Draft triage note. For the analytics lead. Not assigned.`, columns `| # | Rule | What the records show | Source | Mark |`, one row for each rule. Marks: `proposed`, `check the words`, `not a choice`, `none fits`, `no report`, `certified`, `not certified`, `to scope`, `sized`, `not sized`. Proposals, the first that applies: `for the analytics lead, a pick is missing or not on its list: triage the request by hand`; `for the analytics lead, no request type fits: triage the request by hand`; `for the analytics lead, check the words a pick rests on, then assign or decline the request`; `for the analytics lead, weigh the tables not certified, then assign or decline the request`; `for the analytics lead, scope the data needed, then assign or decline the request`; otherwise `for the analytics lead, assign or decline the request`. Saved with `save_triage_note` (draft); `list_triage_notes` lists the drafts. The agent's folder is [data-analytics/agents/analytics-request-triage](../data-analytics/agents/analytics-request-triage/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTRQ-501 | A report that may answer it. | DTRQ-501; DTB-5 reads DTT-14, DTT-11 and DTT-21. | DT-AT-1 proposed: "A one-off analysis, from the words "a one-off analysis of revenue by region"." DT-AT-3 not certified: "DTB-5 reads DTT-14 sales.DailyRevenue, certified; DTT-11 sales.Orders, certified; DTT-21 sales.RegionTargets, not certified. Not certified: DTT-21." To settle first: DT-AT-3. Proposal: `for the analytics lead, weigh the tables not certified, then assign or decline the request`. |
| DTRQ-502 | Nothing to settle first. | DTRQ-502; DTB-6 reads DTT-20. | The type and the report are proposed from the request's own words, every table the report reads is certified, and the request is sized. DT-AT-4 sized: "A new dashboard is sized at 5 to 10 days, or less if DTB-6 already answers it." Proposal: `for the analytics lead, assign or decline the request`. |
| DTRQ-503 | No report answers it. | DTRQ-503; no dashboard reads supplier records. | DT-AT-2 no report: "The answer says that none of the 11 dashboards of the inventory answers the request." DT-AT-3 to scope: "No dashboard is proposed, so the data the request needs is to scope." To settle first: DT-AT-3. Proposal: `for the analytics lead, scope the data needed, then assign or decline the request`. |

- `get_triage_review` with `DTRQ-499` answers 404: "No analytics request with id DTRQ-499. The reporting and metrics system holds no analytics request with that id. Nothing else was looked up and nothing was saved."
