### Rules for changes in the ERP

A change is made in the name of a member of staff, given by employee id, and is refused with 409 when a rule forbids it. The refusal gives the reason and the rule, and nothing is changed. `get_erp_decision_rules` gives the rules.

| Rule | What it asks |
|---|---|
| DR-1 | A decision names the person who makes it by employee id. The person holds the role the decision belongs to and, where a plant is named, works at that plant. |
| DR-2 | A decision is recorded once. A second one on the same record is refused, not written over. |
| DR-3 | A decision that rests on a saved draft names its version. The facts are read again on the day. Where the rules give another proposal than the draft holds, a new draft is saved first. |
| DR-12 | An order is released only when every row of its readiness check is ready. Release reserves its components for it. Stock reserved for one order is not available to another, and an order's own reservation is not counted against it. |
| DR-13 | A planner acts only on a message that stands, of the planner's own run, and does what the message asks. A past due order is given a new due day, on or after the company date. |
| DR-16 | A change is approved only with an effectivity date and only when each component it brings in has both approvals (AS-1). Each order in progress or affected, each stock left and each purchase order affected is answered in the decision. |
