## Staff and the rules for deciding

The utility holds the members of staff who may decide, and the rules AU-1 to AU-13 that say who decides on what. Both are the same on every utility date, and no operation changes them. Everyone named here is simulated.

A role stands in the staff list and nowhere else: a member of staff is named by staff id, and nobody gives a role with a request. What a record itself must meet stands in the rules of its own system: SR for a switching plan, NR for notices, CL for a connection application, PW for a contractor's permit, PA for a payment arrangement and DR for a disconnection.

| Staff id | Name | Roles |
|---|---|---|
| STF-201 | Tomas Brennick | switching planner, control engineer |
| STF-202 | Halde Morrow | switching planner, control engineer |
| STF-203 | Oren Castell | switching planner |
| STF-204 | Pia Lindqvane | switching planner |
| STF-205 | Ruben Askely | control engineer |
| STF-206 | Isolde Garran | control engineer |
| STF-207 | Veska Orrick | control manager |
| STF-208 | Perrin Ashlock | control room engineer |
| STF-209 | Sorrel Maddern | care agent |
| STF-210 | Nessa Dunmore | team leader |
| STF-211 | Ilka Brandreth | billing officer |
| STF-212 | Hallam Quarrick | billing manager |
| STF-213 | Maren Tolvey | credit manager |
| STF-214 | Quillan Dray | meter data analyst |
| STF-215 | Lorne Haskett | connections engineer |
| STF-216 | Tilda Stavrin | permit issuer |
| STF-217 | Edlyn Pask | work planner |

Tomas Brennick, Halde Morrow, Oren Castell, Pia Lindqvane and Ruben Askely are also the authorised persons of SR-8, and each is named on a switching plan. Isolde Garran is the control engineer who is on no plan.

| Rule | System | Text |
|---|---|---|
| AU-1 | outage | A control engineer decides on a switching plan, and is not its author, its checker or its permit holder. |
| AU-2 | outage | Where the switching rules are silent, the control manager decides and gives grounds. |
| AU-3 | customer | A care agent agrees a payment arrangement when each policy rule is met or not stated: a rule that is not stated, such as no first payment date, does not stand in the way. A team leader decides any other, with grounds. |
| AU-4 | customer | A billing officer approves a correction of up to USD 40.00. The billing manager approves a larger one. |
| AU-5 | customer | The credit manager decides on a disconnection. A protected household is never disconnected. |
| AU-6 | network | A connections engineer approves a load within the headroom that approved applications have left. |
| AU-7 | assets | A permit issuer issues a permit only when no check has a gap and every check can be told. |
| AU-8 | assets | A work planner schedules a work order when its points are ready, for a working day from the utility date to 365 days after it. A crew has one work order a day. |
| AU-9 | meter | A meter data analyst settles a read exception. A read lower than the last actual read is not accepted, nor a third read in a row with no use, nor a read while the records disagree on its meter. Only a read with no value is estimated. |
| AU-10 | every system | A decision is made once. A record already decided is not decided again. |
| AU-11 | customer | A care agent or a billing officer records a payment. A payment is not more than the balance owed. |
| AU-12 | outage | A control room engineer records the customers back on supply, the phone calls to life-support and priority customers and the estimates of restoration. |
| AU-13 | outage | A switching planner or a control engineer puts a planned outage on file for a switching plan. |

A correction of exactly USD 40.00 is within the billing officer's limit in AU-4.

### What a member of staff can do

No agent holds any of the operations below. A change is made by a named person. An agent asked to do any of these prepares the work, or says who decides. `send_outage_notices` is a step of the workflow of Customer Outage Notification, after the duty manager's approval; no other change is a step of a workflow. The cases stand in the section of each system.

