## Operations (system: operations)

The monitoring and backup system holds what is monitored on each configuration item and the maintenance windows with their next dates. Each part an agent reads sits beside these, with its own section below.

### Monitoring and the maintenance windows

| What | Ids | Notes |
|---|---|---|
| Monitored items | the configuration items of the service desk system | 18 items, each with what it is watched for |
| Maintenance windows | MW-1 to MW-4 | MW-1 Weekly infrastructure window, 02:00 to 06:00; MW-2 Monthly ERP and warehouse window, 01:00 to 05:00; MW-3 Monthly plant floor window, while the lines are stopped, 22:00 to 04:00 the next day; MW-4 Daily end-user devices window, 12:00 to 13:30 and 18:00 to 22:00 |

- `get_maintenance_window` with `MW-1` gives the weekly infrastructure window and its next four dates.
- `get_maintenance_window` with `MW-9` answers 404: "No maintenance window with id MW-9. The windows are MW-1 to MW-4."
