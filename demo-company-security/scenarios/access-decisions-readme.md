# Note for README.md: who decides in the access security system

Things to know

- `get_access_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each. A holder who depends on the record, such as the owner of a role, is named by the refusal of the change.
- `decide_privileged_assignment`, `decide_checked_account` and `decide_group_change` are changes made by a member of staff, and are given to no agent. The first keeps or removes one assignment of a privileged access review, which reads certified when every assignment is decided. The second disables an account of an account check, keeps it or names its owner. The third lets a change to an administrator group stand, or orders it reversed with an approved ticket from SEKT-901; the group itself is not changed.
- The decisions are held in lists on the review or the check: `assignment_decisions`, `account_decisions` and `change_decisions`. The reads show them. A record with no decision holds no such list.
