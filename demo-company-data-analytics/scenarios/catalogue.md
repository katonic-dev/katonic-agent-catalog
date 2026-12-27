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
