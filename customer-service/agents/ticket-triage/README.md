# Ticket Triage

> **Replaced by [Contact Triage](../contact-triage/).** Contact Triage reads the same emails and new tickets as one model-led agent. This folder is kept until the pack table, the root README, the list of all agents and the generated pack-wide indexes are rewritten to name Contact Triage in its place; then it can be removed. Build Contact Triage, not this one.

For a new ticket, sets out everything the triage lead needs to assign it: the category against the ticket's words, the priority, the team and the owner the rules propose with each adviser's open tickets, the information the category needs and what is missing, the order named, any possible duplicate, who raised the ticket and the first response due, each with the company support system's sentence. An order named that is held for another customer is named as a control point in a row of its own, as the record that holds it, with no detail of that order shared and accusing no one. It assigns, merges and closes nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A ticket opened (the company's arrival `ticket-opened`), or the ticket handed to the desk |
| How people meet it | New tickets: the Contacts desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's support system: the ticket as opened, the categories and their words, the teams and every adviser's open tickets, the customers' orders, the other tickets of the customer and the contacts, and the system's measure of each check, in one read |
| Changes | Saves a draft triage on the ticket. The draft assigns, merges and closes nothing |
| Workflow form | [The job as fixed steps](workflow/README.md), for the workflow builder. |

## What it does

- Reads the ticket, every time. One read gives the ticket as opened (the channel, when and by whom, the customer, the contact or the person who raised it, the subject, the description, the category chosen, the impact stated, the order and the other details the categories need, the attachments) and what the system worked out: a standing and a sentence for each check, and the proposal its rules give.
- Writes one row for each check, in the rules' order (TR-9), with the system's sentence and its standing as the mark: met, proposed, missing, found, nothing found, does not apply, due, control point, disagree or rules silent. It judges no row again and counts no tickets, hours or days.
- Proposes the owner with the fewest open tickets, a tie going to the lower id, with each count as the system gives it.
- Names a possible duplicate only where another open ticket of the customer names the same order in the 7 days; an earlier ticket that is resolved is none.
- Where the category chosen and the ticket's words point to different categories, gives both and chooses neither.
- Where the ticket was raised by someone who is not a contact of a customer, marks it rules silent.
- Names each piece of information missing.
- Names an order held for another customer in the row of the order, marked control point, gives no detail of it, and names no motive.
- Saves the triage as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: assign as proposed; back to the adviser for missing information; a possible duplicate first; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Assign, merge, reopen or close a ticket, or write to a customer.
- Give a detail of an order held for another customer.
- Count open tickets, hours or days of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The triage is a draft for the triage lead. Run the tests on your own model before you rely on it.

## What you set up

- The company's support system, connected as an MCP server or an imported API, with the four operations listed in [`agent.yaml`](agent.yaml) and no others. The read of a ticket already gives the categories, the open loads, the order's customer and any duplicate, so the agent reads nothing apart to triage; the ticket read and the search of tickets are there to answer a question on a ticket a row names.
- For the chat form the tests try, a model for the Reasoning tier.
- The Contacts desk, which sends the ticket's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand: Tool steps read and save, Code steps find the ticket, check the read and write the reply, and there is no model step, since the system gives every finding. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. None of these steps has been run on a cluster yet.

1. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word. The chat agent is on the Reasoning tier with the four tools above and no others.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_ticket_triage` in Studio, Tool approval policies.
3. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft ticket triage. For the triage lead. Not assigned.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Check cell is never a dash) with one row for each check, and a last line that starts "Proposal:".
4. The twelve tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Ticket Triage".
- **The form.** One field, "Ticket", the ticket's id.
- **What a run does.** It takes the message "Triage ticket" with the ticket's id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** The company's arrival `ticket-opened`, which adds a ticket from TKT-4170 upward with no owner, one to assign as proposed and one back to the adviser for a photo in turn.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `TKT-4101`: Corrin Building Supplies, a late delivery of ORD-4502; EMP-3384 and EMP-3385 hold 6 open tickets each, and the earlier ticket on the order is resolved. Proposal: assign as proposed, to EMP-3384.
- `TKT-4102`: Upholland Agricultural Supplies, damaged brackets on ORD-4503 and no photo. Proposal: back to the adviser for missing information.
- `TKT-4103`: Fallowfield Mechanical names ORD-4508, held for another customer. Proposal: a control point first.
- `TKT-4104`: Quenby Industrial Estates chose invoice and account for valves that are cracked and leaking. Proposal: the records disagree.
- `TKT-4105`: a tenant of a flat Easterby Housing Trust owns, not a contact, reports a leaking radiator valve. Proposal: the rules do not cover it.
- `TKT-4106`: Dellow Construction's return of couplings on ORD-4505, with an open ticket on the same order 3 days before. Proposal: a possible duplicate first.
- `TKT-4199`: the system holds no such ticket. Two sentences, and nothing is saved.

Everyone and everything in the simulated company is simulated.

## Where it stops for a person

The triage lead assigns the ticket, decides on a merge, sends a ticket back to the adviser for what is missing, settles a category the ticket's words dispute, and looks at an order named that is held for another customer before any detail of it is shared. The customer service lead rules on a ticket raised by someone who is not a contact. The agent decides nothing, judges no one and changes nothing.
