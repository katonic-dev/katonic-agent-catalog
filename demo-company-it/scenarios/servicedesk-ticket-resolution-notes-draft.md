### Resolved tickets with their notes to write

A technician keeps work notes on a ticket while working it. When the ticket is resolved, its resolution note says the cause, the fix and whether the person confirmed it works. The cases are SDT-4611 to SDT-4615, resolved at 09:30 on the company date with no resolution note yet; every time is laid back on the ticket's own clock. They hold no configuration item and are in no queue scan, so no other part counts them. Ticket Resolution Notes Draft works here: a model picks the note that says each part, and the system measures the picks.

`get_resolution_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_resolution_question` gives the ticket's own words and its work notes by number, and names no person; `get_resolution_review` takes the model's answer as JSON text and measures it. `get_resolution_rules` gives the rules and the targets. A ticket that is not resolved with its note to write answers 409 on both reads. The right answers below are the picks a right model gives.

#### The resolution rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| IT-RS-1 | Cause: The resolution note says what the cause was, from the work notes. Where no note says it, the technician writes it or says it is not known. | None. |
| IT-RS-2 | Fix: The resolution note says what fixed it, from the work notes. | None. |
| IT-RS-3 | Confirmed: A ticket is closed only once the person who raised it confirms it works, and a work note says so. (ITP-18) | A test the technician ran alone is not the person's confirmation. |
| IT-RS-4 | Within target: The ticket was resolved within the resolution target of its priority, on its clock. (ITP-18) | The time to resolve counts every hour for P1 and P2 and working hours for P3 and P4; resolved exactly on the target is met. |

#### Ticket Resolution Notes Draft

Table heading `Draft resolution note. For the technician who holds the ticket. Not written on the ticket.`, columns `| # | Rule | What the records show | Source | Mark |`, one row for each rule. Marks: `proposed`, `check the words`, `not a choice`, `none fits`, `met`, `missed`. Proposals, the first that applies: `for the technician who holds the ticket, a pick is missing or not one of the notes: write the note by hand`; `for the technician who holds the ticket, check the words a pick rests on, then the resolution note`; `for the technician who holds the ticket, a part is not in the work notes: write it, or ask the person, before the ticket is closed`; `for the service desk lead, the ticket was resolved past its target: note the reason`; otherwise `for the technician who holds the ticket, check the resolution note and close the ticket`. Saved with `save_resolution_note` (draft); `list_resolution_notes` lists the drafts. The agent's folder is [it/agents/ticket-resolution-notes-draft](../it/agents/ticket-resolution-notes-draft/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| SDT-4611 | Every part in a note, within target. | SDT-4611, P3, resolved after 7 working hours: N1 the device certificate has expired; N2 renewed it; N3 the person confirmed the client connects. | The cause, the fix and the person's confirmation are each in a work note, and the ticket was resolved within its target. IT-RS-1 proposed: "N1 of 27 Nov 2026 at 12:50: "The client says the device certificate has expired"." Proposal: `for the technician who holds the ticket, check the resolution note and close the ticket`. |
| SDT-4612 | No confirmation from the person. | SDT-4612: N2 a torn label in the rear tray, taken out; N3 the technician printed ten test pages. No note says the person confirmed. | IT-RS-3 none fits: "The answer says that none of the 3 work notes says the confirmation." To settle first: IT-RS-3. Proposal: `for the technician who holds the ticket, a part is not in the work notes: write it, or ask the person, before the ticket is closed`. |
| SDT-4613 | A note that says neither, passed over. | SDT-4613, P4: N1 asked for a screenshot; N2 the mailbox over its size limit; N3 old items archived; N4 the person confirmed. | The cause, the fix and the person's confirmation are each in a work note, and the ticket was resolved within its target. IT-RS-4 met: "SDT-4613 was resolved after 15 working hours, within the resolution target of 5 working days for P4." Proposal: `for the technician who holds the ticket, check the resolution note and close the ticket`. |
| SDT-4614 | Resolved past its target. | SDT-4614, P3, resolved after 40 working hours: N1 a new fan ordered; N2 the fan had failed, the new fan fitted; N3 the person confirmed. | IT-RS-4 missed: "SDT-4614 was resolved after 40 working hours, 10 working hours past the resolution target of 3 working days for P3." Proposal: `for the service desk lead, the ticket was resolved past its target: note the reason`. |
| SDT-4615 | No note says the cause. | SDT-4615, P2: N1 nothing in the report server's logs; N2 the report service restarted; N3 the person confirmed. | IT-RS-1 none fits: "The answer says that none of the 3 work notes says the cause." To settle first: IT-RS-1. Proposal: `for the technician who holds the ticket, a part is not in the work notes: write it, or ask the person, before the ticket is closed`. |

- `get_resolution_review` with `SDT-4699` answers 404: "No ticket with id SDT-4699. The service desk system holds no ticket with that id. Nothing else was looked up and nothing was saved."
