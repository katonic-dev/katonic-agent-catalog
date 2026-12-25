### Rules for changes in the EHS system

A change is made in the name of a member of staff, given by employee id, and is refused with 409 when a rule forbids it. The refusal gives the reason and the rule, and nothing is changed. `get_ehs_decision_rules` gives the rules.

| Rule | What it asks |
|---|---|
| DR-1 | A decision names the person who makes it by employee id. The person holds the role the decision belongs to and, where a plant is named, works at that plant. |
| DR-2 | A decision is recorded once. A second one on the same record is refused, not written over. |
| DR-14 | Days lost are recorded for an injury only, are never more than the days since the incident, and are only corrected upward, until a report to the regulator is on file. A regulator's report is recorded once, only for a reportable incident, with a filing day from the day it happened to the company date. |

| Change | What it does | Who makes it |
|---|---|---|
| `record_days_lost` | Records the days lost after an injury, or corrects them upward. | the safety manager, EMP-411 |
| `record_regulator_report` | Records a report filed with the regulator. It sends nothing. | the safety manager, EMP-411 |

No agent holds these two. The cases are with the review they follow, Safety Incident Report Review.
