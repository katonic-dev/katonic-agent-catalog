### Weekly intelligence reports and the threat profiles

The threat intelligence analyst stores the reports that arrive in a week, each as text. The company keeps a list of 22 techniques, SETQ-101 to SETQ-122, and three threat profiles, SETP-1 to SETP-3, each naming the techniques that matter to it with a priority. A report is relevant when the technique it describes is in a profile. The cases are SEBF-9801 to SEBF-9803. Threat Intelligence Briefing works here: a model reads each report, and the system looks the technique up and lists the points.

`get_briefing_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_briefing_question` gives the three reports and the list of techniques; `get_briefing_review` takes the model's answer as JSON text and measures it. `get_briefing_rules` gives the rules. The right answers below are the picks a right model gives; a pick whose words are not in its report is check the words, and a pick off the list or missing is not a choice.

#### The briefing rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| SE-TB-1 | First report: The technique of the company's list the first report describes, and whether it is in a threat profile of the company. | None. |
| SE-TB-2 | Second report: The same for the second report. | None. |
| SE-TB-3 | Third report: The same for the third report. | None. |
| SE-TB-4 | Points for the briefing: One point for each report whose technique is in a threat profile, the high priority techniques first, each citing its report. | A report makes a point only when its technique is in a threat profile; the high priority points come first. |

#### Threat Intelligence Briefing

Table heading `Threat intelligence briefing, draft. For the threat intelligence analyst. Not issued.`, columns `| # | Report | What the records show | Source | Mark |`, one row for each rule. Marks: `not a choice`, `check the words`, `points`, `relevant`, `not worked out`, `not relevant`, `none stated`, `none`. Proposals, the first that applies: `for the threat intelligence analyst, a pick is missing or not on its list: read that report by hand`; `for the threat intelligence analyst, check the words a pick rests on against its report, then issue the briefing`; `for the threat intelligence analyst, review the points and issue the briefing`; otherwise `for the threat intelligence analyst, issue the briefing with no point for the company, or change it`. Saved with `save_threat_briefing` (draft); `list_threat_briefings` lists the drafts. The agent's folder is [security/agents/threat-intelligence-briefing](../security/agents/threat-intelligence-briefing/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| SEBF-9801 | Two points, and a report that describes no listed technique. | SEBF-9801: reports SEIR-301, SEIR-302 and SEIR-303. | Every report is read, and the points for the company are listed. SE-TB-1 relevant: "SEIR-301, from the sector sharing group: SETQ-102, phishing with an attachment. The report reads: "invoices as attachments that carry a macro". The technique is in the threat profile SETP-1 Ransom groups (high priority). Detection rule switched on for it: SEDR-22." SE-TB-3 none stated: "SEIR-303, from the equipment maker's notice, describes none of the 22 techniques of the company's list, by the answer given." Proposal: `for the threat intelligence analyst, review the points and issue the briefing`. |
| SEBF-9802 | A technique in no profile, and one with its rule switched off. | SEBF-9802: reports SEIR-311, SEIR-312 and SEIR-313; SEDR-31 is switched off. | Every report is read, and the points for the company are listed. SE-TB-2 not relevant: "SEIR-312, from the cloud provider's notice: SETQ-119, cloud access key used from a new address. The report reads: "used from an address never seen before". The technique is in none of the company's threat profiles." SE-TB-3 relevant: "SEIR-313, from the sector sharing group: SETQ-107, command shell started by a service. The report reads: "start a command shell from a database service". The technique is in the threat profile SETP-1 Ransom groups (high priority). No detection rule is switched on for it; SEDR-31 is switched off." Proposal: `for the threat intelligence analyst, review the points and issue the briefing`. |
| SEBF-9803 | Three points ordered by priority. | SEBF-9803: reports SEIR-321, SEIR-322 and SEIR-323. | Every report is read, and the points for the company are listed. SE-TB-4 points: "3 points for the company: (1) SETQ-116 Data sent out over an open connection, high priority in SETP-3 An insider taking data, from SEIR-322. (2) SETQ-117 Files encrypted for ransom, high priority in SETP-1 Ransom groups, from SEIR-323. (3) SETQ-104 Repeated sign-in attempts across accounts, medium priority in SETP-2 Business mail fraud, from SEIR-321." Proposal: `for the threat intelligence analyst, review the points and issue the briefing`. |

- `get_briefing_review` with `SEBF-9799` answers 404: "No briefing with id SEBF-9799. Security monitoring holds no briefing with that id. Nothing else was looked up and nothing was saved."
