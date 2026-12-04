## Master data hub (system: masterdata)

The master data hub: the company's master data entities (customers, suppliers and products), each with its steward, their golden records, the candidate match pairs and match rules, and the internal and external reference code lists. Each part an agent reads sits beside these, with its own section below.

### Master data entities

| What | Ids | Notes |
|---|---|---|
| Master data entities | DTE-1 to DTE-3 | DTE-1 Customer; DTE-2 Supplier; DTE-3 Product |

- `get_master_data_entity` with `DTE-1` gives Customer.
- `get_master_data_entity` with `DTE-999` answers 404: "No master data entity with id DTE-999. The master data entities are DTE-1 to DTE-3."
