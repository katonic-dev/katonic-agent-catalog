| cmms | /cmms | Maintenance management: assets with their criticality and isolation points, spare parts, permits to work and maintenance work orders | 0 |

Things to know

- One read gives each whole job pack, `get_job_pack`; `get_maintenance_work_order` (the MCP read) gives the work order as held.
- Exactly the quantity needed of a spare part is in stock; a permit must be issued and valid on the planned day; the day 90 days before a work order counts in its history. The job pack and the request review read the maintenance work orders (MWO); the history of corrective work orders (MWH) is read by the repeat failure review.
- Arrival: `maintenance-work-order-raised` (MWO-5170 onwards), from two rotating templates.
- Maintenance requests MNR-5401 to MNR-5406 are reviewed by `get_request_review`: the asset, the details, open work orders and requests on the same asset as possible duplicates, the maintenance work orders of the year before and the proposed priority (MX-1 to MX-6).
- Arrival: `maintenance-request-raised` (MNR-5470 onwards), from two rotating templates.
- A maintenance report scope PMR-8201 to PMR-8203 is read by `get_pm_compliance`: for the seven days before the company date, each line's tasks due and done on time against 80 per cent, with its backlog, and each overdue task on an asset of criticality A (PM-1 to PM-5).
- A reliability review scope RFR-8601 to RFR-8603 is read by `get_repeat_failure_review`: the corrective work orders of the 12 months up to the company date by asset and failure code, three failures making a repeat, each with the days between them, the downtime and the cost; a work order with no failure code cannot be told (RF-1 to RF-5).
- A finished maintenance job MJD-8701 to MJD-8704 is debriefed in two reads: `get_debrief_question` gives the technician's notes line by line with the failure code list and the lines of the notes as closed lists, and `get_job_debrief_check` measures an answer, the code and the follow-up line picked with the words they rest on, and sets the parts issued against the parts planned and the labour booked against the estimate (MD-1 to MD-5).
- Arrival: `maintenance-job-finished` (MJD-8770 onwards), from two rotating templates.
- `issue_permit_to_work` issues a requested permit in the name of the safety manager, `schedule_work_order` plans a work order and names its technician, and `decide_maintenance_request` accepts or declines a request, both in the name of the maintenance planner. An accepted request raises a work order from MWO-5201 with one requested permit from PTW-5311 for each hazard. `list_permits_to_work` lists the permits.
- Arrival: `permit-requested` (PTW-5370 onwards), for the first open work order that lacks a permit; when there is none, a work order arrives with it.
- `get_cmms_decision_rules` gives the rules a change by a named member of staff is held to: who may decide, that a decision is recorded once, and the conditions of each decision (DR-1, DR-2, DR-3, DR-9, DR-10, DR-11).
