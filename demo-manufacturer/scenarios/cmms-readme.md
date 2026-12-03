| cmms | /cmms | Maintenance management: assets with their criticality and isolation points, spare parts, permits to work and maintenance work orders | 0 |

Things to know

- One read gives each whole job pack, `get_job_pack`; `get_maintenance_work_order` (the MCP read) gives the work order as held.
- Exactly the quantity needed of a spare part is in stock; a permit must be issued and valid on the planned day; the day 90 days before a work order counts in its history.
- Arrival: `maintenance-work-order-raised` (MWO-5170 onwards), from two rotating templates.
