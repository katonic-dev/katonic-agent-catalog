# Note for README.md: who decides in the risk system

Things to know

- `get_risk_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each. A holder who depends on the record, such as the head of a risk unit, is named by the refusal of the change.
- `decide_regulator_notification` (change) records, for one regime of an incident, whether its regulator is notified, and sends nothing. The case keeps the decisions in the list `regime_decisions`. `set_self_assessment_ratings` (change) records the rating of each risk of a unit and holds the self-assessment, whose review then answers 404. Both are given to no agent. The cases RXNC-9006 to RXNC-9008 and the self-assessment RXW-3106 are for them.
