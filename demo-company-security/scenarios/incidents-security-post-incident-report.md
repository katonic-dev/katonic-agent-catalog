### Closing reviews and post-incident reports

When an incident is closed, its lead writes a closing account in free text, and the register holds it in a closing review beside the minutes of the incident: the earliest known activity, the detection, the containment and the close. The company has five controls, SEKC-1 to SEKC-5, each with an owner and a standard action; a proposed action is due 30 days after the day of the review. The cases are SEPI-7601 to SEPI-7603. Security Post-Incident Report works here: a model reads the closing account, and the system writes the timeline and proposes the action.

`get_closing_review_report` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_closing_review_question` gives the closing account and the three closed lists; `get_closing_review_report` takes the model's answer as JSON text and measures it. `get_post_incident_rules` gives the rules, the controls and the days an action is given. The right answers below are the picks a right model gives; a pick whose words are not in the closing account is check the words, and a pick off its list or missing is not a choice.

#### The post-incident rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| SE-PI-1 | Timeline: The minutes of the incident in order: earliest known activity, detection, containment and close, with the time from activity to detection and from detection to containment. | None. |
| SE-PI-2 | What worked: The one thing the closing account says worked, of detection, playbook, containment and recovery, or none stated. | None. |
| SE-PI-3 | Control gap: The one control the closing account says was missing or did not hold, from the company's controls, or none stated. | None. |
| SE-PI-4 | Root cause: The root cause the closing account states, or not established where the account says it is not known. | A root cause is named only where the closing account states it; otherwise it is not established. |
| SE-PI-5 | Proposed action: The standard action for the control gap, with the control's owner, due 30 days after the day of the review. With no control gap stated, no action is proposed. | None. |

#### Security Post-Incident Report

Table heading `Post-incident report, draft. For the incident response lead. Not issued.`, columns `| # | Rule | What the records show | Source | Mark |`, one row for each rule. Marks: `not a choice`, `check the words`, `not established`, `not worked out`, `none stated`, `stated`, `proposed`. Proposals, the first that applies: `for the incident response lead, a pick is missing or not on its list: write that part of the report by hand`; `for the incident response lead, check the words a pick rests on, then issue or change the report`; `for the incident response lead, establish the root cause, or issue the report with it not established`; otherwise `for the incident response lead, review the report and assign the proposed action`. Saved with `save_post_incident_report` (draft); `list_post_incident_reports` lists the drafts. The agent's folder is [security/agents/security-post-incident-report](../security/agents/security-post-incident-report/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| SEPI-7601 | Every part stated, and an action proposed with its owner. | SEPI-7601: earliest activity 08:10, detected 08:14, contained 09:30, 40 days before the day of the review. | The closing account states what worked, the control gap and the root cause, and an action is proposed. SE-PI-1 stated: "Earliest known activity 21 Oct 2026 at 08:10; detected 21 Oct 2026 at 08:14, 4 minutes later; contained 21 Oct 2026 at 09:30, 1 hour 16 minutes after detection; closed 23 Oct 2026 at 15:00." SE-PI-5 proposed: "Bring every account the gap names under multi-factor authentication. Owner: Melyn Opie (EMP-3709), who owns multi-factor authentication. Due 30 Dec 2026, 30 days after the day of the review. The action is proposed, not assigned." Proposal: `for the incident response lead, review the report and assign the proposed action`. |
| SEPI-7602 | A patching gap and a root cause stated. | SEPI-7602: detected 20 minutes after the earliest known activity, contained 2 hours 10 minutes later. | The closing account states what worked, the control gap and the root cause, and an action is proposed. SE-PI-3 stated: "SEKC-2, patching. The incident lead wrote: "The portal was two versions behind"." Proposal: `for the incident response lead, review the report and assign the proposed action`. |
| SEPI-7603 | A root cause that is not established. | SEPI-7603: the closing account says how the key left the company is not established. | SE-PI-4 not established: "The root cause is not established, by the answer given. The report says so and names none." To settle first: SE-PI-4. Proposal: `for the incident response lead, establish the root cause, or issue the report with it not established`. |

- `get_closing_review_report` with `SEPI-7599` answers 404: "No closing review with id SEPI-7599. The security incident register holds no closing review with that id. Nothing else was looked up and nothing was saved."
