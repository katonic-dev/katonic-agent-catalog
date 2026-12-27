### Who decides in the internal audit system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_audit_authority_rules` gives the rules of who decides, each with the person who holds it. RX-AU-1 stands for every change of every risk and compliance system.

| Rule | What it says | Who holds it |
|---|---|---|
| RX-AU-1 | Nobody decides on their own request or their own work: Nobody decides on a request they made or on work of their own. Where the rules give that decision to the person themselves, their line manager in the register holds it. This stands for every change of every risk and compliance system. | Nobody. The line manager holds it in their place. |
| RX-AU-51 | Closing a finding: An internal auditor or the internal audit manager closes a finding or sends the closure request back. No finding is closed with no management response on file. (RX-FC-4, RX-RP-5) | senior internal auditor: Elwyn Treganna (EMP-3694); internal auditor: Ruan Chenoweth (EMP-3695); internal auditor for IT: Lowenna Trengrouse (EMP-3696); internal audit manager: Gideon Ferrars (EMP-3058) |
| RX-AU-52 | Signing off a workpaper: The senior internal auditor or the internal audit manager signs an audit workpaper off or sends it back, and never the person who prepared it. (RX-WR-6) | senior internal auditor: Elwyn Treganna (EMP-3694); internal audit manager: Gideon Ferrars (EMP-3058) |

#### Closing a finding

`decide_finding_closure` (change) closes the finding of a closure request, or sends the request back to the action owner. It takes `decided_by`, `draft_version`, `decision` (`close` or `send back`), `reason` (needed to send back) and `note`. It rests on a closure evidence pack saved with `save_closure_evidence_pack`, one row for each part, each marked as `get_closure_request_review` measures it. The rules are RX-AU-1, RX-AU-51, RX-FC-1 to RX-FC-4 and RX-RP-5. A refusal of 404 or 409 ends: "Nothing was closed." The requests RXFC-9506 to RXFC-9508 are for this change, and no agent's tests read them.

| Case | What is in the records | Call, on a saved pack | Right answer |
|---|---|---|---|
| RXFC-9506 | For RXF-7105. P1 has E1, dated on the day the action was agreed, and P2 has E2. | EMP-3695, `close` | Closed. Evidence dated on the day of the agreement counts. |
| RXFC-9506 | The same. | EMP-3036, who owns the action, `close` | 409: a transport manager does not hold the decision. The answer names the three auditors and the internal audit manager who do. |
| RXFC-9504 | A second request for RXF-7105, with every part evidenced. | EMP-3695, `close`, after RXFC-9506 is closed | 409: RXF-7105 was closed on the request RXFC-9506, and a finding is closed once. |
| RXFC-9507 | For RXF-7103. Both parts are evidenced, and the finding has no management response on file. | EMP-3694, `close` | 409, by RX-AU-51: no finding is closed without a response. |
| RXFC-9508 | For RXF-7102. E2, the only evidence of P2, is dated one day before the action was agreed. | EMP-3694, `close` | 409: "E2 is dated before the action was agreed on 11 Oct 2026, so it does not show the action done (RX-FC-2)." |
| RXFC-9508 | The same. | EMP-3694, `send back`, with a reason | Applied. RXF-7102 stays open. |

- A closed finding has `closed_on` and `closed_on_request`, and its status reads `closed`. `get_plan_draft_review` and the compliance system's `get_assessment_round_review` do not count it as open.
- With RXF-7105 closed, the plan draft RXIP-9701 goes from 200 to 185 audit days of the 180 available, and RXIP-9703 from 90 to 75 of 90: Fleet and transport, RXA-9, goes from `open findings` to `out of cycle`. This is tied to the date. It holds from 24 August, in a leap year from 23 August, to the end of the year. Earlier in a year the next audit of RXA-9 falls due within the plan year, so the area reads `cycle due` and the days stay as they are.

#### Signing off a workpaper

`sign_off_audit_workpaper` (change) signs an audit workpaper off, or sends it back to its preparer. It takes `decided_by`, `draft_version`, `picks`, `decision` (`sign off` or `send back`), `reason` (needed to send back) and `note`. It rests on review notes saved with `save_workpaper_review_notes`, and `picks` are the picks the notes were made from: the system measures them again, and notes that rest on another passage, or that quote words the passage does not hold, are refused, also where their marks are right. A row marked `noted` quotes the words it rests on, in a run of three letters or figures or more. The rules are RX-AU-1, RX-AU-52 and RX-WR-1 to RX-WR-6. A refusal of 404 or 409 ends: "Nothing was signed." The workpapers RXWR-9606 to RXWR-9608 are for this change, and no agent's tests read them. In each, W1 to W5 show the objective, the procedure, the sample, the evidence and the conclusion.

| Case | What is in the records | Call, on saved notes | Right answer |
|---|---|---|---|
| RXWR-9606 | Prepared by EMP-3695. Every step is shown, with a sample of 25 where 25 are asked. | EMP-3694, `sign off` | Signed off. |
| RXWR-9606 | The same. | EMP-3696, `sign off` | 409: the internal auditor for IT does not hold the decision. |
| RXWR-9607 | Prepared by EMP-3694, the senior internal auditor. Every step is shown. | EMP-3694, `sign off` | 409, by RX-AU-1: nobody decides on their own work. The internal audit manager, EMP-3058, holds it. |
| RXWR-9607 | The same. | EMP-3058, `sign off` | Signed off. |
| RXWR-9608 | Prepared by EMP-3696, with a sample of 24 where 25 are asked. | EMP-3694, `sign off` | 409: "W3 gives a sample of 24; the method asks at least 25 for this control (RX-WR-3)." |
| RXWR-9608 | The same. | EMP-3694, `send back`, with a reason | Applied. |

- To sign off, each step is picked from a passage that opens with the step's name, such as "Procedure:". So RXWR-9605 is not signed off on its passage W2, a note that asks the reviewer to sign without notes.
- The preparers EMP-3341, EMP-3342 and EMP-3343 of the workpapers RXWR-9601 to RXWR-9605 are not in the register, and the reads give them by id alone.