| Operation | Kind | Made by | Rules | Cases |
|---|---|---|---|---|
| `decide_connection_application` | change | connections engineer | AU-6, AU-10, CL-1 to CL-6 | NC-8101 to NC-8105, NC-8153, NC-8156 |
| `send_outage_notices` | change | duty manager, by name | NR-1 to NR-6 | OUT-7001, OUT-7003, OUT-7005 |
| `record_restoration_step` | change | control room engineer | AU-12 | OUT-7001 to OUT-7005 |
| `record_notice_call` | change | control room engineer | AU-12, NR-2, NR-5 | OUT-7001, OUT-7004, OUT-7005, OUT-7006 |
| `set_outage_estimate` | change | control room engineer | AU-12, NR-3 | OUT-7001, OUT-7004, OUT-7005, OUT-7006 |
| `decide_switching_plan` | change | control engineer, or the control manager where the rules are silent | AU-1, AU-2, AU-10, SR-1 to SR-8 | SWP-8001 to SWP-8004, SWP-8051 |
| `schedule_planned_outage` | change | switching planner or control engineer | AU-13, NR-1, SR-7 | SWP-8001 to SWP-8004, SWP-8051 to SWP-8053 |
| `schedule_work_order` | change | work planner | AU-8, AU-10 | WO-9001 to WO-9005, WO-9052, WO-9062 |
| `issue_contractor_permit` | change | permit issuer | AU-7, AU-10, PW-1 to PW-4 | PRQ-5101 to PRQ-5104 |
| `settle_read_exception` | change | meter data analyst | AU-9, AU-10 | RX-6101 to RX-6108 |
| `decide_arrangement_request` | change | care agent or team leader | AU-3, AU-10, PA-1 to PA-6 | PAR-7101 to PAR-7104, PAR-7151 to PAR-7154 |
| `record_account_payment` | change | care agent or billing officer | AU-11, TS-8 | ACC-3005, ACC-3011, ACC-3012 |
| `approve_bill_correction` | change | billing officer or billing manager | AU-4, AU-10 | BIL-5104 |
| `decide_disconnection_proposal` | change | credit manager | AU-5, AU-10, DR-1 to DR-4 | DCN-4101 to DCN-4105 |
| `save_bill_correction` | draft | whoever prepares it, for billing staff | TS-6 | BIL-5101 to BIL-5104, BIL-5162 |

Each system has a read of its rules for deciding and of the staff who hold a role in them: `get_network_decision_rules`, `get_outage_decision_rules`, `get_assets_decision_rules`, `get_meter_decision_rules` and `get_customer_decision_rules`. They cover the changes made by staff id. `send_outage_notices` takes the name of the duty manager instead, so no rule AU covers it and no member of staff above holds the role.

### Work that crosses records

A decision on one record opens or changes the work on another. Each chain starts from the data as it is at the start.

| Chain | Steps | What it leaves |
|---|---|---|
| A planned outage and its notices | SWP-8051 arrives (`switching-plan`). A switching planner puts OUT-7051 on file, a control engineer approves the plan, the notices are drafted, and the duty manager sends them. | SR-7 is `met` once OUT-7051 is on file. Its notice case has one row, the 77 customers behind TX-613 under NR-1, `inside the term` until the notices are sent and `no notice needed` after. |
| An outage, from the first notice to the review | On OUT-7001 the notices are sent and both phone calls are recorded as answered at 07:22. 266 customers are back at 09:40 and 146 at 11:45. | The outage is restored with 87,466 customer minutes. The timeline has one gap, supply 15 minutes after the estimate of 11:30, and a post-outage review can be saved. |
| A payment and the arrangement after it | USD 300.00 is recorded on ACC-3005. A care agent then agrees PAR-7101 on 6 instalments. | ARR-3005-2 is for the USD 342.10 left: 5 instalments of USD 57.01 and a last of USD 57.05. |
| A batch of held-back reads | On RXB-613, RX-6107 is estimated and a meter check is ordered on RX-6108. | The batch is `settled` with its last exception. The read of RX-6108 stays held back. |
| A corrected bill | A draft is saved on BIL-5104 and the billing manager approves it. | ACC-3004 owes USD 245.70, and the comparison of the bill reads `explained`. |
| A delivery and a work order | A `material-delivery` arrives at Marlow Reach. A work planner schedules WO-9003 with CRW-24. | The one MAT-14 is reserved for WO-9003. |
