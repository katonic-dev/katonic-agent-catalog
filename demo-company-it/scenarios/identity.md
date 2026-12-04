## Identity and access (system: identity)

The directory and identity governance system holds every account of the company's people and what each may reach: one employee account for each person on the register who has started (USR- and the number of the person's id), the admin accounts of the IT staff who administer servers, the directory and the cloud, the groups and their members, the business systems with their owners, and the role profile of each department, which says what a person of that department is given. It holds the copy of the company's register it is fed from. Each part an agent reads sits beside these, with its own section below.

### The register and the directory

| What | Ids | Notes |
|---|---|---|
| Entities | ENT-1 to ENT-3 | Tarnwell Manufacturing; Tarnwell Distribution; Tarnwell Services |
| Departments | DEP-11 to DEP-25 | DEP-13 is Information technology |
| Employees | EMP-3001 to EMP-3616, as the register numbers them | a copy of `demo-company`'s register, with the IT staff EMP-3600 to EMP-3616 added |
| Employee accounts | USR- and the number of the employee's id, for example USR-3018 | 158 accounts: everyone on the register who has started, but the people the leaver records hold |
| Admin accounts | ADM-3018, ADM-3603, ADM-3604, ADM-3605, ADM-3606, ADM-3610 | each in an administrators group |
| Groups | GRP-1 to GRP-64 | everyone, each entity, each department, each business system's users, and the administrators groups GRP-60 to GRP-64 |
| Business systems | BSY-1 to BSY-12 | each with its owner, who approves access to it |
| Role profiles | RLP-11 to RLP-25 | one for each department: its groups, its software and its devices |

A starter whose first day is after the company date has no account yet.

- `get_directory_account` with `USR-3018` gives the account of Kit Sandercock (EMP-3018), enabled, with an authenticator app as its sign-in method.
- `get_directory_account` with `USR-9999` answers 404: "No account with id USR-9999. The directory holds no account with that id."
