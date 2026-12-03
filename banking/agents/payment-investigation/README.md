# Payment Investigation

Traces a payment's status, lines up the messages exchanged about it, and drafts the reply to the customer or the other bank. It stops before any recall, amendment or return.

| | |
|---|---|
| Type and form | Workflow of fixed steps, event-triggered agent |
| What starts it | A query on a payment: the bank's payments system announces each new payment investigation through its event, and staff can start a run by hand with the investigation's id |
| How people meet it | An application: the Payments desk |
| Reads from | The bank's payments system: the investigation with the bank rules it lists and the whole payment with its timeline and messages, and a search of earlier payments by the beneficiary's name |
| Changes | Saves a draft reply with the findings it rests on. The draft sends nothing and changes no status |
| Website page | [katonic.ai/use-cases/banking-payment-investigation-agent](https://www.katonic.ai/use-cases/banking-payment-investigation-agent) |

## What it does

- Reads the investigation, the payment it concerns with its status timeline, and every message exchanged about it, in one read.
- Lines up the messages in date order, each with its id, its type, its direction and what its key fields say.
- Sets the amount instructed against the amount settled and the amount credited, and says the difference as a number.
- Applies the bank rule the investigation lists (its id, its text and the note that says why it applies), and checks that the rule's text still says what the reply says the bank does. When it lists none, no rule applies and the table says No rule needed.
- Searches the payments by the beneficiary's name for earlier payments to the same beneficiary, and says what the search found.
- Writes one row for each finding: the evidence ids, what the records show, the rule, and a mark: confirmed, to correct, missing or unclear.
- Drafts the reply to the customer under its own heading, "Draft reply. Not sent.": a greeting, short paragraphs written from fixed sentences filled with the system's fields, a sign-off. It names a rule in words and holds no account id or IBAN. The desk shows it as a card the operator can edit.
- Saves the reply as a draft, and writes its own reply only once the system's reply says the draft that was built was saved.
- Ends with the proposal line "Proposal: approve the reply to the customer".

## What it does not do

- Recall a payment, amend one or return one, or ask another bank to. A person does that.
- Send the reply. The payments operator approves it and a person sends it.
- Claim a charge back from another bank. It says what the bank's rule says the bank does.
- Fill a gap. Where the records do not settle a point the reply rests on, the run stops before the save with a sentence that refers the case to a person.
- Answer a type of investigation, a rule or a return reason it does not know. It refers them to a person.
- Read a desk's own account of the case. Only the investigation's id is taken from the message.
- Answer a question afterwards, or a request to recall or send: a run does one job on one message.

## What you set up

- The bank's payments system, connected as an imported API. The workflow's Tool steps use the three operations listed in [`agent.yaml`](agent.yaml) and no others.
- No model: the workflow has no model step.
- The bank's event for a new payment investigation, pointed at the workflow's webhook, to start a run for each investigation. Staff can also start a run by hand from Work Room, Automations.
- The [Payments desk](../../desks/payments/README.md), if you want the reply shown beside the case. Its cases carry the investigation's id, which is all a run takes from a message.

## Build it

The steps, the code of each Code step and how to build them by hand are in [`workflow/README.md`](workflow/README.md). [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster.

1. The reply must keep the shape the desk reads, which [`instructions.md`](instructions.md) sets: a "Summary" heading, the heading "Draft proposal. For the payments operator. Not issued.", a seven-column table (the fifth column is called Rule), the reply under the heading "Draft reply. Not sent.", and a last line that starts "Proposal:". Code writes it; change `workflow/step.py`, the instructions and the desk's `routing` setting for "Investigation" together.
2. The tests are in [`tests.yaml`](tests.yaml). The workflow answers the five with the bank connected and one message, and leaves out the two it cannot be in; `workflow/README.md` says which and why.

## Try it

Against the simulated bank at its starting data, started with `BANK_TODAY=2026-11-24` so that the dates agree with the desk's demo cases:

- `INV-5001`: a payment of USD 1,850.00 that the beneficiary says never arrived. It was credited on 21 Nov 2026, after a hold at the correspondent bank until its next processing day, 3 days after sending. The status report says ACSC. The system lists no bank rule, so none applies. The reply tells the customer it arrived, with the date.
- `INV-5002`: a payment of USD 25,000.00 that arrived short. An intermediary bank deducted USD 37.50, so 24,962.50 arrived. The charges were OUR, so the deduction is wrong under MTB-PAY-RULE-105, the one rule the system lists. The reply says the bank will claim it back.
- `INV-5003`: a payment of USD 3,200.00 that came back. The beneficiary account is closed (reason AC04). The money was credited back to ACC-1006-01. A new payment needs corrected details (MTB-PAY-RULE-106, the one rule the system lists).

Everyone and everything in the simulated bank is made up.

## Where it stops for a person

The payments operator reads the proposal and approves the reply, asks for more, or refers the case. Nothing is sent by the agent. Any recall, amendment, return or claim on an intermediary bank is done by a person.
