# Note for README.md: who decides in the service desk system

Things to know

- `get_servicedesk_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each. A holder who depends on the record, such as the technician who holds a ticket, is named by the refusal of the change.
- `decide_change_request` (change) approves a change request or sends it back, on a saved change risk check that agrees with the records. An approval needs every change rule and every quality rule met, the approval itself apart. CHG-7011 to CHG-7013 wait only for it.
- `close_ticket` (change) closes a resolved ticket with a saved resolution note whose words stand in the work notes and whose confirmation is the person's own, and `reopen_ticket` (change) opens it again up to 14 days after. SDT-4616 to SDT-4619 are for these. `close_ticket` rests on the note, which an agent saves as a draft. `reopen_ticket` takes a reason and no draft. Neither is given to an agent.
