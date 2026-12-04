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
