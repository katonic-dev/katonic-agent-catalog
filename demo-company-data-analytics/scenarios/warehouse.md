## Data warehouse (system: warehouse)

The data warehouse: the compute pools that run the company's queries, each with its size and owner, the query history and the billing by team and workload, the grants on data sets and the access requests, and the profiles of tables and sources. Each part an agent reads sits beside these, with its own section below.

### Compute pools

| What | Ids | Notes |
|---|---|---|
| Compute pools | DTW-1 to DTW-3 | DTW-1 Reporting pool; DTW-2 Loading pool; DTW-3 Data science pool |

- `get_compute_pool` with `DTW-1` gives Reporting pool.
- `get_compute_pool` with `DTW-999` answers 404: "No compute pool with id DTW-999. The compute pools are DTW-1 to DTW-3."
