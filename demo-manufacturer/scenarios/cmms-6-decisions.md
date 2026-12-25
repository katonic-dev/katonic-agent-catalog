### Rules for changes in the CMMS

A change is made in the name of a member of staff, given by employee id, and is refused with 409 when a rule forbids it. The refusal gives the reason and the rule, and nothing is changed. `get_cmms_decision_rules` gives the rules.

| Rule | What it asks |
|---|---|
| DR-1 | A decision names the person who makes it by employee id. The person holds the role the decision belongs to and, where a plant is named, works at that plant. |
| DR-2 | A decision is recorded once. A second one on the same record is refused, not written over. |
| DR-3 | A decision that rests on a saved draft names its version. The facts are read again on the day. Where the rules give another proposal than the draft holds, a new draft is saved first. |
| DR-9 | A permit is issued by the safety manager, once, for an open work order, with a validity that holds the planned day. |
| DR-10 | A work order is scheduled only when the job pack for the day chosen is ready. A repeat failure needs a word from the planner. The technician named holds the maintenance skill. |
| DR-11 | A request is accepted only with every detail recorded and no possible duplicate open, at the priority MX-5 gives. A decline gives its reason; a decline as duplicate names the open work order or request. |
