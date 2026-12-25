### Rules for changes in the ERP

A change is made in the name of a member of staff, given by employee id, and is refused with 409 when a rule forbids it. The refusal gives the reason and the rule, and nothing is changed. `get_erp_decision_rules` gives the rules.

| Rule | What it asks |
|---|---|
| DR-1 | A decision names the person who makes it by employee id. The person holds the role the decision belongs to and, where a plant is named, works at that plant. |
| DR-2 | A decision is recorded once. A second one on the same record is refused, not written over. |
| DR-3 | A decision that rests on a saved draft names its version. The facts are read again on the day. Where the rules give another proposal than the draft holds, a new draft is saved first. |
| DR-12 | Only a planned order is released, by its own planner, and only when every row of its readiness check is ready. Release reserves its components for it. Stock reserved for one order is not available to another, and an order's own reservation is not counted against it. |
| DR-13 | A planner acts only on a message that stands, of the planner's own run, and does what the message asks. A past due order is given a new due day, on or after the company date; no other message takes a day. |
| DR-16 | A change is approved only with an effectivity date and only when each component it brings in has both approvals (AS-1). Each order in progress or affected, each stock left and each purchase order affected is answered in the decision. A rejection gives its reason and answers no row. |

| Change | What it does | Who makes it |
|---|---|---|
| `release_production_order` | Releases a planned order and reserves its components. | the order's own production planner, EMP-401 or EMP-402 |
| `act_on_exception_message` | Moves or cancels the purchase order a message names. | the production planner of the run, EMP-401 or EMP-402 |
| `decide_engineering_change` | Records approve or reject for an engineering change. | the change board chair, EMP-416 |

No agent holds these three. The cases are with the check each change follows: the release under Production Order Readiness Check, the action under Material Planning Exception Review, the decision under Bill of Materials Change Review.
