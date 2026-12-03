# Note for README.md: identity and access

| System | Path | What it holds | Operations |
|---|---|---|---|
| identity | /identity | The directory and identity governance: the copy of the company's register, the employee, admin and service accounts with their sign-in methods, the groups and their members, the business systems with their owners and the role profile of each department, and beside them the reset requests, access requests, joiners, movers, leavers, access reviews and contractor accounts the agents read | 0 |

Things to know

- The register here is a copy of `demo-company`'s register, with the same ids and values, and the IT staff EMP-3600 to EMP-3616 added. `get_directory_person` reads one person with their accounts.
- An employee account is USR- and the number of the person's id. A starter whose first day is after the company date has no account yet.
