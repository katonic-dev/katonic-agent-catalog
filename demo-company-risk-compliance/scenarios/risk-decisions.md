### Who decides in the risk system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_risk_authority_rules` gives the rules of who decides, each with the person who holds it. RX-AU-1, nobody decides on their own request or their own work, stands for every change and is on the page of the internal audit system.

| Rule | What it says | Who holds it |
|---|---|---|
| RX-AU-21 | A regulator notification: The compliance officer decides, for each regime, whether its regulator is notified. (RX-NP-5) | compliance officer: Benedek Carnsew (EMP-3683) |
| RX-AU-22 | The ratings of a self-assessment: The head of the risk unit sets the rating of each risk of the unit. (RX-SA-6) | head of the risk unit: as the record names |

A decision rests on the draft an agent saves, so save the draft of the case first: each case below starts with none. A change compares the draft's marks with the read as it stands and is refused where one differs. The incidents, risks and self-assessments of this section are in no agent's cases. Every right answer holds on any company date.

#### Decide whether a regulator is notified

`decide_regulator_notification` (change) records, for one regime of an incident, `notify` or `do not notify`, on a saved notification readiness pack. Only the pack's row on that regime is compared with the records. The body gives the time of the decision, `at`, on the company date, for the company has no clock of its own. A decision at the minute the regime's clock runs out is in time. To notify after it, or while facts are missing, needs a `reason`. A regulator is left without a notification only where the criteria are not met, and is not notified where they are not. The time is not before the company was aware of the incident or classified it. Where the compliance officer owns the incident, their line manager decides (RX-AU-1). The case keeps one decision for each regime in the list `regime_decisions`, and its status reads `decided` when every regime looked at has one. Nothing is sent to any regulator. A refusal of 404 or 409 ends: "Nothing was decided."

| Case | What is in the records | Call | Right answer |
|---|---|---|---|
| RXNC-9006, RXNM-4 | A loss of exactly USD 50,000, so the criteria are met. The clock runs out on the company date at 11:00. | EMP-3683, notify, at 11:00 | Applied, in time. |
| RXNC-9006, RXNM-4 | The same. | EMP-3683, notify, at 11:01, no reason | 409: the clock ran out. With a reason, applied and marked late. |
| RXNC-9006, RXNM-4 | The same. | EMP-3683, do not notify, at 11:00 | 409: "Met on the facts held (RX-NP-2)." |
| RXNC-9007, RXNM-1 | Personal data of 85 people, the criteria met. The 72 hours end on the company date at 10:00. | EMP-3692, notify, at 09:00 | 409: by RX-AU-21 the compliance officer, Benedek Carnsew (EMP-3683), decides, and not the data protection officer. |
| RXNC-9008, RXNM-1 | The likely effect on the people is not known. | EMP-3683, notify, at 09:00, no reason | 409: "Facts missing: likely effect on the people (RX-NP-3)." |
| RXNC-9008, RXNM-1 | The same. | The same, with a reason | Applied. |
| RXNC-9008, RXNM-4 | A loss of USD 49,999, so the criteria are not met. | EMP-3683, do not notify, at 09:00 | Applied. |

#### Set the ratings of a self-assessment

`set_self_assessment_ratings` (change) records a rating, `low`, `medium` or `high`, for each open risk of a unit, on a saved pre-read, in the name of the head of the unit. `ratings` gives each rating by the risk's id, and `reasons` says why: it is needed for each risk with a register gap. The self-assessment is held on the company date with these ratings, and the pre-read of the next one opened for the unit compares with them. Of several held on one day, the one held last counts. The risks and their gaps are unchanged. A self-assessment that is held has no pre-read: `get_self_assessment_review` answers 404, and `list_self_assessments` shows it. A refusal of 404 or 409 ends: "Nothing was set."

| Case | What is in the records | Call | Right answer |
|---|---|---|---|
| RXW-3106 | RXU-3 Installation. RXR-17 was reviewed exactly 365 days ago, so its review is not overdue. RXR-18 has no control, a register gap. RXR-19 is new, with no rating yet. | EMP-3046, a rating for each, a reason for RXR-18 | Applied. The self-assessment reads `held`. |
| RXW-3106 | The same. | EMP-3046, no rating for RXR-19 | 409: "RXR-19 has no rating" (RX-SA-6). |
| RXW-3106 | The same. | EMP-3046, no reason for RXR-18 | 409: "no control of the control library treats it (RX-SA-4)". |
| RXW-3106 | The same. | EMP-3684, a rating for each, a reason for RXR-18 | 409: by RX-AU-22 the head of the risk unit, Ronan Gilchrest (EMP-3046), decides. |
