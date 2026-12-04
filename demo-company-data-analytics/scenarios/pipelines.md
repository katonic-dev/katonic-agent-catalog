## Pipelines and data quality (system: pipelines)

The pipelines and data quality system: the pipelines that load and transform the company's data, each with its schedule and owner, their run logs, the transformation code with its tests and pull requests, the schema changes, and the quality checks, monitor alerts and incidents. Each part an agent reads sits beside these, with its own section below.

### Pipelines

| What | Ids | Notes |
|---|---|---|
| Pipelines | DTP-1 to DTP-8 | DTP-1 Order lines load; DTP-2 Ledger load; DTP-3 Stock movements load; DTP-4 Service visits load; DTP-5 Customer records load; DTP-6 Supplier records load; DTP-7 Forecast features build; DTP-8 Price list load |

- `get_pipeline` with `DTP-1` gives Order lines load.
- `get_pipeline` with `DTP-999` answers 404: "No pipeline with id DTP-999. The pipelines are DTP-1 to DTP-8."
