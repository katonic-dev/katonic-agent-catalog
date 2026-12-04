# Data Set Access Request Check

Reads a request for read access to a table and checks it against the rules DT-AR-1 to DT-AR-4, so that the data owner decides from a complete picture: whether the access policy lists the requester's department for the table's classification, the least access that meets the stated purpose (personal columns the purpose does not need left out), whether the days asked are within the most the policy allows, and every approval required, each with the sentence of the company's data warehouse. It never grants access.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The data warehouse, when someone asks for read access to a table |
| How people meet it | Work Room, Automations, with the form; the data owner reads the result |
| Reads from | The company's data warehouse: the access request as made, the requester's department and role from the register, the table's classification and columns from the data catalogue, and the access policy, with the check the system worked out, in one read |
| Changes | Saves a draft access request check. The request, the table and every grant are unchanged; nothing is granted and no one is told. |

## What it does

- Reads the access request, every time. One read gives the request as made (the requester, the table, the columns, the purpose and the days) and what the system worked out: one standing and one sentence for each rule of the check.
- Writes one row for each rule, DT-AR-1 to DT-AR-4, with the system's sentence and its standing as the mark. It works out no rule of its own.
- Says whether the policy lists the requester's department for the table's classification.
- Gives the least access that meets the purpose, leaving out personal columns the purpose does not need.
- Says whether the days asked are within the most the policy allows, exactly the most counting as within, and names every approval required.
- Saves the access request check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Grant, change or revoke access.
- Tell the requester the outcome.
- Widen the least access, or promise an exception.
- Say whether the request is reasonable.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the data warehouse's fields and sentences.
- The company's data warehouse, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft access request check. For the data owner. Not issued.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Data Set Access Request Check".
- **The form.** One field, "Access request": the access request's id.
- **What else starts it.** A webhook. When the data warehouse records a request for read access to a table, the arrival `access-request` calls the workflow's webhook with the access request's id. On the simulated company, `POST /admin/simulate/access-request` makes one arrive, numbered from `DTY-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTY-801`: The sales director asking for all of the customers table for reporting: allowed, but without the names and emails. Proposal: for the data owner, if granted, grant no more than the least access set out.
- `DTY-802`: A buyer asking for the ledger, which is restricted to finance, IT and the executive office: not allowed. Proposal: for the data owner, the policy does not allow this access: decline it or ask the data governance lead for an exception.
- `DTY-803`: The customer service lead asking for customer contact details for 120 days: the right columns, too long. Proposal: for the data owner, if granted, shorten the access to the most the policy allows.
- `DTY-804`: The field maintenance manager asking for the visit performance table for six months: allowed as asked. Proposal: for the data owner, decide on the access as asked.
- `DTY-499`: the system holds no such access request. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The data owner decides whether to grant the access, and how much, with the other approvers the check lists. The data governance lead rules on an exception to the policy. The agent decides nothing, writes to no one and changes nothing.
