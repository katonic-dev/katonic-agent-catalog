# The company and the rules

The sales pack shares its company, its systems and its rules with the finance, HR and procurement packs. The one file for all four is [finance/spec/00-company-and-rules.md](../../finance/spec/00-company-and-rules.md): read it first. It is binding for this pack too.

What is sales's own:

- **The systems sales reads.** `registry` (employees, departments, cost centres, customers) and `sales`, the pack's own system: the customer relationship records of Tarnwell Distribution and Tarnwell Services (accounts, contacts, leads, opportunities with their stage history, activities and meeting records), the products and the price book, quotes, order forms, partners and their deal registrations, quotas and forecast calls, maintenance subscriptions with their usage, the sales rules and the sales policy as numbered sections.
- **The area files.** [01-leads-and-accounts.md](01-leads-and-accounts.md) (group 1, the leads and accounts desk), [02-deals-and-quotes.md](02-deals-and-quotes.md) (group 2, the deal desk), [03-pipeline-forecast-and-renewals.md](03-pipeline-forecast-and-renewals.md) (group 3, the pipeline desk, and the policy questions in chat), [04-desks.md](04-desks.md).
- **The one approval.** The approver the discount matrix names approves a deal before `record_deal_approval` records it, in Deal Approval Pack's workflow.
- **A customer is a company, and a control point stays a record.** A lead from a company on the competitor list, a lead routed to the person who qualified it, a quote approved by the person who prepared it, an order form countersigned by the deal's own owner, an activity recorded long after its date: each is given as the record that holds it, in a row of its own. No agent accuses anyone, and none names a motive.
- **No agent sells, prices or books.** No sales agent sends an email or a quote to a customer, changes a deal's stage, approves a discount, signs or sends a quote or an order form, assigns a lead, merges or changes a record of the customer relationship system, approves a partner's registration or renews a contract. An account executive, the sales development lead, the sales operations manager, the partner manager, the deal desk manager, the renewals manager, the sales director or the managing director decides.

## The sales system

Path `/sales`, record sets starting `sl_`. It reads the register (`rg_`) with `.get(..., {})` and changes nothing outside its own sets. Every percentage is worked out in exact decimals and given to one decimal, rounded half up, so a value exactly on a limit falls the way the rule says. Every amount is in USD to the cent.

### Ids, fixed

| Record | Ids |
|---|---|
| Lead | LD-1001 to LD-1499 (cases from LD-1401, plain leads LD-1001 to LD-1399) |
| Account; contact | ACC-1201 to ACC-1299; CON-1301 to CON-1399 |
| Opportunity; activity | OPP-1501 to OPP-1599; ACT-1601 to ACT-1699 and ACT-3001 upward for plain activities |
| Product; price book line | PRD-1701 to PRD-1799; PBL-1701-<n> |
| Quote | QUO-1801 to QUO-1899 |
| Order form | ORF-1901 to ORF-1999 |
| Partner; deal registration | PRT-2101 to PRT-2199; DR-2201 to DR-2299 |
| Maintenance subscription | SUB-2301 to SUB-2399 |
| Quota; forecast call | QTA-<owner>-<quarter>; FCS-<owner>-<quarter> |
| Stalled deal list (saved) | STL-<owner>-<date> |
| Sales rule | QL-1 to QL-9 (inbound leads), RT-1 to RT-9 (routing), DU-1 to DU-9 (duplicates), PD-1 to PD-9 (partner registrations), RC-1 to RC-9 (records), QC-1 to QC-9 (quotes), DA-1 to DA-9 (deal approval), OFC-1 to OFC-9 (order forms), SD-1 to SD-9 (stalled deals), FO-1 to FO-9 (forecast), RW-1 to RW-9 (renewals) |
| Sales policy section | SLP-1 to SLP-40 |

The id ending in 99 of each kind is the id that is not held. Sales's employees are EMP-3350 to EMP-3359, added to the register by group 1. Accounts link to the register's customers (`customer_id`) where the company already sells to them; a prospect has no customer id.

### The people who decide

| Role | Who | Decides |
|---|---|---|
| Sales development lead | EMP-3354 | An inbound lead: ready for an account executive, nurture or back to marketing |
| Sales operations manager | EMP-3350 | A lead's routing, a merge of two records, a record to complete |
| Partner manager | EMP-3355 | A partner's deal registration |
| Deal desk manager | EMP-3356 | A quote, an order form before booking, a discount above 5.0% up to and including 10.0% |
| Sales director | EMP-3039 | A discount above 10.0% up to and including 20.0%, the stalled deals and the forecast of the sales team |
| Managing director of Tarnwell Distribution | EMP-3032 | A discount above 20.0%, and a deal below the margin floor |
| Renewals manager | EMP-3357 | The renewal of a maintenance subscription |

## Types and forms

Eleven of the twelve agents are workflow agents and one, Product and Policy Q&A, is a chat agent answering from the numbered sections SLP-1 to SLP-40. Each workflow agent is built once as the fixed steps of its `workflow/` folder, in the newer form of [docs/agent-folder-format.md](../../docs/agent-folder-format.md): tools read the case, code checks the read against the rules' order and writes the reply, and the system saves the draft. Its `instructions.md` and `tests.yaml` give the same job as a chat agent, for the tests run in a chat. It is started from Work Room, Automations with a form, by a clock or by an arrival the company raises. The one approval: in Deal Approval Pack's workflow the approver the matrix names approves, then `record_deal_approval` records it.
