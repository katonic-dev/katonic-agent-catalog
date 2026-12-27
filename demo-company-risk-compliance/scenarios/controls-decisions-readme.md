# Note for README.md: who decides in the control testing system

Things to know

- `get_controls_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each. A holder who depends on the record, such as the head of a function, is named by the refusal of the change.
- `decide_remediation_action` (change) moves the due date of a remediation action, closes it or records its escalation, in the name of the head of its function; `raise_control_issue` (change) opens a control issue from a check that failed or drifted, in the name of the compliance monitoring analyst. Each rests on a saved digest whose line on the action or the check still holds. Neither sends anything, and both are given to no agent. The action digest RXOD-6106 and the monitoring digest RXD-4106 hold their cases.
- An issue raised with `raise_control_issue` on RXC-16 is named by the reviews of RXKB-5104 and RXW-3104 until the control testing system is reset.
