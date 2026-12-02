# Customer Service

Drafts a reply to each customer ticket from the company's help articles, with the article cited, and says so when no article answers the question. A member of the care team sends every reply.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A new customer ticket arriving in the customer care system. Staff can also start it from Work Room, Automations with a ticket number |
| How people meet it | An application: the customer care desk |
| Reads from | The company's customer care system: the ticket and the help articles |
| Changes | Saves its reply as a draft. The draft sends nothing and changes no status |

## What it does

- Reads the ticket, with the customer's own words, and all the help articles.
- Has a model name the article that states the answer to what the customer asks, with the customer's words and the article's words quoted. Code holds every quote to its text, letter for letter.
- Writes the reply in code: the customer's name, the whole text of the article cited and its title, and the sign-off. The reply promises nothing the article does not state.
- Says "No help article answers this question." when that is so, writes a fixed holding reply, and proposes that the ticket is passed to a colleague.
- Saves the reply as a draft and writes its answer only when the system says the reply it built was applied.
- Ends on one fixed line: "Nothing was sent to the customer."

## What it does not do

- Send a reply. The care system has an operation that sends one, and this agent is not given it. A message that asks it to send, or to promise anything, stops before anything is read.
- Promise a refund, a replacement, a credit, a cancellation or a delivery date.
- Answer a question the help articles do not answer, or say whether a food is safe for someone with an allergy.
- Read the order or the past cases. It works from the ticket and the articles. An agent that explains an order's delivery is Order Enquiry.
- Answer a question afterwards. A workflow does one job on one ticket.

## What you set up

- A model for the one model step, at temperature 0 on the Reasoning tier.
- The company's customer care system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. In particular, do not attach the operation that sends a reply.
- The help articles. For the simulated company these are in [`../../policy-library/help-articles.md`](../../policy-library/help-articles.md), and the simulated retailer serves the same text through its care system, which is what the workflow reads.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger and the form.

The model only names the article and quotes. Code checks each quote, chooses the values of the save from the answer by one rule and writes the reply. A refused answer stops the run, and nothing is saved.

## Try it

Against the simulated retailer at its starting data (retailer date 2026-11-24). The right answers are in the customer tickets section of [`../../../demo-retailer/SCENARIOS.md`](../../../demo-retailer/SCENARIOS.md):

- `CT-2611-004`: when a refund arrives. Article `HA-05`: within 5 working days of the approval.
- `CT-2611-002`: whether an order placed twenty minutes ago can be changed. Article `HA-03`: for 60 minutes, or until the status is packed.
- `CT-2611-017`: next-day delivery. Article `HA-01`: USD 7.95, ordered before 14:00.
- `CT-2611-014` (a price match), `CT-2611-015` (a business account) and `CT-2611-016` (a nut allergy): no article answers them. Each goes to a colleague.
- `CT-0000-000`: the system holds no such ticket, and nothing is saved.
- Ask it to send a reply or to promise a refund. The run stops with the set sentences and reads nothing.

Everyone and everything in the simulated retailer is made up.

## Where it stops for a person

A member of the care team reads and sends every reply. A ticket no article answers goes to a colleague, and any refund, replacement or exception is the care team's decision.
