# Handover Note Preparation

For one handover from one adviser to another, reads every item handed over so that the adviser taking over starts from a complete note: each item's state against the handover time, in the order of its time due, with the customer and the last contact, each with the support system's sentence. An open item with no time due recorded cannot be told. It changes no item and no owner.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | The adviser handing over, or their team leader, with the handover to prepare |
| How people meet it | Work Room, Automations |
| Reads from | The company's support system: the handover with every handover rule worked out, in one read |
| Changes | Saves a draft handover note. The draft changes no item and no owner |

## What it does

- Reads the handover, every time. One read gives what the support system worked out for each item, with a standing and a sentence.
- Writes one row for each item, in the order of its time due, with the system's sentence and its standing as the mark: done, open, overdue, waiting on customer or cannot tell. It works out no time of its own.
- Gives an open item due exactly at the handover time as overdue, and one due a minute after it as open.
- Gives an item waiting on the customer as waiting on customer, even past its time due.
- Says an open item with no time due recorded cannot be told.
- Saves the note as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: nothing left open; the items waiting on customers; the open items by time due; the overdue items first; or the items with no time due first.

## What it does not do

- Change an item, its owner or its time due, or close an item.
- Write to a customer.
- Give a time due the records do not hold.
- Judge an adviser or a customer.

## What you set up

- No model: the workflow has no model step.
- The company's support system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the support system's read gives every state, time and sentence the reply needs, and code writes the reply in the shape [`instructions.md`](instructions.md) sets. A handover the support system does not hold ends the run at its read step, with the support system's own words, and nothing is saved.

- **Where staff start it.** In Work Room, Automations, as "Handover Note Preparation".
- **The form.** One field, "Handover": the id of the handover.
- **What else starts it.** Nothing else.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- HND-4961: both items resolved before the handover. Proposal: nothing left open.
- HND-4962: HNI-4911 due exactly at the handover time, overdue; HNI-4912 due a minute after it, open. Proposal: the overdue items first.
- HND-4963: an open item and one waiting on the customer. Proposal: the open items by time due.
- HND-4964: HNI-4931 has no time due recorded. Proposal: the items with no time due first.
- HND-4965: one item waiting on the customer, past its time due, so not overdue. Proposal: the items waiting on customers.
- HND-4999: the support system holds no such handover. The run stops with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The adviser taking over works the items in the proposal's order, and the team leader decides any change of owner and has a time due recorded where one is missing. The agent decides nothing, judges no one and changes nothing.
