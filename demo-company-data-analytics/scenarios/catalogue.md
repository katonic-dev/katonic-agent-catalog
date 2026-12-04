## Data catalogue (system: catalogue)

The data catalogue: the company's data domains and who owns each, the tables and columns of the warehouse with their owners, classifications and certification, the lineage from source to report, and the data policies, standards and glossary. Each part an agent reads sits beside these, with its own section below.

### Data domains

| What | Ids | Notes |
|---|---|---|
| Data domains | DTD-1 to DTD-6 | DTD-1 Sales; DTD-2 Finance; DTD-3 Operations; DTD-4 Customer service; DTD-5 Field service; DTD-6 People |

- `get_data_domain` with `DTD-1` gives Sales.
- `get_data_domain` with `DTD-999` answers 404: "No data domain with id DTD-999. The data domains are DTD-1 to DTD-6."
