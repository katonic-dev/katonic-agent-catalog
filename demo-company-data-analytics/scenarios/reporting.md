## Reporting and metrics (system: reporting)

The reporting and metrics system: the dashboards and reports of the company with their owners and view logs, the semantic model and the metric definitions, the metric time series, and the analytics request queue. Each part an agent reads sits beside these, with its own section below.

### Dashboards

| What | Ids | Notes |
|---|---|---|
| Dashboards | DTB-1 to DTB-4 | DTB-1 Daily orders; DTB-2 Stock cover; DTB-3 Service visit performance; DTB-4 Month-end close |

- `get_dashboard` with `DTB-1` gives Daily orders.
- `get_dashboard` with `DTB-999` answers 404: "No dashboard with id DTB-999. The dashboards are DTB-1 to DTB-4."
