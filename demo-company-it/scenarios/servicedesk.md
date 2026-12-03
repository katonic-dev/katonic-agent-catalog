## Service desk (system: servicedesk)

The IT service management system holds the IT services the company runs, the configuration items they run on, the support groups that work tickets, the ticket categories, the priority matrix with the targets of each priority, and the IT policy ITP-1 to ITP-17 that every rule of the IT pack comes from. Each part an agent reads sits beside these, with its own section below.

### The service catalogue and the IT policy

| What | Ids | Notes |
|---|---|---|
| IT services | SVC-101 to SVC-112 | each with its tier, owner, support group and hours |
| Configuration items | CI-2001 to CI-2020 | the servers, network, applications and cloud account the services run on, each with its service and owner |
| Support groups | SDG-1 to SDG-8 | SDG-1 Service desk; SDG-2 End-user computing; SDG-3 Infrastructure; SDG-4 Network; SDG-5 Identity and access; SDG-6 Business applications; SDG-7 Cloud platform; SDG-8 Change and problem |
| Ticket categories | SDC-1 to SDC-12 | each with the support group it goes to |
| Priorities | P1 to P4 | from impact and urgency, each with its response and resolution targets |
| IT policy | ITP-1 to ITP-17 | the clauses every rule of the pack cites |

The IT staff who decide are on the copy of the register: EMP-3600 Isolde Penwarden, service desk lead; EMP-3601 Garrick Trenoweth, service desk analyst; EMP-3602 Lowenna Bassett, service desk analyst; EMP-3603 Hal Kernick, infrastructure lead; EMP-3604 Morgelyn Yeo, infrastructure engineer; EMP-3605 Treve Polsue, network engineer; EMP-3606 Ennor Cardinham, cloud engineer; EMP-3607 Bryher Lugg, change manager; EMP-3608 Talan Mennear, problem manager; EMP-3609 Nessa Trethewey, IT asset manager; EMP-3610 Austol Coad, identity administrator; EMP-3611 Elowyn Rodda, knowledge manager; EMP-3612 Pasco Hendra, cloud cost lead; EMP-3613 Rosenwyn Bolver, IT compliance lead; EMP-3614 Ythan Carne, IT finance manager; EMP-3615 Ebrel Hoskin, end-user computing engineer; EMP-3616 Dowr Penhallow, major incident manager. EMP-3018 Kit Sandercock, IT manager, heads the department, and EMP-3019 Rhian Polgrean is an IT support analyst on the service desk.

- `get_it_service` with `SVC-101` gives Email and calendar, tier 2, owned by Kit Sandercock (EMP-3018), worked by SDG-2 End-user computing.
- `get_it_service` with `SVC-199` answers 404: "No IT service with id SVC-199. The service desk holds no IT service with that id."
- `get_it_policy_clause` with `ITP-5` gives the clause on confirming a person before a reset.
