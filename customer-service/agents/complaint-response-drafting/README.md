# Complaint Response Drafting

Drafts the final response to a customer's letter of complaint. One agent reads the letter and finds each point it raises, quoting the customer's own words, with the records the support system holds for each point and whether they support it. A second agent writes the response sentence by sentence, each sentence with the records it rests on, and a third checks each sentence against the letter and the records. Code holds all three to the complaint as read, checks the remedy against the complaints handler's limit and the deadlines as the system works them out, and writes the frame of the response. The complaints handler, or the customer service lead where the remedy is above the handler's limit, approves before the response is recorded as sent. It decides nothing: it sends nothing, gives no refund or credit, closes nothing and judges no one.

## Agent details

| | |
|---|---|
| How it is started | A complaint ready for its final response, called by the service desk's own tool, or by hand from the Resolutions desk or Work Room, Automations, with the complaint's id |
| How complex | A graph of fifteen steps: one read, three model agents, six Code steps, the save, an approval and the send |
| Model agents | Three: the complaint reader, with four read tools of the support system, and the response drafter and the response checker, with six each |
| Model tier | Reasoning |
| Systems it reads | The company's support system only: the complaint and its letter, the customer's orders, delivery notes, tickets, calls, chats, emails and refund requests, the complaint procedure, the dates of a complaint and the check of its remedy |
| What it changes | Saves a draft complaint response. After the approver approves, the workflow records the response as sent in the approver's name. No other record changes |
| How people meet it | The Resolutions desk, and Work Room, Automations |

## Key features

