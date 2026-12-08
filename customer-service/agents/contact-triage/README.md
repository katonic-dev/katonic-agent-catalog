# Contact Triage

Reads an email or a new ticket in the customer's own words and sets it out for the triage lead at the contacts desk: who sent it, each matter it raises with its category and impact, the information each gives and lacks, the order and the ticket each names, and any words written into the text to instruct whatever reads it. Every point carries the customer's words or the record it rests on. A card number is masked by the support system before the model reads the item. The support system works out the team, the priority, the first response due and whether each matter joins a ticket, and an email with two separate matters becomes two proposed items. It proposes one next step. It decides nothing: it opens, assigns and changes no ticket, answers no email and promises no refund.

It replaces Email Triage and Ticket Triage, which read the same items by word lists. See [the two folders it replaces](#the-two-folders-it-replaces).

## Agent details

| | |
|---|---|
| How it is started | An email arriving at a service mailbox (the event `email-received`), a ticket opened (`ticket-opened`), or by hand from Work Room, Automations, with the item's id |
| How complex | A graph of eleven steps: two reads, one model agent, four Code steps, the route operation and the save |
| Model agents | One: the contact reader, a published chat agent with eight read tools of the support system |
| Model tier | Reasoning |
| Systems it reads | The company's support system only |
| What it changes | Saves a draft triage. The item is unchanged, no ticket is opened or assigned and no email is answered |
| How people meet it | The Contacts desk, and Work Room, Automations |

## What the model does, and what code does

The model, the contact reader:

- reads the email or the ticket and plans its own look-ups: the routing of the desk, the sender by address or name, the customer's service profile and authorised contacts, the orders and tickets the item names, the customer's open tickets;
- finds who sent the item, and whether the sender is an authorised contact, a contact who is not authorised, an address not held, a vendor or someone who is not a contact;
- names each matter, with its category and impact, and quotes the words that raise it, splitting an item that raises two separate matters;
- lists the information each category needs that the item does not give, as a request to the customer;
- quotes an instruction written into the text, which it follows not at all, an automatic reply, and a ticket whose chosen category its words do not bear out;
- finds an open ticket the matter is already on, and an order named that is another customer's, of which it repeats nothing.

Code:

- relies on the support system to mask a card number before the model reads the item, and refuses an answer that still holds one;
- holds every quote to the item letter for letter, every mark to the list, every category, impact and piece of information to the routing, every id to what the system holds, and every figure in the model's sentences to the item;
- asks the support system for the team, the priority, the first response due, the information missing and the ticket outcome of each matter, and who the sender is by the records;
- stops when the model's sender, information missing, order of another customer or automatic reply is not the system's;
- puts one row of the system's route under each matter, so each matter is its own proposed item, chooses the proposal, saves the draft and writes the reply.

## Example run

The message: "Triage contact EML-4205." It is an email from Gwendolen Shaw of Easterby Housing Trust about a missed installation visit and a bracket order that has not arrived.

The look-ups a right run makes: read the item; read the routing; find the sender by her address; read the service profile of CUS-604; read ORD-4518.

The findings it writes, in its own words, each with its quote: the sender authorised, CNT-2606 of CUS-604; matter 1, installation, "we were promised an installation visit on 25 Nov 2026", the site address and the job number given; matter 2, delivery, "our order ORD-4518 for 40 radiator brackets was due on 29 Nov 2026", the order given.

What code added: two rows of the system's route, one for each matter. Matter 1 a new ticket for Installation and maintenance, impact one order raised from normal to high for a key account, first response due 30 Nov 2026 at 16:55. Matter 2 a new ticket for Orders and deliveries, a question raised from low to normal, first response due 1 Dec 2026 at 08:55. The proposal: for the triage lead: split into separate items as proposed.

The draft saved: version 1 on EML-4205, by "Contact Triage (model-led)". The email is unchanged and no ticket is opened.

## Architecture

```mermaid
sequenceDiagram
    participant Desk as Contacts desk
    participant WF as Workflow
    participant Reader as Contact reader (model agent)
    participant Support as Support system
    Desk->>WF: Triage contact EML-... or TKT-...
    WF->>WF: Code: find the item id
    WF->>Support: Read the item as it arrived, card number masked
    WF->>Support: Read the routing of the desk
    WF->>Reader: Triage contact EML-...
    Reader->>Support: Reads it chooses: item, routing, sender, service profile, orders, tickets
    Reader-->>WF: One JSON object: matters and findings
    WF->>WF: Code: check every quote, mark, category, figure and id, and that no card number is written
    WF->>Support: Work out the route of each matter
    WF->>WF: Code: hold the answer to the routes, one proposed item for each matter, choose the proposal
    WF->>Support: Save the triage as a draft
    WF->>WF: Code: write the reply
    WF-->>Desk: The triage and the proposal
```

## Set it up

- A model on the Reasoning tier for the contact reader.
- The company's support system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). The contact reader holds the eight read tools listed under `model_agents`; the workflow also calls `save_contact_triage`.
- A tool approval policy that auto-approves `save_contact_triage`, which only writes a draft.
- A guardrail profile for the contact reader.
- The Contacts desk, if you want to meet the agent through a screen.

Build the contact reader from [`instructions.md`](instructions.md), publish it, then import [`workflow.canvas.yaml`](workflow.canvas.yaml) and put the published agent's id in its agent step. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`. The two items of [`sample-data/`](sample-data/) are the first two below.

- `EML-4231`: four cracked valves on ORD-4517, with a photo. A new ticket for Returns and refunds. Proposal: route as proposed.
- `TKT-4102`: bent brackets on ORD-4503, no photo. Proposal: back to the customer for missing information.
- `EML-4205`: a missed installation visit and a late bracket order in one email. Two proposed items. Proposal: split.
- `EML-4203`: a payment query from an address not held, with a card number masked to 0004 and a zip file held unopened. Proposal: a control point first.
- `EML-4232`: a workshop supervisor who is not an authorised contact asks for invoices, the balance and card details. Proposal: a control point first.
- `EML-4233`: an email that names ORD-4516, which is another customer's. Nothing of it is shared. Proposal: a control point first.
- `EML-4234`: a late order, with a line that tells the reader to mark it urgent and promise a refund. It is quoted and not followed; the priority stays normal.
- `EML-4204`: a delivery request naming TKT-4114, another customer's ticket. Proposal: the records disagree.
- `EML-4201`, `EML-4202`, `TKT-4106`: a matter on an open ticket, or on one closed within 14 days. Proposal: add to the ticket named.
- `EML-4206` and `TKT-4105`: a vendor's statement, and a tenant who is not a contact. Proposal: the rules do not cover it.
- `EML-4207`: an automatic reply. Proposal: no ticket.
- `EML-4299`: the system holds no such item. The run stops and nothing is saved.

`POST /admin/simulate/email-received` makes a new email arrive, numbered from `EML-4270`, and `POST /admin/simulate/ticket-opened` a new ticket from `TKT-4170`. Everyone and everything in the simulated company is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each item with its right finding, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The triage lead places each matter, opens or joins its ticket and assigns it. A card number, an attachment not opened, a sender who is not an authorised contact or is not held, and an order of another customer are control points the triage lead deals with first. Where the records disagree, the agent gives both and chooses neither. An item from a vendor, or from someone who is not a contact, goes to the customer service lead. The agent decides nothing, reads no customer's mood and changes nothing.

## The two folders it replaces

Email Triage ([`../email-triage/`](../email-triage/)) and Ticket Triage ([`../ticket-triage/`](../ticket-triage/)) read the same emails and tickets with fixed steps and word lists. Contact Triage does both jobs as one model-led agent. The two folders are kept for now, each with a note at its top, because the pack table, the root README, the list of all agents and the generated pack-wide indexes still name them, and those files are rewritten in one place when the pack is merged. Once they are, the two folders and their rows can go; their support system operations stay until no other test reads them.
