# Note for README.md: who decides in the security monitoring system

Things to know

- `get_monitoring_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each.
- `decide_containment_ask` approves or refuses a containment ask, and `settle_alert` closes a new alert as expected activity or opens a case on it. Both are changes, given to no agent. Each rests on a saved draft that agrees with the records; `settle_alert` takes the picks again and a time, `at`. No host is isolated and no account is disabled.
- Where `settle_alert` opened a case that has no containment ask, `POST /admin/simulate/containment-asked` adds the ask to the case opened last, with the evidence its playbook asks for next, up to two pieces. With no such case the ask is on SEC-6202.
