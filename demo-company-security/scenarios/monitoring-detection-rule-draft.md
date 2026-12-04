### Rule requests and the log schema

The threat intelligence analyst asks the detection engineer for a rule, with a passage of a threat report as text. The log schema gives the fields of each of the six log sources, SELS-1 to SELS-6, and the company's detection rules are each tagged with a technique. The cases are SEDQ-9901 to SEDQ-9903. Detection Rule Draft works here: a model reads the passage, and the system drafts the rule and its test cases and names the existing rules.

`get_rule_request_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_rule_request_question` gives the passage and the two closed lists; `get_rule_request_review` takes the model's answer as JSON text and measures it. `get_rule_draft_rules` gives the rules and the log schema. The right answers below are the picks a right model gives; a pick whose words are not in the passage is check the words, and a pick off its list or missing is not a choice.

#### The rule draft rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| SE-DD-1 | Technique: The one technique of the company's list the passage describes. | None. |
| SE-DD-2 | Log field: The one field of the log schema in which the behaviour would be seen, with the value the passage gives for it. | None. |
| SE-DD-3 | Draft rule: A rule on the field's log source that matches where the field holds the value. | A rule is drafted only when both picks are settled; it matches where one field contains one value of the passage. |
| SE-DD-4 | Test cases: Two test cases for the draft: an event the rule must match and an event it must not. | None. |
| SE-DD-5 | Existing rules: Every detection rule already tagged with the technique, switched on or off. | None. |

#### Detection Rule Draft

Table heading `Detection rule draft. For the detection engineer. Not deployed.`, columns `| # | Rule | What the records show | Source | Mark |`, one row for each rule. Marks: `not a choice`, `check the words`, `not worked out`, `rule exists`, `stated`, `drafted`, `no rule`. Proposals, the first that applies: `for the detection engineer, a pick is missing or not on its list: write the rule by hand`; `for the detection engineer, check the words a pick rests on against the passage, then review the draft`; `for the detection engineer, compare the draft with the existing rules before deciding on it`; otherwise `for the detection engineer, review the draft rule and its test cases, and decide whether to deploy it`. Saved with `save_detection_rule_draft` (draft); `list_detection_rule_drafts` lists the drafts. The agent's folder is [security/agents/detection-rule-draft](../security/agents/detection-rule-draft/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| SEDQ-9901 | A rule drafted for a technique with no rule. | SEDQ-9901; no detection rule is tagged SETQ-109. | A rule and two test cases are drafted, and no rule is yet tagged with the technique. SE-DD-3 drafted: "Name: New scheduled task to stay on a host, seen in task_name. Log source: SELS-1 Endpoint agent. Matches an event where task_name contains "SysHealthCheck". Tagged SETQ-109. The rule is a draft and is switched on nowhere." SE-DD-5 no rule: "No detection rule is tagged SETQ-109." Proposal: `for the detection engineer, review the draft rule and its test cases, and decide whether to deploy it`. |
| SEDQ-9902 | A technique that already has a rule switched on. | SEDQ-9902; SEDR-20 is tagged SETQ-118 and switched on. | SE-DD-5 rule exists: "Already tagged SETQ-118: SEDR-20 Mail forwarding rule to an outside address, on SELS-3, switched on." To settle first: SE-DD-5. Proposal: `for the detection engineer, compare the draft with the existing rules before deciding on it`. |
| SEDQ-9903 | A technique whose only rule is switched off. | SEDQ-9903; SEDR-31 is tagged SETQ-107 and switched off. | SE-DD-2 stated: "The field parent_process of SELS-1 Endpoint agent, which holds the process that started it. The value the passage gives: "merrowsvc"." SE-DD-5 rule exists: "Already tagged SETQ-107: SEDR-31 Command shell started by the ERP service, on SELS-1, switched off." To settle first: SE-DD-5. Proposal: `for the detection engineer, compare the draft with the existing rules before deciding on it`. |

- `get_rule_request_review` with `SEDQ-9899` answers 404: "No rule request with id SEDQ-9899. Security monitoring holds no rule request with that id. Nothing else was looked up and nothing was saved."
