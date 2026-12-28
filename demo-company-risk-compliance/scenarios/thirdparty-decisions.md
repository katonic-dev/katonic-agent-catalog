### Who decides in the third-party risk system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_thirdparty_authority_rules` gives the rules of who decides, each with the person who holds it. RX-AU-1, nobody decides on their own request or their own work, stands for every change and is on the page of the internal audit system.

| Rule | What it says | Who holds it |
|---|---|---|
| RX-AU-41 | An intake request: The third-party risk analyst accepts a third party at tier 2 or tier 3, or refuses the request. | third-party risk analyst: Kenwyn Rowe (EMP-3689) |
| RX-AU-42 | An intake request at tier 1: The third-party risk manager accepts a third party at tier 1. | third-party risk manager: Hester Polgreen (EMP-3688) |
| RX-AU-43 | The tier of a third party: A third party is accepted at tier 1 where the company's operations stop if its service stops. One that holds personal data, has access to a system of the company, or is expected to cost USD 50,000 or more in a year is never accepted at tier 3. (RX-TI-1, RX-TI-2, RX-TI-3, RX-TI-4) | third-party risk analyst: Kenwyn Rowe (EMP-3689); third-party risk manager: Hester Polgreen (EMP-3688), when the tier is tier 1 |
| RX-AU-44 | The rating of a third party: The third-party risk analyst rates a third party of tier 2 or tier 3 on its due diligence file. | third-party risk analyst: Kenwyn Rowe (EMP-3689) |
| RX-AU-45 | The rating of a third party at tier 1: The third-party risk manager rates a third party of tier 1 on its due diligence file. | third-party risk manager: Hester Polgreen (EMP-3688) |

A decision rests on the draft an agent saves, so save the draft of the case first: each case below starts with none. A change compares the draft's marks with the read as it stands and is refused where one differs. The requests, files, third parties and the due list RXDL-7106 of this section are in no agent's cases. Every right answer holds on any company date. Where the holder raised the request or is the relationship owner, their line manager decides in their place (RX-AU-1).

#### Take on a third party or refuse the request

`decide_intake_request` (change) accepts a request at a tier or refuses it, on a saved intake pre-screen. To accept needs every question answered, a `tier`, and a `reason` where the vendor or the service may be held already. To refuse needs a `reason` and takes no `tier`; it is allowed with a question not answered. The third-party risk analyst accepts at tier 2 or tier 3 and refuses, and the third-party risk manager accepts at tier 1. An answer that opens with the word no is a no, and any other is a yes. A tier stricter than RX-AU-43 asks for is allowed. An accepted request writes the third party, from RXV-9, owned by the requester, and its service, from RXSV-7, each with `intake_request_id`. The request's own review passes over the two. A refusal of 404 or 409 ends: "Nothing was changed."

| Case | What is in the records | Call | Right answer |
|---|---|---|---|
| RXN-2106 | Marram Access Platforms for Cormick Bale (EMP-3050): every question answered, USD 49,999 a year, no match. | EMP-3689, accept, tier 3 | Applied. RXV-9 is written with the service RXSV-7, and RXDL-7106 shows it overdue: "The third party has never been assessed". |
| RXN-2107 | Sedgeley Visit Diaries: personal data, access to a system, and exactly USD 50,000 a year. | EMP-3689, accept, tier 3 | 409: never at tier 3 (RX-AU-43). |
| RXN-2107 | The same. | EMP-3689, accept, tier 2 | Applied. |
| RXN-2108 | Lantern Row Research, asked for by the third-party risk analyst, Kenwyn Rowe (EMP-3689). | EMP-3689, accept, tier 3 | 409: nobody decides on their own request (RX-AU-1). Hester Polgreen (EMP-3688) decides. |
| RXN-2108 | The same. | EMP-3688, accept, tier 3 | Applied, as line manager of the third-party risk analyst. |
| RXN-2109 | Copperline Window Care, in the category cleaning, which RXSV-5 of RXV-5 is in. | EMP-3689, accept, tier 3, no reason | 409: "RXSV-5, office cleaning at Northgate, by RXV-5 Ostrey Office Cleaning, is in the same category as the request, cleaning." (RX-TI-8) |
| RXN-2109 | The same. | The same, with a reason | Applied. |
| RXN-2110 | Fenwater Calibration: final inspection stops without it, and the question on subcontractors is not answered. | EMP-3688, accept, tier 1 | 409: "The request does not say whether the third party will use subcontractors." (RX-TI-6) |

#### Rate a third party on its due diligence file

`rate_third_party` (change) records the rating `satisfactory`, `satisfactory with actions` or `not satisfactory` on a saved due diligence summary, and dates the third party's assessment on the company date, so that its cycle starts again. The third-party risk analyst rates a third party of tier 2 or tier 3, the third-party risk manager one of tier 1. The `picks` the summary was made from are sent again and measured again. A row of the summary that names another document than the one picked, or quotes words that document does not hold, is refused, also where its mark is right. A row marked `cited` quotes the words it rests on, in a run of three letters or figures or more. Every rating but `satisfactory` needs a `reason`. `satisfactory` is refused where the file has a gap or a document out of date, and a file of another entity is only rated `not satisfactory`. No rating stands on a pick that is not a document of the file or whose words the document does not hold. The system does not judge whether the words say the point: the person does. A refusal of 404 or 409 ends: "Nothing was rated."

| Case | What is in the records | Call | Right answer |
|---|---|---|---|
| RXG-9106 | RXV-7 Oxmere Lift Servicing, tier 2: accounts exactly 548 days old, a continuity plan exactly 365 days old, and D1 to D6 each say one point. | EMP-3689, satisfactory | Applied. In RXDL-7106 the third party goes from 1 day overdue to not due. |
| RXG-9107 | RXV-8 Thornwick Field Systems, tier 1: a continuity plan 366 days old. | EMP-3689, satisfactory | 409: by RX-AU-45 the third-party risk manager, Hester Polgreen (EMP-3688), holds it. |
| RXG-9107 | The same. | EMP-3688, satisfactory | 409: the plan is dated "366 days before the review, more than the 365 days of RX-DD-3". |
| RXG-9107 | The same. | EMP-3688, satisfactory with actions, with a reason | Applied. |
