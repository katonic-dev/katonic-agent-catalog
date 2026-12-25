### Rules for changes in the QMS

A change is made in the name of a member of staff, given by employee id, and is refused with 409 when a rule forbids it. The refusal gives the reason and the rule, and nothing is changed. `get_qms_decision_rules` gives the rules.

| Rule | What it asks |
|---|---|
| DR-1 | A decision names the person who makes it by employee id. The person holds the role the decision belongs to and, where a plant is named, works at that plant. |
| DR-2 | A decision is recorded once. A second one on the same record is refused, not written over. |
| DR-3 | A decision that rests on a saved draft names its version. The facts are read again on the day. Where the rules give another proposal than the draft holds, a new draft is saved first. |
| DR-4 | Containment comes before a disposition. Rework needs a released rework instruction. Return to supplier needs a supplier recorded. Use as is needs written grounds. With no measurement outside, the only disposition is release of the lot; with a measurement that cannot be told, there is none until it is taken again. |
| DR-5 | On a critical characteristic the material review board decides, and the quality manager records the decision with the reference of the board's minute. |
| DR-6 | A supplier notice is sent once, when nothing is missing. It opens one corrective action request, due on the day the notice gives. Where a measurement was taken with a gauge out of calibration, the sender writes why the evidence stands. The notice of a closed report may still be sent. |
| DR-7 | A corrective action is verified only after the supplier has answered, on or after the day of the answer. Not effective keeps it open with a new due day, 10 working days on. |
| DR-15 | A claim out of warranty, made late, or with no commissioning recorded is not accepted. A claim accepted with a non-conformance on the build names it. |
