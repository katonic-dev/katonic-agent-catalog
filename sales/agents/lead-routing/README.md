# Lead Routing

For a lead marked sales-ready, sets out everything the sales operations manager needs to decide who owns it: the kind of lead, the segment, the territory, any account already held with the lead's web domain, each owner the routing rules name with the open leads each holds, and the owner the rules propose, each with the company sales system's sentence. An owner proposed who qualified the lead is named as a control point in a row of its own, as the records that hold it, accusing no one. It assigns no lead and writes to no one.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A lead marked sales-ready (the company's arrival `lead-qualified`), or the lead handed to the desk |
| How people meet it | Leads to route: the Leads and accounts desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's sales system: the lead with who qualified it, any company register extract, the territories, the accounts held, each owner's open leads from the register, and the system's measure of each check, in one read |
| Changes | Saves a draft routing on the lead. The draft assigns no owner |
| Workflow form | [The job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the lead, every time. One read gives the lead (the company, its web domain, country, town, employees and industry, the enquiry's words, who qualified it and when, and any company register extract) and what the system worked out: a standing and a sentence for each of the six checks, with each owner the rules name and the open leads each holds.
- Writes one row for each check, in the rules' order, with the system's sentence and its standing as the mark: met, found, nothing found, no room, proposed, control point, disagree or rules silent. It judges no row again and counts no open leads.
- Puts a company of exactly 500 employees in key accounts, and gives an owner holding 24 open leads room, the lead making exactly the limit of 25, with the system's sentence.
- Where every owner the rules name holds 25 open leads, marks the capacity no room and proposes no one.
- Where the lead's form and a company register extract give a different town, gives the territory and the owner each way and chooses neither.
- Where the lead asks for services only, marks the kind of lead rules silent: the routing table covers leads for goods.
- Names an owner proposed who qualified the lead in the owner's row, marked control point, and names no motive.
- Saves the routing as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: route to the owner proposed; no owner has room; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Assign a lead to an owner or move a lead between owners.
- Write to an owner, a lead or a customer.
- Propose an owner the routing rules do not name, or count open leads of its own.
- Judge a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The routing is a draft for the sales operations manager. Run the tests on your own model before you rely on it.

## What you set up

- The company's sales system, connected as an MCP server or an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The routing read already gives the owners from the register with the open leads each holds, so the agent reads nothing apart.
- For the chat form the tests try, a model for the Reasoning tier.
- The Leads and accounts desk, which sends the lead's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand: Tool steps read and save, Code steps find the lead, check the read and write the reply, and there is no model step, since the system gives every finding. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. None of these steps has been run on a cluster yet.

1. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word. The chat agent is on the Reasoning tier with the two tools above and no others.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_lead_routing` in Studio, Tool approval policies.
3. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft lead routing. For the sales operations manager. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Check cell is never a dash) with one row for each check, and a last line that starts "Proposal:".
4. The thirteen tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Lead Routing".
- **The form.** One field, "Lead", the lead's id.
- **What a run does.** It takes the message "Route lead" with the lead's id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** The company's arrival `lead-qualified`, which adds a sales-ready lead from LD-1480 upward, from Tallowby and from outside Meridia in turn.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: five runs from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `LD-1411`: Fernleigh Joinery, Northgate. Dorian Halsey holds 24 open leads and has room; the lead makes exactly 25. Proposal: route to the owner proposed.
- `LD-1412`: Gannet Port Authority Services, exactly 500 employees, key accounts; both key accounts owners hold 25. Proposal: no owner has room.
- `LD-1413`: Hartfield Plumbing, Ferry Row. Rollo Fenwick is proposed and qualified the lead: a control point. Proposal: a control point first.
- `LD-1414`: Kelderby Homes, Tallowby by the form and Marlow Reach by the company register extract CRX-5540. Proposal: the records disagree.
- `LD-1415`: Ruthven Care Group asks only for a maintenance contract. Proposal: the rules do not cover it.
- `LD-1401`: not marked sales-ready. The system's sentence, and nothing is saved.
- `LD-1499`: the system holds no such lead. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The sales operations manager decides who owns the lead and assigns it in the sales system, decides what happens when no owner has room, settles records that disagree, looks at an owner proposed who qualified the lead, and decides on a lead for services only. The agent decides nothing, judges no one and changes nothing.
