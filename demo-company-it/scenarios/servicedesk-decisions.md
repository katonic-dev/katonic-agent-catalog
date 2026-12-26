### Who decides in the service desk system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_servicedesk_authority_rules` gives the rules of who decides, each with the person who holds it. IT-AU-1, nobody decides on their own request, stands for every change and is on the page of the identity system. IT-AU-15 to IT-AU-17 are in the section on publishing below.

| Rule | What it says | Who holds it |
|---|---|---|
| IT-AU-11 | A change request: The change manager approves a change request or sends it back. A high-risk change is decided by the change board, whose chair is the change manager. (ITP-15) | change manager: Bryher Lugg (EMP-3607); change board: Bryher Lugg (EMP-3607), when the change is high risk by the matrix |
| IT-AU-12 | A change of the change manager's own: The IT manager decides on a change request that the change manager asked for or carries out. (ITP-15) | IT manager: Kit Sandercock (EMP-3018) |
| IT-AU-13 | Closing a ticket: The technician who holds a ticket closes it, or the service desk lead does. Neither closes a ticket they raised (IT-AU-1). | technician who holds the ticket: as the record names; service desk lead: Isolde Penwarden (EMP-3600) |
| IT-AU-14 | Reopening a ticket: The person who raised a ticket reopens it, or the service desk lead does, up to 14 days after it was closed. After that a new ticket is opened. Reopening only asks for the work to go on, so IT-AU-1 does not bar the person who raised it. | person who raised the ticket: as the record names; service desk lead: Isolde Penwarden (EMP-3600) |

A refusal leaves every record as it was, gives the reason and ends with `Nothing was decided.`, `Nothing was closed.` or `Nothing was reopened.` The cases below stand on every date. `POST /admin/reset/servicedesk` puts the records back after a trial.

#### Deciding on a change request

`decide_change_request` (change) approves a change request or sends it back. It takes `decided_by`, `draft_version` (the saved change risk check the decision rests on), `decision` (`approve` or `send back`), `reason` (needed to send back) and `note`. The check must show what the records show: a row whose mark differs is refused with the sentence of the read. An approval is given only when IT-CK-1 to IT-CK-4 and IT-CQ-1 to IT-CQ-6 are all met; IT-CK-5 is the approval itself. The approval is dated on the company date at 18:00, the end of the working day, for the company has no clock. `get_change_risk_review` and `get_change_quality_review` then show it. A change request is decided once, and one whose work is made is not decided.

In every row the change risk check is saved first, as version 1, with the marks the review gives.

| Case | For | What is in the records | Call | Right answer |
|---|---|---|---|---|
| CHG-7011 | An approval by the change manager. | A laptop update on CI-2020, low risk, every rule met but IT-CK-5. | EMP-3607, approve | Applied. IT-CK-5 met: "CHG-7011 is low risk by the matrix, so the change manager approves, and the change manager, Bryher Lugg (EMP-3607), approved on 30 Nov 2026 at 18:00." A second call answers 409. |
| CHG-7012 | An approval by the change board. | Firmware on CI-2002, high risk, every rule met but IT-CK-5. | EMP-3607, approve | Applied, as the change board. IT-CK-5 met. |
| CHG-7006 | An earlier approval that does not stand. | High risk with no way back out, approved by the change manager only. | EMP-3607, approve | Applied, as the change board. Both approvals are on it: the change manager and the chair of the board are one person, and only the board's counts at high risk. |
| CHG-7013 | The change manager's own request. | A laptop update on CI-2020 that EMP-3607 asked for, every rule met but IT-CK-5. | EMP-3607, approve | 409: "By IT-AU-12 it is held by the IT manager, Kit Sandercock (EMP-3018)." |
| CHG-7013 | The person who decides in place of the change manager. | The same. | EMP-3018, approve | Applied. IT-CK-5 met: "CHG-7013 is low risk by the matrix, so the change manager approves, and Kit Sandercock (EMP-3018), in place of the change manager, approved on 30 Nov 2026 at 18:00." |
| CHG-7010 | A rule that is not met. | On CI-2011 at the same time as CHG-7005. | EMP-3607, approve | 409, IT-CK-4: "CHG-7005 File server storage expansion works on CI-2011 File server, Northgate on 6 Dec 2026 from 03:00 to 05:00, at the same time as CHG-7010, planned on 6 Dec 2026 from 02:30 to 04:00." |
| CHG-7010 | Sending back. | The same. | EMP-3607, send back, with a reason | Applied. The status is "sent back to the person who asked for it", and the reason is on the record. Its approval and its planned time stay, so CHG-7005 still reads the clash. |

