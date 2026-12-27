### Who decides in the pipelines and data quality system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_pipelines_authority_rules` gives the rules of who decides, each with the person who holds it. DT-AU-1, nobody decides on their own request, stands for every change and is in the section of the data warehouse.

| Rule | What it says | Who holds it |
|---|---|---|
| DT-AU-21 | A schema change: The data governance lead approves a schema change or sends it back. An asset that breaks with no owner on file has one named before the change is approved. (DT-SI-3) | data governance lead: Sidony Polwhele (EMP-3723) |
| DT-AU-22 | A change notice: The person who proposed the change sends its notice. A notice goes out 7 days or more before the change takes effect, exactly 7 included. (DT-CN-4) | change owner: as the record names |
| DT-AU-23 | A proposed quality check: The data owner of the table approves, changes or declines a check proposed for a column. A limit looser than the one proposed, or set where the history is unsettled, needs a reason. (DT-QR-2, DT-QR-4) | data owner: as the record names |
| DT-AU-24 | Closing a quality incident: The owner of the pipeline the monitor watches closes a quality incident, once the monitor's latest reading is within its limit. Where the cause is not on file, the owner gives it. (DT-QI-1, DT-QI-2) | pipeline owner: as the record names |

#### Four changes

Each change names the saved draft it rests on (`draft_version`), and is refused with 409 when that draft is not saved, or when a mark in it differs from what the records show. An unknown record or person answers 404, a body out of form 422, and a decision made already 409. A refusal gives the reason and changes nothing. `POST /admin/reset/pipelines` gives the start back.

| Operation | What it does | What it does not do |
|---|---|---|
| `decide_schema_change` | Approves a schema change, or sends it back with a reason. An approval opens the change notice (from DTCN-791) with the time it was approved, the day it takes effect, the way to migrate where one is given, and an owner for each asset that breaks and has none on file. Where nothing breaks, no notice is opened. | The table is not altered and no one is told. An owner named here is kept on the notice, and the dashboard's own record still has none. |
| `send_change_notice` | Records the notice as sent, with one row for each asset that breaks and the owner who is told. The sender gives what the notice lacks: a way to migrate, an owner, or a later day. A way to migrate given here is in the decision, and the review says that the change owner wrote it when the notice was sent. | No message leaves and the change is not applied. |
| `decide_check_proposal` | Approves a proposed check, changes its limit, or declines it with a reason. An approved or changed check is a monitor (from DTN-91). Once each check of the profile that needs a decision has one, the profile is decided; a check switched on from another profile of the table needs none. | No pipeline runs, so the monitor has no reading. |
| `close_quality_incident` | Closes a quality incident with its cause and what was done. A scorecard counts open incidents only. | The data is unchanged and no pipeline is rerun. |

#### The records the changes are tried on

The records are the schema changes DTS-608 to DTS-613, the notices DTCN-704 to DTCN-706, the column profiles DTQ-505 and DTQ-506, the monitors DTN-6 and DTN-7 and the incidents DTI-406 and DTI-407. No agent's case uses them. The draft of the record is saved first, with the marks its review gives. A day is counted from the company date, so every answer stands on any date.

