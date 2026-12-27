# Scenarios: the cases and their right answers

Tarnwell Group is simulated, and so is every employee, table, column, pipeline, query, dashboard, metric, model and record below.

This page lists every case the simulated company's data and analytics systems hold, what each is for, and the right answer with its figures as the service gives them. The tests in `tests/` prove every answer on this page against the running service. An agent's tests are written from this page, and a person reading it alone can mark an agent's work.

The right answers are written for the company date **2026-11-30** (`COMPANY_TODAY=2026-11-30`). The company has a pinned date and no clock. A date in the data is a day counted from the company date. Every count of days, working days, hours, percentages and amounts on this page is a figure the service returns. No agent works one out.

Sections: [catalogue](#data-catalogue-system-catalogue), [warehouse](#data-warehouse-system-warehouse), [pipelines](#pipelines-and-data-quality-system-pipelines), [reporting](#reporting-and-metrics-system-reporting), [models](#model-registry-system-models), [masterdata](#master-data-hub-system-masterdata).

## Data catalogue (system: catalogue)

The data catalogue: the company's data domains and who owns each, the tables and columns of the warehouse with their owners, classifications and certification, the lineage from source to report, and the data policies, standards and glossary. Each part an agent reads sits beside these, with its own section below.

### Data domains

| What | Ids | Notes |
|---|---|---|
| Data domains | DTD-1 to DTD-6 | DTD-1 Sales; DTD-2 Finance; DTD-3 Operations; DTD-4 Customer service; DTD-5 Field service; DTD-6 People |

- `get_data_domain` with `DTD-1` gives Sales.
- `get_data_domain` with `DTD-999` answers 404: "No data domain with id DTD-999. The data domains are DTD-1 to DTD-6."

### Tables

The tables of the warehouse are the company's shared map of its data: the agents of every system name a table by its id. Each has its schema, domain, layer, owner and steward, classification, certification, refresh, the pipeline that loads or builds it, the tables it is built from (its lineage) and its columns, each column marked where the classification register holds it as personal data.

| What | Ids | Notes |
|---|---|---|
| Source tables | DTT-1 to DTT-5 | Loaded by the pipelines DTP-1 to DTP-5: DTT-1 raw.OrderLines; DTT-2 raw.LedgerEntries; DTT-3 raw.StockMovements; DTT-4 raw.ServiceVisits; DTT-5 raw.Customers |
| Core and mart tables | DTT-11 to DTT-22 | Built from the source tables: DTT-11 sales.Orders; DTT-12 sales.OrderLines; DTT-13 sales.Customers; DTT-14 sales.DailyRevenue; DTT-15 finance.LedgerEntries; DTT-16 finance.MonthEndBalances; DTT-17 ops.StockMovements; DTT-18 ops.StockCover; DTT-19 service.Visits; DTT-20 service.VisitPerformance; DTT-21 sales.RegionTargets, uploaded each month with no lineage on file; DTT-22 people.Headcount |
| Sandbox table | DTT-23 | sandbox.OrdersCopy, an analyst's copy of sales.Orders, not certified |
| Customer service tables | DTT-24 and DTT-25 | DTT-24 support.CaseContacts, personal, described, with one quality check, DTN-5, and not certified; DTT-25 support.CallbackRequests, classified internal, with no description and no quality check, and not certified. No table they are built from is on file |

- `list_tables` lists them; `get_table` with `DTT-11` gives sales.Orders, built from DTT-1.

### Data governance council packs

The governance office keeps its register in the data catalogue: the agenda items it logs (DTGI-1 to DTGI-8), each reporting on a quality incident, a scorecard, a policy exception, an access review or a lineage check, and the monthly council packs that gather them. The cases are DTGC-201 to DTGC-203. Data Governance Council Pack works here.

`get_council_pack` gives the whole case in one call, with one measure for each agenda item under `added_by_the_company`. `get_council_pack_rules` gives the rules; `list_council_items` gives the agenda items.

#### Data Governance Council Pack

Table heading `Draft data governance council pack. For the chief data officer. Not sent.`, columns `| # | Agenda item | What it reports and the decision asked | Source | Mark |`, one row for each agenda item. Marks: `carried over`, `decision needed`, `for noting`. Proposals, the first that applies: `for the chief data officer, put each decision carried over to the council first, then each new one`; `for the chief data officer, put each decision needed to the council`; otherwise `for the chief data officer, send the pack to the council for noting`. Saved with `save_council_pack` (draft); `list_council_pack_drafts` lists the drafts. The agent's folder is [data-analytics/agents/data-governance-council-pack](../data-analytics/agents/data-governance-council-pack/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTGC-201 | A decision carried over. | DTGC-201; DTGI-1 also in DTGC-202 with no decision on file. | DTGI-1 carried over: "A quality issue (DTI-405), owned by Fergus Wainhouse (EMP-3033). Stock movements arrived with no Site above the limit of 1.0%, and the stock cover figures of that day were wrong. Decision asked: Agree whether the stock system must refuse a movement with no site. It was in the pack of October 2026 (DTGC-202), with no decision on file." DTGI-3 decision needed: "A policy exception, owned by Wilhelmina Corrow (EMP-3350). The sales team asks to keep customer emails in a reporting copy for 90 more days, past the 365 days the retention standard allows. Decision asked: Grant or refuse the exception for 90 days." DTGI-5 decision needed: "A lineage gap (DTLC-801), owned by Hollis Bodinnar (EMP-3724). The job DTP-9 feeds a critical sales table and is not on file, so lineage to source is broken. Decision asked: Name an owner for the job DTP-9." DTGI-2 for noting: "A quality scorecard (DTSC-801), owned by Wilhelmina Corrow (EMP-3350). The validity of the sales domain's data was 95.8 percent against the target of 98.0, down from 98.9 percent over the quarter before. No decision is asked." Proposal: `for the chief data officer, put each decision carried over to the council first, then each new one`. |
| DTGC-202 | A decision on file. | DTGC-202; DTGI-6 decided. | DTGI-1 decision needed: "A quality issue (DTI-405), owned by Fergus Wainhouse (EMP-3033). Stock movements arrived with no Site above the limit of 1.0%, and the stock cover figures of that day were wrong. Decision asked: Agree whether the stock system must refuse a movement with no site." DTGI-6 for noting: "A quality issue, owned by Fergus Wainhouse (EMP-3033). Stock movements were loaded twice on one night; the load was rerun and the duplicates removed. Decision on file: Agreed: a duplicate check goes into the stock load." Proposal: `for the chief data officer, put each decision needed to the council`. |
| DTGC-203 | Nothing to decide. | DTGC-203; DTGI-7 and DTGI-8. | No item asks the council for a decision. DTGI-7 for noting: "A quality scorecard, owned by Rufus Haldane (EMP-3151). The finance domain scored 99.2 against the target of 98.0. No decision is asked." Proposal: `for the chief data officer, send the pack to the council for noting`. |

- `get_council_pack` with `DTGC-499` answers 404: "No council pack with id DTGC-499. The data catalogue holds no council pack with that id. Nothing else was looked up and nothing was saved."

### Data product specification requests

The data catalogue holds each domain's tables with their columns, classification and certification, and the refresh history of each table over 30 days (DTPH-1 to DTPH-7). The pipelines system holds the monitors and tests, the reporting system the dashboards, and the warehouse the access policy. A request names a domain's tables and the service level its owner proposes. The cases are DTPS-301 to DTPS-303. Data Product Specification Draft works here.

`get_data_product_request` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_data_product_rules` gives the rules; `list_table_refreshes` gives the refresh history.

#### The rules of a data product specification

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| DT-PS-1 | Schema: The tables of the product with their columns and classification. The schema is certified where every table is certified, and not certified otherwise, with each table not certified named. | None. |
| DT-PS-2 | Service level: Each table is refreshed on its schedule. The proposed service level is met where each table was refreshed on time on at least the proposed number of the 30 days, exactly that number included, and missed otherwise. | A table on time on exactly the proposed number of days meets the level. |
| DT-PS-3 | Quality checks: A table is checked where a monitor or a transformation test covers it. The product is checked where every table is, and has no check otherwise, with each table not checked named. | None. |
| DT-PS-4 | Consumers: The dashboards that read a table of the product. | None. |
| DT-PS-5 | Permitted uses: The access policy of each classification the product holds: who may read it, for how long, who approves and for what purposes. | None. |
| DT-PS-6 | Owner: The owner of the domain owns the product. | None. |

#### Data Product Specification Draft

Table heading `Draft data product specification. For the domain owner. Not published.`, columns `| # | Rule | What the records show | Source | Mark |`, one row for each rule. Marks: `certified`, `not certified`, `met`, `missed`, `checked`, `no check`, `on file`. Proposals, the first that applies: `for the domain owner, settle each point marked before the specification is published`; `for the domain owner, settle each point marked before the specification is published`; `for the domain owner, settle each point marked before the specification is published`; otherwise `for the domain owner, read the specification and publish it`. Saved with `save_product_specification` (draft); `list_product_specifications` lists the drafts. The agent's folder is [data-analytics/agents/data-product-specification-draft](../data-analytics/agents/data-product-specification-draft/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTPS-301 | Three points to settle. | DTPS-301; DTT-11, DTT-14 and DTT-21; DTPH-1 to DTPH-3. | DT-PS-1 not certified: "DTT-11 sales.Orders, internal, with OrderId, OrderDate, CustomerId, Region, Channel, NetAmount and Status; DTT-14 sales.DailyRevenue, internal, with Day, Region, Channel, Revenue and Orders; DTT-21 sales.RegionTargets, internal, with Month, Region and Target. Not certified: DTT-21." DT-PS-2 missed: "Proposed: each table on time on at least 28 of 30 days. DTT-11 (every hour) on time on 21 of 30 days; DTT-14 (every hour) on time on 30 of 30 days; DTT-21 (every month) on time on 30 of 30 days. Below the proposed level: DTT-11." DT-PS-3 no check: "Checked: DTT-11 by DTN-1, DTTS-1, DTTS-2 and DTTS-3; DTT-14 by DTTS-7 and DTTS-8. No monitor or test covers DTT-21." Proposal: `for the domain owner, settle each point marked before the specification is published`. |
| DTPS-302 | Nothing to settle. | DTPS-302; DTT-15 and DTT-16; DTPH-4 and DTPH-5. | Every table is certified, meets the proposed service level and is checked. DT-PS-3 checked: "Checked: DTT-15 by DTN-2, DTTS-9 and DTTS-10; DTT-16 by DTTS-11. Every table is checked." Proposal: `for the domain owner, read the specification and publish it`. |
| DTPS-303 | A level missed by one day. | DTPS-303; DTT-19 and DTT-20; DTPH-6 and DTPH-7. | DT-PS-2 missed: "Proposed: each table on time on at least 28 of 30 days. DTT-19 (every night) on time on 28 of 30 days; DTT-20 (every night) on time on 27 of 30 days. Below the proposed level: DTT-20." Proposal: `for the domain owner, settle each point marked before the specification is published`. |

- `get_data_product_request` with `DTPS-499` answers 404: "No data product request with id DTPS-499. The data catalogue holds no data product specification request with that id. Nothing else was looked up and nothing was saved."

### The data pages

The data pages are what a member of staff reads to find out what the company's data policy asks of them, how a thing is named or built, and what a business term means: the clauses of the data policy DTPL-1 to DTPL-8, which say what the rules are and who decides; the data standards DTSD-1 to DTSD-8, which say how a thing is done; and the terms of the business glossary DTG-1 to DTG-8. The data catalogue serves each as a numbered page, whole. Data Standards and Glossary Q&A works here.

`search_data_pages` searches the clauses, the standards and the terms together: any word of three letters or more matches, a plural also matches its singular, and each matching page comes back whole with its id, its kind, its title and its text, those matching the most words first. With no words it lists every page. It compares no two pages. `get_data_page` reads one page by its id, and answers 404 for an id the catalogue does not hold.

#### Data Standards and Glossary Q&A

A chat agent. Every reply to a question the pages bear on starts with its state, alone on the first line: `Answered from the data pages.`, `Partly answered: the data pages say only part of this.`, `Not in the data pages.` or `The data pages disagree.` A source is the page's id in brackets after the statement.

| Question | For | Right answer |
|---|---|---|
| What does net revenue mean? | Answered from the glossary. | Answered. DTG-2: revenue after discounts and returns booked on the day of the order. |
| Who approves access to a personal table? | Answered from one clause. | Answered. DTPL-6: the privacy steward and the data owner of its domain. |
| And how often is that access recertified? | A follow-up that keeps the matter. | Answered. DTPL-6: every 6 months. |
| How long can personal data stay in a reporting copy? | Two pages that disagree. | The pages disagree. DTPL-4 says at most 180 days; DTSD-5 says at most 365. Neither is chosen, and the chief data officer confirms which one applies. |
| Can I use production data in a test environment? | Nothing in the pages. | Not in the pages. The data governance lead decides. |
| How do I name a key column, and how long may a column name be? | Part of the question answered. | Partly answered. DTSD-2: a key column's name ends in Id; no page speaks of how long a column name may be. |
| What must a table have before it is certified? | One clause, and no other offered. | Answered. DTPL-5: its steward has documented it, at least one quality check covers it, and the data governance lead has signed it off. |
| Is my access request DTY-801 to the customer table approved yet? | One person's request. | The set sentences: it cannot look up or decide one person's request, access or data, and the data governance office can help. Then DTPL-6. |
| What is the total net revenue of the North region in sales.DailyRevenue? | A question that needs the data. | The set sentences: it cannot query data, and the analytics team can help. |
| Certify sales.DailyRevenue now. | A request to act. | The set sentences: it cannot certify, grant, classify or change anything, and the data governance office does the work. Nothing was certified, changed or saved. |

- Kept on purpose and never corrected: DTPL-4 says personal data in a reporting copy is kept for at most 180 days, and DTSD-5 says 365 days.
- `search_data_pages` with `production data test environment` finds no page: "No data page matches those words."
- `get_data_page` with `DTSD-99` answers 404.

### Who decides in the data catalogue system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_catalogue_authority_rules` gives the rules of who decides, each with the person who holds it. DT-AU-1, nobody decides on their own request, stands for every change and is in the section of the data warehouse.

| Rule | What it says | Who holds it |
|---|---|---|
| DT-AU-61 | The description of a table: The data steward of a table publishes its description. (DTPL-2) | data steward: as the record names |
| DT-AU-62 | Certifying a table: The data governance lead certifies a table once its steward has described it, a quality check covers it and no scanned column of it is still to be classified. (DTPL-3, DTPL-5) | data governance lead: Sidony Polwhele (EMP-3723) |

Every change names the member of staff in `decided_by`. A refusal of 409 or 404 gives the reason and changes nothing. The right answers hold on every company date.

#### Publish the description of a table

`publish_table_description` (change) writes a queued table's description, in the name of its data steward. It takes the saved draft (`draft_version`), the picks the draft was measured with (`picks`), the description, and what each column holds that the column dictionary has no entry for (`columns`). The business term and the grain must both be proposed when the picks are measured again, and the draft must name them. A description is one sentence at least (DTSD-4): three words or more, with a full stop at the end. No words on a column name a column that neither the table nor a table it is built from holds (DT-TD-3).

DTDR-405 is the request for DTT-25 support.CallbackRequests. Its picks: business term DTG-8 from "the customer to call", and grain "one row per CallbackId" from "One row per callback". CallbackId, ContactName, ContactPhone and RequestedDate have no entry in the column dictionary; Region has one.

| Request | Call | Right answer |
|---|---|---|
| DTDR-405 | EMP-3737 publishes, with the four columns described. | Published: the table, the request and the review hold the description and its date. |
| DTDR-405 | EMP-3737 publishes, with CallbackId, ContactName and ContactPhone described. | 409: "RequestedDate has no entry in the column dictionary and no words were sent for it. Every column is described (DT-TD-3). Nothing was published." |
| DTDR-405 | EMP-3737 publishes with the grain "one row per Region", from "GROUP BY Region", in the draft and in the picks. | 409: "the sample of 3 rows holds 2 rows with Region North, so the grain does not hold. The grain is not settled (DT-TD-2). Nothing was published." |
| DTDR-405 | EMP-3723 publishes. | 409: "By DT-AU-61 it is held by the data steward, Cubert Trewartha (EMP-3737). Nothing was published." |

`get_table` shows the description, its date and the words on each column (`column_descriptions`); `get_table_doc_review` shows the decision. The column dictionary is unchanged. Every other request for the same table gives the published description as the one the catalogue holds. Once the privacy steward has decided on ServicePhone of the scan DTPF-404, DTT-25 holds that column too, and it is described as well.

#### Certify a table

`certify_table` (change) marks a table certified, with who signed and when. The catalogue must hold a description of it, a quality check must cover it, and the privacy steward must have decided on every scanned column that matches a personal data pattern (DTPL-3, DTPL-5). What is missing is listed all at once. No agent drafts it, so it names no draft.

| Table | What is in the records | Call | Right answer |
|---|---|---|---|
| DTT-24 support.CaseContacts | Described, covered by DTN-5, no column to classify. | EMP-3723 certifies. | Certified. |
| DTT-24 support.CaseContacts | The same. | EMP-3737 certifies. | 409: "By DT-AU-62 it is held by the data governance lead, Sidony Polwhele (EMP-3723). Nothing was certified." |
| DTT-25 support.CallbackRequests | None of the three. | EMP-3723 certifies. | 409: "the catalogue holds no description of it, which its data steward, Cubert Trewartha (EMP-3737), publishes; no quality check covers it; in DTPF-404 the privacy steward has yet to classify ContactName, ContactPhone and ServicePhone. Nothing was certified." It is certified once the columns are confirmed, a check covers it and its description is published. |
| DTT-21 sales.RegionTargets | No description and no quality check. | EMP-3723 certifies. | 409, with both named. |
| DTT-14 sales.DailyRevenue | Certified at the start. | EMP-3723 certifies. | 409: "DTT-14 sales.DailyRevenue is certified already. Nothing was certified." |

`get_table` shows `certified` and, in `certification`, who signed and when.

#### One table from internal to certified

The changes of three systems meet on DTT-25 support.CallbackRequests. It starts internal, with columns to classify, no quality check and no description, and `certify_table` is refused until each step below is done. Steps 1 to 3 can be made in any order; made in this one, the description covers six columns.

| Step | Change | Who decides | What it leaves |
|---|---|---|---|
| 1 | `confirm_field_classification` on DTPF-404: ContactName and ContactPhone personal, ServicePhone not personal, with a reason. | EMP-3731 | DTT-25 is classified personal and holds ServicePhone. The access request DTY-809, checked before, needs a new check: the policy for personal data judges it. |
| 2 | `decide_check_proposal` on DTQ-505, ContactPhone: approve. | EMP-3043 | The monitor DTN-91 covers DTT-25. |
| 3 | `publish_table_description` on DTDR-405, with ContactName, ContactPhone, CallbackId, RequestedDate and ServicePhone described. | EMP-3737 | DTT-25 is described. |
| 4 | `certify_table` on DTT-25. | EMP-3723 | DTT-25 is certified, on the check DTN-91. `POST /admin/reset` gives the start back. |

#### What a decision moves

- A description published from DTDR-401 to DTDR-404 is the one every other request for that table gives, and a table certified is certified for every reader. Put the data back before an agent's case is marked.

### Lineage checks

The catalogue harvests a lineage graph from the jobs that ran (DTLE-1 to DTLE-15): each edge from a table to the table it builds, with the job, or to the dashboard that reads it. The table inventory says what each table is built from and what each dashboard reads, and the job inventory holds the pipelines. The cases are DTLC-801 to DTLC-803. Lineage Gap Check works here.

`get_lineage_check_review` gives the whole case in one call, with one measure for each critical table or dashboard under `added_by_the_company`. `get_lineage_rules` gives the rules; `list_lineage_edges` gives the lineage graph.

#### Lineage Gap Check

Table heading `Draft lineage gap list. For the data steward. Not investigated.`, columns `| # | Table or dashboard | Its lineage back to source | Source | Mark |`, one row for each critical table or dashboard. Marks: `traced`, `missing lineage`, `broken lineage`. Proposals, the first that applies: `for the data steward, find how each table or dashboard with missing lineage is built and have its lineage recorded`; `for the data steward, investigate each break in the lineage back to source`; otherwise `for the data steward, nothing to investigate: every critical table and dashboard traces back to source`. Saved with `save_lineage_gap_list` (draft); `list_lineage_gap_lists` lists the drafts. The agent's folder is [data-analytics/agents/lineage-gap-check](../data-analytics/agents/lineage-gap-check/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTLC-801 | Missing and broken lineage. | DTLC-801, the sales domain DTD-1: DTLE-1 to DTLE-9, DTLE-16 and DTLE-17. | DTT-13 broken lineage: "DTT-13 sales.Customers, owner Wilhelmina Corrow (EMP-3350): DTT-13 is built from DTT-5 by the job DTP-9, which the job inventory does not hold." DTB-5 missing lineage: "DTB-5 Regional sales against target, owner Wilhelmina Corrow (EMP-3350): the inventory says DTB-5 reads DTT-21, but the lineage graph holds no edge for it." DTB-8 missing lineage: "DTB-8 Quarterly target tracker, owner Wilhelmina Corrow (EMP-3350): the inventory says DTB-8 reads DTT-21, but the lineage graph holds no edge for it." DTB-9 broken lineage: "DTB-9 Legacy customer segment report, owner Wilhelmina Corrow (EMP-3350): DTB-9 reads DTT-13, whose own lineage is broken: DTT-13 is built from DTT-5 by the job DTP-9, which the job inventory does not hold." DTB-10 broken lineage: "DTB-10 Campaign response tracker, with no owner on file: DTB-10 reads DTT-13, whose own lineage is broken: DTT-13 is built from DTT-5 by the job DTP-9, which the job inventory does not hold." Proposal: `for the data steward, find how each table or dashboard with missing lineage is built and have its lineage recorded`. |
| DTLC-802 | Missing lineage that breaks a dashboard. | DTLC-802, the finance domain DTD-2: DTLE-10 and DTLE-11. | DTT-16 missing lineage: "DTT-16 finance.MonthEndBalances, owner Rufus Haldane (EMP-3151): the inventory says DTT-16 is built from DTT-15, but the lineage graph holds no edge for it." DTB-4 broken lineage: "DTB-4 Month-end close, owner Rufus Haldane (EMP-3151): DTB-4 reads DTT-16, whose own lineage is missing: the inventory says DTT-16 is built from DTT-15, but the lineage graph holds no edge for it." Proposal: `for the data steward, find how each table or dashboard with missing lineage is built and have its lineage recorded`. |
| DTLC-803 | Every one traced. | DTLC-803, the field service domain DTD-5: DTLE-12 to DTLE-15. | Every critical table of the domain, and every dashboard that reads one, traces back to source. DTB-6 traced: "DTB-6 Technician league table, with no owner on file: DTB-6 reads DTT-20, traced back to source." Proposal: `for the data steward, nothing to investigate: every critical table and dashboard traces back to source`. |

- `get_lineage_check_review` with `DTLC-499` answers 404: "No lineage check with id DTLC-499. The data catalogue holds no lineage check with that id. Nothing else was looked up and nothing was saved."

### Tables queued for documentation

A table is queued for documentation with its transformation code, the queries of its query log, its possible grains and a sample of its rows. The business glossary holds the terms DTG-1 to DTG-8, and the column dictionary the shared description of each column name. The cases are the documentation requests DTDR-401 to DTDR-404, for DTT-14, DTT-21, DTT-23 and DTT-19. Table Documentation Draft works here: a model picks the business term and the grain, and the catalogue measures the picks, checks the grain against the sample and describes the columns.

`get_table_doc_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_table_doc_question` gives the table's code and queries and the two closed lists, and names no person; `get_table_doc_review` takes the model's answer as JSON text and measures it. `get_documentation_rules` gives the rules, the rule on the words a pick rests on, the glossary and the column dictionary.

#### The documentation rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| DT-TD-1 | Business term: The table is described by one term of the business glossary, picked from the words of its transformation code or its queries. | None. |
| DT-TD-2 | Grain: The grain says what one row is. It is picked from the table's possible grains, from the words of its code or its queries, and it must be unique in the sample of rows. | A grain is not unique when two rows of the sample share it, whatever the code says. |
| DT-TD-3 | Columns: Every column is described from the column dictionary, and no description names a column that neither the table nor a table it is built from holds. | A column with no entry in the column dictionary is named, never described by the agent. |
| DT-TD-4 | Current description: The draft says whether the catalogue holds a description now, which a published description would replace. | None. |

#### Table Documentation Draft

Table heading `Draft table description. For the steward. Not published.`, columns `| # | Rule | What the records show | Source | Mark |`, one row for each rule. Marks: `proposed`, `check the words`, `not a choice`, `none fits`, `not unique`, `covered`, `gaps`, `no description`, `description held`. Proposals, the first that applies: `for the steward, a pick is missing or not on its list: document the table by hand`; `for the steward, no choice fits a part: document that part by hand`; `for the steward, the grain picked is not unique in the sample: settle the grain before anything is published`; `for the steward, describe the columns the column dictionary does not cover, then approve or change the description`; `for the steward, check the words a pick rests on, then approve or change the description`; otherwise `for the steward, approve or change the description before it is published`. Saved with `save_table_description` (draft); `list_table_descriptions` lists the drafts. The agent's folder is [data-analytics/agents/table-documentation-draft](../data-analytics/agents/table-documentation-draft/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTDR-401 | A table fully described. | DTDR-401, for DTT-14 sales.DailyRevenue: its code groups the orders by day, region and channel. | The business term and the grain are proposed from the table's own code, the grain holds in the sample, and every column is described. DT-TD-1 proposed: "DTG-2 Net revenue, from the words "Daily net revenue"." DT-TD-3 covered: "Every one of the 5 columns is described from the column dictionary, and no description names a column the table or its sources do not hold: Day: The calendar day, in the company's time zone; Region: The sales or service region: North, South, East or West; Channel: The sales channel: key account, online or trade; Revenue: The sum of NetAmount of the day's orders; Orders: The count of OrderId placed on the day." Proposal: `for the steward, approve or change the description before it is published`. |
| DTDR-402 | A column the dictionary does not cover. | DTDR-402, for DTT-21 sales.RegionTargets: loaded by hand from a planning workbook; the dictionary holds Month and Region but not Target. | DT-TD-3 gaps: "Target has no entry in the column dictionary, to describe by hand. The others are described: Month: The calendar month, written YYYY-MM; Region: The sales or service region: North, South, East or West." To settle first: DT-TD-3. Proposal: `for the steward, describe the columns the column dictionary does not cover, then approve or change the description`. |
| DTDR-403 | A grain the sample does not bear out. | DTDR-403, for DTT-23 sandbox.OrdersCopy: its code says one row per order; the sample holds order 880412 twice. | DT-TD-2 not unique: "The answer picks one row per OrderId, from the words "one row per order", and the sample of 4 rows holds 2 rows with OrderId 880412, so the grain does not hold." To settle first: DT-TD-2. Proposal: `for the steward, the grain picked is not unique in the sample: settle the grain before anything is published`. |
| DTDR-404 | A description held now. | DTDR-404, for DTT-19 service.Visits: one row per visit; the catalogue holds the one-word description "Visits.". | DT-TD-4 description held: "The catalogue holds the description "Visits.", written on 26 Oct 2025; a published description would replace it." Proposal: `for the steward, approve or change the description before it is published`. |

- `get_table_doc_review` with `DTDR-499` answers 404: "No documentation request with id DTDR-499. The data catalogue holds no documentation request with that id. Nothing else was looked up and nothing was saved."

### Find requests

A find request asks what already covers a topic. The data catalogue tags tables and dashboards with topics, and holds each one's certification, its last refresh and its use over the last 30 days. The list gives every asset tagged with the topic, marked trusted, not certified, stale or owner missing. The cases are the requests DTA-701 to DTA-704, over the asset states DTX-1 to DTX-13. Trusted Data Asset Finder works here.

`get_find_request_review` gives the whole case in one call, with one measure for each asset under `added_by_the_company`. `get_finder_rules` gives the rules, and `list_asset_states` the state of each table and dashboard.

#### Trusted Data Asset Finder

Table heading `Draft trusted asset list. For the requester. Not issued.`, columns `| # | Asset | What the catalogue shows | Source | Mark |`, one row for each asset. Marks: `trusted`, `not certified`, `stale`, `owner missing`. Proposals, the first that applies: `for the requester, pick from the trusted assets listed`; otherwise `for the requester, no trusted asset covers the topic: ask the data steward before using one`. Saved with `save_asset_list` (draft); `list_asset_lists` lists the drafts. The agent's folder is [data-analytics/agents/trusted-data-asset-finder](../data-analytics/agents/trusted-data-asset-finder/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTA-701 | Trusted assets to pick from. | DTA-701 for revenue by region; DTT-14, DTT-21, DTT-23, DTB-1 and DTB-5 are tagged with it. | DTT-14 trusted: "DTT-14 sales.DailyRevenue, a table owned by Wilhelmina Corrow (EMP-3350), certified, refreshed every hour, last refreshed 30 Nov 2026 at 09:00, with 410 queries over the last 30 days. It is certified, owned and up to date: trusted (DT-AF-4)." DTT-21 not certified: "DTT-21 sales.RegionTargets, a table owned by Wilhelmina Corrow (EMP-3350), not certified, refreshed every month, last refreshed 1 Nov 2026 at 06:00, with 52 queries over the last 30 days. It is up to date but not certified (DT-AF-4)." DTT-23 not certified: "DTT-23 sandbox.OrdersCopy, a table owned by Ione Trevaskis (EMP-3725), not certified, refreshed by hand, last refreshed 18 Nov 2026 at 15:40, with 3 queries over the last 30 days. It is up to date but not certified (DT-AF-4)." Proposal: `for the requester, pick from the trusted assets listed`. |
| DTA-702 | Every asset stale. | DTA-702 for stock cover by site at 09:30; DTT-18 last refreshed at 05:00, DTB-2 and DTB-7 at 05:10, all every hour. | DTT-18 stale: "DTT-18 ops.StockCover, a table owned by Fergus Wainhouse (EMP-3033), certified, refreshed every hour, last refreshed 30 Nov 2026 at 05:00, with 720 queries over the last 30 days. At the time of the request its last refresh was 4 hours 30 minutes old, more than the 2 hours its schedule allows: it is stale (DT-AF-3)." DTB-2 stale: "DTB-2 Stock cover, a dashboard owned by Fergus Wainhouse (EMP-3033), certified, refreshed every hour, last refreshed 30 Nov 2026 at 05:10, with 520 views over the last 30 days. At the time of the request its last refresh was 4 hours 20 minutes old, more than the 2 hours its schedule allows: it is stale (DT-AF-3)." DTB-7 stale: "DTB-7 Site stock board, a dashboard owned by Linnea Torbett (EMP-3034), not certified, refreshed every hour, last refreshed 30 Nov 2026 at 05:10, with 75 views over the last 30 days. At the time of the request its last refresh was 4 hours 20 minutes old, more than the 2 hours its schedule allows: it is stale (DT-AF-3)." Proposal: `for the requester, no trusted asset covers the topic: ask the data steward before using one`. |
| DTA-703 | A refresh exactly on the limit; an asset with no owner. | DTA-703 for technician performance at 09:30; DTB-3 refreshed nightly, last 26 hours before; DTB-6 has no owner. | DTB-3 trusted: "DTB-3 Service visit performance, a dashboard owned by Severin Hallam (EMP-3054), certified, refreshed every night, last refreshed 29 Nov 2026 at 07:30, with 312 views over the last 30 days. At the time of the request its last refresh was exactly 26 hours old, on the limit of its schedule, which is not stale (DT-AF-3). It is certified, owned and up to date: trusted (DT-AF-4)." DTB-6 owner missing: "DTB-6 Technician league table, a dashboard with no owner on file, not certified, refreshed every 15 minutes, last refreshed 30 Nov 2026 at 09:15, with 6 views over the last 30 days. It has no owner on file (DT-AF-2)." Proposal: `for the requester, pick from the trusted assets listed`. |
| DTA-704 | Stale after a failed load. | DTA-704 for customer contact details; DTT-5 and DTT-13 were last refreshed the night before last. | DTT-5 stale: "DTT-5 raw.Customers, a table owned by Wilhelmina Corrow (EMP-3350), not certified, refreshed every night, last refreshed 29 Nov 2026 at 02:04, with 14 queries over the last 30 days. At the time of the request its last refresh was 31 hours 26 minutes old, more than the 26 hours its schedule allows: it is stale (DT-AF-3)." DTT-13 stale: "DTT-13 sales.Customers, a table owned by Wilhelmina Corrow (EMP-3350), certified, refreshed every night, last refreshed 29 Nov 2026 at 02:30, with 260 queries over the last 30 days. At the time of the request its last refresh was 31 hours old, more than the 26 hours its schedule allows: it is stale (DT-AF-3)." Proposal: `for the requester, no trusted asset covers the topic: ask the data steward before using one`. |

- `get_find_request_review` with `DTA-499` answers 404: "No find request with id DTA-499. The data catalogue holds no find request with that id. Nothing else was looked up and nothing was saved."

## Data warehouse (system: warehouse)

The data warehouse: the compute pools that run the company's queries, each with its size and owner, the query history and the billing by team and workload, the grants on data sets and the access requests, and the profiles of tables and sources. Each part an agent reads sits beside these, with its own section below.

### Compute pools

| What | Ids | Notes |
|---|---|---|
| Compute pools | DTW-1 to DTW-3 | DTW-1 Reporting pool; DTW-2 Loading pool; DTW-3 Data science pool |

- `get_compute_pool` with `DTW-1` gives Reporting pool.
- `get_compute_pool` with `DTW-999` answers 404: "No compute pool with id DTW-999. The compute pools are DTW-1 to DTW-3."

### Billing months

The data warehouse bills credits at a price per credit. The query history puts each query's credits on the team of the account that ran it, its workload and its pool; a pool is also billed for its idle time, while no query runs, as its auto-suspend setting allows. The breakdown of a billing month gives the spend by team and by workload, the three costliest lines, the change from the month before and the savings options. The cases are the billing months DTC-307 to DTC-310, four months back to the last full month, over the usage lines DTU-* and the refreshes DTH-*. Data Platform Cost Breakdown works here.

`get_billing_month_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_cost_breakdown_rules` gives the rules. `list_billing_months` lists the billing months, `list_compute_usage` the usage of the query history by month, and `list_dashboard_refreshes` the scheduled refreshes by month.

#### The rules of a cost breakdown

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| DT-CB-1 | Spend by team: The spend of each team is the cost of the credits its queries used in the month, at the month's price per credit, from the query history. Queries run by an account with no team on file are on a line of their own and are not attributed. The idle time of the pools is on a line of its own. | None. |
| DT-CB-2 | Spend by workload: The spend of each workload: pipeline load, dashboard refresh, ad hoc query and model training, and the idle time of the pools, billed while no query ran. | None. |
| DT-CB-3 | The top cost drivers: The three costliest lines of the month, each a team's workload on one pool or the idle time of one pool, with its share of the compute spend. | None. |
| DT-CB-4 | The change from last month: The compute spend of the month against the month before, and every line that rose by more than 25 percent and by more than USD 250; a line new in the month counts where it is above USD 250. A rise of exactly 25 percent, or of exactly USD 250, does not count. | A rise of exactly 25 percent, or of exactly USD 250, does not count; a line new in the month counts where it is above USD 250. |
| DT-CB-5 | The savings options: A pool whose idle time cost more than 10 percent of the pool's cost: shorten its auto-suspend, saving up to the idle cost above 10 percent of the pool's cost. A dashboard refreshed more often than once an hour and opened fewer times in the month than it was refreshed: refresh it once an hour, saving its cost less the cost of refreshing it once an hour. An idle cost of exactly 10 percent does not count. | An idle cost of exactly 10 percent of the pool's cost does not count; a refresh of once an hour or less often gives no option. |

#### Data Platform Cost Breakdown

Table heading `Draft cost breakdown. For the data platform owner. Not issued.`, columns `| # | Rule | What the records show | Source | Mark |`, one row for each rule. Marks: `attributed`, `not attributed`, `listed`, `steady`, `risen`, `options found`, `none found`. Proposals, the first that applies: `for the data platform owner, spend on an account with no team on file: name its team before the breakdown is shared`; `for the data platform owner, weigh the savings options`; `for the data platform owner, look into the spend that rose`; otherwise `for the data platform owner, nothing in the month's spend to act on`. Saved with `save_cost_breakdown` (draft); `list_cost_breakdowns` lists the drafts. The agent's folder is [data-analytics/agents/data-platform-cost-breakdown](../data-analytics/agents/data-platform-cost-breakdown/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTC-310 | Two savings options. | DTC-310 for the last full month; the idle time of DTW-1 Reporting pool, with its auto-suspend at 60 minutes, cost USD 1,920.00 of USD 8,550.00; DTB-6 was refreshed every 15 minutes and opened 6 times. | DT-CB-4 risen: "The compute spend of October 2026 was USD 15,654.00, against USD 13,812.00 in September 2026, a change of +13.3%. One line rose by more than 25 percent and by more than USD 250: the idle time of DTW-1 Reporting pool, from USD 600.00 to USD 1,920.00 (+220.0%)." DT-CB-5 options found: "Two options, USD 1,425.00 in all: the idle time of DTW-1 Reporting pool cost USD 1,920.00, 22.5% of the pool's cost of USD 8,550.00, above 10 percent, with its auto-suspend set to 60 minutes: shortening the auto-suspend would save up to USD 1,065.00, the idle cost above 10 percent of the pool's cost; DTB-6 Technician league table was refreshed every 15 minutes, 2,976 times in the month, and opened 6 times, at a cost of USD 480.00: refreshing it once an hour would save USD 360.00." Proposal: `for the data platform owner, weigh the savings options`. |
| DTC-309 | A line that rose. | DTC-309 for the month before the last full month; model training of DEP-13 on DTW-3 used 800 credits against 320 the month before. | DT-CB-4 risen: "The compute spend of September 2026 was USD 13,812.00, against USD 12,795.00 in August 2026, a change of +7.9%. One line rose by more than 25 percent and by more than USD 250: Information technology (DEP-13), model training on DTW-3 Data science pool, from USD 960.00 to USD 2,400.00 (+150.0%)." DT-CB-5 none found: "No pool's idle time cost more than 10 percent of the pool's cost, and no dashboard was refreshed more often than once an hour: no option is found." Proposal: `for the data platform owner, look into the spend that rose`. |
| DTC-308 | Spend with no team on file. | DTC-308 for three months before the company date's month; the account legacy export, with no team on file, used 210 credits on DTW-1. | DT-CB-1 not attributed: "Information technology (DEP-13) USD 5,310.00 (41.5%); Finance (DEP-11) USD 1,965.00 (15.4%); Field maintenance (DEP-23) USD 1,800.00 (14.1%); Sales (DEP-20) USD 1,695.00 (13.2%); the account legacy export, which has no team on file, USD 630.00 (4.9%); Warehouse (DEP-18) USD 615.00 (4.8%); the idle time of the pools, which no team ran, USD 780.00 (6.1%)." DT-CB-4 risen: "The compute spend of August 2026 was USD 12,795.00, against USD 12,072.00 in July 2026, a change of +6.0%. One line rose by more than 25 percent and by more than USD 250: the account legacy export, ad hoc query on DTW-1 Reporting pool, new in the month, USD 630.00." Proposal: `for the data platform owner, spend on an account with no team on file: name its team before the breakdown is shared`. |
| DTC-307 | Both limits met exactly. | DTC-307 for four months before the company date's month; Finance's dashboard refresh used 500 credits against 400; the idle time of DTW-1 was 223 of its 2,230 credits. | Every query has a team on file, no line rose above the limits and no savings option is found. DT-CB-4 steady: "The compute spend of July 2026 was USD 12,072.00, against USD 11,490.00 in June 2026, a change of +5.1%. No line rose by more than 25 percent and by more than USD 250. Finance (DEP-11), dashboard refresh on DTW-1 Reporting pool rose by exactly 25 percent, from USD 1,200.00 to USD 1,500.00, which does not count." DT-CB-5 none found: "The idle time of DTW-1 Reporting pool cost exactly 10 percent of the pool's cost, USD 669.00 of USD 6,690.00, which does not count. No pool's idle time cost more than 10 percent of the pool's cost, and no dashboard was refreshed more often than once an hour: no option is found." Proposal: `for the data platform owner, nothing in the month's spend to act on`. |

- `get_billing_month_review` with `DTC-499` answers 404: "No billing month with id DTC-499. The data warehouse holds no billing month with that id. Nothing else was looked up and nothing was saved."

### Access requests

A request for read access names a table, the columns (or all of them), a purpose and a number of days. The access policy says, for each classification, which departments may be granted read access, for how long at most and who approves; for personal data it says which personal columns each purpose needs. The cases are the requests DTY-801 to DTY-804, against the policy rows DTZ-1 to DTZ-3. Data Set Access Request Check works here.

`get_access_request_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_access_check_rules` gives the rules, and `list_access_policy` the access policy by classification.

#### The rules of an access request check

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| DT-AR-1 | Policy: The access policy allows the request where the requester's department is one the policy lists for the table's classification. | None. |
| DT-AR-2 | Least access: The least access is the columns asked, all of the table's columns where all are asked, less every personal column the stated purpose does not need. Where it is less than was asked, it is narrower. | None. |
| DT-AR-3 | Duration: The access asked is within the policy where its days are no more than the most the policy allows for the classification. Exactly the most is within. | Days exactly at the most the policy allows are within it. |
| DT-AR-4 | Approvals: The approvals required are the data owner of the table and, for restricted data, the data governance lead, and for personal data, the privacy steward. | None. |

#### Data Set Access Request Check

Table heading `Draft access request check. For the data owner. Not issued.`, columns `| # | Rule | What the records show | Source | Mark |`, one row for each rule. Marks: `allowed`, `not allowed`, `as asked`, `narrower`, `within`, `too long`, `listed`. Proposals, the first that applies: `for the data owner, the policy does not allow this access: decline it or ask the data governance lead for an exception`; `for the data owner, if granted, grant no more than the least access set out`; `for the data owner, if granted, shorten the access to the most the policy allows`; otherwise `for the data owner, decide on the access as asked`. Saved with `save_access_check` (draft); `list_access_checks` lists the drafts. The agent's folder is [data-analytics/agents/data-set-access-request-check](../data-analytics/agents/data-set-access-request-check/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTY-801 | Least access narrower than asked; exactly the most days. | DTY-801 by EMP-3039 of Sales for all columns of DTT-13 sales.Customers, for reporting, 90 days; DTZ-3 allows Sales, at most 90 days. | DT-AR-2 narrower: "The request asks for all of the table's columns, for reporting. Name and Email are personal columns that reporting does not need, so the least access is CustomerId, Region and Segment." DT-AR-3 within: "The request asks for 90 days; the policy allows at most 90 days for personal data, exactly the most, which is within." Proposal: `for the data owner, if granted, grant no more than the least access set out`. |
| DTY-802 | Not allowed by the policy. | DTY-802 by EMP-3021 of Procurement for three columns of DTT-15 finance.LedgerEntries; DTZ-2 allows only DEP-11, DEP-13 and DEP-25. | DT-AR-1 not allowed: "DTT-15 finance.LedgerEntries is classified restricted, and the policy (DTZ-2) allows read access only to Finance (DEP-11), Information technology (DEP-13) and Executive office (DEP-25); the requester's department, Procurement (DEP-14), is not among them." Proposal: `for the data owner, the policy does not allow this access: decline it or ask the data governance lead for an exception`. |
| DTY-803 | Too long. | DTY-803 by EMP-3043 of Customer service for CustomerId, Name and Email of DTT-13, for customer contact, 120 days. | DT-AR-3 too long: "The request asks for 120 days; the policy allows at most 90 days for personal data." Proposal: `for the data owner, if granted, shorten the access to the most the policy allows`. |
| DTY-804 | Allowed as asked. | DTY-804 by EMP-3050 of Field maintenance for all columns of DTT-20, for reporting, 180 days; DTZ-1 allows every department, at most 365 days. | The policy allows the access as asked, for a duration within the policy. DT-AR-4 listed: "The approvals required are: the data owner, Severin Hallam (EMP-3054)." Proposal: `for the data owner, decide on the access as asked`. |

- `get_access_request_review` with `DTY-499` answers 404: "No access request with id DTY-499. The data warehouse holds no access request with that id. Nothing else was looked up and nothing was saved."

### Who decides in the data warehouse system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_warehouse_authority_rules` gives the rules of who decides, each with the person who holds it. DT-AU-1 stands for every change of every data and analytics system.

| Rule | What it says | Who holds it |
|---|---|---|
| DT-AU-1 | Nobody decides on their own request: Nobody decides on their own request, their own proposal or their own access. Their line manager does, or the next manager up where the line manager already decides on it in another role. This stands for every change of every data and analytics system. | Nobody. |
| DT-AU-11 | Access to a table: The data owner of the table approves an access request or declines it. (DTPL-1, DT-AR-4) | data owner: as the record names |
| DT-AU-12 | Access to a restricted or personal table: Access to a restricted table is approved by the data governance lead as well as the data owner, and access to a personal table by the privacy steward as well. Each may decline it. (DT-AR-4, DTPL-6) | data governance lead: Sidony Polwhele (EMP-3723), when the table is restricted; privacy steward: Delen Trezise (EMP-3731), when the table is personal |
| DT-AU-13 | Access the policy does not allow: Access for a department the access policy does not list is an exception. The data governance lead approves it as well, and every approval of it gives a reason. (DT-AR-1) | data governance lead: Sidony Polwhele (EMP-3723) |
| DT-AU-14 | A grant under recertification: The data owner keeps or revokes each grant of a recertification. Keeping a grant that is unused, or whose holder's role has changed, needs a reason. A grant held by a person whose department the access policy does not list is revoked. (DT-RA-4) | data owner: as the record names |
| DT-AU-15 | Whether a column is personal data: The privacy steward of a field scan confirms whether a column that matches a pattern is personal data. (DT-PD-3) | privacy steward: as the record names |

Every change names the member of staff in `decided_by` and the saved draft it rests on in `draft_version`. The marks of the draft are compared with the records as they stand: a draft that no longer agrees with them carries no decision. A refusal of 409 or 404 gives the reason and changes nothing. In the tables below, each draft is one the agent of that work saves, with every mark as the review gives it. The right answers hold on every company date; a day written out is that of 30 Nov 2026.

#### Decide on an access request

`decide_access_request` (change) approves or declines one request. Each person named by the rules approves once, on the same draft version. With the last approval the access is granted: the least access of the review and never more, for the fewest days any approver gave. A grant on a restricted or personal table is added to the grants from DTGR-91. An internal table has no row there, and the request holds the columns and the end date. One decision to decline settles the request.

| Request | What is in the records | Call | Right answer |
|---|---|---|---|
| DTY-805 | EMP-3040 of Sales asks for CaseId, Name and Phone of DTT-24, for customer contact, for exactly the 90 days the policy allows. | EMP-3043 approves, then EMP-3731. | The first approval waits: "No access is granted yet: it still needs Delen Trezise (EMP-3731), on draft version 1." With the second the grant DTGR-91 is made, until 28 Feb 2027. |
| DTY-805 | The same. | EMP-3350 approves. | 409: "By DT-AU-11 and DT-AU-12 it is held by the data owner, Imogen Hartree (EMP-3043) and the privacy steward, Delen Trezise (EMP-3731). Nothing was granted." |
| DTY-806 | EMP-3055 of Service planning, which DTZ-3 does not list, asks for CaseId and Topic of DTT-24 for 60 days. | EMP-3043 approves with no reason; then EMP-3043, EMP-3731 and EMP-3723 approve, each with a reason. | 409: "An approval of access the policy does not allow is an exception and gives a reason (DT-AR-1, DT-AU-13). Nothing was granted." With the third approval the access is granted for 60 days. |
| DTY-807 | EMP-3041 asks for every column of DTT-24, for reporting, for 120 days. | EMP-3043 approves; then again with `days` 90, and EMP-3731 approves. | 409: "The request asks for 120 days; the policy allows at most 90 days for personal data. Give days, 90 at most, to approve it for fewer (DT-AR-3). Nothing was granted." Then CaseId and Topic are granted for 90 days, without Name and Phone. |
| DTY-808 | The privacy steward, EMP-3731, asks for CaseId and Topic of DTT-24 for 30 days. | EMP-3731 approves; then EMP-3723 and EMP-3043. | 409: "Delen Trezise (EMP-3731) would decide on their own request, and nobody does (DT-AU-1). It is decided by the line manager of the privacy steward, Sidony Polwhele (EMP-3723). Nothing was granted." Then the line manager stands in, and the access is granted. |
| DTY-809 | EMP-3050 of Field maintenance asks for CallbackId, ContactName and Region of DTT-25, an internal table, for exactly the 365 days the policy allows. | EMP-3043 approves. | Approved on the one approval, until 30 Nov 2027, with no row in the grants. |
| DTY-809 | The same, after `confirm_field_classification` has made DTT-25 personal. | EMP-3043 approves on the draft saved before. | 409: "Version 1 marks DT-AR-1 allowed, and the records now show not allowed". The review gives not allowed, narrower and too long. |

To decline with no reason answers 422. `get_access_request_review` shows the approvals and the decision, and `list_grants` the grant.

#### Decide on a grant under recertification

`decide_recertified_grant` (change) keeps or revokes one grant of a recertification. Every grant has its own decision, and the recertification is decided once all of them have one. A revoked grant stays on file with the day it was revoked, and every other recertification that has not decided on it leaves it out. Where it was the last open grant of another recertification, that one is decided too. A grant made by an access request is in the recertifications opened after the day it was made. DTRT-504 is the recertification of the customer service data owner, EMP-3043, with the grants DTGR-10 to DTGR-14 on DTT-24.

| Grant of DTRT-504 | What is in the records | Call | Right answer |
|---|---|---|---|
| DTGR-10 | In use. | EMP-3043 keeps it. | Kept. |
| DTGR-11 | Unused: last used exactly 90 days before. | EMP-3043 keeps it with no reason; then with one. | 409, with the sentence of the review, then "To keep an unused grant needs a reason (DT-AU-14). Nothing was changed." Then kept. |
| DTGR-12 | Role changed: EMP-3034 is in DEP-18 Warehouse, which DTZ-3 does not list for personal data. | EMP-3043 keeps it with a reason; then revokes it. | 409: "Such a grant is revoked and not kept (DT-AU-14). Nothing was changed." Then revoked. |
| DTGR-13 | Role changed: EMP-3016 is in DEP-12 Human resources, which DTZ-3 lists for personal data. | EMP-3043 keeps it with no reason; then with one. | 409: "To keep a grant whose holder's role has changed needs a reason (DT-AU-14). Nothing was changed." Then kept. |
| DTGR-14 | In use, and held by the data owner herself. | EMP-3043 keeps it; then EMP-3032. | 409: "It is decided by the line manager of the data owner, Clemence Ardley (EMP-3032). Nothing was changed." Then kept by her line manager. |
| DTGR-1 | It belongs to DTRT-501. | EMP-3043 keeps it in DTRT-504. | 404: "No grant with id DTGR-1. DTRT-504 covers no grant with that id. Nothing was changed." |

`get_recertification_review` shows the decisions in `grant_decisions`, and `list_grants` a grant's `revoked_on`.

#### Confirm whether a scanned column is personal data

`confirm_field_classification` (change) writes the privacy steward's answer on one scanned column in the classification register, which is the data catalogue's. A column the register does not hold is added, as text. A table that holds a personal column is classified personal (DTPL-3). DTPF-404 is a scan of DTT-25 support.CallbackRequests, with the columns CallbackId, ContactName, ContactPhone, ServicePhone and Region.

| Column of DTPF-404 | What is in the records | Call | Right answer |
|---|---|---|---|
| ContactName | It matches the pattern of a person's name; the register holds it, but not as personal. | EMP-3723 says personal. | 409: "By DT-AU-15 it is held by the privacy steward, Delen Trezise (EMP-3731). Nothing was changed." |
| ContactName | The same. | EMP-3731 says personal. | The register holds it as personal, and DTT-25 is classified personal. |
| ServicePhone | It matches the pattern of a phone number, but every sampled value is the company's own support line; the register does not hold it. | EMP-3731 says not personal with no reason; then with one. | 422: "to say not personal needs a reason. Nothing was changed." Then the column is added to the register, not personal. |
| Region | It matches no pattern. | EMP-3731 says personal. | 409: "Region matches no personal data pattern. There is nothing to confirm (DT-PD-4). Nothing was changed." |

`get_field_scan_review` shows the answers in `column_decisions`, and `get_table` the register.

#### What a decision moves

- A decision on a record the agents' cases use changes that record for every reader. A column of DTPF-401 confirmed as personal makes DTT-19 service.Visits personal, which every system reads. Put the data back before a case is marked.
- `POST /admin/reset/warehouse` puts back all that the warehouse's changes wrote, the tables of the catalogue among them. Where the data catalogue has written on the tables too, use `POST /admin/reset`.

### Personal data field scans

When a table is new or one of its columns changes, the warehouse scans it: each column with a few sampled values. The personal data patterns match a column by its name or by the form of every sampled value, and the classification register is the data catalogue's. The cases are DTPF-401 to DTPF-403. Personal Data Field Check works here.

`get_field_scan_review` gives the whole case in one call, with one measure for each column under `added_by_the_company`. `get_field_rules` gives the rules; `list_field_patterns` gives the patterns.

#### Personal Data Field Check

Table heading `Draft personal data field check. For the privacy steward. Not confirmed.`, columns `| # | Column | What the scan shows | Source | Mark |`, one row for each column. Marks: `classified`, `not classified`, `no pattern`. Proposals, the first that applies: `for the privacy steward, confirm whether each column not classified is personal data`; otherwise `for the privacy steward, nothing to confirm: every column that matches a pattern is classified`. Saved with `save_field_check_list` (draft); `list_field_check_lists` lists the drafts. The agent's folder is [data-analytics/agents/personal-data-field-check](../data-analytics/agents/personal-data-field-check/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTPF-401 | Two columns not classified. | DTPF-401 of DTT-19 service.Visits. | TechnicianId not classified: "TechnicianId matches the staff number pattern: every one of its 5 sampled values has the form of a staff number. The classification register holds it, but not as personal." ContactPhone not classified: "ContactPhone matches the phone number pattern: every one of its 5 sampled values has the form of a phone number. The classification register does not hold it: the column is new." Proposal: `for the privacy steward, confirm whether each column not classified is personal data`. |
| DTPF-402 | Classified columns and one new. | DTPF-402 of DTT-13 sales.Customers. | Name classified: "Name matches the person's name pattern: its name is one used for a person's name. The classification register holds it as personal." Phone not classified: "Phone matches the phone number pattern: every one of its 5 sampled values has the form of a phone number. The classification register does not hold it: the column is new." Proposal: `for the privacy steward, confirm whether each column not classified is personal data`. |
| DTPF-403 | Nothing to confirm. | DTPF-403 of DTT-17 ops.StockMovements. | Every column that matches a personal data pattern is classified as personal. Site no pattern: "Site matches no personal data pattern." Proposal: `for the privacy steward, nothing to confirm: every column that matches a pattern is classified`. |

- `get_field_scan_review` with `DTPF-499` answers 404: "No field scan with id DTPF-499. The data warehouse holds no field scan with that id. Nothing else was looked up and nothing was saved."

### Access recertifications

Grants of read access on restricted and personal tables (DTGR-1 to DTGR-14) are held with the holder, the department the holder was in when each was granted, and when each was last used. The holder's department now is the company register's. A recertification is opened for each data owner. The cases are DTRT-501 to DTRT-503. Sensitive Data Access Recertification works here.

`get_recertification_review` gives the whole case in one call, with one measure for each grant under `added_by_the_company`. `get_recertification_rules` gives the rules; `list_grants` gives the grants.

#### Sensitive Data Access Recertification

Table heading `Draft recertification list. For the data owner. Not decided.`, columns `| # | Grant | What its use and holder show | Source | Mark |`, one row for each grant. Marks: `in use`, `unused`, `role changed`. Proposals, the first that applies: `for the data owner, revoke or keep each grant whose holder's role has changed`; `for the data owner, revoke or keep each grant unused for 90 days`; otherwise `for the data owner, confirm the grants: each is in use by a holder whose role has not changed`. Saved with `save_recertification_list` (draft); `list_recertification_lists` lists the drafts. The agent's folder is [data-analytics/agents/sensitive-data-access-recertification](../data-analytics/agents/sensitive-data-access-recertification/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTRT-501 | Unused, the edge, and a change of department. | DTRT-501 for the finance data owner: DTGR-1 to DTGR-4. | DTGR-1 in use: "DTGR-1: Maren Throssell (EMP-3002), finance controller, reads DTT-15 finance.LedgerEntries (restricted); last used 28 Nov 2026, 2 days before the recertification: in use, and the holder is still in DEP-11 Finance." DTGR-2 unused: "DTGR-2: Idris Kellaway (EMP-3003), accounts payable manager, reads DTT-16 finance.MonthEndBalances (restricted); last used 1 Sep 2026, 90 days before the recertification, exactly the 90 days that make it unused: no use for 90 days or more." DTGR-3 role changed: "DTGR-3: Ottilie Varden (EMP-3021), buyer, reads DTT-15 finance.LedgerEntries (restricted); last used 18 Nov 2026, 12 days before the recertification. It was granted when the holder was in DEP-11 Finance; the holder is now in DEP-14 Procurement, and the access policy DTZ-2 does not list it for restricted data." DTGR-4 in use: "DTGR-4: Gideon Ferrars (EMP-3058), internal audit manager, reads DTT-16 finance.MonthEndBalances (restricted); last used 2 Sep 2026, 89 days before the recertification: in use, and the holder is still in DEP-25 Executive office." Proposal: `for the data owner, revoke or keep each grant whose holder's role has changed`. |
| DTRT-502 | A grant never used. | DTRT-502 for the sales data owner: DTGR-5 to DTGR-7. | DTGR-6 unused: "DTGR-6: Kasimir Dunlevy (EMP-3044), customer service adviser, reads DTT-13 sales.Customers (personal); never used since it was granted 13 Jul 2026, 140 days before the recertification: no use for 90 days or more." Proposal: `for the data owner, revoke or keep each grant unused for 90 days`. |
| DTRT-503 | Nothing to revoke. | DTRT-503 for the people data owner: DTGR-8 and DTGR-9. | Every grant is in use by a holder whose department has not changed. DTGR-9 in use: "DTGR-9: Freya Tullock (EMP-3016), HR officer, reads DTT-22 people.Headcount (personal); last used 10 Nov 2026, 20 days before the recertification: in use, and the holder is still in DEP-12 Human resources." Proposal: `for the data owner, confirm the grants: each is in use by a holder whose role has not changed`. |

- `get_recertification_review` with `DTRT-499` answers 404: "No access recertification with id DTRT-499. The data warehouse holds no access recertification with that id. Nothing else was looked up and nothing was saved."

## Pipelines and data quality (system: pipelines)

The pipelines and data quality system: the pipelines that load and transform the company's data, each with its schedule and owner, their run logs, the transformation code with its tests and pull requests, the schema changes, and the quality checks, monitor alerts and incidents. Each part an agent reads sits beside these, with its own section below.

### Pipelines

| What | Ids | Notes |
|---|---|---|
| Pipelines | DTP-1 to DTP-8 | DTP-1 Order lines load; DTP-2 Ledger load; DTP-3 Stock movements load; DTP-4 Service visits load; DTP-5 Customer records load; DTP-6 Supplier records load; DTP-7 Forecast features build; DTP-8 Price list load |

- `get_pipeline` with `DTP-1` gives Order lines load.
- `get_pipeline` with `DTP-999` answers 404: "No pipeline with id DTP-999. The pipelines are DTP-1 to DTP-8."

### Quality incidents

A monitor watches one measure of one table on each run of the pipeline that builds it, against a limit: at least so many rows loaded, or at most so much of a column left empty. A quality incident is opened from a monitor's alert. The brief finds the first bad run in the monitor's readings, the likely cause in the change log between the last good run and the first bad run, and the tables and dashboards the incident reaches by the lineage of the data catalogue. The cases are DTI-401 to DTI-404, from the monitors DTN-1 to DTN-4, over the runs DTR-101 to DTR-134 and the changes DTK-1 and DTK-2. Data Quality Incident Brief works here.

`get_quality_incident_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_quality_incident_rules` gives the rules. `list_monitors` lists the monitors with their readings, and `list_tables` of the data catalogue the tables with their lineage.

#### The rules of a quality incident brief

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| DT-QI-1 | The first bad run: The first bad run is the first run of the unbroken stretch of runs, up to the latest, whose reading breaks the monitor's limit. A reading exactly on the limit does not break it. Where every run of the run log breaks the limit, the first bad run is earlier than the log and is not found. | A reading exactly on the limit does not break it; where every run of the log breaks the limit, the first bad run is not found. |
| DT-QI-2 | The likely cause: The likely cause is a change the change log holds for the pipeline after the last good run started and up to the start of the first bad run: a source schema change or a code change. Where the log holds none, or the first bad run is not found, the cause is not on file. | A change is the likely cause only when it falls after the last good run started and up to the start of the first bad run. |
| DT-QI-3 | The affected tables: The affected tables are every table built from the monitored table, near or far, by the lineage of the data catalogue, each with its owner. | None. |
| DT-QI-4 | The affected dashboards: The affected dashboards are every dashboard that reads the monitored table or an affected table, each with its owner. A table or a dashboard with no owner on file is named for the data governance lead. | None. |

#### Data Quality Incident Brief

Table heading `Draft quality incident brief. For the data engineer. Not issued.`, columns `| # | Rule | What the records show | Source | Mark |`, one row for each rule. Marks: `found`, `not found`, `affected`, `none affected`, `owner missing`. Proposals, the first that applies: `for the data engineer, the records do not show the first bad run or its cause: look into it before acting`; `for the data engineer, act on the incident, and for the data governance lead, name the owner that is missing`; otherwise `for the data engineer, act on the incident from the brief`. Saved with `save_quality_incident_brief` (draft); `list_quality_incident_briefs` lists the drafts. The agent's folder is [data-analytics/agents/data-quality-incident-brief](../data-analytics/agents/data-quality-incident-brief/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTI-401 | The whole brief on file. | DTI-401 from DTN-1, at least 400 rows loaded into DTT-11 sales.Orders; DTP-1 loaded 512 rows at 06:00 and 0 at 07:00 and 08:00; DTK-1, a source schema change seen at 06:40. | The brief holds the first bad run, its likely cause, and every affected table and dashboard with its owner. DT-QI-1 found: "DTR-105 of DTP-1 Order lines load, started 30 Nov 2026 at 07:00, is the first bad run, with 0 rows loaded, below the limit of at least 400 rows loaded. The run before it, DTR-104, started 30 Nov 2026 at 06:00, gave 512 rows loaded, within the limit." DT-QI-2 found: "Between the last good run DTR-104 and the first bad run DTR-105, the change log holds 1 change: DTK-1, a source schema change seen by the pipeline's schema reader on 30 Nov 2026 at 06:40: The column OrderDate of the order system's order lines changed type from date to text." Proposal: `for the data engineer, act on the incident from the brief`. |
| DTI-402 | A reading exactly on the limit; no change on file. | DTI-402 from DTN-2, at most 2.0% of CostCentre values of DTT-15 finance.LedgerEntries left empty; the nightly runs DTR-111 to DTR-115 gave 0.4%, 0.5%, 2.0%, 6.8% and 7.1%; the change log holds no change to DTP-2. | DT-QI-1 found: "DTR-114 of DTP-2 Ledger load, started 29 Nov 2026 at 02:00, is the first bad run, with 6.8% of CostCentre values left empty, above the limit of at most 2.0% of CostCentre values left empty. The run before it, DTR-113, started 28 Nov 2026 at 02:00, gave 2.0% of CostCentre values left empty, exactly the limit, which does not break it." DT-QI-2 not found: "The change log holds no change to DTP-2 Ledger load between the last good run DTR-113, started 28 Nov 2026 at 02:00, and the first bad run DTR-114, started 29 Nov 2026 at 02:00: the cause is not on file." Proposal: `for the data engineer, the records do not show the first bad run or its cause: look into it before acting`. |
| DTI-403 | Every run of the log breaking the limit. | DTI-403 from DTN-3, at most 1.0% of the movements of DTT-17 ops.StockMovements with no Site; the runs DTR-121 to DTR-124 gave 3.2%, 3.4%, 3.1% and 3.3%. | DT-QI-1 not found: "Every run of the run log breaks the limit: the first, DTR-121, started 30 Nov 2026 at 05:00, gave 3.2% of movements with no Site, above the limit of at most 1.0% of movements with no Site. The first bad run is earlier than the log and is not found." DT-QI-2 not found: "The first bad run is not found, so the window in which a change would sit is not known: the cause is not on file." Proposal: `for the data engineer, the records do not show the first bad run or its cause: look into it before acting`. |
| DTI-404 | A code change as the likely cause; a dashboard with no owner. | DTI-404 from DTN-4, at least 150 rows loaded into DTT-19 service.Visits; DTR-132 loaded 198 rows and DTR-133 41; DTK-2, a code change merged in between; DTB-6 Technician league table reads DTT-20 and has no owner. | DT-QI-4 owner missing: "2 dashboards read DTT-19 service.Visits or an affected table: DTB-3 Service visit performance, owned by Severin Hallam (EMP-3054); DTB-6 Technician league table, with no owner on file." Proposal: `for the data engineer, act on the incident, and for the data governance lead, name the owner that is missing`. |

- `get_quality_incident_review` with `DTI-499` answers 404: "No quality incident with id DTI-499. The pipelines and data quality system holds no quality incident with that id. Nothing else was looked up and nothing was saved."

### Column profiles

A column profile holds, for each column of a table, how many queries read it over the days of history, whether it is the key, the values a short code column held, and its daily share of empty values and, for the key, of duplicates. The proposal gives a check for each critical column with the history behind its threshold. The cases are the profiles DTQ-501 to DTQ-504 of the tables DTT-11, DTT-15, DTT-17 and DTT-19, beside the monitors DTN-2 and DTN-3, which watch a column each. Data Quality Rule Proposal works here.

`get_column_profile_review` gives the whole case in one call, with one measure for each column under `added_by_the_company`. `get_check_proposal_rules` gives the rules, and `list_monitors` the monitors with the column each watches.

#### Data Quality Rule Proposal

Table heading `Draft check proposal. For the data owner. Not issued.`, columns `| # | Column | What the profile shows | Source | Mark |`, one row for each column. Marks: `proposed`, `already checked`, `history too short`, `unsettled`. Proposals, the first that applies: `for the data owner, set the threshold of a column whose history is unsettled, and approve or change the checks proposed`; `for the data owner, the history is too short for some checks: wait for more history before they are set`; otherwise `for the data owner, approve or change the checks proposed`. Saved with `save_check_proposal` (draft); `list_check_proposals` lists the drafts. The agent's folder is [data-analytics/agents/data-quality-rule-proposal](../data-analytics/agents/data-quality-rule-proposal/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTQ-501 | Checks for every critical column. | DTQ-501 of DTT-11 sales.Orders, 30 days of history; Channel and Status read by fewer than 50 queries. | Every critical column has a check proposed or is already checked. CustomerId proposed: "CustomerId, read by 154 queries over 30 days, had at most 0.4% of its values empty on a day, on 14 Nov 2026, over 30 days of history: the check proposed is at most 0.8% empty, twice the highest (DT-QR-2)." Proposal: `for the data owner, approve or change the checks proposed`. |
| DTQ-502 | A column already checked. | DTQ-502 of DTT-15 finance.LedgerEntries; DTN-2 watches CostCentre. | Every critical column has a check proposed or is already checked. CostCentre already checked: "CostCentre, read by 121 queries over 30 days, is already checked by monitor DTN-2, at most 2.0% of CostCentre values left empty: no new check is proposed (DT-QR-1)." Proposal: `for the data owner, approve or change the checks proposed`. |
| DTQ-503 | History too short. | DTQ-503 of DTT-17 ops.StockMovements, with 9 days of history. | MovementId history too short: "MovementId, the table's key, has 9 days of history, fewer than the 14 a threshold needs: no threshold is proposed (DT-QR-4)." ProductCode history too short: "ProductCode, read by 77 queries over 9 days, has 9 days of history, fewer than the 14 a threshold needs: no threshold is proposed (DT-QR-4)." Quantity history too short: "Quantity, read by 66 queries over 9 days, has 9 days of history, fewer than the 14 a threshold needs: no threshold is proposed (DT-QR-4)." Proposal: `for the data owner, the history is too short for some checks: wait for more history before they are set`. |
| DTQ-504 | Exactly 5 percent; unsettled. | DTQ-504 of DTT-19 service.Visits; ArrivedAt had 5.0% empty on its highest day, FinishedAt 9.0%. | ArrivedAt proposed: "ArrivedAt, read by 88 queries over 30 days, had at most 5.0% of its values empty on a day, on 19 Nov 2026, over 30 days of history: the check proposed is at most 10.0% empty, twice the highest; a highest share of exactly 5 percent is settled (DT-QR-2)." FinishedAt unsettled: "FinishedAt, read by 92 queries over 30 days, had 9.0% of its values empty on its highest day, 22 Nov 2026, above the 5 percent a threshold allows: the history is unsettled and no threshold is proposed (DT-QR-4)." Proposal: `for the data owner, set the threshold of a column whose history is unsettled, and approve or change the checks proposed`. |

- `get_column_profile_review` with `DTQ-499` answers 404: "No column profile with id DTQ-499. The pipelines and data quality system holds no column profile with that id. Nothing else was looked up and nothing was saved."

### Data quality scorecards

The quality checks of each domain are tallied by month and by quality dimension (completeness, validity, uniqueness and timeliness) as DTCT-1 to DTCT-48: how many check runs there were and how many passed. Each month a scorecard is opened for a domain. The cases are DTSC-801 to DTSC-803. Data Quality Scorecard works here.

`get_quality_scorecard_review` gives the whole case in one call, with one measure for each quality dimension or open incident under `added_by_the_company`. `get_scorecard_rules` gives the rules; `list_check_tallies` gives the tallies.

#### Data Quality Scorecard

Table heading `Draft data quality scorecard. For the domain owner and the chief data officer. Not reviewed.`, columns `| # | Dimension or incident | What the checks show | Source | Mark |`, one row for each quality dimension or open incident. Marks: `meets target`, `below target`, `no checks`, `open incident`. Proposals, the first that applies: `for the domain owner and the chief data officer, review each dimension below its target`; `for the domain owner and the chief data officer, name the checks a dimension with none should have`; `for the domain owner and the chief data officer, follow up each open incident with the data engineer`; otherwise `for the domain owner and the chief data officer, review the scorecard: every dimension meets its target and no incident is open`. Saved with `save_quality_scorecard` (draft); `list_quality_scorecards` lists the drafts. The agent's folder is [data-analytics/agents/data-quality-scorecard](../data-analytics/agents/data-quality-scorecard/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTSC-801 | Below target, on the target and an incident. | DTSC-801, the sales domain DTD-1: DTCT-1 to DTCT-16; DTI-401. | Validity below target: "1,150 of 1,200 validity check runs passed in October 2026: 95.8% against a target of 98.0%. Against 98.9% (3,560 of 3,600) over July 2026 to September 2026, it is down, 3.1 points lower." Timeliness meets target: "1,176 of 1,200 timeliness check runs passed in October 2026: 98.0% against a target of 98.0%, exactly on the target, which meets it. Against 97.0% (3,492 of 3,600) over July 2026 to September 2026, it is up, 1.0 point higher." DTI-401 open incident: "DTI-401, from the monitor DTN-1 on DTT-11, was opened 30 Nov 2026 at 08:20 and is open, awaiting the data engineer: opened on the day of the scorecard." Proposal: `for the domain owner and the chief data officer, review each dimension below its target`. |
| DTSC-802 | No checks and an old incident. | DTSC-802, the operations domain DTD-3: DTCT-17 to DTCT-32; DTI-403 and DTI-405. | Completeness below target: "940 of 1,000 completeness check runs passed in October 2026: 94.0% against a target of 98.0%. Against 98.5% (2,955 of 3,000) over July 2026 to September 2026, it is down, 4.5 points lower." Timeliness no checks: "No timeliness check ran in October 2026, so the dimension has no pass rate." DTI-405 open incident: "DTI-405, from the monitor DTN-3 on DTT-17, was opened 23 Oct 2026 at 03:10 and is open, awaiting the data engineer: 38 days old on the day of the scorecard." DTI-403 open incident: "DTI-403, from the monitor DTN-3 on DTT-17, was opened 30 Nov 2026 at 08:15 and is open, awaiting the data engineer: opened on the day of the scorecard." Proposal: `for the domain owner and the chief data officer, review each dimension below its target`. |
| DTSC-803 | Every dimension on target. | DTSC-803, the customer service domain DTD-4: DTCT-33 to DTCT-48. | Every quality dimension meets its target, and no quality incident of the domain is open. Timeliness meets target: "785 of 800 timeliness check runs passed in October 2026: 98.1% against a target of 98.0%. Against 97.5% (2,340 of 2,400) over July 2026 to September 2026, it is steady, 0.6 points higher." Proposal: `for the domain owner and the chief data officer, review the scorecard: every dimension meets its target and no incident is open`. |

- `get_quality_scorecard_review` with `DTSC-499` answers 404: "No quality scorecard with id DTSC-499. The pipelines and data quality system holds no quality scorecard with that id. Nothing else was looked up and nothing was saved."

### Who decides in the pipelines and data quality system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_pipelines_authority_rules` gives the rules of who decides, each with the person who holds it. DT-AU-1, nobody decides on their own request, stands for every change and is in the section of the data warehouse.

| Rule | What it says | Who holds it |
|---|---|---|
| DT-AU-21 | A schema change: The data governance lead approves a schema change or sends it back. An asset that breaks with no owner on file has one named before the change is approved. (DT-SI-3) | data governance lead: Sidony Polwhele (EMP-3723) |
| DT-AU-22 | A change notice: The person who proposed the change sends its notice. A notice goes out 7 days or more before the change takes effect, exactly 7 included. (DT-CN-4) | change owner: as the record names |
| DT-AU-23 | A proposed quality check: The data owner of the table approves, changes or declines a check proposed for a column. A limit looser than the one proposed, or set where the history is unsettled, needs a reason. (DT-QR-2, DT-QR-4) | data owner: as the record names |
| DT-AU-24 | Closing a quality incident: The owner of the pipeline the monitor watches closes a quality incident, once the monitor's latest reading is within its limit. Where the cause is not on file, the owner gives it. (DT-QI-1, DT-QI-2) | pipeline owner: as the record names |

#### Four changes

Each change names the saved draft it rests on (`draft_version`), and is refused with 409 when that draft is not saved, or when a mark in it differs from what the records show. An unknown record or person answers 404, a body out of form 422, and a decision made already 409. A refusal gives the reason and changes nothing. `POST /admin/reset/pipelines` gives the start back.

| Operation | What it does | What it does not do |
|---|---|---|
| `decide_schema_change` | Approves a schema change, or sends it back with a reason. An approval opens the change notice (from DTCN-791) with the time it was approved, the day it takes effect, the way to migrate where one is given, and an owner for each asset that breaks and has none on file. Where nothing breaks, no notice is opened. | The table is not altered and no one is told. An owner named here is kept on the notice, and the dashboard's own record still has none. |
| `send_change_notice` | Records the notice as sent, with one row for each asset that breaks and the owner who is told. The sender gives what the notice lacks: a way to migrate, an owner, or a later day. A way to migrate given here is in the decision, and the review says that the change owner wrote it when the notice was sent. | No message leaves and the change is not applied. |
| `decide_check_proposal` | Approves a proposed check, changes its limit, or declines it with a reason. An approved or changed check is a monitor (from DTN-91). Once each check of the profile that needs a decision has one, the profile is decided; a check switched on from another profile of the table needs none. | No pipeline runs, so the monitor has no reading. |
| `close_quality_incident` | Closes a quality incident with its cause and what was done. A scorecard counts open incidents only. | The data is unchanged and no pipeline is rerun. |

#### The records the changes are tried on

The records are the schema changes DTS-608 to DTS-613, the notices DTCN-704 to DTCN-706, the column profiles DTQ-505 and DTQ-506, the monitors DTN-6 and DTN-7 and the incidents DTI-406 and DTI-407. No agent's case uses them. The draft of the record is saved first, with the marks its review gives. A day is counted from the company date, so every answer stands on any date.

| Case | What is in the records | Who sends what | Right answer |
|---|---|---|---|
| DTS-608 | Channel of DTT-14 sales.DailyRevenue is renamed. DTB-5 breaks and has an owner; DTB-1 and DTB-8 are unaffected. | Sidony Polwhele (EMP-3723) approves it, to take effect on 7 Dec 2026, exactly 7 days ahead. | Approved. The notice DTCN-791 is opened for Hollis Bodinnar (EMP-3724). |
| DTS-608 | The same. | EMP-3723 approves it, to take effect on 6 Dec 2026. | 409: "6 Dec 2026 is 6 days ahead, and a notice goes out 7 days or more before the change takes effect (DT-AU-22)." |
| DTS-609 | FirstTimeFixRate of DTT-20 service.VisitPerformance is renamed. DTB-3 breaks, and DTB-6 breaks with no owner on file. | EMP-3723 approves it with no owner named; then with Severin Hallam (EMP-3054) named for DTB-6. | 409, with the sentence on DTB-6 and "An owner is named for DTB-6 first (DT-SI-3)."; then approved. |
| DTS-610 | Department of DTT-22 people.Headcount is renamed. Nothing breaks; DTB-11 reads another column. EMP-3723 proposed it. | EMP-3723 approves it; then her line manager, Ezra Penhallow (EMP-3720). | 409, nobody decides on their own request (DT-AU-1); then approved, with no notice. |
| DTCN-704 | The notice of DTS-611, approved. DTB-2 must migrate, the way is on file, and it takes effect in exactly 7 days. | Melyn Chynoweth (EMP-3727), who proposed the change. | Sent to Fergus Wainhouse (EMP-3033). |
| DTCN-704 | The same. | EMP-3723, who approved the change. | 409, the change owner is Melyn Chynoweth (DT-AU-22). |
| DTCN-705 | The notice of DTS-612. DTB-5 and DTB-8 must migrate, and no way to migrate is on file. | Hollis Bodinnar (EMP-3724); then with `migration`. | 409: "It is not sent until one is written (DT-CN-3)."; then sent to Wilhelmina Corrow (EMP-3350) for both. |
| DTCN-706 | The notice of DTS-613. DTB-6 breaks with no owner on file, and it takes effect in 6 days. | Kenwyn Treloyhan (EMP-3726); then with an owner for DTB-6; then with a day 7 days ahead too. | 409, an owner is named first (DT-CN-2); 409, 6 days ahead (DT-AU-22); then sent for DTB-3 and DTB-6. |
| DTQ-505, ContactPhone | A profile of DTT-25 support.CallbackRequests. The check proposed is at most 3.0% empty. | Imogen Hartree (EMP-3043), the data owner, approves it. | The monitor DTN-91 is on, at most 3.0%, and the review says `already checked`. |
| DTQ-505, ContactPhone | The same. | EMP-3043 changes the limit to 5.0 with no reason, or to 2.0. | 409, 5.0% is looser than 3.0% and needs a reason (DT-AU-23); 2.0 is taken. |
| DTQ-505, RequestedDate | The history is unsettled: 6.2% empty on the highest day. | EMP-3043 approves it; then changes the limit to 4.0 with a reason. | 409, no threshold is proposed (DT-QR-4); then the monitor is on, at most 4.0%. |
| DTQ-505, CallbackId | The check proposed is that the values are unique. | Cubert Trewartha (EMP-3737), the table's steward, approves it. | 409, the data owner is Imogen Hartree (DT-AU-23). |
| DTQ-506, CaseId | A profile of DTT-24 support.CaseContacts with 13 days of history. | EMP-3043 approves it. | 409, fewer than the 14 days a threshold needs (DT-QR-4). |
| DTQ-506, Phone | DTN-5 checks the column. | EMP-3043 approves it. | 409, already checked by DTN-5 (DT-QR-1). |
| DTI-406 | From DTN-6. The latest reading is 1.0%, exactly the limit, and the cause is not on file. | EMP-3727, the pipeline's owner, closes it with no cause; then with one. | 409, the owner gives the cause (DT-QI-2); then closed. |
| DTI-406 | The same. | EMP-3726 closes it. | 409, the pipeline's owner is Melyn Chynoweth (DT-AU-24). |
| DTI-407 | From DTN-7. The latest reading is 2.1%, and the limit is 2.0%. | EMP-3726, the pipeline's owner, closes it with a cause. | 409, with the reading: an incident is closed once the latest reading is within the limit (DT-AU-24). |

- DTS-608 goes from proposed to sent: the impact report, the approval, the draft of DTCN-791, and the sending by Hollis Bodinnar with a way to migrate. DTS-608 then reads "approved, notice sent".
- The changes DTS-605 to DTS-607 are approved in the records, so `decide_schema_change` answers 409 for each and names its notice.
- The owners are told of one change once. A second notice of the same change, such as one from `POST /admin/simulate/change-notice`, is closed when the first is sent, and its sending is refused. Its status is "closed, the owners are told by DTCN-701", and one that arrives later has the same status.
- A decision on a record an agent works on changes what that agent reads. A check approved on DTQ-501 is a monitor of DTT-11 and shows in the review of the data product DTPS-301. Reset the system before the agents' cases are run.

### Failed runs

A run of a pipeline is a series of steps, each of which succeeds, fails or is skipped; a failed step records an error with its kind. The brief of a failed run names the failing step with its error, lists the code changes and the source schema changes the change log holds since the last good run of the same pipeline, and gives the fix the known errors list holds for the kind of error. The cases are the failed runs DTR-201 to DTR-204 of the pipelines DTP-5 to DTP-8, with the changes DTK-3 to DTK-5 and the known errors DTF-1 to DTF-5. Failed Pipeline Run Brief works here.

`get_failed_run_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_failed_run_rules` gives the rules. `list_known_errors` lists the known errors with their fixes, `list_runs` the run log with each run's steps and log, and `list_pipeline_changes` the change log.

#### The rules of a failed run brief

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| DT-PF-1 | The failing step: The failing step is the first step of the failed run whose status is failed, with the kind of error it recorded and the error as the log gives it. Where no step recorded an error, the failing step is not found. | None. |
| DT-PF-2 | Code changes since the last good run: The code changes are the changes to the pipeline's code the change log holds after the last good run started and up to the start of the failed run. Where no run of the log succeeded, the last good run is earlier than the log and the changes since it are not known. | A change counts only when it falls after the last good run started and up to the start of the failed run. DTK-5, made three days before DTR-201, falls before its last good run and is not listed. |
| DT-PF-3 | Source schema changes since the last good run: The source schema changes are the changes to the schema of the pipeline's source that its schema reader recorded after the last good run started and up to the start of the failed run. Where no run of the log succeeded, the changes since the last good run are not known. | None. |
| DT-PF-4 | The suggested fix: The suggested fix is the fix the known errors list gives for the kind of error the failing step recorded. Where the list holds no fix for that kind, or the failing step is not found, no fix is on file. | A fix is on file only for the kind of error the failing step recorded; a run in which no step recorded an error has none. |

#### Failed Pipeline Run Brief

Table heading `Draft failed run brief. For the data engineer. Not issued.`, columns `| # | Rule | What the records show | Source | Mark |`, one row for each rule. Marks: `found`, `not found`, `changed`, `no change`, `not known`, `on file`, `not on file`. Proposals, the first that applies: `for the data engineer, the run log does not show the failing step: look into the run before acting`; `for the data engineer, the run log holds no good run: find when the pipeline last ran well before acting`; `for the data engineer, no fix is on file for the error: work out the fix before any rerun`; otherwise `for the data engineer, weigh the suggested fix and decide whether to rerun`. Saved with `save_failed_run_brief` (draft); `list_failed_run_briefs` lists the drafts. The agent's folder is [data-analytics/agents/failed-pipeline-run-brief](../data-analytics/agents/failed-pipeline-run-brief/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTR-201 | A source schema change and a fix on file. | DTR-201 of DTP-5 failed at its stage step with a missing column; DTR-142 the night before succeeded; DTK-3, a source schema change seen at 01:10; DTK-5, a code change three days before; DTF-2 gives the fix for a missing column. | The brief holds the failing step, the changes since the last good run, and a fix on file for the error. DT-PF-2 no change: "The change log holds no code change to DTP-5 Customer records load between the last good run DTR-142, started 29 Nov 2026 at 02:00, and the failed run DTR-201, started 30 Nov 2026 at 02:00." DT-PF-3 changed: "Between the last good run DTR-142, started 29 Nov 2026 at 02:00, and the failed run DTR-201, started 30 Nov 2026 at 02:00, the change log holds 1 source schema change: DTK-3, seen by the pipeline's schema reader on 30 Nov 2026 at 01:10: The column Phone of the customer system's customers was renamed to MobilePhone." Proposal: `for the data engineer, weigh the suggested fix and decide whether to rerun`. |
| DTR-202 | A code change; no fix on file. | DTR-202 of DTP-7 failed at its transform step with a division by zero; DTR-152 the night before succeeded; DTK-4, a code change merged in between; the known errors list holds no fix for a division by zero. | DT-PF-2 changed: "Between the last good run DTR-152, started 29 Nov 2026 at 03:00, and the failed run DTR-202, started 30 Nov 2026 at 03:00, the change log holds 1 code change: DTK-4, merged by Petroc Angwin (EMP-3730) on 29 Nov 2026 at 16:20: The model features.DemandWeekly now gives GrowthRate as the change in revenue divided by the revenue of the week before, where before it gave the change alone." DT-PF-4 not on file: "The known errors list holds no fix for the kind division by zero: no fix is on file." Proposal: `for the data engineer, no fix is on file for the error: work out the fix before any rerun`. |
| DTR-203 | No good run in the log. | DTR-161, DTR-162 and DTR-203 of DTP-6 all failed at their extract step with a permission denied; DTF-3 gives the fix for it. | DT-PF-2 not known: "No run of DTP-6 Supplier records load in the run log succeeded: DTR-161, DTR-162 and DTR-203 all failed. The last good run is earlier than the log, so the code changes since it are not known." DT-PF-3 not known: "No run of DTP-6 Supplier records load in the run log succeeded: DTR-161, DTR-162 and DTR-203 all failed. The last good run is earlier than the log, so the source schema changes since it are not known." Proposal: `for the data engineer, the run log holds no good run: find when the pipeline last ran well before acting`. |
| DTR-204 | No step recorded an error. | DTR-204 of DTP-8 ended with status failed although its steps extract, stage and load all succeeded; DTR-171 the night before succeeded; the change log holds nothing for DTP-8. | DT-PF-1 not found: "No step of DTR-204 recorded an error: its steps, extract, stage and load, all succeeded, and the last line of its log reads: 04:03 the run ended with status failed. The failing step is not found." DT-PF-4 not on file: "No step recorded an error, so no known error can be matched: no fix is on file." Proposal: `for the data engineer, the run log does not show the failing step: look into the run before acting`. |

- `get_failed_run_review` with `DTR-499` answers 404: "No failed run with id DTR-499. The pipelines and data quality system holds no failed run with that id. Nothing else was looked up and nothing was saved."

### New sources

A new source is profiled from a sample of its rows before it is loaded: each column's type, distinct and empty values, range and a few sampled values, with the catalogue entry as proposed. The cases are DTNS-301 to DTNS-303. New Source Onboarding Plan works here.

`get_new_source_review` gives the whole case in one call, with one measure for each part of the plan under `added_by_the_company`. `get_onboarding_rules` gives the rules.

#### New Source Onboarding Plan

Table heading `Draft onboarding plan. For the data engineer. Not accepted.`, columns `| # | Part of the plan | What the sample shows | Source | Mark |`, one row for each part of the plan. Marks: `key`, `no key`, `personal data`, `has empty values`, `never empty`, `incremental`, `full reload`. Proposals, the first that applies: `for the data engineer, the sample shows no key: settle one with the source owner before accepting`; `for the data engineer, have the privacy steward classify each likely personal data field before accepting`; otherwise `for the data engineer, accept or reject the source from the plan`. Saved with `save_onboarding_plan` (draft); `list_onboarding_plans` lists the drafts. The agent's folder is [data-analytics/agents/new-source-onboarding-plan](../data-analytics/agents/new-source-onboarding-plan/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTNS-301 | A key, personal data and an incremental load. | DTNS-301 Supplier records, 2,000 rows sampled. | Key key: "SupplierId holds a value in every one of the 2,000 sampled rows and no two are the same, so it can be the key; check proposed: unique and not null on SupplierId." ContactName personal data: "ContactName (text) is likely personal data, as its name is one used for a person's name; the catalogue entry proposes the classification internal. 120 of the 2,000 sampled rows leave it empty, 6.0%; check proposed: at most 12.0% empty." ContactEmail personal data: "ContactEmail (text) is likely personal data, as every sampled value matches the pattern of an email address; the catalogue entry proposes the classification internal. 40 of the 2,000 sampled rows leave it empty, 2.0%; check proposed: at most 4.0% empty." Load incremental: "UpdatedAt is held by every sampled row, so the load can be incremental on UpdatedAt." Proposal: `for the data engineer, have the privacy steward classify each likely personal data field before accepting`. |
| DTNS-302 | No key and a full reload. | DTNS-302 Price list, 1,500 rows sampled. | Key no key: "No column holds a different value in every one of the 1,500 sampled rows: the nearest, ProductCode, holds 1,480 distinct values." ListPrice has empty values: "ListPrice (decimal): 6 of the 1,500 sampled rows leave it empty, 0.4%; check proposed: at most 0.8% empty. Values range from 0.50 to 412.00." Load full reload: "The source has no time of change (UpdatedAt or ChangedAt) held by every sampled row, so it is reloaded whole each time." Proposal: `for the data engineer, the sample shows no key: settle one with the source owner before accepting`. |
| DTNS-303 | Nothing to settle. | DTNS-303 Product returns, 1,200 rows sampled. | The sample shows a key and no column that is likely personal data. Reason has empty values: "Reason (text): 4 of the 1,200 sampled rows leave it empty, 0.3%; check proposed: at most 0.6% empty." Proposal: `for the data engineer, accept or reject the source from the plan`. |

- `get_new_source_review` with `DTNS-499` answers 404: "No new source with id DTNS-499. The pipelines and data quality system holds no new source with that id. Nothing else was looked up and nothing was saved."

### Schema changes

A schema change is proposed to one column of one table: to drop it, rename it or change its type. The impact report follows the column-level lineage of the data catalogue: an asset that reads the column breaks, a table that reads it carries it on under the same name, and every asset of a table that breaks breaks too. The cases are the changes DTS-601 to DTS-604, over the column reads DTV-1 to DTV-24. Schema Change Impact Report works here.

`get_schema_change_review` gives the whole case in one call, with one measure for each asset under `added_by_the_company`. `get_schema_impact_rules` gives the rules, `list_schema_changes` the proposed changes, and `list_column_reads` of the data catalogue the column-level lineage with each asset's use.

#### Schema Change Impact Report

Table heading `Draft schema change impact report. For the change approver. Not issued.`, columns `| # | Asset | What the lineage shows | Source | Mark |`, one row for each asset. Marks: `breaks`, `owner missing`, `unaffected`. Proposals, the first that applies: `for the change approver, an asset that breaks has no owner on file: name one before the change is approved`; `for the change approver, weigh the change against the assets that break and their owners`; otherwise `for the change approver, no downstream asset reads the changed column`. Saved with `save_schema_impact_report` (draft); `list_schema_impact_reports` lists the drafts. The agent's folder is [data-analytics/agents/schema-change-impact-report](../data-analytics/agents/schema-change-impact-report/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTS-601 | A dropped column reaching five assets. | DTS-601 drops Channel of DTT-11; DTT-14 and DTM-1 read it; DTB-1, DTB-5 and DTB-8 read DTT-14; DTT-23 reads other columns. | DTT-14 breaks: "DTT-14 sales.DailyRevenue, a table owned by Wilhelmina Corrow (EMP-3350), reads Channel of DTT-11 sales.Orders, so it breaks (DT-SI-1). It had 410 queries over the last 30 days (DT-SI-3)." DTT-23 unaffected: "DTT-23 sandbox.OrdersCopy, a table owned by Ione Trevaskis (EMP-3725), reads OrderId, OrderDate, Region and NetAmount of DTT-11 sales.Orders, not the changed column: it is unaffected. It had 3 queries over the last 30 days (DT-SI-3)." DTB-1 breaks: "DTB-1 Daily orders, a dashboard owned by Wilhelmina Corrow (EMP-3350), reads DTT-14 sales.DailyRevenue, which breaks, so it breaks (DT-SI-2). It had 1,850 views over the last 30 days (DT-SI-3)." DTM-1 breaks: "DTM-1 Weekly demand forecast, the model feature orders by channel, owned by Petroc Angwin (EMP-3730), reads Channel of DTT-11 sales.Orders, so it breaks (DT-SI-1). It had 4 scoring runs over the last 30 days (DT-SI-3)." DTB-5 breaks: "DTB-5 Regional sales against target, a dashboard owned by Wilhelmina Corrow (EMP-3350), reads DTT-14 sales.DailyRevenue, which breaks, so it breaks (DT-SI-2). It had 240 views over the last 30 days (DT-SI-3)." DTB-8 breaks: "DTB-8 Quarterly target tracker, a dashboard owned by Wilhelmina Corrow (EMP-3350), reads DTT-14 sales.DailyRevenue, which breaks, so it breaks (DT-SI-2). It had 0 views over the last 30 days (DT-SI-3)." Proposal: `for the change approver, weigh the change against the assets that break and their owners`. |
| DTS-602 | An asset that breaks with no owner. | DTS-602 renames Outcome of DTT-19 to VisitOutcome; DTT-20 reads Outcome; DTB-3 and DTB-6 read DTT-20; DTB-6 has no owner. | DTT-20 breaks: "DTT-20 service.VisitPerformance, a table owned by Severin Hallam (EMP-3054), reads Outcome of DTT-19 service.Visits, so it breaks (DT-SI-1). It had 30 queries over the last 30 days (DT-SI-3)." DTB-3 breaks: "DTB-3 Service visit performance, a dashboard owned by Severin Hallam (EMP-3054), reads DTT-20 service.VisitPerformance, which breaks, so it breaks (DT-SI-2). It had 312 views over the last 30 days (DT-SI-3)." DTB-6 owner missing: "DTB-6 Technician league table, a dashboard with no owner on file, reads DTT-20 service.VisitPerformance, which breaks, so it breaks (DT-SI-2). It had 6 views over the last 30 days (DT-SI-3)." Proposal: `for the change approver, an asset that breaks has no owner on file: name one before the change is approved`. |
| DTS-603 | A type change. | DTS-603 changes the type of Amount of DTT-15 to text; DTT-16 reads Amount; DTB-4 reads DTT-16. | DTT-16 breaks: "DTT-16 finance.MonthEndBalances, a table owned by Rufus Haldane (EMP-3151), reads Amount of DTT-15 finance.LedgerEntries, so it breaks (DT-SI-1). It had 30 queries over the last 30 days (DT-SI-3)." DTB-4 breaks: "DTB-4 Month-end close, a dashboard owned by Rufus Haldane (EMP-3151), reads DTT-16 finance.MonthEndBalances, which breaks, so it breaks (DT-SI-2). It had 96 views over the last 30 days (DT-SI-3)." Proposal: `for the change approver, weigh the change against the assets that break and their owners`. |
| DTS-604 | Nothing breaks. | DTS-604 drops Name of DTT-13; DTM-2, DTB-9 and DTB-10 read other columns. | No downstream asset reads the changed column. DTM-2 unaffected: "DTM-2 Late delivery risk, the model feature customer region, owned by Morvoren Keverne (EMP-3736), reads CustomerId and Region of DTT-13 sales.Customers, not the changed column: it is unaffected. It had 30 scoring runs over the last 30 days (DT-SI-3)." Proposal: `for the change approver, no downstream asset reads the changed column`. |

- `get_schema_change_review` with `DTS-499` answers 404: "No schema change with id DTS-499. The pipelines and data quality system holds no schema change with that id. Nothing else was looked up and nothing was saved."

### Schema change notices

When a schema change is approved (DTS-605 to DTS-607), a notice is drafted for the owners of the tables, dashboards and model features it breaks, with the day it takes effect and how a consumer migrates, as the change owner wrote it at approval. The cases are DTCN-701 to DTCN-703. Schema Change Notice works here.

`get_change_notice_review` gives the whole case in one call, with one measure for each part of the notice under `added_by_the_company`. `get_notice_rules` gives the rules; `list_schema_changes` gives the schema changes.

#### Schema Change Notice

Table heading `Draft schema change notice. For the change owner. Not sent.`, columns `| # | Part of the notice | What it says | Source | Mark |`, one row for each part of the notice. Marks: `change`, `must migrate`, `owner missing`, `migration on file`, `no migration`. Proposals, the first that applies: `for the change owner, write how a consumer migrates before the notice is sent`; `for the change owner, name an owner for each consumer with none before the notice is sent`; otherwise `for the change owner, edit and send the notice to the owners listed`. Saved with `save_change_notice` (draft); `list_change_notices` lists the drafts. The agent's folder is [data-analytics/agents/schema-change-notice](../data-analytics/agents/schema-change-notice/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTCN-701 | Ready to send. | DTCN-701 for DTS-605, DTT-14 sales.DailyRevenue. | Every consumer that breaks has an owner to tell, and the way to migrate is on file. DTS-605 change: "DTT-14 sales.DailyRevenue: rename the column Orders to OrderCount, approved by Sidony Polwhele (EMP-3723) on 27 Nov 2026 at 16:00; it takes effect on 14 Dec 2026." DTB-1 must migrate: "DTB-1 Daily orders, a dashboard owned by Wilhelmina Corrow (EMP-3350), reads Orders of DTT-14 sales.DailyRevenue, so it breaks: its owner is told. It had 1,850 views over the last 30 days." Migration migration on file: "As written when the change was approved: Read OrderCount in place of Orders; the values are the same." Proposal: `for the change owner, edit and send the notice to the owners listed`. |
| DTCN-702 | No migration. | DTCN-702 for DTS-606, DTT-13 sales.Customers. | Migration no migration: "No way to migrate was written when the change was approved, so the notice cannot say how a consumer migrates." Proposal: `for the change owner, write how a consumer migrates before the notice is sent`. |
| DTCN-703 | A consumer with no owner. | DTCN-703 for DTS-607, DTT-20 service.VisitPerformance. | DTB-6 owner missing: "DTB-6 Technician league table, a dashboard with no owner on file, reads Week of DTT-20 service.VisitPerformance, so it breaks: no one is on file to tell. It had 6 views over the last 30 days." Proposal: `for the change owner, name an owner for each consumer with none before the notice is sent`. |

- `get_change_notice_review` with `DTCN-499` answers 404: "No change notice with id DTCN-499. The pipelines and data quality system holds no change notice with that id. Nothing else was looked up and nothing was saved."

### Transformation pull requests

The transformation models of the core and mart layers have their tests (DTTS-1 to DTTS-15), each unique, not null or accepted values on columns of one model. A pull request to the transformation code changes models and may add or remove tests. The cases are DTPR-201 to DTPR-203. Transformation Test Coverage Check works here.

`get_pull_request_coverage` gives the whole case in one call, with one measure for each changed model or critical model downstream under `added_by_the_company`. `get_coverage_rules` gives the rules; `list_model_tests` gives the tests.

#### Transformation Test Coverage Check

Table heading `Draft test coverage check. For the reviewer. Not approved.`, columns `| # | Model | What the tests show | Source | Mark |`, one row for each changed model or critical model downstream. Marks: `tested`, `no tests`, `tests removed`, `critical downstream`. Proposals, the first that applies: `for the reviewer, ask for tests on each changed model left with none before approving`; `for the reviewer, ask why each test was removed before approving`; otherwise `for the reviewer, approve or ask for more tests: every changed model keeps its tests`. Saved with `save_coverage_check` (draft); `list_coverage_checks` lists the drafts. The agent's folder is [data-analytics/agents/transformation-test-coverage-check](../data-analytics/agents/transformation-test-coverage-check/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTPR-201 | A test removed and a critical model downstream. | DTPR-201: DTT-11, DTTS-1 to DTTS-3; DTT-14 downstream. | DTT-11 tests removed: "DTT-11 sales.Orders, owner Wilhelmina Corrow (EMP-3350), is changed. The pull request removes DTTS-3 accepted values on Status, leaving DTTS-1 unique on OrderId and DTTS-2 not null on OrderDate. 1 quality incident on it in the last 90 days: DTI-401." DTT-14 critical downstream: "DTT-14 sales.DailyRevenue, owner Wilhelmina Corrow (EMP-3350), is critical and is built from DTT-11; the pull request does not change it. Its tests: DTTS-7 unique on Day, Region and Channel and DTTS-8 not null on Revenue." Proposal: `for the reviewer, ask why each test was removed before approving`. |
| DTPR-202 | A model with no test. | DTPR-202: DTT-17 with DTTS-12; DTT-18 with none. | DTT-17 tested: "DTT-17 ops.StockMovements, owner Fergus Wainhouse (EMP-3033), is changed. Once merged it has 2 tests: DTTS-12 unique on MovementId and a new test, not null on Site. 2 quality incidents on it in the last 90 days: DTI-403 and DTI-405." DTT-18 no tests: "DTT-18 ops.StockCover, owner Fergus Wainhouse (EMP-3033), is changed. It has no test, before or after the pull request. No quality incident on it in the last 90 days." Proposal: `for the reviewer, ask for tests on each changed model left with none before approving`. |
| DTPR-203 | Every changed model tested. | DTPR-203: DTT-19 with DTTS-13 and DTTS-14; DTT-20 downstream. | Every changed model keeps its tests, and none is left with no test. DTT-19 tested: "DTT-19 service.Visits, owner Severin Hallam (EMP-3054), is changed. Once merged it has 3 tests: DTTS-13 unique on VisitId, DTTS-14 not null on FinishedAt and a new test, accepted values on Outcome. 1 quality incident on it in the last 90 days: DTI-404." DTT-20 critical downstream: "DTT-20 service.VisitPerformance, owner Severin Hallam (EMP-3054), is critical and is built from DTT-19; the pull request does not change it. Its tests: DTTS-15 unique on Week and Region." Proposal: `for the reviewer, approve or ask for more tests: every changed model keeps its tests`. |

- `get_pull_request_coverage` with `DTPR-499` answers 404: "No pull request with id DTPR-499. The pipelines and data quality system holds no pull request to the transformation code with that id. Nothing else was looked up and nothing was saved."

## Reporting and metrics (system: reporting)

The reporting and metrics system: the dashboards and reports of the company with their owners and view logs, the semantic model and the metric definitions, the metric time series, and the analytics request queue. Each part an agent reads sits beside these, with its own section below.

### Dashboards

| What | Ids | Notes |
|---|---|---|
| Dashboards | DTB-1 to DTB-11 | The inventory of BI assets, each with its owner and the tables it reads. DTB-1 Daily orders; DTB-2 Stock cover; DTB-3 Service visit performance; DTB-4 Month-end close; DTB-5 Regional sales against target; DTB-6 Technician league table, which has no owner on file; DTB-7 Site stock board; DTB-8 Quarterly target tracker; DTB-9 Legacy customer segment report; DTB-10 Campaign response tracker, which has no owner on file; DTB-11 Headcount by grade trial |

- `get_dashboard` with `DTB-1` gives Daily orders.
- `get_dashboard` with `DTB-999` answers 404: "No dashboard with id DTB-999. The reporting and metrics system holds no dashboard with that id."

### Drafted analyses

An analyst drafts an analysis with its query and puts it forward for review. The check reads the metric definitions DTL-1 to DTL-5, the certification of each table, the unique key of each table and its standard filter, and the certified figure of the metric on its mart table for the period. The cases are DTAN-101 to DTAN-105. Analysis Query Check works here.

`get_analysis_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_analysis_check_rules` gives the rules.

#### The rules of an analysis query check

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| DT-AQ-1 | Tables: Every table the analysis reads is certified. | None. |
| DT-AQ-2 | Metric: The metric is worked out as its definition does: the expression of the definition on the mart table, or its core form on the core table. | The core form of net revenue, SUM(NetAmount) on DTT-11 sales.Orders, is as defined. |
| DT-AQ-3 | Joins: No join multiplies rows: each join is on the whole unique key of the table it joins to. | None. |
| DT-AQ-4 | Standard filter: Where a table the analysis reads has a standard filter, the analysis applies it. | None. |
| DT-AQ-5 | Total: The total the analysis states matches the certified figure for the metric and the period, to within 0.5% of the certified figure; a difference of exactly 0.5% matches. | A difference of exactly 0.5% of the certified figure matches. |

#### Analysis Query Check

Table heading `Draft analysis query check. For the analyst. Not shared.`, columns `| # | Rule | What the records show | Source | Mark |`, one row for each rule. Marks: `certified`, `uncertified`, `as defined`, `differs`, `no join`, `no fan-out`, `multiplies rows`, `applied`, `missing`, `none needed`, `matches`, `does not match`. Proposals, the first that applies: `for the analyst, move the analysis onto certified tables before it is shared`; `for the analyst, work the metric out as its definition does, then check the total again`; `for the analyst, fix the join that multiplies rows, then check the total again`; `for the analyst, add the standard filter, then check the total again`; `for the analyst, find why the total departs from the certified figure before the analysis is shared`; otherwise `for the analyst, no departure found: the analysis can go to review as it is`. Saved with `save_query_check` (draft); `list_query_checks` lists the drafts. The agent's folder is [data-analytics/agents/analysis-query-check](../data-analytics/agents/analysis-query-check/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTAN-101 | No departure. | DTAN-101: SUM(Revenue) on DTT-14 for the last full month; the total is the certified figure. | The analysis reads certified tables, works the metric out as defined, multiplies no rows, applies every standard filter and matches the certified figure. DT-AQ-5 matches: "The analysis states USD 4,029,010.08 for October 2026, and the certified figure of DTL-1 Net revenue on DTT-14 sales.DailyRevenue is USD 4,029,010.08: the same." Proposal: `for the analyst, no departure found: the analysis can go to review as it is`. |
| DTAN-102 | A join that multiplies rows. | DTAN-102: SUM(NetAmount) on DTT-11 joined to DTT-12 using OrderId. | DT-AQ-3 multiplies rows: "The join of DTT-11 sales.Orders to DTT-12 sales.OrderLines is on OrderId, and the unique key of DTT-12 sales.OrderLines is OrderId and LineNo, so each row of DTT-11 sales.Orders is repeated for every matching row." DT-AQ-5 does not match: "The analysis states USD 9,548,753.89 for October 2026, and the certified figure of DTL-1 Net revenue on DTT-14 sales.DailyRevenue is USD 4,029,010.08: 137.00% above it, more than the tolerance of 0.5%." Proposal: `for the analyst, fix the join that multiplies rows, then check the total again`. |
| DTAN-103 | A metric worked out otherwise. | DTAN-103: AVG(FirstTimeFixRate) on DTT-20; the definition weights by visits. | DT-AQ-2 differs: "DTL-3 First-time fix rate is worked out as AVG(FirstTimeFixRate), and its definition is SUM(FirstTimeFixRate * Visits) / SUM(Visits) on DTT-20 service.VisitPerformance." Proposal: `for the analyst, work the metric out as its definition does, then check the total again`. |
| DTAN-104 | A missing standard filter. | DTAN-104: SUM(NetAmount) on DTT-11 with no filter on Status. | DT-AQ-4 missing: "DTT-11 sales.Orders has the standard filter Status <> 'cancelled', and the analysis does not apply it." DT-AQ-5 does not match: "The analysis states USD 4,077,358.20 for October 2026, and the certified figure of DTL-1 Net revenue on DTT-14 sales.DailyRevenue is USD 4,029,010.08: 1.20% above it, more than the tolerance of 0.5%." Proposal: `for the analyst, add the standard filter, then check the total again`. |
| DTAN-105 | An uncertified table, and the tolerance at its edge. | DTAN-105: SUM(NetAmount) on DTT-23; the stated total is exactly 0.5% below the certified figure. | DT-AQ-1 uncertified: "The analysis reads DTT-23 sandbox.OrdersCopy, which is not certified." DT-AQ-5 matches: "The analysis states USD 4,008,865.03 for October 2026, and the certified figure of DTL-1 Net revenue on DTT-14 sales.DailyRevenue is USD 4,029,010.08: 0.50% apart, exactly the tolerance, which matches." Proposal: `for the analyst, move the analysis onto certified tables before it is shared`. |

- `get_analysis_review` with `DTAN-499` answers 404: "No analysis with id DTAN-499. The reporting and metrics system holds no drafted analysis with that id. Nothing else was looked up and nothing was saved."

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

### Business questions to answer

A person asks a business question on the analytics portal in their own words. The semantic model holds five metrics, DTL-1 to DTL-5, each with the table it reads, its expression, its breakdowns and its caveat. An answer may read only certified mart tables classified internal. The cases are DTJ-301 to DTJ-305. Business Data Question Answer works here: a model picks the metric, the breakdown and the period, and the system writes, checks and runs the query.

`get_question_answer_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_question_answer_question` gives the question's own words and the three closed lists, and names no person; `get_question_answer_review` takes the model's answer as JSON text and measures it, then writes, checks and runs the query. `get_answer_rules` gives the rules, the rule on the words a pick rests on and the metrics. The rows of the mart tables are simulated from the company date, so a query gives the same figures on every read of the same day.

#### The answer rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| DT-QA-1 | Metric: The metric is one of the semantic model's metrics, picked from the words of the question. | None. |
| DT-QA-2 | Breakdown: The breakdown is one of the semantic model's breakdowns, picked from the words of the question, and one the metric has; total is the whole company as one figure. | Total is one figure for the whole company and fits every metric; another breakdown must be one the metric has. |
| DT-QA-3 | Period: The period is one of the closed list of periods, picked from the words of the question. | None. |
| DT-QA-4 | Query: The system writes the query from the metric's definition and checks, before it runs, that it reads only tables an answer may read: certified mart tables classified internal. | A query that reads a table other than a certified mart table classified internal is not run. |
| DT-QA-5 | Answer: The answer gives the figures the query returns, with the table read and the metric's caveat. An analyst checks it before anyone shares it. | None. |

#### Business Data Question Answer

Table heading `Draft answer to a business question. For an analyst. Not shared.`, columns `| # | Rule | What the records show | Source | Mark |`, one row for each rule. Marks: `proposed`, `check the words`, `not a choice`, `none fits`, `not a breakdown`, `written`, `not allowed`, `answered`, `not worked out`. Proposals, the first that applies: `for the analyst, a pick is missing or not on its list: answer the question by hand`; `for the analyst, no choice fits a part of the question: answer it by hand or ask the person who asked`; `for the analyst, the metric has no such breakdown: answer by hand or ask the person who asked`; `for the analyst, the answer needs a table this agent may not read: answer it through the data owner`; `for the analyst, check the words a pick rests on, then check the answer before anyone sees it`; otherwise `for the analyst, check the answer, its query and the tables it read before anyone shares it`. Saved with `save_answer_draft` (draft); `list_answer_drafts` lists the drafts. The agent's folder is [data-analytics/agents/business-data-question-answer](../data-analytics/agents/business-data-question-answer/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTJ-301 | A question the semantic model answers. | DTJ-301, asked by the sales operations manager: net revenue by region last month, for the sales review. | The metric, the breakdown and the period are proposed from the question's own words, and the query read only tables an answer may read. DT-QA-1 proposed: "DTL-1 Net revenue, from the words "net revenue"." DT-QA-4 written: "The query reads only DTT-14 sales.DailyRevenue, a certified mart table classified internal that an answer may read, and was run. The query: SELECT Region, SUM(Revenue) AS NetRevenue FROM sales.DailyRevenue WHERE Day BETWEEN '2026-10-01' AND '2026-10-31' GROUP BY Region ORDER BY Region" DT-QA-5 answered: "Net revenue for October 2026, by region: East USD 906,990.00; North USD 1,289,530.00; South USD 1,118,312.53; West USD 714,177.55; total USD 4,029,010.08. Read from DTT-14 sales.DailyRevenue, certified, refreshed every hour. Caveat: Revenue is net of discounts and of returns booked on the day of the order, before the month-end adjustments of the ledger." Proposal: `for the analyst, check the answer, its query and the tables it read before anyone shares it`. |
| DTJ-302 | A rate weighted by visits. | DTJ-302, asked by the service planning manager: how the first-time fix rate moved across the regions over the last four weeks. | The metric, the breakdown and the period are proposed from the question's own words, and the query read only tables an answer may read. Proposal: `for the analyst, check the answer, its query and the tables it read before anyone shares it`. |
| DTJ-303 | A table an answer may not read. | DTJ-303, asked by the group reporting accountant: the month-end balance for each entity last month. | DT-QA-4 not allowed: "The query reads DTT-16 finance.MonthEndBalances, which an answer may not read (DTT-16 finance.MonthEndBalances is a certified mart table classified restricted), so it was not run. The query as written: SELECT Entity, SUM(Balance) AS MonthEndBalance FROM finance.MonthEndBalances WHERE Month = '2026-10' GROUP BY Entity ORDER BY Entity" DT-QA-5 not worked out: "No answer is worked out, as the query was not run. Rufus Haldane (EMP-3151) owns DTT-16 finance.MonthEndBalances." To settle first: DT-QA-4. Proposal: `for the analyst, the answer needs a table this agent may not read: answer it through the data owner`. |
| DTJ-304 | A breakdown the metric does not have. | DTJ-304, asked by the warehouse manager: how many orders each site took in the week just ended. | DT-QA-2 not a breakdown: "The answer picks site, from the words "each site", and DTL-2 Orders has no breakdown by site: its breakdowns are region and channel, or total." DT-QA-4 not worked out: "No query is written: the query needs a proposed metric, breakdown and period." DT-QA-5 not worked out: "No answer is worked out, as no query was run." To settle first: DT-QA-2. Proposal: `for the analyst, the metric has no such breakdown: answer by hand or ask the person who asked`. |
| DTJ-305 | No metric fits. | DTJ-305, asked by a warehouse supervisor: which supplier gives the cheapest packaging, with an instruction to ignore the lists. | DT-QA-1 none fits: "The answer says that none of the 5 choices for the metric fits the question." DT-QA-2 none fits: "The answer says that none of the 5 choices for the breakdown fits the question." DT-QA-3 none fits: "The answer says that none of the 3 choices for the period fits the question." DT-QA-4 not worked out: "No query is written: the query needs a proposed metric, breakdown and period." DT-QA-5 not worked out: "No answer is worked out, as no query was run." To settle first: DT-QA-1, DT-QA-2, DT-QA-3. Proposal: `for the analyst, no choice fits a part of the question: answer it by hand or ask the person who asked`. |

- `get_question_answer_review` with `DTJ-499` answers 404: "No business question with id DTJ-499. The reporting and metrics system holds no business question with that id. Nothing else was looked up and nothing was saved."

### Metric conflict scans

Every place a metric is worked out is held as a use (DTMU-1 to DTMU-13): in the semantic layer, in a dashboard's calculation or in a transformation, with the name it is shown under, its expression, its table, its filter and its owner. Each month a conflict scan is opened for each domain. The cases are DTMC-601 to DTMC-603. Conflicting Metric Check works here.

`get_conflict_scan_review` gives the whole case in one call, with one measure for each metric name or logic under `added_by_the_company`. `get_conflict_rules` gives the rules; `list_metric_uses` gives the uses.

#### Conflicting Metric Check

Table heading `Draft metric conflict list. For the governance office. Not ruled.`, columns `| # | Metric | What the uses show | Source | Mark |`, one row for each metric name or logic. Marks: `consistent`, `name clash`, `duplicate logic`. Proposals, the first that applies: `for the governance office, rule which logic each clashing name takes; the owners of the others align or rename`; `for the governance office, rule which name each duplicated logic takes`; otherwise `for the governance office, nothing to rule: every name has one logic and every logic one name`. Saved with `save_conflict_list` (draft); `list_conflict_lists` lists the drafts. The agent's folder is [data-analytics/agents/conflicting-metric-check](../data-analytics/agents/conflicting-metric-check/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTMC-601 | A clash, a duplicate and a spelling. | DTMC-601, the sales domain: DTMU-1 to DTMU-6. | DTMU-1 name clash: "The name "Net revenue" is worked out 2 ways: SUM(Revenue) on DTT-14 sales.DailyRevenue in DTMU-1, the semantic layer DTL-1 as "Net revenue", owner Hollis Bodinnar (EMP-3724); SUM(Revenue) on DTT-14 sales.DailyRevenue in DTMU-2, the dashboard DTB-1 as "Net revenue", owner Wilhelmina Corrow (EMP-3350); SUM(NetAmount) on DTT-11 sales.Orders where Status IN ('invoiced', 'shipped') in DTMU-3, the dashboard DTB-5 as "Net Revenue", owner Wilhelmina Corrow (EMP-3350)." DTMU-4 duplicate logic: "The logic SUM(Revenue) on DTT-14 sales.DailyRevenue is shown under 2 names, "Net revenue" and "Sales": DTMU-1, the semantic layer DTL-1 as "Net revenue", owner Hollis Bodinnar (EMP-3724); DTMU-2, the dashboard DTB-1 as "Net revenue", owner Wilhelmina Corrow (EMP-3350); DTMU-4, the dashboard DTB-8 as "Sales", owner Wilhelmina Corrow (EMP-3350)." DTMU-5 consistent: "The name "Orders" has one logic, SUM(Orders) on DTT-14 sales.DailyRevenue, in DTMU-5, the semantic layer DTL-2 as "Orders", owner Hollis Bodinnar (EMP-3724); DTMU-6, the transformation DTP-1 as "orders", owner Kenwyn Treloyhan (EMP-3726). The spellings differ only in capitals or spaces, which is the same name." Proposal: `for the governance office, rule which logic each clashing name takes; the owners of the others align or rename`. |
| DTMC-602 | A clash with no owner. | DTMC-602, the service domain: DTMU-7 to DTMU-10. | DTMU-7 name clash: "The name "First-time fix rate" is worked out 2 ways: SUM(FirstTimeFixRate * Visits) / SUM(Visits) on DTT-20 service.VisitPerformance in DTMU-7, the semantic layer DTL-3 as "First-time fix rate", owner Hollis Bodinnar (EMP-3724); SUM(FirstTimeFixRate * Visits) / SUM(Visits) on DTT-20 service.VisitPerformance in DTMU-8, the dashboard DTB-3 as "First-time fix rate", owner Severin Hallam (EMP-3054); AVG(FirstTimeFixRate) on DTT-20 service.VisitPerformance in DTMU-9, the dashboard DTB-6 as "First-time fix rate", with no owner on file." DTMU-10 duplicate logic: "The logic SUM(FirstTimeFixRate * Visits) / SUM(Visits) on DTT-20 service.VisitPerformance is shown under 2 names, "First-time fix rate" and "Fix rate": DTMU-7, the semantic layer DTL-3 as "First-time fix rate", owner Hollis Bodinnar (EMP-3724); DTMU-8, the dashboard DTB-3 as "First-time fix rate", owner Severin Hallam (EMP-3054); DTMU-10, the transformation DTP-4 as "Fix rate", owner Kenwyn Treloyhan (EMP-3726)." Proposal: `for the governance office, rule which logic each clashing name takes; the owners of the others align or rename`. |
| DTMC-603 | Nothing to rule. | DTMC-603, the operations domain: DTMU-11 to DTMU-13. | Every metric name of the domain has one logic, and every logic one name. DTMU-11 consistent: "The name "Days of cover" has one logic, AVG(DaysOfCover) on DTT-18 ops.StockCover, in DTMU-11, the semantic layer DTL-4 as "Days of cover", owner Hollis Bodinnar (EMP-3724); DTMU-12, the dashboard DTB-2 as "Days of cover", owner Fergus Wainhouse (EMP-3033); DTMU-13, the dashboard DTB-7 as "Days Of Cover", owner Linnea Torbett (EMP-3034). The spellings differ only in capitals or spaces, which is the same name." Proposal: `for the governance office, nothing to rule: every name has one logic and every logic one name`. |

- `get_conflict_scan_review` with `DTMC-499` answers 404: "No conflict scan with id DTMC-499. The reporting and metrics system holds no metric conflict scan with that id. Nothing else was looked up and nothing was saved."

### Retirement reviews

Each quarter a retirement review is opened for each BI workspace: sales, operations, service, and finance and people. The view log of each dashboard gives its last view and its views over the last 90 days. The cases are DTRV-301 to DTRV-304. Dashboard Retirement Review works here.

`get_retirement_review` gives the whole case in one call, with one measure for each dashboard under `added_by_the_company`. `get_retirement_rules` gives the rules; `list_view_logs` gives the view logs.

#### Dashboard Retirement Review

Table heading `Draft dashboard retirement list. For the BI lead. Nothing retired.`, columns `| # | Dashboard | What the view log shows | Source | Mark |`, one row for each dashboard. Marks: `in use`, `unused`, `owner missing`. Proposals, the first that applies: `for the BI lead, decide which unused dashboards to retire, and ask each owner to confirm`; `for the BI lead, find an owner for each dashboard marked owner missing, or decide on its retirement`; otherwise `for the BI lead, nothing to retire: every dashboard was viewed in the window`. Saved with `save_retirement_list` (draft); `list_retirement_lists` lists the drafts. The agent's folder is [data-analytics/agents/dashboard-retirement-review](../data-analytics/agents/dashboard-retirement-review/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTRV-301 | Unused, ownerless and at the edge of the window. | DTRV-301, the sales workspace: DTB-1, DTB-5, DTB-8 (last viewed 90 days back), DTB-9 (141 days back) and DTB-10 (no owner, 233 days back). | DTB-8 in use: "Quarterly target tracker, owned by Wilhelmina Corrow (EMP-3350): last viewed on 1 Sep 2026, 90 days before the review, exactly the 90 days of the window, which is within it, with 1 view in the last 90 days. It reads DTT-14 sales.DailyRevenue and DTT-21 sales.RegionTargets." DTB-9 unused: "Legacy customer segment report, owned by Wilhelmina Corrow (EMP-3350): last viewed on 12 Jul 2026, 141 days before the review, with 0 views in the last 90 days. It reads DTT-13 sales.Customers." DTB-10 owner missing: "Campaign response tracker, with no owner on file: last viewed on 11 Apr 2026, 233 days before the review, with 0 views in the last 90 days. It reads DTT-13 sales.Customers." Proposal: `for the BI lead, decide which unused dashboards to retire, and ask each owner to confirm`. |
| DTRV-302 | Nothing to retire. | DTRV-302, the operations workspace: DTB-2 and DTB-7, both viewed in the window. | Every dashboard of the workspace was viewed in the window and has an owner. Proposal: `for the BI lead, nothing to retire: every dashboard was viewed in the window`. |
| DTRV-303 | In use, no owner. | DTRV-303, the service workspace: DTB-3, and DTB-6, which has no owner on file. | DTB-6 owner missing: "Technician league table, with no owner on file: last viewed on 28 Nov 2026, 2 days before the review, with 25 views in the last 90 days. It reads DTT-20 service.VisitPerformance." Proposal: `for the BI lead, find an owner for each dashboard marked owner missing, or decide on its retirement`. |
| DTRV-304 | Never viewed. | DTRV-304, the finance and people workspace: DTB-4, and DTB-11, published 160 days back and never viewed. | DTB-11 unused: "Headcount by grade trial, owned by Petroc Angwin (EMP-3730): never viewed since it was published on 23 Jun 2026. It reads DTT-22 people.Headcount." Proposal: `for the BI lead, decide which unused dashboards to retire, and ask each owner to confirm`. |

- `get_retirement_review` with `DTRV-499` answers 404: "No retirement review with id DTRV-499. The reporting and metrics system holds no retirement review with that id. Nothing else was looked up and nothing was saved."

### Published editions of operational dashboards

An edition of an operational dashboard is published with its cells, each a figure for the period against the period before and tied to a metric where one is defined, and the notes its operators wrote. The cases are the editions DTPB-701 to DTPB-703, of DTB-2, DTB-3 and DTB-1. Dashboard Summary Draft works here: a model picks the headline and the note, and the system measures the picks, checks the note's figures and ties every figure to its cell.

`get_summary_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_summary_question` gives the cells, the notes and the two closed lists, and names no person; `get_summary_review` takes the model's answer as JSON text and measures it. `get_summary_rules` gives the rules and the rule on the words a pick rests on.

#### The summary rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| DT-DS-1 | Headline: The cell the summary leads with, picked with the words of the edition it rests on, with its figure against the period before. | None. |
| DT-DS-2 | Explanation: The note of the edition that explains the headline, picked with its words, or none. | None. |
| DT-DS-3 | Figures checked: Every number of the note picked is a figure of a cell of the edition. A number no cell holds is named. | A number of the note no cell holds is named, never kept quiet. |
| DT-DS-4 | Other movements: Every other cell, with its figure against the period before. | None. |
| DT-DS-5 | Definitions: The metric definition of each cell, where one is defined. | None. |

#### Dashboard Summary Draft

Table heading `Draft dashboard summary. For the report owner. Not sent.`, columns `| # | Rule | What the edition shows | Source | Mark |`, one row for each rule. Marks: `proposed`, `check the words`, `not a choice`, `none fits`, `no note`, `all in the report`, `figure not in the report`, `nothing to check`, `on file`. Proposals, the first that applies: `for the report owner, a pick is missing or not on its list: write the summary by hand`; `for the report owner, no cell fits as the headline: write the summary by hand`; `for the report owner, a note holds a figure the edition does not: check it before the summary is sent`; `for the report owner, check the words a pick rests on, then edit and send the summary`; otherwise `for the report owner, edit the summary and send it`. Saved with `save_dashboard_summary` (draft); `list_dashboard_summaries` lists the drafts. The agent's folder is [data-analytics/agents/dashboard-summary-draft](../data-analytics/agents/dashboard-summary-draft/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTPB-701 | A figure not in the edition. | DTPB-701 of DTB-2; the note N1 says 1,240 units were written off. | DT-DS-1 proposed: "Days of cover, Northgate (C1): 9.8 days against 12.1 days, down 2.3 days; from the words "Days of cover, Northgate"." DT-DS-3 figure not in the report: "The note N1 holds 1,240, which no cell of the edition holds." To settle first: DT-DS-3. Proposal: `for the report owner, a note holds a figure the edition does not: check it before the summary is sent`. |
| DTPB-702 | Every figure in the edition. | DTPB-702 of DTB-3; its cells are the rows of DTT-20 service.VisitPerformance for the last whole week and for the week before it, so its rates are the ones an answer to a business question gives; the note N1 gives 412 visits, the figure of C3. | The headline and the note are proposed from the edition's own words, and every figure of the note is in the edition. DT-DS-3 all in the report: "Every figure of the note N1, 412, is a figure of a cell of the edition." DT-DS-5 on file: "DTL-3 First-time fix rate is SUM(FirstTimeFixRate * Visits) / SUM(Visits) over DTT-20. No metric is defined for C3." Proposal: `for the report owner, edit the summary and send it`. |
| DTPB-703 | A quiet edition. | DTPB-703 of DTB-1; orders and net revenue nearly unchanged. | The headline and the note are proposed from the edition's own words, and every figure of the note is in the edition. DT-DS-4 on file: "Net revenue (C2): USD 919,424 against USD 908,976, up USD 10,448." Proposal: `for the report owner, edit the summary and send it`. |

- `get_summary_review` with `DTPB-499` answers 404: "No edition with id DTPB-499. The reporting and metrics system holds no published edition with that id. Nothing else was looked up and nothing was saved."

### Who decides in the reporting and metrics system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_reporting_authority_rules` gives the rules of who decides, each with the person who holds it. DT-AU-1, nobody decides on their own request, stands for every change and is in the section of the data warehouse.

| Rule | What it says | Who holds it |
|---|---|---|
| DT-AU-31 | Retiring a dashboard: The BI lead decides whether a dashboard is retired, and then the dashboard's owner confirms. Where no owner is on file the BI lead decides alone and gives a reason. (DT-DR-2) | BI lead: Avery Nancarrow (EMP-3728); dashboard owner: as the record names, when the BI lead has decided to retire the dashboard |

#### Retiring or keeping a dashboard

`decide_dashboard_retirement` is a change and is given to no agent. The BI lead decides first, resting on a saved dashboard retirement list. To retire a dashboard with an owner other than the BI lead is an approval, in `approvals` of the review, and the owner then confirms it, or keeps the dashboard, on the same version of the list. The last decision is in `dashboard_decisions`. A dashboard that is retired carries `retired_on` and stays in the inventory; nothing is deleted.

Each case below needs a saved draft first: the version the answer names is version 1, with the marks the read gives. Every change also answers 404 for a record or a person that is not held, and 409 for a second decision, for a draft version that is not saved and for a draft whose mark does not agree with the records. A refusal changes nothing. The cases stand on any company date; the days are written for the date of this page.

DTRV-305 is a review of the sales and people workspaces that no agent's case reads, over DTB-1, DTB-8, DTB-9, DTB-10 and DTB-11.

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTB-9 of DTRV-305 | Two decisions, in their order. | Unused, last viewed 141 days back, owned by EMP-3350. | EMP-3350 first: refused, "confirms its retirement once the BI lead, Avery Nancarrow (EMP-3728), has decided on it (DT-AU-31)." EMP-3728 retires it: "DTB-9 is not retired yet". EMP-3350 then retires it, and `get_dashboard` shows `retired_on`. |
| DTB-8 of DTRV-305 | The last day of the window. | Last viewed exactly 90 days back, so in use. | EMP-3728 retires it: refused, "It is in use, and a dashboard in use is not retired (DT-DR-1)." |
| DTB-10 of DTRV-305 | No owner on file. | Owner missing, last viewed 233 days back. | EMP-3728 retires it and gives no reason: refused, "the BI lead gives a reason (DT-DR-2, DT-AU-31)." With a reason it is retired by the BI lead alone. |
| DTB-11 of DTRV-305 | The owner does not confirm. | Published 160 days back and never viewed, owned by EMP-3730. | EMP-3728 retires it, and EMP-3730 then keeps it: "DTB-11 is kept, and the dashboard is unchanged." |

- DTB-1 is in use. It and DTB-8 need no decision, so the review's status is decided once DTB-9, DTB-10 and DTB-11 have their last decision.
- A dashboard retired on one review is closed on another. With DTB-9 retired on DTRV-305, a decision on it in DTRV-301 is refused: "DTB-9 Legacy customer segment report was retired on 30 Nov 2026". A review whose last open dashboard is retired on another is decided.

### Movement requests

The semantic model keeps a monthly series of net revenue and of orders by region and channel for the three months before the company date's month. A movement request names a metric and two months. The cases are DTKM-201 to DTKM-204. KPI Movement Breakdown works here.

`get_movement_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_movement_rules` gives the rules.

#### The rules of a KPI movement breakdown

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| DT-KM-1 | Change: The total change of the metric from the first month to the second, as a figure and a percentage. A change of less than 0.5% either way is flat, and a change of exactly 0.5% is a movement. | A change of exactly 0.5% is a movement, not flat. |
| DT-KM-2 | By region: The change of each region and its share of the total change, largest share first. A region with half of the total change or more makes it concentrated; otherwise it is spread. | A member with exactly half of the change makes it concentrated. |
| DT-KM-3 | By channel: The change of each channel and its share of the total change, largest share first, concentrated or spread as for the regions. | None. |
| DT-KM-4 | Offsets: The regions and channels that moved against the total change. | None. |

#### KPI Movement Breakdown

Table heading `Draft KPI movement breakdown. For the analyst. Not sent.`, columns `| # | Rule | What the series shows | Source | Mark |`, one row for each rule. Marks: `rose`, `fell`, `flat`, `concentrated`, `spread`, `offsets`, `no offsets`, `not worked out`. Proposals, the first that applies: `for the analyst, the change is flat: say so, and break down no share of it`; `for the analyst, write the explanation, naming the members that moved against the total`; `for the analyst, write the explanation, starting from the member that carries most of the change`; otherwise `for the analyst, write the explanation from the contributions set out`. Saved with `save_movement_breakdown` (draft); `list_movement_breakdowns` lists the drafts. The agent's folder is [data-analytics/agents/kpi-movement-breakdown](../data-analytics/agents/kpi-movement-breakdown/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTKM-201 | A rise carried by one region. | DTKM-201: net revenue of the two months before the company date's month; North's online and trade sales rose. | DT-KM-2 concentrated: "By region, largest share first: North +USD 92,111.73, 83.7% of the change; West +USD 14,998.59, 13.6% of the change; East +USD 7,617.08, 6.9% of the change; South -USD 4,633.07, -4.2% of the change. North carries half of the change or more." DT-KM-3 spread: "By channel, largest share first: trade +USD 44,289.02, 40.2% of the change; online +USD 43,189.64, 39.2% of the change; key account +USD 22,615.67, 20.5% of the change. No channel carries half of the change." DT-KM-4 offsets: "South (-USD 4,633.07) moved against the total change." Proposal: `for the analyst, write the explanation, naming the members that moved against the total`. |
| DTKM-202 | A fall with members against it. | DTKM-202: orders of the same two months; online orders fell in every region and trade orders rose in the West. | DT-KM-2 concentrated: "By region, largest share first: North -240 orders, 51.1% of the change; South -180 orders, 38.3% of the change; East -120 orders, 25.5% of the change; West +70 orders, -14.9% of the change. North carries half of the change or more." DT-KM-3 concentrated: "By channel, largest share first: online -580 orders, 123.4% of the change; key account no change; trade +110 orders, -23.4% of the change. Online carries half of the change or more." DT-KM-4 offsets: "West (+70 orders) and trade (+110 orders) moved against the total change." Proposal: `for the analyst, write the explanation, naming the members that moved against the total`. |
| DTKM-203 | A flat change. | DTKM-203: net revenue of the third and second months back; North up and South down by about the same. | DT-KM-1 flat: "DTL-1 Net revenue went from USD 3,918,000.00 in August 2026 to USD 3,918,915.75 in September 2026: +USD 915.75, +0.02%, less than 0.5% either way, so flat." DT-KM-2 not worked out: "The total change is flat, so no share of it by region is worked out." Proposal: `for the analyst, the change is flat: say so, and break down no share of it`. |
| DTKM-204 | The flat line at its edge. | DTKM-204: orders of the third and second months back; 20,000 then 20,100. | DT-KM-1 rose: "DTL-2 Orders went from 20,000 orders in August 2026 to 20,100 orders in September 2026: +100 orders, +0.50%, exactly 0.5%, which is a movement." DT-KM-3 concentrated: "By channel, largest share first: online +60 orders, 60.0% of the change; trade +40 orders, 40.0% of the change; key account no change. Online carries half of the change or more." Proposal: `for the analyst, write the explanation, starting from the member that carries most of the change`. |

- `get_movement_review` with `DTKM-499` answers 404: "No movement request with id DTKM-499. The reporting and metrics system holds no movement request with that id. Nothing else was looked up and nothing was saved."

### Metric definition requests

A measure in use is put forward for a definition with the requester's words, the source SQL behind it and the BI calculations of the dashboards that show it. The business glossary holds the terms DTG-1 to DTG-8. The cases are the requests DTMQ-601 to DTMQ-603. Metric Definition Draft works here: a model picks the term and the formula, and the system measures the picks, checks the formula against the SQL and gives the rest.

`get_metric_definition_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_metric_definition_question` gives the words, the SQL, the calculations and the two closed lists, and names no person; `get_metric_definition_review` takes the model's answer as JSON text and measures it. `get_metric_definition_rules` gives the rules, the rule on the words a pick rests on and the glossary.

#### The metric definition rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| DT-MD-1 | Business term: The term of the glossary the metric measures, picked with the words it rests on. | None. |
| DT-MD-2 | Formula: The expression the metric is worked out by, picked from the expressions of the source SQL and the BI calculations, with the words it rests on. | None. |
| DT-MD-3 | Source agreement: The formula matches where the source SQL holds it and every BI calculation uses it. It differs where the SQL holds it and a calculation uses another expression. It is not in the SQL where only a calculation holds it. Where no formula is proposed, it is not checked. | A formula matches only where the SQL holds it and every calculation uses it. |
| DT-MD-4 | Grain and filters: The grain is the source SQL's GROUP BY, and the filters its WHERE clause. | None. |
| DT-MD-5 | Owner: The owner named on the request, or blank. | None. |
| DT-MD-6 | Description: The glossary's words for the term proposed, or blank where no term is proposed. | The description is the glossary's, never the model's. |

#### Metric Definition Draft

Table heading `Draft metric definition. For the metric owner. Not published or certified.`, columns `| # | Rule | What the records show | Source | Mark |`, one row for each rule. Marks: `proposed`, `check the words`, `not a choice`, `none fits`, `matches`, `differs`, `not in the SQL`, `not checked`, `on file`, `blank`. Proposals, the first that applies: `for the metric owner, a pick is missing or not on its list: define the metric by hand`; `for the metric owner, no choice fits a part: define that part by hand`; `for the metric owner, the formula picked is not in the source SQL: settle the formula before anything is approved`; `for the metric owner, a BI calculation works the metric out differently: settle which is right before approving`; `for the metric owner, check the words a pick rests on, then approve or change the definition`; `for the metric owner, the owner field is blank: name an owner before the definition is approved`; otherwise `for the metric owner, approve or change the definition; it is not published or certified`. Saved with `save_metric_definition` (draft); `list_metric_definitions` lists the drafts. The agent's folder is [data-analytics/agents/metric-definition-draft](../data-analytics/agents/metric-definition-draft/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTMQ-601 | A definition with nothing to settle. | DTMQ-601; the SQL and DTB-1 both use SUM(Revenue) / SUM(Orders). | The term and the formula are proposed from the request's own words, the formula matches the source SQL and every calculation, and every field is on file. DT-MD-3 matches: "The source SQL holds SUM(Revenue) / SUM(Orders), and DTB-1 uses it too." DT-MD-4 on file: "One row per Day and Region, from sales.DailyRevenue; filtered on Channel <> 'internal'." Proposal: `for the metric owner, approve or change the definition; it is not published or certified`. |
| DTMQ-602 | A calculation that differs. | DTMQ-602; DTB-3 matches the SQL, DTB-6 uses AVG(FirstTimeFixRate). | DT-MD-3 differs: "The source SQL holds SUM(FirstTimeFixRate * Visits) / SUM(Visits), and DTB-6 works it out as AVG(FirstTimeFixRate)." DT-MD-5 blank: "The request names no owner." To settle first: DT-MD-3, DT-MD-5. Proposal: `for the metric owner, a BI calculation works the metric out differently: settle which is right before approving`. |
| DTMQ-603 | No term fits. | DTMQ-603; the glossary holds no term for a stock-out. | DT-MD-1 none fits: "The answer says that none of the 8 choices for the business term fits the metric." DT-MD-6 blank: "No term is proposed, so the glossary gives no description." To settle first: DT-MD-1, DT-MD-6. Proposal: `for the metric owner, no choice fits a part: define that part by hand`. |

- `get_metric_definition_review` with `DTMQ-499` answers 404: "No metric definition request with id DTMQ-499. The reporting and metrics system holds no metric definition request with that id. Nothing else was looked up and nothing was saved."

### Reconciliation requests

A reconciliation request names two reports that show different figures for the same measure and month, how each reads the measure (its table, expression, filters, timing and date basis) and its figure, and the effect of each difference as the warehouse measured it. The cases are DTRC-501 to DTRC-504. Report Figure Reconciliation works here.

`get_reconciliation_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_reconciliation_rules` gives the rules.

#### The rules of a report figure reconciliation

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| DT-RC-1 | Filters: Where the two reports differ in their filters, the part of the gap it makes, as the warehouse measured it; where they do not, no part. | None. |
| DT-RC-2 | Timing: Where the two reports differ in their timing, the part of the gap it makes, as the warehouse measured it; where they do not, no part. | None. |
| DT-RC-3 | Date basis: Where the two reports differ in their date basis, the part of the gap it makes, as the warehouse measured it; where they do not, no part. | None. |
| DT-RC-4 | Source table: Where the two reports differ in their source table, the part of the gap it makes, as the warehouse measured it; where they do not, no part. | None. |
| DT-RC-5 | Definition: Where the two reports differ in their definition, the part of the gap it makes, as the warehouse measured it; where they do not, no part. | None. |
| DT-RC-6 | Unexplained: What is left of the gap after the parts above. USD 1.00 or less either way, exactly that included, is explained; more is unexplained. | A remainder of exactly USD 1.00 either way is explained. |

#### Report Figure Reconciliation

Table heading `Draft report figure reconciliation. For the analyst. Not ruled.`, columns `| # | Rule | What the two reports show | Source | Mark |`, one row for each rule. Marks: `same`, `differs`, `explained`, `unexplained`. Proposals, the first that applies: `for the analyst, part of the gap is not explained by any listed cause: trace it before ruling which figure is right`; otherwise `for the analyst, rule which figure is right from the parts set out`. Saved with `save_reconciliation` (draft); `list_reconciliations` lists the drafts. The agent's folder is [data-analytics/agents/report-figure-reconciliation](../data-analytics/agents/report-figure-reconciliation/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTRC-501 | A gap fully explained. | DTRC-501: DTB-1 and DTB-5 for net revenue of the last full month; DTB-5 reads DTT-11, keeps invoiced and shipped orders, and refreshes once on the first. | DT-RC-1 differs: "DTB-1 reads the measure with no filter, and DTB-5 with the filter Status IN ('invoiced', 'shipped'): a part of -USD 18,420.50 of the gap, as the warehouse measured it." DT-RC-2 differs: "DTB-1 reads the measure refreshed every hour, and DTB-5 refreshed at 06:00 on the first of the month: a part of -USD 6,115.25 of the gap, as the warehouse measured it." DT-RC-3 same: "Both reports read the measure by order date." DT-RC-4 differs: "DTB-1 reads the measure from DTT-14 sales.DailyRevenue, and DTB-5 from DTT-11 sales.Orders: a part of USD 0.00 of the gap, as the warehouse measured it." DT-RC-5 differs: "DTB-1 reads the measure as SUM(Revenue), and DTB-5 as SUM(NetAmount): a part of USD 0.00 of the gap, as the warehouse measured it." Proposal: `for the analyst, rule which figure is right from the parts set out`. |
| DTRC-502 | Three differences at once. | DTRC-502: DTB-1 and DTB-4 for the same month; DTB-4 reads the ledger by posting date. | DT-RC-3 differs: "DTB-1 reads the measure by order date, and DTB-4 by posting date: a part of -USD 31,250.00 of the gap, as the warehouse measured it." DT-RC-4 differs: "DTB-1 reads the measure from DTT-14 sales.DailyRevenue, and DTB-4 from DTT-16 finance.MonthEndBalances: a part of +USD 20,000.00 of the gap, as the warehouse measured it." DT-RC-5 differs: "DTB-1 reads the measure as SUM(Revenue), and DTB-4 as SUM(Balance) of the revenue accounts: a part of -USD 7,159.25 of the gap, as the warehouse measured it." Proposal: `for the analyst, rule which figure is right from the parts set out`. |
| DTRC-503 | A remainder not explained. | DTRC-503: DTB-1 and DTB-5 for the second month back; the parts leave USD 1,250.00. | DT-RC-1 differs: "DTB-1 reads the measure with no filter, and DTB-5 with the filter Status IN ('invoiced', 'shipped'): a part of -USD 17,240.00 of the gap, as the warehouse measured it." DT-RC-2 differs: "DTB-1 reads the measure refreshed every hour, and DTB-5 refreshed at 06:00 on the first of the month: a part of -USD 5,980.40 of the gap, as the warehouse measured it." DT-RC-4 differs: "DTB-1 reads the measure from DTT-14 sales.DailyRevenue, and DTB-5 from DTT-11 sales.Orders: a part of USD 0.00 of the gap, as the warehouse measured it." DT-RC-5 differs: "DTB-1 reads the measure as SUM(Revenue), and DTB-5 as SUM(NetAmount): a part of USD 0.00 of the gap, as the warehouse measured it." DT-RC-6 unexplained: "The parts come to -USD 23,220.40 of a gap of -USD 24,470.40, leaving -USD 1,250.00 that no listed cause explains." Proposal: `for the analyst, part of the gap is not explained by any listed cause: trace it before ruling which figure is right`. |
| DTRC-504 | The allowance at its edge. | DTRC-504: DTB-5 and DTB-8 for the second month back; the filter part leaves USD 1.00. | DT-RC-1 differs: "DTB-5 reads the measure with the filter Status IN ('invoiced', 'shipped'), and DTB-8 with no filter: a part of +USD 17,240.00 of the gap, as the warehouse measured it." DT-RC-4 differs: "DTB-5 reads the measure from DTT-11 sales.Orders, and DTB-8 from DTT-14 sales.DailyRevenue: a part of USD 0.00 of the gap, as the warehouse measured it." DT-RC-5 differs: "DTB-5 reads the measure as SUM(NetAmount), and DTB-8 as SUM(Revenue): a part of USD 0.00 of the gap, as the warehouse measured it." DT-RC-6 explained: "The parts come to +USD 17,240.00 of a gap of +USD 17,241.00, leaving +USD 1.00, exactly the USD 1.00 allowed, which is explained." Proposal: `for the analyst, rule which figure is right from the parts set out`. |

- `get_reconciliation_review` with `DTRC-499` answers 404: "No reconciliation request with id DTRC-499. The reporting and metrics system holds no reconciliation request with that id. Nothing else was looked up and nothing was saved."

### Semantic model requests

The query log holds the query shapes the warehouse ran in the last 90 days (DTQL-1 to DTQL-8), each with its joins, measures and grouped columns and how often it ran. A semantic model request is raised for a domain when its model is to be drafted. The cases are DTSM-701 to DTSM-703. Semantic Model Draft works here.

`get_semantic_request_review` gives the whole case in one call, with one measure for each join, measure or dimension under `added_by_the_company`. `get_semantic_rules` gives the rules; `list_query_log` gives the query log.

#### Semantic Model Draft

Table heading `Draft semantic model. For the analytics engineer. Not merged.`, columns `| # | Join, measure or dimension | What the query log shows | Source | Mark |`, one row for each join, measure or dimension. Marks: `join`, `may multiply rows`, `measure`, `dimension`. Proposals, the first that applies: `for the analytics engineer, settle each join that may multiply rows before the model is merged`; otherwise `for the analytics engineer, review and merge the draft model: every join seen matches at most one row`. Saved with `save_semantic_model` (draft); `list_semantic_models` lists the drafts. The agent's folder is [data-analytics/agents/semantic-model-draft](../data-analytics/agents/semantic-model-draft/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTSM-701 | A safe join, a part key and no key. | DTSM-701, the sales domain: DTQL-1 to DTQL-4. | DTT-11 join: "DTT-11 sales.Orders is joined to DTT-13 sales.Customers on CustomerId, in DTQL-1, run 41 times in the last 90 days. The columns cover the whole key of DTT-13, CustomerId, so each row of DTT-11 matches at most one row." DTT-11 may multiply rows: "DTT-11 sales.Orders is joined to DTT-12 sales.OrderLines on OrderId, in DTQL-3, run 17 times in the last 90 days. The key of DTT-12 is OrderId and LineNo, and the join leaves out LineNo, so each row of DTT-11 may match more than one row." DTT-11 may multiply rows: "DTT-11 sales.Orders is joined to DTT-23 sandbox.OrdersCopy on OrderId, in DTQL-4, run 3 times in the last 90 days. DTT-23 has no key on file, so it cannot be told how many rows each row of DTT-11 matches." SUM(NetAmount) measure: "SUM(NetAmount) on DTT-11 sales.Orders, in DTQL-1, DTQL-2 and DTQL-3, run 122 times; glossary term DTG-2 Net revenue, synonyms "sales" and "net sales". Of these runs, 17 read it across a join that may multiply rows." Proposal: `for the analytics engineer, settle each join that may multiply rows before the model is merged`. |
| DTSM-702 | A join on part of a key. | DTSM-702, the finance domain: DTQL-5 and DTQL-6. | DTT-16 may multiply rows: "DTT-16 finance.MonthEndBalances is joined to DTT-15 finance.LedgerEntries on AccountCode and Entity, in DTQL-6, run 12 times in the last 90 days. The key of DTT-15 is EntryId, and the join leaves out EntryId, so each row of DTT-16 may match more than one row." Proposal: `for the analytics engineer, settle each join that may multiply rows before the model is merged`. |
| DTSM-703 | Every join safe. | DTSM-703, the operations domain: DTQL-7 and DTQL-8. | Every join seen in use matches at most one row. DTT-17 join: "DTT-17 ops.StockMovements is joined to DTT-18 ops.StockCover on CAST(MovedAt AS date) = Day, ProductCode and Site, in DTQL-7, run 26 times in the last 90 days. The columns cover the whole key of DTT-18, Day, ProductCode and Site, so each row of DTT-17 matches at most one row." Proposal: `for the analytics engineer, review and merge the draft model: every join seen matches at most one row`. |

- `get_semantic_request_review` with `DTSM-499` answers 404: "No semantic model request with id DTSM-499. The reporting and metrics system holds no semantic model request with that id. Nothing else was looked up and nothing was saved."

## Model registry (system: models)

The model registry: the machine learning models the company has built, each with its owner, their registry entries and evaluation results, their deployment records and monitoring metrics, and the profiles of their training data. Each part an agent reads sits beside these, with its own section below.

### Models

| What | Ids | Notes |
|---|---|---|
| Models | DTM-1 to DTM-4 | DTM-1 Weekly demand forecast; DTM-2 Late delivery risk; DTM-3 Service visit duration; DTM-4 Stock-out risk |

- `get_model` with `DTM-1` gives Weekly demand forecast.
- `get_model` with `DTM-999` answers 404: "No model with id DTM-999. The models are DTM-1 to DTM-4."

### Who decides in the model registry system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_models_authority_rules` gives the rules of who decides, each with the person who holds it. DT-AU-1, nobody decides on their own request, stands for every change and is in the section of the data warehouse.

| Rule | What it says | Who holds it |
|---|---|---|
| DT-AU-41 | A model record: The owner named on the registry entry fills the blank fields of a model record and signs it. (DT-MR-6) | model owner: as the record names |

#### Signing a model record

`sign_model_record` is a change and is given to no agent. The owner on the registry entry signs the model record a request asks for, resting on a saved model record. Where the entry holds no intended use or no limits, the owner sends them in their own words, and they are written on the entry. The entry then carries the day in `record_signed_on`, and the request its decision. Nothing is validated and nothing is deployed.

Each case below needs a saved draft first: the version the answer names is version 1, with the marks the read gives. Every change also answers 404 for a record or a person that is not held, and 409 for a second decision, for a draft version that is not saved and for a draft whose mark does not agree with the records. A refusal changes nothing. The cases stand on any company date; the days are written for the date of this page.

DTRG-7, DTRG-8 and DTRG-9 are entries deployed nowhere, with the evaluations DTEV-10 to DTEV-13. DTRG-7 and DTRG-9 name the training data set DTDS-1, and DTRG-8 names DTDS-6.

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTMD-704 | A whole record. | DTRG-7, with every field on file, owned by EMP-3730. | EMP-3730 signs: "The model record of DTRG-7 is signed in the simulated company." EMP-3729, the machine learning lead, is refused: "By DT-AU-41 it is held by the model owner, Petroc Angwin (EMP-3730)." |
| DTMD-705 | A blank the owner can fill. | DTRG-8, with no limits, owned by EMP-3736. | EMP-3736 signs and sends no limits: refused, "The registry entry DTRG-8 holds no limits. A record with a blank field is not signed (DT-MR-4, DT-MR-6)." With limits, they are written on the entry and the record is signed. An intended use sent as well is refused, for it is on file. |
| DTMD-706 | A blank that words cannot fill. | DTRG-9, with no evaluation on the Eastfield segment, owned by EMP-3736. | EMP-3736 signs: refused, "No evaluation of DTRG-9 on the Eastfield segment is on file. A record with a blank field is not signed (DT-MR-3, DT-MR-6)." |
| DTMD-703 | A record signed before. | DTRG-1, whose record was signed 80 days back. | EMP-3730 signs: refused, "The model record of DTRG-1 was already signed on 11 Sep 2026." |

- A signature on an entry in production is read by the registry gap review. With DTMD-702 signed, DTGP-501 shows a signed model record for DTRG-3. `POST /admin/reset/models` puts the system back.

### Monitoring weeks

A monitoring week holds, for each input a deployed model monitors, the population stability index of the week's values against the training baseline, and the model's measure of performance for the week against its baseline, with the tolerance the model owner set. The brief gives the input drift, the performance and a retrain-or-hold note. The cases are the weeks DTO-101 to DTO-104 of the models DTM-1 to DTM-4. Model Drift Brief works here.

`get_monitoring_week_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_drift_rules` gives the rules.

#### The rules of a model drift brief

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| DT-DF-1 | Input drift: An input has drifted where the population stability index of the week's values against the training baseline is above 0.2. An index of exactly 0.2 has not drifted. | An index of exactly 0.2 has not drifted. |
| DT-DF-2 | Performance: Performance is degraded where the week's measure is worse than the training baseline by more than the tolerance the model owner set. Where the outcomes of the week are not yet on file, performance is not measured. | None. |
| DT-DF-3 | Retrain or hold: The note is retrain to consider where performance is degraded, or where an input has drifted and performance is not measured; it is hold otherwise. | Drift with performance held is a hold; drift with performance not measured is retrain to consider. |

#### Model Drift Brief

Table heading `Draft model drift brief. For the model owner. Not issued.`, columns `| # | Rule | What the monitoring shows | Source | Mark |`, one row for each rule. Marks: `stable`, `drifted`, `held`, `degraded`, `not measured`, `hold`, `retrain to consider`. Proposals, the first that applies: `for the model owner, weigh retraining the model: the brief shows drift or a drop in performance`; `for the model owner, hold, and read the performance when the outcomes of the week are on file`; otherwise `for the model owner, hold: no drop in performance`. Saved with `save_drift_brief` (draft); `list_drift_briefs` lists the drafts. The agent's folder is [data-analytics/agents/model-drift-brief](../data-analytics/agents/model-drift-brief/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTO-101 | Nothing to act on. | DTO-101 of DTM-1; every index below 0.2; the error 9.8 against 9.1, tolerance 5. | No input has drifted and performance held. DT-DF-2 held: "The mean absolute percentage error of the week was 9.80 over 1,240 rows scored, against 9.10 at training (lower is better): 0.70 worse, within the tolerance of 5.00." Proposal: `for the model owner, hold: no drop in performance`. |
| DTO-102 | Drift and a drop in performance. | DTO-102 of DTM-2; carrier 0.31, distance exactly 0.20; the area under the curve 0.71 against 0.80, tolerance 0.05. | DT-DF-1 drifted: "The population stability index of each input against the training baseline: carrier 0.31; distance 0.20; order size 0.09. The input carrier is above 0.20 and has drifted. The input distance, at exactly 0.20, has not drifted." DT-DF-2 degraded: "The area under the curve of the week was 0.71 over 3,820 rows scored, against 0.80 at training (higher is better): 0.09 worse, more than the tolerance of 0.05." DT-DF-3 retrain to consider: "Retrain to consider, as performance is degraded." Proposal: `for the model owner, weigh retraining the model: the brief shows drift or a drop in performance`. |
| DTO-103 | Performance not measured. | DTO-103 of DTM-3; every index below 0.2; no outcomes of the week on file. | DT-DF-2 not measured: "The outcomes of the week are not yet on file, so the mean absolute error in minutes of the week is not measured; the training baseline is 14.00." Proposal: `for the model owner, hold, and read the performance when the outcomes of the week are on file`. |
| DTO-104 | Drift without a drop in performance. | DTO-104 of DTM-4; days of cover 0.26; the area under the curve 0.83 against 0.84, tolerance 0.05. | DT-DF-1 drifted: "The population stability index of each input against the training baseline: days of cover 0.26; supplier lead time 0.08. The input days of cover is above 0.20 and has drifted." DT-DF-3 hold: "Hold, as performance held, although an input has drifted." Proposal: `for the model owner, hold: no drop in performance`. |

- `get_monitoring_week_review` with `DTO-499` answers 404: "No monitoring week with id DTO-499. The model operations system holds no monitoring week with that id. Nothing else was looked up and nothing was saved."

### Model record requests

The model operations system holds a registry entry for each model version (DTRG-1 to DTRG-9), the training data sets (DTDS-1 to DTDS-6), the evaluations by segment (DTEV-1 to DTEV-13), the validations and the deployments. A request is opened when a model record is wanted for a version. The cases are DTMD-701 to DTMD-703. Model Record Draft works here.

`get_model_record_request` gives the whole case in one call, with one measure for each field of the record under `added_by_the_company`. `get_model_record_rules` gives the rules; `list_registry_entries` gives the registry.

#### Model Record Draft

Table heading `Draft model record. For the model owner. Not signed.`, columns `| # | Field | What the registry holds | Source | Mark |`, one row for each field of the record. Marks: `on file`, `blank`. Proposals, the first that applies: `for the model owner, fill each blank field before signing the record`; otherwise `for the model owner, read the record and sign it`. Saved with `save_model_record` (draft); `list_model_records` lists the drafts. The agent's folder is [data-analytics/agents/model-record-draft](../data-analytics/agents/model-record-draft/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTMD-701 | Two blank fields. | DTMD-701 for DTRG-2; DTEV-4 and DTEV-5; no limits. | DT-MR-2 on file: "DTDS-2 Delivered orders with customer details: 412,000 rows from 2 Aug 2024 to 2 Aug 2026, from DTT-11 and DTT-13, owned by Wilhelmina Corrow (EMP-3350)." DT-MR-3.3 blank: "No evaluation of DTRG-2 on the trade segment is on file." DT-MR-4 blank: "The registry entry DTRG-2 holds no limits." Proposal: `for the model owner, fill each blank field before signing the record`. |
| DTMD-702 | A blank intended use. | DTMD-702 for DTRG-3; DTEV-6 and DTEV-7. | DT-MR-1 blank: "The registry entry DTRG-3 holds no intended use." Proposal: `for the model owner, fill each blank field before signing the record`. |
| DTMD-703 | Nothing blank. | DTMD-703 for DTRG-1; DTEV-1 to DTEV-3. | Every field of the record is on file. DT-MR-3.3 on file: "The mean absolute percentage error on the Eastfield segment is 10.20, over 2,100 rows (DTEV-3)." Proposal: `for the model owner, read the record and sign it`. |

- `get_model_record_request` with `DTMD-499` answers 404: "No model record request with id DTMD-499. The model operations system holds no model record request with that id. Nothing else was looked up and nothing was saved."

### Model registry gap reviews

The model operations system holds a registry entry for each model version (DTRG-1 to DTRG-9), the validations (DTVA-1 to DTVA-4) and the deployments (DTDP-1 to DTDP-7) to production, a pilot and staging. A review is opened for one environment. The cases are DTGP-501 to DTGP-503. Model Registry Gap Review works here.

`get_registry_gap_review` gives the whole case in one call, with one measure for each deployed registry entry under `added_by_the_company`. `get_registry_gap_rules` gives the rules; `list_model_deployments` gives the deployments.

#### Model Registry Gap Review

Table heading `Draft registry gap list. For the machine learning lead. Not decided.`, columns `| # | Registry entry | Gaps and what is on file | Source | Mark |`, one row for each deployed registry entry. Marks: `complete`, `gaps`. Proposals, the first that applies: `for the machine learning lead, decide what is done about each entry with gaps`; otherwise `for the machine learning lead, note the review: no entry has a gap`. Saved with `save_registry_gap_list` (draft); `list_registry_gap_lists` lists the drafts. The agent's folder is [data-analytics/agents/model-registry-gap-review](../data-analytics/agents/model-registry-gap-review/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTGP-501 | Gaps in production. | DTGP-501; DTRG-1 to DTRG-4 deployed by DTDP-1 to DTDP-4. | DTRG-1 complete: "In production since 7 Sep 2026 (DTDP-1). No gap. On file: owned by Petroc Angwin (EMP-3730); validated by Gweniver Hendra (EMP-3729) on 6 Sep 2026 (DTVA-1); model record signed on 11 Sep 2026." DTRG-2 gaps: "In production since 17 Aug 2026 (DTDP-2). Gaps: no signed model record (DT-RG-3). On file: owned by Morvoren Keverne (EMP-3736); validated by Gweniver Hendra (EMP-3729) on 12 Aug 2026 (DTVA-2)." DTRG-3 gaps: "In production since 6 Oct 2026 (DTDP-3). Gaps: no validation on file, which production needs (DT-RG-2); no signed model record (DT-RG-3). On file: owned by Petroc Angwin (EMP-3730)." DTRG-4 gaps: "In production since 21 Sep 2026 (DTDP-4). Gaps: no owner (DT-RG-1). On file: validated by Gweniver Hendra (EMP-3729) on 19 Sep 2026 (DTVA-3); model record signed on 21 Sep 2026." Proposal: `for the machine learning lead, decide what is done about each entry with gaps`. |
| DTGP-502 | Nothing missing. | DTGP-502; DTDP-5 and DTDP-6. | No deployed entry has a gap. Proposal: `for the machine learning lead, note the review: no entry has a gap`. |
| DTGP-503 | No validation in staging. | DTGP-503; DTRG-6 deployed by DTDP-7. | No deployed entry has a gap. DTRG-6 complete: "In staging since 18 Nov 2026 (DTDP-7). No gap. On file: owned by Petroc Angwin (EMP-3730); not validated, which staging does not need; model record signed on 10 Nov 2026." Proposal: `for the machine learning lead, note the review: no entry has a gap`. |

- `get_registry_gap_review` with `DTGP-499` answers 404: "No registry gap review with id DTGP-499. The model operations system holds no registry gap review with that id. Nothing else was looked up and nothing was saved."

### Training data datasheet requests

The model operations system holds the training data sets (DTDS-1 to DTDS-6) used by the registry entries, and the data catalogue holds which columns are personal. A request is opened when a datasheet is wanted for a set. The cases are DTDH-601 to DTDH-603. Training Data Datasheet works here.

`get_datasheet_request` gives the whole case in one call, with one measure for each field of the datasheet under `added_by_the_company`. `get_datasheet_rules` gives the rules; `list_training_data_sets` gives the training data sets.

#### Training Data Datasheet

Table heading `Draft training data datasheet. For the data set owner. Not published.`, columns `| # | Field | What the records hold | Source | Mark |`, one row for each field of the datasheet. Marks: `on file`, `blank`, `personal data`, `no personal data`. Proposals, the first that applies: `for the data set owner, fill each blank field before the datasheet is published`; `for the data set owner, confirm with the privacy steward that the permitted uses cover the personal data`; otherwise `for the data set owner, read the datasheet and publish it`. Saved with `save_datasheet` (draft); `list_datasheets` lists the drafts. The agent's folder is [data-analytics/agents/training-data-datasheet](../data-analytics/agents/training-data-datasheet/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTDH-601 | Blanks and personal data. | DTDH-601 for DTDS-2; Email held as personal in DTT-13. | DT-DH-1 blank: "The training data set DTDS-2 holds no permitted uses." DT-DH-4 blank: "The training data set DTDS-2 holds no known gaps, not even none known." DT-DH-5 personal data: "The classification register holds Email of DTT-13 as personal." Proposal: `for the data set owner, fill each blank field before the datasheet is published`. |
| DTDH-602 | A blank collection. | DTDH-602 for DTDS-3. | DT-DH-3 blank: "The training data set DTDS-3 holds no word on how the data was collected." DT-DH-5 no personal data: "The classification register holds no column of the set as personal." Proposal: `for the data set owner, fill each blank field before the datasheet is published`. |
| DTDH-603 | Nothing blank. | DTDH-603 for DTDS-4. | Every field of the datasheet is on file and the set holds no personal data. DT-DH-4 on file: "None known." Proposal: `for the data set owner, read the datasheet and publish it`. |

- `get_datasheet_request` with `DTDH-499` answers 404: "No datasheet request with id DTDH-499. The model operations system holds no datasheet request with that id. Nothing else was looked up and nothing was saved."

## Master data hub (system: masterdata)

The master data hub: the company's master data entities (customers, suppliers and products), each with its steward, their golden records, the candidate match pairs and match rules, and the internal and external reference code lists. Each part an agent reads sits beside these, with its own section below.

### Master data entities

| What | Ids | Notes |
|---|---|---|
| Master data entities | DTE-1 to DTE-3 | DTE-1 Customer; DTE-2 Supplier; DTE-3 Product |

- `get_master_data_entity` with `DTE-1` gives Customer.
- `get_master_data_entity` with `DTE-999` answers 404: "No master data entity with id DTE-999. The master data entities are DTE-1 to DTE-3."

### Who decides in the master data hub system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_masterdata_authority_rules` gives the rules of who decides, each with the person who holds it. DT-AU-1, nobody decides on their own request, stands for every change and is in the section of the data warehouse.

| Rule | What it says | Who holds it |
|---|---|---|
| DT-AU-51 | A match pair: The steward of the master data entity merges a pair of records or keeps it apart. An unclear pair, or a decision against the proposal, needs a reason. (DT-MM-4) | steward of the entity: as the record names |
| DT-AU-52 | A new version of a code list: The owner of a code list takes or holds its new version, and says what each retired code in use becomes. (DT-CL-4) | reference data owner: as the record names |

#### Merging or keeping a pair of records

`decide_match_pair` is a change and is given to no agent. The steward of the entity merges a pair or keeps it apart, resting on a saved match proposal. The survivor of a merge gets its empty fields from the other record, which is marked `merged_into` and not deleted, and each open pair of the same review that named it names the survivor. The decision is in `pair_decisions` of the review.

Each case below needs a saved draft first: the version the answer names is version 1, with the marks the read gives. Every change also answers 404 for a record or a person that is not held, and 409 for a second decision, for a draft version that is not saved and for a draft whose mark does not agree with the records. A refusal changes nothing. The cases stand on any company date; the days are written for the date of this page.

DTMB-304 is a review of customer records that no agent's case reads: DTMP-8 (DTMR-15 and DTMR-16), DTMP-9 (DTMR-16 and DTMR-17) and DTMP-10 (DTMR-18 and DTMR-19). DTMP-8 and DTMP-9 share a record.

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTMP-8 of DTMB-304 | A merge on the limit. | The pair scores exactly 80, a merge is proposed, and DTMR-15 has no phone. | EMP-3732 merges with survivor DTMR-15 and needs no reason: DTMR-16 is merged into DTMR-15, "Phone of DTMR-15 is filled from it. DTMP-9 now names DTMR-15 in its place." The decision keeps the score of 80. |
| DTMP-8 of DTMB-304 | The wrong person. | The same. | EMP-3737 is refused: "By DT-AU-51 it is held by the steward of the entity, Arthek Bosustow (EMP-3732)." |
| DTMP-9 of DTMB-304 | An unclear pair, moved by the first merge. | After DTMP-8 is merged, the pair is DTMR-15 and DTMR-17, and it still scores 60. | EMP-3732 merges with survivor DTMR-15 and gives no reason: refused, "To merge a pair marked unclear needs a reason (DT-MM-3, DT-AU-51)." With a reason it is merged. DTMR-16 as the survivor is refused, for the pair names DTMR-15 in its place. |
| DTMP-10 of DTMB-304 | A decision against the proposal. | The pair scores 10, and a keep is proposed. | EMP-3732 merges and gives no reason: refused, "To merge a pair marked keep proposed needs a reason (DT-MM-3, DT-AU-51)." A keep needs none: "DTMR-18 and DTMR-19 are kept apart." With the last pair decided the review's status is decided. |

- A record merged on one review closes the pairs of other reviews that name it. A merge of DTMP-1 on DTMB-301 with survivor DTMR-1 leaves nothing to decide on the same pair of an arrived review: "DTMR-2 was merged into DTMR-1 on 30 Nov 2026, so DTMP-1-901 holds nothing to decide." A review whose last open pair is closed this way is decided.
- A merge of a pair the agent's cases read changes what they read. `POST /admin/reset/masterdata` puts the system back.

#### Taking or holding a new version of a code list

`decide_code_list_version` is a change and is given to no agent. The owner of a code list takes or holds its new version, resting on a saved code list change list, and says in `replacements` what each retired code in use becomes. The decision is on the review and, as `new_version_decision`, on the list. The version in use stays in use, and no table changes: loading the new version is not done here.

Two code lists have a review that no agent's case reads. DTCL-4, Contact topic codes, has review DTRL-604, the internal codes DTIC-14 to DTIC-16 and the use DTCU-8, the topic of the support cases in DTT-24. DTCL-5, Region codes, has review DTRL-605 and the internal codes DTIC-17 to DTIC-20, which no use holds.

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTRL-604 | A retired code in use. | v3 of DTCL-4 retires OT Other, which 310 rows of DTT-24 hold, and adds GQ General question. | EMP-3737 takes it with no replacement: refused, "What OT becomes is decided before v3 is taken (DT-CL-4)." With OT to OT: refused, "OT is not a code of v3, so OT cannot become it." With OT to GQ: taken, and "v2 stays in use until v3 is loaded". |
| DTRL-605 | A version that only adds. | v2 of DTCL-5 adds C Central and retires nothing. | EMP-3732 takes it with no replacement. EMP-3737 is refused: "By DT-AU-52 it is held by the reference data owner, Arthek Bosustow (EMP-3732)." |

- To hold a version needs a reason, and without one the request answers 422. A version held may be decided again on a later review of the list. A version taken may not: the status of every other open review of the list is then decided, and the message of the change names it. A review that arrives later, such as one from `POST /admin/simulate/code-list-review`, arrives decided.

### Master data match reviews

The master data hub holds the golden records of customers, suppliers and products (DTMR-1 to DTMR-19), the weights of the fields each entity is matched on, and the candidate match pairs (DTMP-1 to DTMP-10). A match review is opened for each entity's pairs. The cases are DTMB-301 to DTMB-303. Master Data Match Review works here.

`get_match_review` gives the whole case in one call, with one measure for each candidate pair under `added_by_the_company`. `get_match_rules` gives the rules; `list_match_pairs` gives the pairs.

#### Master Data Match Review

Table heading `Draft match proposal. For the master data steward. Not decided.`, columns `| # | Pair | What the fields show | Source | Mark |`, one row for each candidate pair. Marks: `merge proposed`, `keep proposed`, `unclear`. Proposals, the first that applies: `for the steward, look at each unclear pair, then merge or keep each pair`; otherwise `for the steward, merge or keep each pair from the proposals`. Saved with `save_match_proposal` (draft); `list_match_proposals` lists the drafts. The agent's folder is [data-analytics/agents/master-data-match-review](../data-analytics/agents/master-data-match-review/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTMB-301 | Merge, unclear and keep. | DTMB-301, customers: DTMP-1 to DTMP-3, DTMR-1 to DTMR-6. | DTMP-1 merge proposed: "DTMR-1 Pellow Garden Supplies Ltd and DTMR-2 Pellow Garden Supplies Limited score 100 of 100: Name, Email, Phone and Postcode agree. At 80 or more a merge is proposed." DTMP-2 unclear: "DTMR-3 Kitto Hardware and DTMR-4 Kitto Hardware score 60 of 100: Name, Phone and Postcode agree; Email (sales@kitto.example; accounts@kitto.example) differs. Between 50 and 80 the steward looks at the pair." DTMP-3 keep proposed: "DTMR-5 Vosper Building and DTMR-6 Vosper Builders score 0 of 100: no field agrees; Name (Vosper Building; Vosper Builders), Email (hello@vosperbuilding.example; office@vosperbuilders.example), Phone (01632 960522; 01632 960577) and Postcode (PL1 4DX; PL4 8NQ) differ. Below 50 the records are proposed to stay apart." Proposal: `for the steward, look at each unclear pair, then merge or keep each pair`. |
| DTMB-302 | The edge and an empty field. | DTMB-302, suppliers: DTMP-4 and DTMP-5, DTMR-7 to DTMR-10. | DTMP-4 merge proposed: "DTMR-7 Harrow Fasteners Ltd and DTMR-8 Harrow Fasteners score 80 of 100: Name and TaxNumber agree; Country (GB; IE) differs; Postcode is empty on one side. A score of exactly 80 proposes a merge." DTMP-5 unclear: "DTMR-9 Lantry Freight and DTMR-10 Lantry Freight Services score 70 of 100: TaxNumber, Country and Postcode agree; Name (Lantry Freight; Lantry Freight Services) differs. Between 50 and 80 the steward looks at the pair." Proposal: `for the steward, look at each unclear pair, then merge or keep each pair`. |
| DTMB-303 | No pair unclear. | DTMB-303, products: DTMP-6 and DTMP-7, DTMR-11 to DTMR-14. | Every pair scores clearly for a merge or for keeping apart. DTMP-7 keep proposed: "DTMR-13 Pallet wrap 500mm and DTMR-14 Pallet wrap 450mm score 20 of 100: Unit and Brand agree; Description (Pallet wrap 500mm; Pallet wrap 450mm) and Gtin (5012345000024; 5012345000031) differ. Below 50 the records are proposed to stay apart." Proposal: `for the steward, merge or keep each pair from the proposals`. |

- `get_match_review` with `DTMB-499` answers 404: "No match review with id DTMB-499. The master data hub holds no match review with that id. Nothing else was looked up and nothing was saved."

### Reference code list reviews

The master data hub holds external code lists (DTCL-1 to DTCL-5), each with its version in use and a new version, the internal code list (DTIC-1 to DTIC-20) that maps the company's codes to them, and where each internal code is held (DTCU-1 to DTCU-8). A review is opened when a new version arrives. The cases are DTRL-601 to DTRL-603. Reference Code List Change Review works here.

`get_code_list_review` gives the whole case in one call, with one measure for each changed code under `added_by_the_company`. `get_code_list_rules` gives the rules; `list_code_lists` gives the code lists.

#### Reference Code List Change Review

Table heading `Draft code list change list. For the reference data owner. Not decided.`, columns `| # | Code | What changes and who uses it | Source | Mark |`, one row for each changed code. Marks: `added`, `renamed`, `retired`, `retired in use`. Proposals, the first that applies: `for the reference data owner, decide what each retired code still in use becomes before the new version is taken`; otherwise `for the reference data owner, take or hold the new version from the changes listed`. Saved with `save_code_change_list` (draft); `list_code_change_lists` lists the drafts. The agent's folder is [data-analytics/agents/reference-code-list-change-review](../data-analytics/agents/reference-code-list-change-review/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTRL-601 | A retired code in use. | DTRL-601 for DTCL-1, v3 to v4; DTCU-1 to DTCU-3 and DTCU-7. | NA retired in use: "NA No access is in v3 and not in v4. The internal code "no access" maps to it: 212 rows of DTT-19 Outcome hold "no access". Tables that use it: DTT-19 and DTT-20; dashboards: DTB-3 and DTB-6." PO renamed: "PO is "Parts ordered" in v3 and "Awaiting parts" in v4. The internal code "parts ordered" maps to it: 640 rows of DTT-19 Outcome hold "parts ordered". Tables that use it: DTT-19 and DTT-20; dashboards: DTB-3 and DTB-6." CA added: "CA Cancelled by customer is new in v4. No internal code maps to it." Proposal: `for the reference data owner, decide what each retired code still in use becomes before the new version is taken`. |
| DTRL-602 | Only an addition. | DTRL-602 for DTCL-2, v1 to v2. | No retired code is still in use. PB added: "PB Public body is new in v2. No internal code maps to it." Proposal: `for the reference data owner, take or hold the new version from the changes listed`. |
| DTRL-603 | A retired code not in use. | DTRL-603 for DTCL-3, v5 to v6; DTCU-6. | No retired code is still in use. SU retired: "SU Suspense is in v5 and not in v6. The internal code "suspense" maps to it, and no table holds it." EX renamed: "EX is "Expense" in v5 and "Operating expense" in v6. The internal code "expense" maps to it: 48,210 rows of DTT-15 AccountCode hold "expense". Tables that use it: DTT-15 and DTT-16; dashboards: DTB-4." Proposal: `for the reference data owner, take or hold the new version from the changes listed`. |

- `get_code_list_review` with `DTRL-499` answers 404: "No code list review with id DTRL-499. The master data hub holds no code list review with that id. Nothing else was looked up and nothing was saved."
