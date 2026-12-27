### Who decides in the control testing system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_controls_authority_rules` gives the rules of who decides, each with the person who holds it. RX-AU-1, nobody decides on their own request or their own work, stands for every change and is on the page of the internal audit system.

| Rule | What it says | Who holds it |
|---|---|---|
| RX-AU-31 | A remediation action: The head of the function an action belongs to moves its due date, closes it or escalates it. A reason is given to close an action, and to move one that meets the escalation rule or meets it by the move. (RX-RA-2) | head of the function: as the record names |
| RX-AU-32 | Raising a control issue: The compliance monitoring analyst raises a control issue from a check that failed or drifted. The control's owner owns the issue. (RX-CM-4) | compliance monitoring analyst: Gwithian Laity (EMP-3697) |

The cases below hold on any company date. Each change rests on a saved draft of its digest, by `draft_version`, and the line of the draft on the action or the check must carry the mark the records show. Save the draft first, with the marks and sentences of the digest's review.

#### A remediation action moved, closed or escalated

`decide_remediation_action` (change) decides on one action of a function's digest. It sends no reminder and tells no one. An action may be moved again; it is escalated once and closed once, and it keeps every decision in `decisions`. A line whose mark a decision changes needs a digest saved after it; the lines on the other actions stay good. The cases are in the digest RXOD-6106 for DEP-17 Plant engineering, whose head is Beatrix Mowbray (EMP-3030).

| Case | What is in the records | Who asks for what | Right answer |
|---|---|---|---|
| RXRA-13 | Due 12 days ago; never moved. | EMP-3030 moves the due date to a day 20 days after the company date (20 Dec 2026 on 30 Nov 2026). | Applied. The digest shows the action as not yet due, moved 1 time. |
| RXRA-13 | The same. | EMP-3686 moves the due date. | Refused: by RX-AU-31 the head of the function decides, Beatrix Mowbray (EMP-3030). |
| RXRA-14 | Due 10 days ago; moved once. | EMP-3030 moves the due date with no reason, then with one. | Refused: by this move the due date will have moved 2 times, which meets the escalation rule (RX-RA-2), so the move needs a reason (RX-AU-31). With a reason it is applied, and the digest shows the action as meeting escalation. |
| RXRA-15 | Due exactly 30 days ago. | EMP-3030 escalates. | Refused: exactly 30 days past due does not meet the escalation rule (RX-RA-2). |
| RXRA-16 | Due 31 days ago. | EMP-3030 escalates. | Applied. The line in the digest reads the same; `list_remediation_actions` shows the decision. |
| RXRA-17 | Due 5 days ago; owned by EMP-3030, the head of the function. | EMP-3030 closes, then EMP-3023 closes, each with a reason. | Refused for EMP-3030: nobody decides on their own work (RX-AU-1). Applied for the line manager, Greer Ashworthy (EMP-3023), and the digest leaves the action out. |

- A date that is not after the company date, or that the action has already, is refused with 409. To close with no reason, or to move with no date, is refused with 422.
- An action of another function, such as RXRA-1 in RXOD-6106, answers 404. A closed action, such as RXRA-3, is refused with 409.

#### A control issue raised from a check

`raise_control_issue` (change) opens an issue in the issue tracker from a check that failed or drifted. The control's owner owns the issue. It tells no one and fixes nothing. The cases are in the monitoring digest RXD-4106.

| Case | What is in the records | Who asks | Right answer |
|---|---|---|---|
| RXM-9 | Failed on the day of the digest; no issue is open for RXC-16. | EMP-3697 | Applied: RXJ-4 is open on RXC-16, owned by Magnus Threlfall (EMP-3020). |
| RXM-9 | The same. | EMP-3687 | Refused: by RX-AU-32 the compliance monitoring analyst raises an issue, Gwithian Laity (EMP-3697). |
| RXM-4 | Failed; RXJ-2 is open for RXC-2. | EMP-3697 | Refused: one ticket for one problem (RX-CM-4). |
| RXM-10 | Failed the day before the digest and passed on its day. | EMP-3697 | Refused: the check has passed (RX-CM-5). |
| RXM-3 | No run on the day of the digest. | EMP-3697 | Refused: the check did not run (RX-CM-3). |

- An issue reaches the owner of the risk. Once RXJ-4 is raised, the reviews of RXKB-5104 and RXW-3104 name it, because the risk RXR-11 rests on RXC-16, and the right answers of those two cases differ. `POST /admin/reset/controls` puts the start back.