- **The points come from the letter, not from a list.** The support system keeps the letter whole and holds no list of points. The reader finds each point and quotes the customer's words; code checks every quote against the letter, letter for letter.
- **Each point is held to the records.** For each point the reader names the records it looked at and gives the words of a record that holds it. A point no record supports is marked nothing found, and a record the letter names that the system does not hold is shown to the approver and never named in the response.
- **Every date and figure is the records'.** A date, time or amount in a point or a sentence that its sources do not hold stops the run.
- **The remedy and the limits are the system's.** The amount must be the one the register logs. The system's rows give it against the complaints handler's USD 250.00 (CM-5) and the customer's goodwill credits in 365 days against USD 1,500.00 (GW-2, the goodwill check's rule), and choose who approves.
- **The deadlines are the system's.** The acknowledgement within 3 days and the final response due 21 days after receipt are worked out with the company's clock; an overdue response is drafted all the same and says so.
- **A second agent checks the first.** The checker marks each sentence supported, not supported, or a promise no record makes. Anything but supported stops the run.
- **The frame is code's.** The first line, the remedy at the logged amount, the referral wording of KB-31 word for word and the sign-off are written by code. No sentence names a member of staff, gives blame or offers a remedy.
- **A control point names records, not motives.** A handler who is the person complained about is named in a row of its own, as the records that hold it.

## What the models do, and what code does

The complaint reader:

- reads the complaint and its letter whole, lists every point the letter raises in the customer's words, and plans its own look-ups among the customer's records and any record the letter names;
- marks each point found or nothing found, with the record words that show it, and gives the remedy the letter asks for.

The response drafter:

- reads the complaint and the records itself, and writes a sentence for each point, plain and fair, each with the ids of the records it rests on and the words it quotes;
- says "we hold no record" where no record holds a point, and promises nothing.

The response checker:

- reads the letter and the records itself, and gives each sentence one verdict: supported, not supported, or a promise, with the record and the words that support it.

Code:

- holds every quote to the letter or its record, every record id to what the read holds, and every date and figure to its sources;
- holds the remedy to the register and every verdict to its record, and checks that each point has a sentence;
- writes the frame of the response, the rows (the system's own, with a row for each point), the summary and the proposal the system's rules give, saves the draft, writes what the approver reads, and lets only a response ready to approve reach the approval.

## Example interaction

The message: "Draft the response to complaint CMP-4701." Sybil Marwood of Jessop and Wray Builders writes that two pallets of press-fit tees were confirmed for 19 Nov 2026, that the service line promised them "first thing" that day "without fail", that they came on 23 Nov 2026 and were left outside a locked site gate, that one pallet's wrapping was torn, and that nobody called back. She asks for a goodwill credit of USD 250.00.

What the reader finds, each point quoted from the letter:

| Point | Records | Mark |
|---|---|---|
| The order confirmed for delivery on 19 Nov 2026 | ORD-4561 promised 19 Nov 2026; DN-66561 dated 23 Nov 2026 | found |
| Told the pallets would come first thing, without fail | CALL-4361: the call holds no such words | nothing found |
| Left outside the locked site gate | DN-66561: "left outside the locked site gate; no one on site to sign" | found |
| One pallet's wrapping torn open | no record holds it | nothing found |
| Nobody ever called | CALL-4361: "I'll call you back when the driver has a time." | found |

The response the drafter writes, in its own words, each sentence with what it rests on: the order promised for 19 Nov 2026 and delivered on 23 Nov 2026; that the record of the call holds no promise of delivery without fail; the pallets left at the locked gate, as the delivery note records; that we hold no record of the torn wrapping; that our adviser said we would call back and did not; an apology. The checker marks each sentence supported.

What code adds: the line with the complaint and the date received, "A goodwill credit of USD 250.00, as you asked, is offered with this response.", the referral wording to the Meridia Trade Disputes Service word for word and the sign-off; the system's rows, with the remedy exactly the handler's USD 250.00, within, and the goodwill credits in 365 days within; and the proposal for the complaints handler: response ready to approve.

The draft saved: version 1 on CMP-4701, by "Complaint Response Drafting". The run waits for the complaints handler, EMP-3382. Nothing is sent until the handler approves.

## Architecture

```mermaid
sequenceDiagram
    participant Desk as Resolutions desk
    participant WF as Workflow
    participant Reader as Complaint reader (model agent)
    participant Drafter as Response drafter (model agent)
    participant Checker as Response checker (model agent)
    participant Support as Support system
    participant Approver as Complaints handler or customer service lead
    Desk->>WF: Draft the response to complaint CMP-...
    WF->>WF: Code: find the complaint id
    WF->>Support: Read the complaint whole
    WF->>Reader: Read the letter of complaint CMP-...
    Reader->>Support: Reads it chooses: complaint and letter, customer's records, any record by id, procedure
    Reader-->>WF: One JSON object: each point quoted, its records, record words and mark; the remedy
    WF->>WF: Code: check every quote, record, figure and the remedy
    WF->>Drafter: Draft the final response, with the points as checked
    Drafter->>Support: Reads it chooses: records, dates, remedy check
    Drafter-->>WF: One JSON object: the sentences, each with its sources and quotes
    WF->>WF: Code: hand on the sentences only
    WF->>Checker: Check each sentence of the draft
    Checker->>Support: Reads it chooses: letter, records, dates, remedy check
    Checker-->>WF: One JSON object: a verdict for each sentence
    WF->>WF: Code: check every sentence and verdict, write the frame, rows and proposal
    WF->>Support: Save the complaint response as a draft
    WF->>WF: Code: write what the approver reads; let only a response ready to approve go on
    WF->>Approver: Approve
    Approver-->>WF: Approved
    WF->>Support: Record the response as sent, in the approver's name
    WF-->>Desk: The draft response and the proposal
```

## Set it up

- A model on the Reasoning tier for the three model agents.
- The company's support system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). Each model agent holds the read tools listed for it under `model_agents`; the workflow also calls `get_complaint_response`, `save_complaint_response`, and after an approval `send_complaint_response`.
- A tool approval policy that auto-approves `save_complaint_response`, which only writes a draft. `send_complaint_response` is not auto-approved: it runs only after the approval step.
- A guardrail profile for each model agent.
- The Resolutions desk, if you want to meet the agent through a screen.

Build the complaint reader from [`instructions.md`](instructions.md), the response drafter from [`agents/response-drafter.md`](agents/response-drafter.md) and the response checker from [`agents/response-checker.md`](agents/response-checker.md), publish all three, then import [`workflow.canvas.yaml`](workflow.canvas.yaml) and put each published agent's id in its agent step. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form, the approval and what to check once it is built.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`. The two cases of [`sample-data/`](sample-data/) are `CMP-4701`, complete, and `CMP-4703`, incomplete; each holds the letter as the system holds it and what a right run finds.

- `CMP-4701`: a late delivery left at a locked gate. Five points, three found and two nothing found, and a goodwill credit of exactly the handler's USD 250.00. Proposal: ready to approve, for the complaints handler.
- `CMP-4702`: an invoice for 60 valves where 48 were delivered, and the complaint is overdue. Proposal: overdue, ready to approve.
- `CMP-4703`: missed engineer visits under a job number the system does not hold, a call-out charge no record holds, and a goodwill credit of USD 400.00 above the handler's limit. Proposal: for the customer service lead.
- `CMP-4704`: a call to the service line, and the handler is the person complained about. Proposal: a control point first.
- `CMP-4705`: a valve that keeps leaking, and the ticket's history and the acknowledgement message give different acknowledgement dates. Proposal: the records disagree.
- `CMP-4706`: a subcontractor's driver at the customer's yard. Proposal: the rules do not cover it.
- `CMP-4799`: the system holds no such complaint. The run stops and nothing is saved.

`POST /admin/reset/support` puts the support system back, with no response recorded as sent. Everyone and everything in the simulated company is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each complaint with the points and records a right run finds, the look-ups each agent makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The complaints handler approves the final response, or the customer service lead where the remedy is above the handler's USD 250.00, and only then is it recorded as sent, in the approver's name. A complaint with a control point, records that disagree, or a matter the rules do not cover stops before the approval, for a person to settle first. A point no record holds is answered as "we hold no record of it" and never promised. The agent decides nothing, judges no one and sends nothing by itself.
