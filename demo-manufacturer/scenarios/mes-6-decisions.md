### Rules for changes in the MES

A change is made in the name of a member of staff, given by employee id, and is refused with 409 when a rule forbids it. The refusal gives the reason and the rule, and nothing is changed. `get_mes_decision_rules` gives the rules.

| Rule | What it asks |
|---|---|
| DR-1 | A decision names the person who makes it by employee id. The person holds the role the decision belongs to and, where a plant is named, works at that plant. |
| DR-2 | A decision is recorded once. A second one on the same record is refused, not written over. |
| DR-3 | A decision that rests on a saved draft names its version. The facts are read again on the day. Where the rules give another proposal than the draft holds, a new draft is saved first. |
| DR-8 | A batch is released only on a complete record. A test outside its limits is rejected and never released. A record incomplete, or a result missing, goes back for correction and is neither released nor rejected. A rejection and a record sent back give the reason. |

| Change | What it does | Who makes it |
|---|---|---|
| `decide_batch_release` | Records release, reject or send back on a closed batch record. | the quality assurance reviewer, EMP-413 |

No agent holds it. The cases are with the check it follows, Batch Record Check.
