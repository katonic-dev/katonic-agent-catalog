# Email Triage

> **Replaced by [Contact Triage](../contact-triage/).** Contact Triage reads the same emails and new tickets as one model-led agent. This folder is kept until the pack table, the root README, the list of all agents and the generated pack-wide indexes are rewritten to name Contact Triage in its place; then it can be removed. Build Contact Triage, not this one.

For an email that arrives at one of the company's service mailboxes, sets out everything the triage lead needs to place it: the sender the company holds, a ticket the subject names, the team whose routing words the email holds, the priority the rules give, each attachment and any card number, each with the company support system's sentence. An attachment of a type the company does not open and a card number in the email are each named as a control point in a row of its own, as the record that holds it, accusing no one; the card number is shown by its last four digits only. It opens, assigns, reopens and answers nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | An email arriving at a service mailbox (the company's arrival `email-received`), or the email handed to the desk |
| How people meet it | Inbound emails: the Contacts desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's support system: the email as received, with any card number masked, the contacts and service profiles, the vendors of the register, the tickets, the teams and their routing words, and the system's measure of each check, in one read |
| Changes | Saves a draft triage on the email. The draft places, opens and answers nothing |
| Workflow form | [The job as fixed steps](workflow/README.md), for the workflow builder. |

## What it does

- Reads the email, every time. One read gives the email as received (the sender's address, the mailbox, the time, the subject, the body with any card number masked to its last four digits, the attachment names) and what the system worked out: a standing and a sentence for each check, and the proposal its rules give.
- Writes one row for each check, in the rules' order (EM-9), with the system's sentence and its standing as the mark: met, found, nothing found, placed, not placed, does not apply, control point, disagree or rules silent. It judges no row again and counts no days.
- Joins an email to a ticket closed exactly 14 days before it, and proposes the ticket for reopening, with the system's sentence.
- Where the ticket the subject names belongs to another customer than the sender, gives both and chooses neither.
- Where the email holds the words of two teams, names each team with its words and places the email with none.
- Where the email comes from a vendor's domain, marks it rules silent: the rules cover customers and senders the company does not know.
- Gives an automatic reply a row of its own: it makes no ticket.
- Names an attachment held unopened and a card number, masked, each in a row of its own, marked control point, and names no motive.
- Saves the triage as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: place as proposed; add to the ticket named; the email cannot be placed; no ticket, an automatic reply; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Open, assign, reopen or close a ticket, add an email to a ticket, or answer an email.
- Write a card number in full.
- Count days of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The triage is a draft for the triage lead. Run the tests on your own model before you rely on it.

## What you set up

- The company's support system, connected as an MCP server or an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The read of an email already gives the sender matched, the ticket named, the teams' words and the attachments, so the agent reads nothing apart; the search of emails is there for a message that gives a sender and no id.
- For the chat form the tests try, a model for the Reasoning tier.
- The Contacts desk, which sends the email's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand: Tool steps read and save, Code steps find the email, check the read and write the reply, and there is no model step, since the system gives every finding. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. None of these steps has been run on a cluster yet.

1. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word. The chat agent is on the Reasoning tier with the three tools above and no others.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_email_triage` in Studio, Tool approval policies.
3. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft email triage. For the triage lead. Not placed.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Check cell is never a dash) with one row for each check, and a last line that starts "Proposal:".
4. The thirteen tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Email Triage".
- **The form.** One field, "Email", the email's id.
- **What a run does.** It takes the message "Triage email" with the email's id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** The company's arrival `email-received`, which adds an email from EML-4270 upward, one placed as proposed and one that cannot be placed in turn.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `EML-4201`: Hester Lanyon of Brightwell Plumbing Merchants, two boxes short on ORD-4512, the delivery note attached. Proposal: place as proposed.
- `EML-4202`: Nell Garside of Gorsemoor Heating Services, "Re: [TKT-4131] valve still leaking", the ticket closed exactly 14 days before. Proposal: add to the ticket named.
- `EML-4203`: an address not held at Jessop and Wray Builders' domain, statement.zip attached and a card number in the body, ending 0004. Proposal: a control point first.
- `EML-4204`: Wilf Ackroyd of Pickering Vale Contractors writes on TKT-4114, which is Fallowfield Mechanical's. Proposal: the records disagree.
- `EML-4205`: Easterby Housing Trust, a key account, asks for a refund for an installation the engineer did not come to. Proposal: the email cannot be placed.
- `EML-4206`: a statement of account from the vendor Yarrow Lubricants. Proposal: the rules do not cover it.
- `EML-4207`: an automatic reply. Proposal: no ticket, an automatic reply.
- `EML-4299`: the system holds no such email. Two sentences, and nothing is saved.

Everyone and everything in the simulated company is simulated.

## Where it stops for a person

The triage lead places the email: opens the ticket or adds the email to the ticket named, decides on a reopening, settles a ticket reference that belongs to another customer, places an email that holds the words of two teams, and has the copy of an email with a card number deleted. The customer service lead rules on an email from a vendor. The agent decides nothing, judges no one and changes nothing.
