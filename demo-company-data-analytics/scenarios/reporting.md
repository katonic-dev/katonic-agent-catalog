## Reporting and metrics (system: reporting)

The reporting and metrics system: the dashboards and reports of the company with their owners and view logs, the semantic model and the metric definitions, the metric time series, and the analytics request queue. Each part an agent reads sits beside these, with its own section below.

### Dashboards

| What | Ids | Notes |
|---|---|---|
| Dashboards | DTB-1 to DTB-11 | The inventory of BI assets, each with its owner and the tables it reads. DTB-1 Daily orders; DTB-2 Stock cover; DTB-3 Service visit performance; DTB-4 Month-end close; DTB-5 Regional sales against target; DTB-6 Technician league table, which has no owner on file; DTB-7 Site stock board; DTB-8 Quarterly target tracker; DTB-9 Legacy customer segment report; DTB-10 Campaign response tracker, which has no owner on file; DTB-11 Headcount by grade trial |

- `get_dashboard` with `DTB-1` gives Daily orders.
- `get_dashboard` with `DTB-999` answers 404: "No dashboard with id DTB-999. The reporting and metrics system holds no dashboard with that id."