#### Closing a ticket

`close_ticket` (change) closes a resolved ticket with a saved resolution note. It takes `decided_by`, `draft_version` (the saved note), `cause` (only where no work note says the cause: the cause, or that it is not known), `reason` (needed where the ticket was resolved past its target) and `note`. The words of each part are looked up in the work note the row names. The confirmation counts only when the work note says that the person confirmed it: a test the technician ran alone is refused. The note is written on the ticket as `resolution_note`, and `get_resolution_question` shows it.

| Case | For | What is in the records | Call | Right answer |
|---|---|---|---|---|
| SDT-4616 | A ticket closed with its note. | P3, resolved within target: N1 the client ends the session when the address changes; N2 the setting turned on; N3 the person confirmed. Held by EMP-3605, raised by EMP-3047. | EMP-3605, a note that picks N1, N2 and N3 | Applied. The status is closed and `resolution_note` holds the three parts. |
| SDT-4616 | A person without the role. | The same. | EMP-3602, the same note | 409: "By IT-AU-13 it is held by the technician who holds the ticket, Treve Polsue (EMP-3605) or the service desk lead, Isolde Penwarden (EMP-3600)." |
| SDT-4616 | Words that are not in the work note. | The same. | EMP-3605, a note that quotes other words for N3 | 409: "N3 does not hold those words." |
| SDT-4617 | Nobody confirmed. | N2 new toner fitted; N3 the technician printed ten test labels. Held by EMP-3019, raised by EMP-3047. | EMP-3019, a note with none for the confirmation | 409, IT-RS-3: ask Elodie Sparrowe (EMP-3047) first. A note that picks N3 as the confirmation is refused as well. |
| SDT-4614 | Resolved past its target. | Resolved 10 working hours past the target of a P3. | EMP-3019, a right note | 409, IT-RS-4, without a reason. Applied with one. |
| SDT-4615 | No note says the cause. | No work note says the cause. | EMP-3614, a note with none for the cause | 409, IT-RS-1, without `cause`. Applied with it. |

#### Reopening a ticket

`reopen_ticket` (change) opens a closed ticket again. It takes `decided_by`, `reason` and `note`. Exactly 14 days after the closing day is within the limit. The resolution note goes to `earlier_notes`; the technician, the work notes and the time the ticket was resolved stay. The ticket can be closed again with a resolution note saved after it was reopened, on the same work notes, for no operation adds a work note.

| Case | For | What is in the records | Call | Right answer |
|---|---|---|---|---|
| SDT-4618 | Exactly on the limit. | Closed 14 days before the company date, raised by EMP-3047. | EMP-3047, with a reason | Applied. The status is open and the note is in `earlier_notes`. |
| SDT-4619 | One day past the limit. | Closed 15 days before the company date, raised by EMP-3047. | EMP-3047, with a reason | 409: "SDT-4619 was closed on 15 Nov 2026, 15 days ago, and a ticket is reopened up to 14 days after it was closed (IT-AU-14). Open a new ticket." |
| SDT-4616 | A ticket that is not closed. | Resolved. | EMP-3047, with a reason | 409: "SDT-4616 is not closed: its status is resolved." |

The round trip on SDT-4616: close it with version 1, reopen it as EMP-3047, save version 2, close it with version 2. Version 1 is refused the second time, for it was saved before the ticket was reopened.
