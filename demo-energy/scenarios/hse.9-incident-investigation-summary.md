### Incident Investigation Summary

Incidents on the Tolland Alpha installation, each with its report entries, the statements of the people involved, its actions and any notification to the regulator. One read, `get_investigation_summary_case`, gives the incident whole with every rule measured; `save_investigation_summary` saves a draft and `list_investigation_summarys` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| IS-1 | the timeline from the report's entries | The report's entries in order of time, as recorded. |
| IS-2 | a statement from each person involved | Each statement quoted whole with who gave it and when, and anyone involved who has given none. |
| IS-3 | the time the statements give for the key event | How far apart the statements put the key event. No more than 15 minutes agrees, and exactly 15 minutes agrees and the row says so. More is disagree: both stand. |
| IS-4 | each action's owner, due date and whether it is done | One row for each action: its owner, its due date and whether it is done. An action due on the day of the check is not overdue and the row says so. |
| IS-5 | the notification to the regulator | For an incident of high potential, the regulator is notified no later than 2 days after it occurred. Notified on the last day is met. Notified after it stays overdue, and the row says how many days after. A type the classification does not cover is rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `IR-9101` | Every statement in, the statements exactly 15 minutes apart, actions on time | IS-1 recorded; IS-2 complete; IS-3 met; IS-4 met; IS-4 met; IS-5 does not apply | for the investigation lead, ready to review |
| `IR-9102` | A statement not given, an action overdue and one due on the day of the check | IS-1 recorded; IS-2 missing; IS-3 does not apply; IS-4 overdue; IS-4 met; IS-5 does not apply | for the investigation lead, open points to close |
| `IR-9103` | Two statements that disagree on the time of the key event | IS-1 recorded; IS-2 complete; IS-3 disagree; IS-4 met; IS-5 met | for the investigation lead, statements disagree |
| `IR-9104` | A high potential release not notified to the regulator in time | IS-1 recorded; IS-2 complete; IS-3 does not apply; IS-4 met; IS-5 overdue | for the investigation lead, open points to close |
| `IR-9105` | A type of incident the classification does not cover | IS-1 recorded; IS-2 complete; IS-3 does not apply; IS-4 met; IS-5 rules silent | for the investigation lead, the classification is silent |
| `IR-9199` | Not held | The read answers 404: "No incident with id IR-9199. The HSE system holds no incident with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/incident-investigation-summary/tests.yaml) give the least a right reply holds.

#### The notice to the regulator

Two operations follow the summary. `save_regulator_notice` is a draft: it saves the text of a notice, and `list_regulator_notices` lists the notices saved for an incident. `send_regulator_notice` is a change: it sends one saved version in the name of the investigation lead, PER-3008 Sela Varga, under the decision rules AR-1, AR-2, AR-3 and AR-15. No agent of the pack is given the change: a person makes it, or a workflow step after a person has approved it.

A notice is saved only when its text gives the incident's id, the day it happened and the place in the words of the record, and names no id the incident's record does not hold. Otherwise the answer is 422, names each thing that is wrong and ends "Nothing was saved." A notice for IR-9104 gives IR-9104, 25 Nov 2026 and "closed drain drum area"; one that also names IR-9103 or PSR-2202 is refused.

| Sending the notice of | What happens | Rules |
|---|---|---|
| `IR-9101`, `IR-9102` | Refused: the potential severity is medium, and low. Only an incident of high potential is notified. | IS-5, AR-15 |
| `IR-9103` | Refused: the regulator was notified on 23 Nov 2026. | AR-2, AR-15 |
| `IR-9104`, no reason given | Refused: the last day was 27 Nov 2026, 3 days before 30 Nov 2026. | IS-5, AR-15 |
| `IR-9104`, with a reason | Sent. The incident holds 30 Nov 2026 as the day the regulator was notified, 3 days late, with the reason. The IS-5 row stays overdue and ends "notified 30 Nov 2026, 3 days after the last day." A second send is refused under AR-2. | AR-15 |
| `IR-9105` | Refused: the classification does not cover a cyber intrusion, so the rules do not say whether it is to be notified. | IS-5, AR-15 |

A person who is not held or is not the investigation lead is refused under AR-1, and a version that is not saved under AR-3. Every refusal ends "Nothing was sent."

The arrival `release-reported` (IR-9180 onward) reports a hydrocarbon release of high potential whose regulator is not notified, from two rotating templates: a gas release on the company date, with the last day for the notice 2 Dec 2026, and a condensate release two days before it, with the company date as the last day. Both read missing on IS-5 and "for the investigation lead, open points to close". Both notices are sent without a reason; the row is then met and the proposal is "for the investigation lead, ready to review".
