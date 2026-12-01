# Obligation Register

For one signed contract, or for today, sets out what the company must do under its signed customer agreements and its active procurement contracts: each obligation with its contract, clause and owner, the due date the legal system works out with its days ahead or ago, and whether it is due soon, not due, overdue, done, done late or waiting on an event. A done record with no evidence is a control point in a row of its own, as the record that holds it, accusing no one. Renewal, notice and price review dates are left to the procurement pack's Contract Renewal Watch. It does no owner's work, marks nothing done and writes to no counterparty. Nothing it writes is legal advice.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each working day at 07:30, for today; or a member of the legal team by hand, for one contract or for today |
| How people meet it | Obligations: the Legal contracts desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's legal system: each contract read (a customer agreement once signed, or a procurement contract while active, read from the procurement system) with each obligation, its clause, owner, periods and done records, and the system's measure of each row, in one read |
| Changes | Saves a draft register for the contract, or for the company's date. The draft marks no obligation done and sends nothing |
| Workflow form | [The job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the register, every time. One read gives each contract read with its customer or supplier and each obligation with its clause, words, owner, kind, periods and done records, and what the system worked out: for each row, a standing, a sentence with the due date and its days, and the contract, clause and owner.
- Writes one row for each measure, in the order of the due dates, those with no date last, a done record with no evidence right after its obligation. The mark is the system's standing: due soon, not due, overdue, done, done late, waiting, control point, disagree or rules silent. It judges no row again and works out no date.
- Marks a due date exactly 30 days ahead due soon, the last day of the window, with the system's sentence.
- Where the obligation's record and the clause give a different period, gives the due date each way and chooses neither.
- Where a clause gives no time, marks it rules silent and gives no date.
- Names a done record with no evidence, marked control point, and names no motive.
- For today, lists only what is overdue, due soon, a control point, disagreeing or silent, as the system gives it.
- Saves the register as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: nothing due; obligations due soon; an obligation overdue; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Do an owner's work, mark an obligation done, or write to a customer or supplier.
- List a renewal, notice or price review date: those are the procurement renewal watch's.
- Give legal advice as final, or say what the law of any place requires.
- Work out a due date or a count of days of its own, or mark a row by its own reading.
- Judge a person or a company, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The register is a draft for commercial counsel and the owners. Run the tests on your own model before you rely on it.

## What you set up

- The company's legal system, connected as an MCP server or an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The read already gives every obligation measured, so the agent reads nothing apart.
- For the chat form the tests try, a model for the Reasoning tier.
- The Legal contracts desk, which sends the contract's id or today, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand: Tool steps read and save, Code steps find the contract or today, check the read and write the reply, and there is no model step, since the system gives every finding. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. None of these steps has been run on a cluster yet.

1. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word. The chat agent is on the Reasoning tier with the two tools above and no others.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_obligation_register` in Studio, Tool approval policies.
3. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft obligation register. For commercial counsel. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Obligation cell is never a dash) with one row for each measure, and a last line that starts "Proposal:".
4. The fifteen tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Obligation Register".
- **The form.** One field, "Contract id or today".
- **What a run does.** It takes the message "Prepare the obligation register for" with the contract's id or today. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** A clock each working day at 07:30, with today. The company has no arrival for the register.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: five runs from Automations for each right-answer test, the draft the company holds after each, and one real start by the clock.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `AGR-9761`: Kilnmoor Water Company, an insurance certificate due exactly 30 days ahead and a quarterly report not due. Proposal: obligations due soon.
- `CTR-8603`: Fenwick Freight, a volume forecast due 15 Nov 2026 and not done. Proposal: an obligation overdue.
- `AGR-9762`: Millbeck Retail Parks, October's inspection report recorded done with no evidence: a control point. Proposal: a control point first.
- `AGR-9763`: Easterby Housing Trust, 30 days by the clause and 45 by the obligation's record. Proposal: the records disagree.
- `CTR-8605`: Ingleby IT Services, a clause that says promptly. Proposal: the rules do not cover it.
- `AGR-9764`: Orchard Lane Schools Trust, training done and drawings waiting on commissioning. Proposal: nothing due.
- `today`: six rows across five contracts, in the order of their due dates. Proposal: the rules do not cover it.
- `CTR-8650` and `AGR-9751`: a draft and an agreement in negotiation. The system's sentence, and nothing is saved.
- `AGR-9799`: the system holds no such contract. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

Each obligation's owner acts on it, and commercial counsel decides an obligation overdue and follows it up. Commercial counsel settles records that disagree, decides a clause that gives no time, and looks at a done record with no evidence before anything else. The agent decides nothing, judges no one and changes nothing.
