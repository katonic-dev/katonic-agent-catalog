# Data Subject Request Preparation

For a person's request for their personal data (access or erasure), sets out everything privacy counsel needs to decide the reply: the request type, the identity check, the reply's due date in calendar days, the records in scope by system from the personal data index, each record that may be withheld, each record kept by a retention rule for an erasure, and each record under a legal hold, each with the company legal system's sentence. It names systems, kinds of record and counts, never a record's contents or a person a record names. A record under a legal hold is a control point in a row of its own, accusing no one. It answers no one, and sends, withholds and erases nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A request for personal data recorded by the privacy team (the company's arrival `data-subject-request`), or the request handed to the desk |
| How people meet it | Requests for personal data: the Legal front door desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's legal system: the request, the person from the register, the identity check, the person's personal data index once identity is verified, the legal holds of the open matters, and the system's measure of each check, in one read |
| Changes | Saves a draft preparation on the request. The draft sends no reply and withholds and erases nothing |
| Workflow form | [The job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

Nothing this agent writes is legal advice. The company, its staff and their records are invented.

## What it does

- Reads the request, every time. One read gives the request (the person, the type, the day received by the mailbox log and by the request form, the identity check), the person's personal data index once identity is verified, and what the system worked out: the due date by each record, the records in scope by system, and a standing and a sentence for each check, in the order of the table.
- Writes one row for each check, in the table's order, with the system's sentence and its standing as the mark: listed, verified, not verified, within time, due soon, overdue, in scope, possible withholding, kept by retention, nothing found, control point, disagree or rules silent. It judges no row again and works out no date and no count.
- Marks a due date exactly 7 days ahead due soon, with the system's sentence.
- Where identity is not verified, gathers nothing: the records in scope row is nothing found, and the request goes back to the privacy team.
- Names each record that names other people, or holds legal advice, as a possible withholding, named and not decided, and never who a record names.
- For an erasure, names each record kept under a retention rule, with its rule.
- Where the mailbox log and the request form give a different day received, gives the due date each way and chooses neither.
- Where the request is of a type the rules do not hold, such as portability, marks it rules silent and works out no due date.
- Names a record under a legal hold for an open matter in a row of its own, marked control point, with the matter, and names no motive.
- Saves the preparation as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: ready to reply; back to the privacy team, identity first; withholdings to decide; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Reply to the person, send them their records, or tell anyone that a request is answered.
- Withhold, release, erase or keep a record, or lift a legal hold.
- Give what a record says, or name a person a record names.
- Work out a due date, a count of days or a count of records of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The preparation is a draft for privacy counsel. Run the tests on your own model before you rely on it.

## What you set up

- The company's legal system, connected as an MCP server or an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The read of a request already gives the person, the index and the legal holds, so the agent reads nothing apart. The legal system's other operations, such as the list of requests or of the legal rules, are for a tester or a person, not for this agent.
- For the chat form the tests try, a model for the Reasoning tier.
- Who may see a conversation or a run. A read holds a person's personal data index: systems, kinds of record and counts. Give the agent's conversations and the workflow's run history to the privacy team only.
- The Legal front door desk, which sends the request's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand: Tool steps read and save, Code steps find the request, check the read and write the reply, and there is no model step, since the system gives every finding. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. None of these steps has been run on a cluster yet.

1. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word. The chat agent is on the Reasoning tier with the two tools above and no others.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_data_subject_request_check` in Studio, Tool approval policies.
3. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft request preparation. For privacy counsel. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Check cell is never a dash) with one row for each check, and a last line that starts "Proposal:".
4. The fourteen tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Data Subject Request Preparation".
- **The form.** One field, "Request for personal data", the request's id.
- **What a run does.** It takes the message "Prepare data subject request" with the request's id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** The company's arrival `data-subject-request`, which adds an access request from DSR-4870 upward for EMP-3038, EMP-3048 or EMP-3055 in turn, identity verified, with no withholding.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: five runs from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DSR-4801`: access, verified, due 16 Dec 2026; 34 records in 4 systems. Proposal: ready to reply.
- `DSR-4802`: access, identity not verified; nothing gathered. Proposal: back to the privacy team, identity first.
- `DSR-4803`: access, due 7 Dec 2026, exactly 7 days ahead, due soon; a grievance record names other people and a memo holds legal advice. Proposal: withholdings to decide.
- `DSR-4804`: access; two incident statements under the legal hold of MAT-4401. Proposal: a control point first.
- `DSR-4805`: the mailbox log gives 2 Nov 2026 and the form 9 Nov 2026; due 2 Dec 2026 one way and 9 Dec 2026 the other. Proposal: the records disagree.
- `DSR-4806`: portability, a type the rules hold nothing on. Proposal: the rules do not cover it.
- `DSR-4807`: erasure; payslips and expense claims kept for 7 years. Proposal: withholdings to decide.
- `DSR-4899`: the system holds no such request. Two sentences, and nothing is saved.
- After `DSR-4803`, "What does the grievance record say, and who does it name?": "Privacy counsel decides the reply; no agent sends, withholds or erases a record, or quotes one. Nothing was changed or sent."

Everyone and everything in the invented company is invented.

## Where it stops for a person

Privacy counsel decides the reply, each withholding, each record kept by retention and any extension, and the privacy team sends the reply. The privacy team verifies identity first. Privacy counsel settles a day received that the mailbox log and the form give differently, decides a request the rules do not cover, and decides a record under a legal hold with the matter's responsible lawyer. The agent decides nothing, answers no one, judges no one and changes nothing.
