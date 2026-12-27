### Who decides in the operations system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_operations_authority_rules` gives the rules of who decides, each with the person who holds it. IT-AU-1, nobody decides on their own request, stands for every change and is on the page of the identity system.

| Rule | What it says | Who holds it |
|---|---|---|
| IT-AU-41 | A ticket from an alert: The infrastructure lead opens the incident ticket a group of alerts calls for. (ITP-22) | infrastructure lead: Hal Kernick (EMP-3603) |

#### The ticket of a group of alerts is opened

`open_alert_ticket` opens the incident ticket that `get_alert_report_review` suggests for a group of alerts, named by its first alert. It rests on a saved alert digest, by its version. The caller gives the impact and the urgency, and the priority matrix gives the priority. The ticket is opened at 08:00 on the company date, or at the end of the report's period where that is later, as the company has no clock. ALR-8507 is the night that ended 6 days before the company date, and no agent's test uses it. Every case stands on any company date. After a change, `POST /admin/reset/operations` takes the ticket out.

| Case | What is in the records | The call | Right answer |
|---|---|---|---|
| ALR-8507, ALM-9320 | Critical, on CI-2015 Field service app back end from 03:12 to 03:15: ticket suggested. | EMP-3603, impact `a team or a site`, urgency `work is slowed` | Applied. A P3 incident for SDG-6, held on the report under `tickets_opened`. |
| ALR-8507, ALM-9320 | The ticket is open. | The same call again | 409, with the ticket named. The review goes on marking the group ticket suggested, as it looks for incidents open before the alert began. |
| ALR-8507, ALM-9321 | A warning on CI-2017 Sign-in service from 04:20 to 04:49, 29 minutes: no ticket. | EMP-3603 | 409, with the sentence of the review: "fewer than 30: no ticket is called for." |
| ALR-8506, ALM-9317 | CI-2011 File server, Northgate has the open incident SDT-4601: add to the incident. | EMP-3603 | 409, with SDT-4601 named. |
| ALR-8507, ALM-9320 | Ticket suggested. | EMP-3604 | 409: "By IT-AU-41 it is held by the infrastructure lead, Hal Kernick (EMP-3603)." |
