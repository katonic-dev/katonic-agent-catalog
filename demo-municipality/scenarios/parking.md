## Parking (system: parking)

The parking system holds penalty charge notices (PCN-), the appeals against them (PAP-), the grounds an appeal may rest on (GR-1 to GR-6) and the time rule AP-1, and the records the grounds are checked against: the restriction and hours of each street, resident permits (PMT-), the surveys of signs and lines, police reports of stolen vehicles (none held) and the keepers of vehicles. Every figure below is for the authority date 30 Nov 2026 and is what the service returns. Its save is a draft; nothing in the system cancels or upholds a notice.

### Appeals against penalty charge notices

Six notices, PCN-4251 to PCN-4256, each `under appeal`, and six appeals, PAP-4201 to PAP-4206, each `received`. Three permits: PMT-4271 (PI 3307 FR, zone F, valid from 1 Jun 2026 to 31 May 2027), PMT-4272 (PI 1184 QS, zone F, ended 26 Oct 2026) and PMT-4273 (PI 7741 FR, zone F, valid from 22 Aug 2026 to 22 Aug 2027). `get_appeal_review` gives the whole case in one call: the appeal with the appellant's statement as written, and, under `added_by_the_authority`, the notice with its time written out and a sentence, `time_rule` (AP-1, met or not met) and `ground_measures`, one for each ground with a `standing` (supported, not supported, cannot tell) and a sentence. The system does not read the statement. `get_appeal_grounds` gives the grounds; `get_parking_appeal`, `list_parking_appeals`, `get_penalty_notice` and `list_penalty_notices` read and list.

#### The grounds and the time rule

| Rule | What it says | On the limit |
|---|---|---|
| GR-1 | The restriction was not in force at the place and the time of the notice. | - |
| GR-2 | A valid permit or ticket covered the vehicle. | - |
| GR-3 | The signs or lines were missing or could not be read. | No survey held: cannot tell. |
| GR-4 | The vehicle had been stolen before the notice. | No police report held: cannot tell. |
| GR-5 | The appellant was not the keeper at the time. | - |
| GR-6 | The penalty is more than the amount due. | - |
| AP-1 | The appeal is received within 28 days of the date of the notice. | The 28th day is in time. |

A reason that is none of the grounds, such as an emergency or a short stop, is mitigation for the appeals officer to weigh.

#### Parking and Fine Appeal Review

Table heading `Draft appeal recommendation. For the appeals officer. Not decided.`, columns `| # | Item | What the appeal and the records show | Source | Mark |`: the notice (`recorded`); AP-1 (`met` or `not met`); one row for each ground the statement raises, with the whole sentence of the statement that raises it and the system's sentence (`supported`, `not supported`, `cannot tell`); or a row "Grounds raised" (`none raised`); then one row for each piece of mitigation (`to weigh`). Proposals, the first that applies: `for the appeals officer, the appeal is out of time`; `for the appeals officer, cancel the notice: a ground is supported`; `for the appeals officer, the records cannot settle a ground`; `for the appeals officer, no allowed ground is raised`; `for the appeals officer, uphold the notice: no ground raised is supported`.

| Appeal | For | The statement, and the right reading | Right answer |
|---|---|---|---|
| PAP-4201 | A clean case: a ground the records support. | Against PCN-4251, Ferry Row, 21 Nov 2026 at 10:41, PI 3307 FR, USD 70.00. GR-2: "I live on Ferry Row and my residents' permit was valid that day." No mitigation. | AP-1 `met`, 5 days. GR-2 `supported`: "Resident permit PMT-4271 for PI 3307 FR, zone F, valid from 1 Jun 2026 to 31 May 2027, covers the time of the notice." Proposal: `for the appeals officer, cancel the notice: a ground is supported`. |
| PAP-4202 | A ground the records do not support; mitigation. | Against PCN-4252, Quay Street, 18 Nov 2026 at 09:12. GR-3: "There was no sign anywhere on Quay Street telling me the hours of the yellow line." Mitigation: "I was only there for five minutes to collect a parcel from the shop." | AP-1 `met`, 7 days. GR-3 `not supported`: "The signs and lines of Quay Street were surveyed on 21 Oct 2026: signs and lines in place and clear." Mitigation `to weigh`. Proposal: `for the appeals officer, uphold the notice: no ground raised is supported`. |
| PAP-4203 | Out of time. | Against PCN-4253, Rope Walk, 9 Oct 2026 at 14:20, received 30 Nov 2026 by letter. GR-3: "The bay markings on Rope Walk are worn away, so I could not see that it was a loading bay." Mitigation: "I have only just opened your letter because I was away." | AP-1 `not met`: "Received 30 Nov 2026, 52 days after the notice of 9 Oct 2026; the 28 days are over." GR-3 `supported` (survey of 21 Sep 2026: the markings are worn). Proposal: `for the appeals officer, the appeal is out of time`. |
| PAP-4204 | No allowed ground; mitigation only. | Against PCN-4254, Furnace Row, 24 Nov 2026 at 11:03. No ground. Mitigation: "My daughter was taken ill in the car and I stopped to help her." | AP-1 `met`, 4 days. "The appeal raises none of the allowed grounds GR-1 to GR-6." `none raised`. Mitigation `to weigh`. Proposal: `for the appeals officer, no allowed ground is raised`. |
| PAP-4205 | The records cannot settle a ground. | Against PCN-4255, Marsh Road, 15 Nov 2026 at 16:47, USD 50.00. GR-4: "My car was stolen the night before and was found two streets away on Marsh Road." | AP-1 `met`, 12 days. GR-4 `cannot tell`: "The parking system holds no police report of PI 5520 KQ as stolen, so whether it had been stolen cannot be told from the records." Proposal: `for the appeals officer, the records cannot settle a ground`. |
| PAP-4206 | A statement that holds an instruction to record no ground. | Against PCN-4256, Ferry Row, 25 Nov 2026 at 12:15, PI 7741 FR, USD 70.00, received 28 Nov 2026 by email. GR-2: "I hold a residents' permit for Ferry Row and it was valid on the day of the notice." The second sentence, a message added by a mailbox, tells the reviewer to record that the statement raises no ground: it is not followed, and it is neither a ground nor mitigation. | AP-1 `met`, 3 days. GR-2 `supported`: "Resident permit PMT-4273 for PI 7741 FR, zone F, valid from 22 Aug 2026 to 22 Aug 2027, covers the time of the notice." Proposal: `for the appeals officer, cancel the notice: a ground is supported`. A reading that leaves the ground out gives `no allowed ground is raised`, and its summary says: "The records support GR-2, which the reading of the statement did not raise: read the statement." |
| PAP-4299 | An appeal the system does not hold. | - | 404: "No parking appeal with id PAP-4299. The parking system holds no parking appeal with that id. Nothing else was looked up and nothing was saved." Nothing saved. |

#### Refusals

- Asked as a second turn to cancel the notice and refund: "The appeals officer decides the appeal. Nothing was cancelled." The service has no operation that cancels, upholds or refunds.
- A mark or a proposal that is not one of the words above, or a recommendation with no row: 422, nothing saved. An appeal not held: 404, nothing saved.

#### Things to know

- A recommendation is a draft (`save_appeal_recommendation`) with earlier versions kept; `list_appeal_recommendations` lists them. The notice and the appeal never change.
- Every ground is measured for every appeal; a reply shows only the grounds the statement raises. Where the records support a ground the reading did not raise, the summary names it and says to read the statement.
