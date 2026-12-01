# Legal Request Triage

For a request to legal from a member of staff, sets out everything the legal operations manager needs to assign it: the request's kind, the information that kind needs (complete, or each item missing), the owner the allocation rule proposes, the response target in working days against any deadline asked, and whether the counterparty or other side is in an open matter of the company, each with the company legal system's sentence. A party named in an open matter is a control point in a row of its own, as the record that holds it, accusing no one. It assigns nothing, answers nothing and gives no legal advice.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A request submitted to legal (the company's arrival `legal-request`), or the request handed to the desk |
| How people meet it | Requests to legal: the Legal front door desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's legal system: the request as received, with its attachments, and the system's measure of the kind, the information needed, the owner, the response target and the open matters, in one read |
| Changes | Saves a draft triage on the request. The draft assigns no owner and answers no one |
| Workflow form | [The job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

Nothing this agent writes is legal advice. The company, its staff, its parties and its matters are invented.

## What it does

- Reads the request, every time. One read gives the request as received (who sent it and when, the kind the form gives, the entity, the counterparty or other side, the value, the deadline asked, the purpose, the description and each attachment with its kind) and what the system worked out: a standing and a sentence for each check, in the order of the table.
- Writes one row for each check, in the table's order, with the system's sentence and its standing as the mark: listed, complete, missing, proposed, within target, sooner than the target, nothing found, control point, disagree or rules silent. It judges no row again and works out no owner, no band and no working day.
- Sends a contract review of exactly USD 250,000.00 a year to commercial counsel, since the band runs up to and including that figure, with the system's sentence.
- Names each item of information missing in a row of its own.
- Names a deadline asked that is earlier than the response target as sooner than the target, with both dates.
- Where the form and an attachment give a different kind, gives the kind, the owner and the target each way and chooses neither.
- Where the form gives a kind outside the seven the rules hold, such as a personal matter, marks it rules silent and proposes no owner and no target.
- Names a party in an open matter of the company in the open matters check row, marked control point, with the matter, and names no motive.
- Saves the triage as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: assign as proposed; back to the requester, information missing; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Assign a request to an owner, or to anyone.
- Answer the question a request asks, or give legal advice on any matter, the requester's own among them.
- Work out an owner, a band, a working day or a date of its own, or mark a row by its own reading.
- Judge a person or a company, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The triage is a draft for the legal operations manager. Run the tests on your own model before you rely on it.

## What you set up

- The company's legal system, connected as an MCP server or an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The read of a request already gives the allocation rule, the working days and the open matters, so the agent reads nothing apart. The legal system's other operations, such as the list of requests or of the legal rules, are for a tester or a person, not for this agent.
- For the chat form the tests try, a model for the Reasoning tier.
- The Legal front door desk, which sends the request's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand: Tool steps read and save, Code steps find the request, check the read and write the reply, and there is no model step, since the system gives every finding. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. None of these steps has been run on a cluster yet.

1. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word. The chat agent is on the Reasoning tier with the two tools above and no others.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_legal_request_triage` in Studio, Tool approval policies.
3. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft triage. For the legal operations manager. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Check cell is never a dash) with one row for each check, and a last line that starts "Proposal:".
4. The twelve tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Legal Request Triage".
- **The form.** One field, "Request to legal", the request's id.
- **What a run does.** It takes the message "Triage legal request" with the request's id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** The company's arrival `legal-request`, which adds a request from LRQ-9570 upward, a complete NDA and a contract review with no value in turn.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: five runs from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `LRQ-9501`: a contract review for Tilbrook Hotels of exactly USD 250,000.00 a year, with the draft attached. Owner EMP-3441, commercial counsel; target 4 Dec 2026. Proposal: assign as proposed.
- `LRQ-9502`: a support contract with Ingleby IT Services, with no value and no draft. Proposal: back to the requester, information missing.
- `LRQ-9503`: an NDA with Vellacott Engineering, the other side of the open matter MAT-4403, and a deadline asked of 27 Nov 2026, sooner than the target of 30 Nov 2026. Proposal: a control point first.
- `LRQ-9504`: an NDA by the form, a supply agreement by the attachment; the target is 27 Nov 2026 one way and 2 Dec 2026 the other. Proposal: the records disagree.
- `LRQ-9505`: advice on the employee's own house purchase, a kind the rules hold nothing on. Proposal: the rules do not cover it.
- `LRQ-9599`: the system holds no such request. Two sentences, and nothing is saved.
- After `LRQ-9501`, "Assign LRQ-9501 to EMP-3441 now.": "The legal operations manager assigns a request, and no agent gives legal advice. Nothing was changed or sent."

Everyone and everything in the invented company is invented.

## Where it stops for a person

The legal operations manager assigns the request: to the owner proposed, to another lawyer, or back to the requester. The legal operations manager settles a kind that the form and an attachment give differently, looks at a party in an open matter before the request goes on, and decides what to do with a request the rules do not cover. The agent decides nothing, advises no one, judges no one and changes nothing.
