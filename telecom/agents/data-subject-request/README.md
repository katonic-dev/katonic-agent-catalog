# Data Subject Request

When a person asks to see or erase the data the operator holds on them, sets the request against the privacy procedure and the map of systems that hold personal data, and drafts the assembly for the privacy officer. It releases nothing, erases nothing, confirms nobody's identity and writes to nobody.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A data subject request arriving. Staff can also start it from Work Room, Automations |
| How people meet it | An application: the Compliance desk |
| Reads from | The operator's compliance system: the request with the identity check and where the customer's records are, counted and dated; the privacy procedure PP-1 to PP-8; the data map DM-1 to DM-6 |
| Changes | Saves a draft assembly. It releases nothing and erases nothing |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the request, the privacy procedure and the data map, every time. One read gives the request as received, the identity check, the response date with the days from the operator date and, only where identity is confirmed, for each entry of the data map the records by kind, the counts by standing of retention, the latest date kept until, and the groups that name or belong to another person.
- Assembles nothing while identity is not confirmed: one row, with the system's sentence. Where no step of the procedure covers the request, such as one made for a person who has died, says so and leaves the decision to the privacy officer.
- Reads the request's own words. Where they ask for something other than the kind the request was logged as, gives both and marks nothing for release or erasure.
- For a request to see data, puts each entry that holds records in scope and gives a row of its own for each group that concerns other people: the other number in each call record taken out, the lines other people use and their records left out, a note that names another person with the name to be taken out. It writes no such name.
- For a request to erase data, puts in scope what is past retention and keeps what is inside it or on the last day of its period, and says for each group kept why and until when.
- Lists systems, counts and rules, and shows no record's contents.
- Saves the assembly as a draft, and says it was saved only if the system's reply says so.
- Ends with one of five proposal lines for the privacy officer.

## What it does not do

- Release data, erase records, send a response or write to a requester. The privacy officer approves every release and every erasure.
- Confirm anybody's identity, or assemble anything for a requester whose identity is not confirmed.
- Count records or days, or work out a date. Every count and date is the system's.
- Show the contents of a record, a call's other number or the name a note gives.
- Guarantee every reading. Whether a note names another person, whether the procedure covers a request, and what a request's words ask for are the model's readings; code holds each to what was read. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier, for the workflow's one model step.
- The operator's compliance system, connected as an imported API, with the four operations listed in [`agent.yaml`](agent.yaml) and no others. The system's two changes for the privacy officer, `release_data_subject_response` and `erase_customer_records`, are never attached.
- A tool approval policy that auto-approves `save_data_subject_assembly`, which saves a draft only.
- The Compliance desk, [`../../desks/compliance/`](../../desks/compliance/README.md), if you want to meet the agent through a screen.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. [`../../BUILD-PLAN.md`](../../BUILD-PLAN.md) says why.

## Try it

Against the invented operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

- `DSR-5601`: a clean request to see data. Due 20 Dec 2026, 22 days after the operator date. Six rows in scope, and complaints hold none. Proposal: to approve the release.
- `DSR-5602`: an erasure of a closed account. The account, its contacts and 3 orders in scope; 31 bills (until 30 Jun 2032) and 2,040 call records (until 30 Jun 2027) kept by law. Proposal: to approve the erasure, with records kept by law.
- `DSR-5603`: the requester is not the account holder and holds no authority. One row, identity not confirmed. Nothing is assembled.
- `DSR-5604`: a family account. The lines two other people use and their 1,930 call records are left out, the other number is taken out of her own 880, and a note that names a neighbour gets a row. Proposal: to approve the release.
- `DSR-5605`: a daughter asks for the data of her late father. The procedure does not cover it, and the privacy officer decides.
- `DSR-5606`: 40 bills, 11 past retention and in scope, one on the last day of its period and still kept, 28 inside retention. Proposal: to approve the erasure, with records kept by law.
- `DSR-5607`: logged as a request to see data, while its own words ask that everything be deleted. Both are given, nothing is marked. Proposal: with a point that needs settling first.
- `DSR-5699`: the system holds no such request. Nothing is saved.

Everyone and everything in the invented operator is invented, and so is its data protection office.

## Also tried with documents

Not yet run. The area file asks for DSR-5601 to be tried once as a draft with the request as a file uploaded in the conversation and the privacy procedure as a document in a knowledge source. The workflow takes one message and reads the request from the system, so this run is a chat draft of the instructions, not the workflow. Record the result here and in the agent's State as it comes out.

## Where it stops for a person

The privacy officer approves every release and every erasure, decides what the procedure does not cover, settles which a request asks for where its records disagree, and asks a requester whose identity is not confirmed for what is missing. A person sends the response. The agent decides nothing and changes nothing.
