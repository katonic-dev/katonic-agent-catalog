# Customer Context

For a customer, and the contact on the line where one is named, gathers into one view what the adviser needs before speaking: the contacts of the last 90 days by channel, each open ticket with its first response and resolution due and where each stands, each order of the 90 days on time, late or due, each promised update not yet given, an open complaint, whether the contact on the line is authorised, and the preferred contact, each with the company support system's sentence. A contact on the line who is not authorised is named as a control point in a row of its own, as the record that holds it, accusing no one. It changes nothing and shares nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A ticket opened, for its customer, through a message that names the customer; or the customer handed to the desk |
| How people meet it | Customer context: the Contacts desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's support system: the customer from the register with its service profile, the emails, calls, chats and tickets of the 90 days, the open tickets with their targets, the orders, the promised updates, the complaints and the contacts, and the system's measure of each record, in one read |
| Changes | Saves a draft context for the customer. The draft shares nothing and changes nothing |
| Workflow form | [The job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the context, every time, with the contact on the line where the message names one. One read gives the customer and its service profile (the tier, the authorised contacts, the preferred contact) and what the system worked out: a standing and a sentence for each record, and the proposal its rules give.
- Writes one row for each record, in the rules' order (CX-9), with the system's sentence and its standing as the mark: listed, within, passed, on time, late, due, overdue, open, met, nothing found, control point, disagree or rules silent. It judges no row again and works out no time due.
- Marks a promised update due on the company's own date due, not overdue, with the system's sentence.
- Names first, in the summary, each row to act on: a target passed, an update overdue or due, an order late.
- Where the service profile and a later message name different preferred contacts, gives both and chooses neither.
- Where the contact on the line is held for two customers, marks it rules silent.
- Names a contact on the line who is not authorised in the row of the contact on the line, marked control point, says no account detail is shared, and names no motive.
- Saves the context as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: context ready; overdue promises and passed targets first; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Share an account detail with a caller, write to a customer, or change a ticket, a contact, a preferred contact or a customer record.
- Say what a contact may or may not be told.
- Work out a time due, a count of contacts or the days late of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The context is a draft for the adviser. Run the tests on your own model before you rely on it.

## What you set up

- The company's support system, connected as an MCP server or an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The read of a customer's context already gives every record and its measure, so the agent reads nothing apart.
- For the chat form the tests try, a model for the Reasoning tier.
- The Contacts desk, which sends the customer's id and the contact on the line, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand: Tool steps read and save, Code steps find the customer and the contact, check the read and write the reply, and there is no model step, since the system gives every finding. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. None of these steps has been run on a cluster yet.

1. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word. The chat agent is on the Reasoning tier with the two tools above and no others.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_customer_context` in Studio, Tool approval policies.
3. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft customer context. For the adviser. Not shared.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Record cell is never a dash) with one row for each record, and a last line that starts "Proposal:".
4. The eleven tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Customer Context".
- **The form.** Two fields: "Customer", the customer's id, and "Contact on the line", the contact's id, which may be left empty.
- **What a run does.** It takes the message "Gather the context for" with the customer's id and ", contact" with the contact's id. It is the message the tests send, so what was tested is what runs. With the contact left empty the first Code step finds the customer alone. The workflow's result is the reply in the shape above.
- **What else starts it.** Nothing yet. The area file has a ticket opened start Customer Context for its customer, and `workflow.yaml` names the arrival `ticket-opened`; but that arrival's message names the ticket and not the customer, so it does not start this form as written. A small adapter that reads the ticket and sends the message with its customer is needed, and is not written.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: five runs from Automations for each right-answer test, the draft the company holds after each, and whether an adapter can send the ticket's customer.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `CUS-607` with the contact CNT-2631: Hollybank Care Estates, a key account; two open tickets within, one order late by 3 days, and a promised update due today at 16:00. Proposal: context ready.
- `CUS-610`: Kilnmoor Water Company, two tickets with targets passed, an order late, a promised update overdue. Proposal: overdue promises and passed targets first.
- `CUS-612` with the contact CNT-2641: Millbeck Retail Parks; the site manager on the line is not an authorised contact. Proposal: a control point first.
- `CUS-614`: Orchard Lane Schools Trust; the service profile and a later message on a ticket name different preferred contacts. Proposal: the records disagree.
- `CUS-619` with the contact CNT-2650: Tilbrook Hotels; the facilities agent on the line is held for two customers. Proposal: the rules do not cover it.
- `CUS-699`: the register holds no such customer. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The adviser on the contact decides what to say, settles which preferred contact stands with the customer's authorised contacts, and shares no account detail with a contact who is not authorised. The customer service lead rules on a contact held for two customers. The agent decides nothing, judges no one and changes nothing.
