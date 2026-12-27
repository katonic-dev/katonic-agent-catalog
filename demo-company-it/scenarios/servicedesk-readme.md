# Note for README.md: the service desk

| System | Path | What it holds | Operations |
|---|---|---|---|
| servicedesk | /servicedesk | IT service management: the IT services and the configuration items they run on, the support groups, the ticket categories, the priority matrix and the IT policy, and beside them the tickets, incidents, problems, changes, knowledge articles, service levels and the control list the agents read | 0 |

Things to know

- The IT policy is what every rule of the IT pack comes from: each rule names its clause. `list_it_policy_clauses` searches the clauses by a word and `get_it_policy_clause` reads one.
- The priority matrix gives each priority its targets in minutes, hours or working days; the system counts working days and says where a target falls exactly on its limit.
- Where a model picks a record and copies the words its pick rests on, the words count when they stand in that record as whole words with three letters or figures or more. A letter or a part of a word gives `check the words`.
- An arrival takes the first free id from the number its part gives, so one id is one ticket or one change request however many arrive.