| Case | What is in the records | Who sends what | Right answer |
|---|---|---|---|
| DTS-608 | Channel of DTT-14 sales.DailyRevenue is renamed. DTB-5 breaks and has an owner; DTB-1 and DTB-8 are unaffected. | Sidony Polwhele (EMP-3723) approves it, to take effect on 7 Dec 2026, exactly 7 days ahead. | Approved. The notice DTCN-791 is opened for Hollis Bodinnar (EMP-3724). |
| DTS-608 | The same. | EMP-3723 approves it, to take effect on 6 Dec 2026. | 409: "6 Dec 2026 is 6 days ahead, and a notice goes out 7 days or more before the change takes effect (DT-AU-22)." |
| DTS-609 | FirstTimeFixRate of DTT-20 service.VisitPerformance is renamed. DTB-3 breaks, and DTB-6 breaks with no owner on file. | EMP-3723 approves it with no owner named; then with Severin Hallam (EMP-3054) named for DTB-6. | 409, with the sentence on DTB-6 and "An owner is named for DTB-6 first (DT-SI-3)."; then approved. |
| DTS-610 | Department of DTT-22 people.Headcount is renamed. Nothing breaks; DTB-11 reads another column. EMP-3723 proposed it. | EMP-3723 approves it; then her line manager, Ezra Penhallow (EMP-3720). | 409, nobody decides on their own request (DT-AU-1); then approved, with no notice. |
| DTCN-704 | The notice of DTS-611, approved. DTB-2 must migrate, the way is on file, and it takes effect in exactly 7 days. | Melyn Chynoweth (EMP-3727), who proposed the change. | Sent to Fergus Wainhouse (EMP-3033). |
| DTCN-704 | The same. | EMP-3723, who approved the change. | 409, the change owner is Melyn Chynoweth (DT-AU-22). |
| DTCN-705 | The notice of DTS-612. DTB-5 and DTB-8 must migrate, and no way to migrate is on file. | Hollis Bodinnar (EMP-3724); then with `migration`. | 409: "It is not sent until one is written (DT-CN-3)."; then sent to Wilhelmina Corrow (EMP-3350) for both. |
| DTCN-706 | The notice of DTS-613. DTB-6 breaks with no owner on file, and it takes effect in 6 days. | Kenwyn Treloyhan (EMP-3726); then with an owner for DTB-6; then with a day 7 days ahead too. | 409, an owner is named first (DT-CN-2); 409, 6 days ahead (DT-AU-22); then sent for DTB-3 and DTB-6. |
| DTQ-505, ContactPhone | A profile of DTT-25 support.CallbackRequests. The check proposed is at most 3.0% empty. | Imogen Hartree (EMP-3043), the data owner, approves it. | The monitor DTN-91 is on, at most 3.0%, and the review says `already checked`. |
| DTQ-505, ContactPhone | The same. | EMP-3043 changes the limit to 5.0 with no reason, or to 2.0. | 409, 5.0% is looser than 3.0% and needs a reason (DT-AU-23); 2.0 is taken. |
| DTQ-505, RequestedDate | The history is unsettled: 6.2% empty on the highest day. | EMP-3043 approves it; then changes the limit to 4.0 with a reason. | 409, no threshold is proposed (DT-QR-4); then the monitor is on, at most 4.0%. |
| DTQ-505, CallbackId | The check proposed is that the values are unique. | Cubert Trewartha (EMP-3737), the table's steward, approves it. | 409, the data owner is Imogen Hartree (DT-AU-23). |
| DTQ-506, CaseId | A profile of DTT-24 support.CaseContacts with 13 days of history. | EMP-3043 approves it. | 409, fewer than the 14 days a threshold needs (DT-QR-4). |
| DTQ-506, Phone | DTN-5 checks the column. | EMP-3043 approves it. | 409, already checked by DTN-5 (DT-QR-1). |
| DTI-406 | From DTN-6. The latest reading is 1.0%, exactly the limit, and the cause is not on file. | EMP-3727, the pipeline's owner, closes it with no cause; then with one. | 409, the owner gives the cause (DT-QI-2); then closed. |
| DTI-406 | The same. | EMP-3726 closes it. | 409, the pipeline's owner is Melyn Chynoweth (DT-AU-24). |
| DTI-407 | From DTN-7. The latest reading is 2.1%, and the limit is 2.0%. | EMP-3726, the pipeline's owner, closes it with a cause. | 409, with the reading: an incident is closed once the latest reading is within the limit (DT-AU-24). |

- DTS-608 goes from proposed to sent: the impact report, the approval, the draft of DTCN-791, and the sending by Hollis Bodinnar with a way to migrate. DTS-608 then reads "approved, notice sent".
- The changes DTS-605 to DTS-607 are approved in the records, so `decide_schema_change` answers 409 for each and names its notice.
- The owners are told of one change once. A second notice of the same change, such as one from `POST /admin/simulate/change-notice`, is closed when the first is sent, and its sending is refused. Its status is "closed, the owners are told by DTCN-701", and one that arrives later has the same status.
- A decision on a record an agent works on changes what that agent reads. A check approved on DTQ-501 is a monitor of DTT-11 and shows in the review of the data product DTPS-301. Reset the system before the agents' cases are run.
