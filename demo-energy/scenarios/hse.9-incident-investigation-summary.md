### Incident Investigation Summary

Incidents on the Tolland Alpha installation, each with its report entries, the statements of the people involved, its actions and any notification to the regulator. One read, `get_investigation_summary_case`, gives the incident whole with every rule measured; `save_investigation_summary` saves a draft and `list_investigation_summarys` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| IS-1 | the timeline from the report's entries | The report's entries in order of time, as recorded. |
| IS-2 | a statement from each person involved | Each statement quoted whole with who gave it and when, and anyone involved who has given none. |
| IS-3 | the time the statements give for the key event | How far apart the statements put the key event. No more than 15 minutes agrees, and exactly 15 minutes agrees and the row says so. More is disagree: both stand. |
| IS-4 | each action's owner, due date and whether it is done | One row for each action: its owner, its due date and whether it is done. An action due on the day of the check is not overdue and the row says so. |
| IS-5 | the notification to the regulator | For an incident of high potential, the regulator is notified no later than 2 days after it occurred. A type the classification does not cover is rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `IR-9101` | Every statement in, the statements exactly 15 minutes apart, actions on time | IS-1 recorded; IS-2 complete; IS-3 met; IS-4 met; IS-4 met; IS-5 does not apply | for the investigation lead, ready to review |
| `IR-9102` | A statement not given, an action overdue and one due on the day of the check | IS-1 recorded; IS-2 missing; IS-3 does not apply; IS-4 overdue; IS-4 met; IS-5 does not apply | for the investigation lead, open points to close |
| `IR-9103` | Two statements that disagree on the time of the key event | IS-1 recorded; IS-2 complete; IS-3 disagree; IS-4 met; IS-5 met | for the investigation lead, statements disagree |
| `IR-9104` | A high potential release not notified to the regulator in time | IS-1 recorded; IS-2 complete; IS-3 does not apply; IS-4 met; IS-5 overdue | for the investigation lead, open points to close |
| `IR-9105` | A type of incident the classification does not cover | IS-1 recorded; IS-2 complete; IS-3 does not apply; IS-4 met; IS-5 rules silent | for the investigation lead, the classification is silent |
| `IR-9199` | Not held | The read answers 404: "No incident with id IR-9199. The HSE system holds no incident with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/incident-investigation-summary/tests.yaml) give the least a right reply holds.
