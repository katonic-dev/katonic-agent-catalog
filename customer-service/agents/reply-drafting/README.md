# Reply Drafting

For a ticket waiting on the service team, sets out when the reply is due, whether the writer of the customer's latest message is an authorised contact, the order line by line, the delivery records, the help articles that are current, any refund or credit record, each promise not yet kept and anything asked that the rules hold nothing on, each with the company support system's sentence, and drafts the reply to the latest message, citing each current article by its id. A writer who is not an authorised contact is named as a control point in a row of its own, as the record that holds it, accusing no one, and the reply gives that writer no account detail. It sends nothing: the adviser who owns the ticket edits and sends the reply.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A customer's message on a ticket, called by the service desk's own tool, or the ticket handed to the desk |
| How people meet it | A reply: the Resolutions desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's support system: the ticket with its messages, history and promised updates, the latest message, the articles that may be cited and the system's measure of each reply rule, in one read |
| Changes | Saves a draft, with the reply. The draft sends nothing |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder, with one model step for the words of the reply. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the ticket, every time. One read gives the ticket as held and what the system worked out: the latest message, the articles that may be cited, a standing and a sentence for each check and the proposal the rules give.
- Writes one row for each check, in the order of RD-9, with the system's sentence and its standing as the mark. It works out no quantity, no date due and no count of days, and judges no row again.
- Gives an article reviewed exactly 365 days before the company's date as current, and cites it; an article reviewed longer ago is not current and is not cited.
- Where a refund or credit record is pending, says in the reply that it is with the refunds and credits officer and gives no amount.
- Where the delivery note and the proof of delivery give a different quantity, gives each and chooses neither, and the reply says only that the records are being checked.
- Where the customer asks for compensation, lost business or a penalty, marks it rules silent, and the reply neither grants nor refuses it.
- Names a writer who is not an authorised contact in a row of its own, marked control point, and names no person as to blame and no motive; the reply gives no account detail.
- Drafts the reply as one paragraph: the greeting, the answer from the records, each open promise spoken to, each current article cited, and the sign-off with the ticket's id.
- Saves the draft with the reply, and says it was saved only if the system's reply says so.
- Ends with one proposal line: reply ready to check and send; a decision is needed before the reply; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Send a reply.
- Promise, grant or refuse a refund, a credit, a replacement or compensation.
- Change a ticket, its priority or its owner, or close it.
- Work out a quantity, a date due or a count of days of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The reply is a draft for the adviser. Run the tests on your own model before you rely on it.

## What you set up

- The company's support system, connected with the two operations listed in [`agent.yaml`](agent.yaml) and no others: the read and the save.
- A model for the Reasoning tier, for the chat form and for the workflow form's one model step.
- The Resolutions desk, which sends the ticket's id, if you want to meet the agent through a screen.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The agent is built as the fixed steps of [`workflow/`](workflow/README.md): a Tool step reads, a Code step checks the read and asks the model for the words of the reply, a Code step holds those words to the records and puts the greeting and the sign-off round them, a Tool step saves the draft and a Code step writes the reply. Its README holds the steps, the model's prompt, the build by hand and what the form does not guarantee.
2. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word, on the Reasoning tier with the read and the save and no other tool.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_reply_draft` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft reply. For the adviser. Not sent.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Check cell is never a dash) with one row for each check, the heading "Reply" with the reply as one paragraph, and a last line that starts "Proposal:".
5. The ten tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Reply Drafting".
- **The form.** One field, "Ticket": the ticket's id.
- **What a run does.** It takes the message "Draft a reply for" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply, word for word. No step waits for a person: the adviser sends the reply from the service desk's own tool.
- **What else starts it.** A call from the service desk's own tool, when a customer's message arrives on a ticket. The invented company raises no arrival for that.

To be checked on a cluster, and not yet run: five runs from Automations for each right-answer test, the draft the company holds after each, and the model step's answers.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `TKT-4121`: Callum Rees asks when the rest of ORD-4521 will arrive; line 2 is short by 10, the balance promised for 2 Dec 2026; KB-6 reviewed exactly 365 days before, current. Proposal: reply ready to check and send.
- `TKT-4122`: RFD-4611 pending; KB-12 current, KB-27 not current. Proposal: a decision is needed before the reply.
- `TKT-4123`: Pieter Brandt is not an authorised contact of CUS-613: a control point, and the reply gives no account detail. Proposal: a control point first.
- `TKT-4124`: by DN-66524, 60 delivered; by the proof of delivery, 54. Proposal: the records disagree.
- `TKT-4125`: compensation for lost business asked, and a promised update not given. Proposal: the rules do not cover it.
- `TKT-4199`: the system holds no such ticket. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The adviser who owns the ticket edits and sends the reply, gets the decision a pending refund or an open promise needs, settles a disagreement between the delivery records, and does not share account detail with a writer who is not authorised. The customer service lead rules on a request the rules are silent on. The agent decides nothing, judges no one and sends nothing.
